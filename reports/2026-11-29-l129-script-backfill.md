# v1.2.9 · L1/L3：script 标签规则修复 + DB 回填（KR/JP）+ R7 审计

- 日期：2026-11-29（北京，谷段）｜工位：**backend**（`task-1`）｜唯一 DB 写窗口（Lead 已开）
- 依据：`reports/2026-11-28-lang1b-backfill-assessment.md` §1.3 / §4.2 / §6 L1·L3
- 范围：`etl/normalize_name.py`、`db/consistency_audit_identity.py`、`data/drugs.db`（**只改 `name_key.script`**）、
  `etl/test_normalize_name.py`、`lib/test_search_local_script.py`（新）、`tests/trilingual/run_tests.py`
- **未做**（按任务书）：`site/build.py` / `site/dist` / commit / 发布 / 各国 ingest / `name_key.lang` 回填

## 0 结论先行

1. **R7（script 与实际字符集不符）从 1,190 → 0**：把 R7 改成按 `name_variant.raw`（NFC 原文）判，并让
   `HANGUL_RE` 认 NFD 拆开的 Jamo「后，回填 `hangul=106,378` / `kana=1,184` 个 key，`db/consistency_audit_identity.py` 全库复跑 **0 条**。
2. **`name_key` 只动了 `script` 一列**：`key_id / norm / compact` 全表指纹不变；`name_key` 总数 **369,829**、
   `product` **731,078**、`name_variant` **416,162** 均不变；`PRAGMA integrity_check = ok`。
3. **数据/测试全绿**：`db/check_data.py` exit 0；`unittest etl` 105/105、`unittest lib` 75/75、
   `tests/trilingual` 82 例通过 79（3 个失败全部是 `ci_checks` 的既有 allowlist 缺口，与本改动无关，
   新增的 4 条 KR/JP 本地文字用例 **4/4 PASS**）。
4. **本版不改变检索键与 URL**：`key_id / norm / compact` 不动 → core 索引与韩文 Jamo 名字页 URL 不重建；
   浏览器「韩文搜不到」属 **L2 客户端归一化**（frontend 的 `site/build.py`），本工位未触碰。
5. 备份：`data/backups/drugs-20261129-prev129.db`（823,312,384 B，sha256 `76145CCA…DAE96`，与写前 `data/drugs.db` 逐字节一致）。

## 1 验收对照（任务书 ①–⑦）

| # | 验收项 | 结果 | 证据 |
|---|---|---|---|
| ① | R7 基线（改前）与改后 | 改前 **1,190**（旧口径）→ 改后 **0**（新口径，按 raw） | `.tmp/backend-l129/r7-before.json` / `r7-after.json`；§3 |
| ② | `script` 分布 before / after | `latin 333,170 → 225,608`；`hangul 0 → 106,378`；`kana 0 → 1,184`；`han 36,659` 不变 | §2 表；`db/q.py` 命令 §6 |
| ③ | 总数不变 | `name_key 369,829`、`product 731,078`、`name_variant 416,162`、其余表同（audit `counts` 前后完全相等） | `r7-before.json` vs `r7-after.json` |
| ④ | `db/check_data.py` | exit **0** | 改前 exit 0；改后输出 `.tmp/backend-l129/check-data-after.txt` |
| ⑤ | `unittest etl` / `unittest lib` / trilingual | etl **105 OK**；lib **75 OK**；trilingual **82 例通过 79，3 个失败全在 allowlist**（见 §5） | 命令见 §6 |
| ⑥ | 新增 KR/JP 用例 ≥3 条 | **6 条**（DB 现查真实名：KR 3 / JP 3，固定 2 + 自动抽样 4）在 `lib/test_search_local_script.py`；trilingual 另加 **4 条**（KR 2 / JP 2，`cat=ko/ja`） | §5 |
| ⑦ | 报告 | 本文件 | — |

## 2 改前 / 改后数字（现查，不照抄旧数字）

### 2.1 `name_key.script` 分布

```sql
SELECT script, COUNT(*) FROM name_key GROUP BY script ORDER BY 2 DESC;
```

| script | 改前 | 改后 | 变化 |
|---|---:|---:|---:|
| latin | 333,170 | 225,608 | −107,562 |
| han | 36,659 | 36,659 | 0 |
| hangul | 0 | **106,378** | +106,378 |
| kana | 0 | **1,184** | +1,184 |
| 合计 | 369,829 | 369,829 | 0 |

### 2.2 R7（`name_key.script` 与文本实际字符集不符）

| 口径 | 库 | R7 | by_pair |
|---|---|---:|---|
| 旧口径（按 `norm`，HANGUL_RE 只认音节；改前代码） | 改前 | **1,190** | `latin→kana 1,184` + `han→kana 6`（假阳性） |
| 新口径（按 raw，HANGUL_RE 认 Jamo） | **改前备份库** | **107,562** | `latin→hangul 106,378` + `latin→kana 1,184`（6 条假阳性消失） |
| 新口径 | 改后现库 | **0** | — |

> 读法：旧口径对 10.6 万个韩文 key **完全盲**（Jamo 不匹配音节正则），只报 1,190；新口径在回填前能报出
> **107,562**，回填后归零。这说明「R7=0」不是审计变松，而是标签与规则同时对齐。
> 其它 7 条规则计数前后完全一致：R1 25,325 / R2 99 / R3 13,442 / R4 10,220 / R5 2,095 / R6 852 / R8 3,630。

### 2.3 其它计数

| 项 | 改前 | 改后 |
|---|---:|---:|
| `product` | 731,078 | 731,078 |
| `name_key` | 369,829 | 369,829 |
| `name_variant` | 416,162 | 416,162 |
| `product_name` | 942,585 | 942,585 |
| `product_component` | 922,345 | 922,345 |
| `key_id + norm + compact` 指纹（sha256 全表） | — | `21048b4c…5cc15fc2`（写前写后一致） |

## 3 改了什么

### 3.1 规则：`etl/normalize_name.py::_script()`

- 新增 **Kana**（`\u3040-\u30ff`）与 **Hangul（含 Jamo）** 分支：
  `\uac00-\ud7af`（音节）+ `\u1100-\u11ff`（Jamo）+ `\u3130-\u318f` + `\ua960-\ua97f` + `\ud7b0-\ud7ff`。
- **Han 优先**保持不变：日文混合名（汉字 + 假名）仍记 `han`；顺序 Han → Kana → Hangul → Cyrillic → latin。
- 只改 `script` 的推导，不动 `norm` / `compact` / `strengths` / `form_hint` —— 已验证既有 `etl` 105 个测试全过。
- 入库端白名单已含 `kana/hangul`（`ingest_ema_medicines.py:512`、`ingest_hk_druglist.py:359`、`ingest_artg_medicines.py:419/461`、
  `ingest_tw_tfda.py:571`），未来重跑入库不会再落回 `latin`。

### 3.2 审计：`db/consistency_audit_identity.py`

- `HANGUL_RE` 加 Jamo（同上四段），否则 R7 对 NFD 韩文 key 不可见。
- `rule7_script()` 改为**按 raw 判**：取该 key 的第一条非空 `name_variant.raw`，空才回退 `norm`。
  原因：`normalize()` 会删「錠/片/顆…」等剂型词，日文「ユーロジン錠」的 norm 只剩假名，
  按 norm 复核会产生 6 条 `han→kana` 假阳性（2026-11-28 评估 §1.3）。

### 3.3 DB 回填（唯一写库动作）

```sql
-- 写前备份：Copy-Item data\drugs.db data\backups\drugs-20261129-prev129.db
BEGIN IMMEDIATE;
-- 韩文 Jamo（U+1100–U+11FF）：字面就是下面方括号里的 ᄀ-ᇿ
UPDATE name_key SET script='hangul'
 WHERE script='latin' AND norm GLOB '*[ᄀ-ᇿ]*';   -- 106,378 行
-- 假名（U+3040–U+30FF）：字面就是下面方括号里的 ぀-ヿ
UPDATE name_key SET script='kana'
 WHERE script='latin' AND norm GLOB '*[぀-ヿ]*';   --   1,184 行
COMMIT;
```

> 上面两行方括号里是**真实字符**（不是 `\uXXXX` 字面量）；实际执行脚本 `.tmp/backend-l129/backfill.py` 用 Python 转义拼出同样的 SQL。

- 写前先用**内存模拟**（`.tmp/backend-l129/simulate.py`）核对：回填后分布 `hangul=106,378 / kana=1,184`、
  R7（新口径）= 0，才执行真写。
- 执行脚本 `.tmp/backend-l129/backfill.py` 内置保护：`rowcount` 与预期不符 → **ROLLBACK**；`name_key` 总数变化 → **ROLLBACK**；
  提交后复核 `key_id+norm+compact` 指纹、`product` / `name_variant` 计数、`PRAGMA integrity_check`。
- 未新增/删除任何名字行；未重跑 ingest；未改 `key_id / norm / compact`；未回填 `lang`（任务书明确本版不做，仍全 NULL）。
- **回滚方法**：停掉一切读库任务后，用备份覆盖 `data\drugs.db`（`Copy-Item data\backups\drugs-20261129-prev129.db data\drugs.db -Force`），
  再复核 `script` 分布回到 `latin=333,170 / han=36,659`。

## 4 测试与数据体检

| 检查 | 命令 | 结果 |
|---|---|---|
| 归一化单测 | `python -m unittest discover -s etl -t etl` | **105 例 OK**（新增 `test_script_tag`：Hangul/NFD-Jamo/Kana/Han 优先/Cyrillic/Latin） |
| 检索单测 | `python -m unittest discover -s lib -t lib` | **75 例 OK**（新增 4 个测试方法，6 条 KR/JP DB 现查用例；约 +3.5 s，仍属 fast 档） |
| 三语检索 | `python tests/trilingual/run_tests.py --jobs 8` | **82 例通过 79**；ko 2/2、ja 2/2 全 PASS；3 个失败见 §5 |
| 数据体检 | `python db/check_data.py` | **exit 0**（改前也 exit 0）；`== counts ==`：products 731,078 / name_keys 369,829 / names 942,585 不变 |
| 一致性审计 | `python db/consistency_audit_identity.py --json …` | R7 **0**（改前 1,190）；R1–R6/R8 数字不变；表计数全等 |

### 新增 KR/JP 用例（不手写期望，全部从 DB 取）

1. `lib/test_search_local_script.py`（进 fast CI 的 `unittest lib`）：
   - 固定 2 条：`KR-200805356`（간포트점안액，Bimatoprost+Timolol）、`JP-1124001B1039`（ユーロジン散1%，Estazolam）；
   - 自动抽样 4 条（KR/JP 各 2，按 `product_id` 排序，script 分别为 `hangul` / `kana`）；
   - 断言：`script` 标签正确 → `normalize(raw).norm == 库内 norm` 且存在于 `SearchIndex._norm_set`（服务端 exact 分支前提）
     → `SearchIndex.name_page(key_id)` 带出该产品成分与国家。无 `data/drugs.db` 时整类 skip。
2. `tests/trilingual/run_tests.py`（全量 CI；端到端 `SearchIndex.search()`）：
   - `cat=ko`：`간포트점안액`→bimatoprost、`종근당아스피린정`→aspirin；
   - `cat=ja`：`ユーロジン散1%`→estazolam、`アモバルビタール`→amobarbital；
   - 4/4 通过，Top-1 也全部命中（输出里没有新增 `[FAIL]` 行）。

> 说明：`lib` 侧刻意不跑 `search()` 全链路——KR/JP 名 exact 命中后 `hits<5` 会触发全库 `difflib` 模糊回退（单查询 3–5 s），
> 6 条用例会让 fast CI 多 ~45 s；端到端 `search()` 交给 trilingual（全量、8 进程并行）覆盖。

## 5 已知缺口 / 非本次失败（必读）

1. **trilingual 3 个失败都是历史 allowlist 缺口**：`metformin/combo`（zh 西格列汀二甲双胍片）、
   `beclometasone/dup_inn`（en beclomethasone）、`chlorphenamine/dup_inn`（es clorfenamina）。
   `deploy/ci_checks.py` 的 `ALLOWED_TRILINGUAL_FAILURES` 已登记这三类（词表/INN 拆分问题，2026-10-30 基线），
   与本次 `script` 改动无关：现有 en/es/zh 查询的 `_script()` 返回值不变，`normalize().norm` 也不变。
   `ci_checks` 的判定为 PASS（未登记失败 0，82≥78、79≥74）。
2. **浏览器韩文检索（P0）仍待 L2**：`site/build.py` 客户端 `norm()` 产出 NFC、索引键是 NFD。本工位按任务书**不碰** `site/build.py`；
   本报告只保证服务端 / CLI / 评测口径命中（`cli.py "간포트점안액"`、`SearchIndex.search()` 均命中 `KR-200805356`）。
3. **`name_key.lang` 仍全 NULL**（369,829 行）：任务书明确本版不回填；若后续按语言分组展示需另开任务。
4. **韩文名字页 URL 仍是 NFD Jamo**（`site/dist/name/…`）：本版 `key_id` 不变，URL 不变；NFC 键迁移仍属 v1.3.x（评估 §4.3）。
5. **`tests/trilingual/gen_cases.py` 的取样池会变**：该生成器按 `script='latin'` 抽拉丁样本，回填后 KR/JP 名不再落 `latin`；
   这是预期（生成器不入 CI，且用例集 `cases_v*.json` 未改）。
6. **未跑 `deploy/ci_checks.py`**：fast 档的 dist 检查读 `site/dist`，谷段 `site/build.py` 与发布由 frontend / release 工位占着
   （AGENTS §7 构建/发布单通道），本工位逐项跑了它包含的等价比验（py 单测 / check_data / trilingual）并全绿；
   全量 `ci_checks`（含首屏、dist 完整性）由 release 在构建窗口执行。
7. **工作树有其它工位改动**（`CHANGELOG.md`、`deploy/ci_checks.py`、`deploy/verify_live.py`、`docs/`、`data/release_notes_i18n.json`、
   `tests/test_longtail_langs.py`、`.dsh/` 等）：本工位**未触碰、未 commit**；我的改动仅 §3 所列文件 + 本报告。
8. **构建前重量 core**：本版不改索引键，理论上 core 字节不变；但按评估 §7-9，构建前仍应现量
   `site/dist/data/idx/core.json`，不要拿 2026-11-26 的 67.96 / 13.32 MB 当下一版基线。

## 6 复现命令（全量，可逐条复制）

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

# 1) 现状分布 / 总数（只读）
& $py db\q.py "SELECT script, COUNT(*) FROM name_key GROUP BY script ORDER BY 2 DESC"
& $py db\q.py "SELECT (SELECT COUNT(*) FROM name_key) name_key, (SELECT COUNT(*) FROM product) product"

# 2) R7（写库前后各跑一次，--json 留证据）
& $py db\consistency_audit_identity.py --json .tmp\backend-l129\r7-before.json
& $py db\consistency_audit_identity.py --json .tmp\backend-l129\r7-after.json
& $py -c "import json;d=json.load(open(r'.tmp/backend-l129/r7-after.json',encoding='utf-8'));print([r['count'] for r in d['rules'] if r['id']=='R7'])"

# 3) 回填模拟（只读，先看分布与 R7 预测再动手）
& $py .tmp\backend-l129\simulate.py
# 4) 备份 + 回填（脚本内置 rowcount/总数/指纹保护）
Copy-Item data\drugs.db data\backups\drugs-20261129-prev129.db
& $py .tmp\backend-l129\backfill.py

# 5) 验收
& $py db\check_data.py
& $py -m unittest discover -s etl -t etl
& $py -m unittest discover -s lib -t lib
& $py tests\trilingual\run_tests.py --jobs 8
```

## 7 证据清单

| 文件 | 内容 |
|---|---|
| `.tmp/backend-l129/r7-before.json` | 改前 R7=1,190（旧口径）+ 8 条规则 + 各表计数 |
| `.tmp/backend-l129/r7-after.json` | 改后 R7=0（新口径）+ 其余规则/计数与改前完全一致 |
| `.tmp/backend-l129/simulate.py` | 回填前内存模拟（候选行数 / 回填后分布 / R7 预测） |
| `.tmp/backend-l129/backfill.py` | 实际 UPDATE 脚本（rowcount 校验、指纹、integrity_check） |
| `.tmp/backend-l129/check-data-after.txt` | 改后 `check_data` 全量输出（exit 0） |
| `.tmp/backend-l129/trilingual-after.txt` | 改后 trilingual 全量输出（82 例 / 79 通过 / 3 个 allowlist 失败） |
| `.tmp/backend-l129/trilingual-krjp.json` | 新增 KR/JP 4 例的逐条明细（4/4 PASS） |
| `data/backups/drugs-20261129-prev129.db` | 写前备份（823,312,384 B；sha256 `76145CCA77DB93534A28E706C58D7DBB746DC6EF5523D818AF03EC2AA32DAE96`） |
