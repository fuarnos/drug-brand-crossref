# NEXT-6 身份模型只读审计（2026-12-22 谷段）

> 执行：backend 工位｜状态：**只读审计完成**，未改库 / 未改实现 / 未改测试 / 未改页面、队列、CHANGELOG、site/dist；未 ingest、未 build、未发布、未 commit。
> 截至：**北京时间 2026-12-22 03:40（UTC+8）**。数据库 `data/drugs.db`（mtime 2026-12-16 11:27:55，831,275,008 B），连接只用 `sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`；`product.retrieved_at` 范围 2025-04-04～2026-12-17。
> 范围：六层职责、现有合并规则、重复 variant、未核验 fuzzy / 近似映射、盐型 / 成分合并风险、空字段、过度合并或把不确定写成确定、分优先级清单与守卫测试建议。只谈身份与来源，不含任何用药 / 替代结论。

## 1. 结论（先说答案）

1. **六层职责本身是清楚的**：`source` 记来源，`substance` 是规范活性成分，`variant` 是盐型 / 水合物 / 酯层，`product` 是某国一个包装，`product_name` / `name_key` 是查找键，`collision` 是只由视图推导的碰撞分级（非表、无人工标注）。主要问题不在 schema，而在**入口把近似当确定、碰撞只认 substance_id、同一身份被拆成多个 id / 多个盐型**，以及**无成分产品静默不进碰撞**。
2. **未核验近似映射已经落库且无逐条出处（P1）**：MX `mx_inn_map.json` 1,513 个 term 中 **219 个 via=fuzzy**（score 0.900～0.978，97 个 <0.92），最近 `cofepris_mx-2026-10-25` 的 `ingest_run.note` 记 **inn_fuzzy=526 个组件**；TW `tw_ingredient_aliases.csv` 有 **82 条"名称相似度"status=mapped / confidence=medium**（occ_full 合计 440）。有可指认的可疑项，例如 TW `SORBIC ACID → Ascorbic Acid`（0.91，12 次）、`DEXTROSE HYDROUS → Dextrose Anhydrous`（0.94，15 次）。组件层没有任何 `via / score / verified` 可回查。
3. **collision 看不见盐型 / 水合物 / 同物异名（P1）**：同一 substance_id 下 **1,803 个 info + 243 个 warning** 名称键对应多个 variant；其中 **1,789 info + 243 warning** 的 salt/hydrate/ester/salt_code 组合不同，**24 info + 5 warning** 含 ≥2 个已分类 salt_code（如 `amlodipine` 的 besylate/benzoate、`clindamycin` 的 phosphate/HCl、`chlorpromazine` 的 HCl/pamoate 都判 info）。另有 **64 个名称键**同时出现 `substance_aliases.csv` 同组的两个 substance，**38 个仍判 severe**（含 `葡萄糖注射液`：glucose 4,311 产品 + dextrose 1 产品，4,312 产品 severe）。
4. **重复 / 盐型缺口是"过度合并"与"过度拆分"并存（P1）**：按 `inn_en` 去标点小写后有 **113 组 / 332 个 substance / 涉及 17,819 个产品**（全英文 82 组、全 cn-* 26 组、混合 5 组）；完全相同的 variant 身份字段有 **28 组 / 57 个 variant / 1,559 个产品**；`salt<>''` 但 `salt_code=''` 有 **481 个 variant / 被 75,999 个产品引用**。同时 `data/cross_market_merge_candidates.csv` 的 **178 个 status=mergeable 中 125 个是 confidence=low**（125 条证据文字均含"模糊"，分数 0.84～0.98），`auto_merge_substances.py --pairs` 装载时只看 status / route，不看 confidence。
5. **身份覆盖缺口很大（P1）**：**76,020 / 736,189 个产品没有 product_component**（KR 47,770、MY 17,637、JP 2,708、US 2,314 等），它们**不进 collision**；**75,931 个 name_key / 72,951 个有名称的产品**因此没有 collision 行。这些产品不能表述成"已确认成分"。
6. **来源与空字段（P2）**：`substance` 溯源四列 **12,692 / 16,606（76.4%）全空**，其余 3,914 全是 `imported`（high 2,925 / medium 989）；`source` **29 / 48 行 data_as_of 为空**（关联 42,717 个产品，其中 42,706 个只有 live/annual note）；`name_key.lang` **374,286 行全空**；`product_name` 里有 **5,197 条 `name_type='colloquial'`**（2,656 key，全部来自 zva_lv，raw 看着是商品名 / 包装文字），与 AGENTS §4「俗称 / 旧名进 nickname、不进 product_name」冲突；63 个产品有多个 primary name、127,091 个产品没有 primary name（126,716 个来自 CN nhsa，商品名空白属源事实）。

## 2. 口径与复现

### 2.1 现查计数

| 对象 | 行数 | 说明 |
|---|---:|---|
| `source` / `ingest_run` | 48 / 38 | 来源登记 / 入库批次 |
| `substance` | 16,606 | `inn_en` UNIQUE；`name_lang`：en 14,753 / zh 1,759 / other 46 / NULL 48 |
| `variant` | 18,222 | `strength_basis`：unknown 18,184 / salt 38；`interchange` 全部 unknown |
| `product` | 736,189 | 17 个国家 + EU 层 |
| `product_component` | 930,824 | 76,020 个产品 0 组件 |
| `product_name` | 950,207 | trade 551,717 / inn 393,293 / colloquial 5,197 / old 0 / translit 0 |
| `name_key` / `name_variant` | 374,286 / 422,725 | `name_key.lang` 全 NULL |
| `collision`（视图） | 290,915 | info 251,970 / warning 1,112 / severe 37,833 |

复跑连接：

```python
import sqlite3
c = sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)
```

单条查询也可用 `& $py db/q.py "SELECT ..."`（`$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'`）。以下 SQL 均针对同一只读连接；JSON / CSV 统计用 Python 只读打开 `data/mx_inn_map.json`、`data/tw_ingredient_aliases.csv`、`data/cross_market_merge_candidates.csv`、`data/substance_aliases.csv`。

### 2.2 核心复核 SQL

```sql
-- 表计数 / collision 对象类型
SELECT type FROM sqlite_master WHERE name='collision';           -- view
SELECT level, COUNT(*) FROM collision GROUP BY level;
SELECT COUNT(*) FROM product p WHERE NOT EXISTS
  (SELECT 1 FROM product_component pc WHERE pc.product_id=p.product_id);  -- 76020

-- 完全相同字段的重复 variant；非空 salt 但 salt_code 空；未使用 variant
SELECT COUNT(*) groups, SUM(n) rows FROM
  (SELECT COUNT(*) n FROM variant GROUP BY substance_id,salt,hydrate,ester,salt_code,strength_basis HAVING n>1);
SELECT COUNT(*) FROM variant WHERE salt<>'' AND salt_code='';
SELECT COUNT(*) FROM variant v WHERE NOT EXISTS
  (SELECT 1 FROM product_component pc WHERE pc.variant_id=v.variant_id);

-- 同一 substance 下 salt/hydrate/ester/salt_code 组合不同、collision 却仍 info
WITH x AS (
  SELECT pn.key_id, COUNT(DISTINCT v.substance_id) ns, COUNT(DISTINCT v.variant_id) nv,
         COUNT(DISTINCT CASE WHEN v.salt_code NOT IN ('','non_salt','mixed') THEN v.salt_code END) nsalt,
         COUNT(DISTINCT v.salt||'|'||v.hydrate||'|'||v.ester||'|'||v.salt_code) nform
  FROM product_name pn JOIN product_component pc ON pc.product_id=pn.product_id
  JOIN variant v ON v.variant_id=pc.variant_id GROUP BY pn.key_id)
SELECT c.level, COUNT(*), SUM(x.nsalt>1), SUM(x.nform>1)
FROM x JOIN collision c ON c.key_id=x.key_id WHERE x.ns=1 AND x.nv>1 GROUP BY c.level;
-- info|1803|24|1789 ; warning|243|5|243

-- 有名称但不在 collision 的名称键
SELECT COUNT(DISTINCT pn.key_id) FROM product_name pn
WHERE NOT EXISTS (SELECT 1 FROM collision c WHERE c.key_id=pn.key_id);  -- 75931
```

MX / TW 近似映射的 JSON、CSV 统计：

```python
import json, csv, collections
m = json.load(open('data/mx_inn_map.json', encoding='utf-8'))['terms']
fz = {k:v for k,v in m.items() if v.get('via')=='fuzzy'}       # 219
print(len(fz), min(v['score'] for v in fz.values()), max(v['score'] for v in fz.values()))
tw = list(csv.DictReader(open('data/tw_ingredient_aliases.csv', encoding='utf-8-sig')))
print(collections.Counter((r['status'], r['confidence']) for r in tw))
print(sum(1 for r in tw if r['status']=='mapped' and '相似度' in r['evidence']))   # 82
```

`ingest_run` 的 MX 统计：

```sql
SELECT run_id, finished_at, note FROM ingest_run WHERE source_id='cofepris_mx'
ORDER BY finished_at DESC LIMIT 1;   -- note 含 "inn_fuzzy": 526
```

## 3. 六层职责与现有合并规则复核

| 层 | 现职责 | 现有合并 / 推导规则 | 本次审计发现 |
|---|---|---|---|
| `source` | 来源登记：url / license / retrieved_at / data_as_of / note；`product.source_id NOT NULL` | 无合并；来源逐条登记 | 29/48 无 `data_as_of`；`mx_ccby_pervolume`、`cima_combo_fix` 两行 url / license / retrieved_at 全空；组件映射路径不落来源层 |
| `substance` | 规范活性成分；`inn_en` UNIQUE；溯源四列 `source_id/method/confidence/decided_at` | 仅脚本合并：`auto_merge_substances.py` 全库扫描按 ATC 前 5 位分组、英文归一或中文完全相同才成对（保留产品多者）；`merge_cn_substances.py` / `merge_es_substances.py` 只吃 `status=mergeable` 且做源 / 目标 / 单 base variant / 引用 / corroboration 校验，默认只删 cn-* / mx-es-* 源侧（ES 另有 `--include-unprefixed` 门槛），带撤销清单 | 113 组归一化同名 substance；`substance_aliases.csv` 25 行 / 23 组与 DB 未合并状态并存；说明"同物异名"目前是检索层扩展，不是身份层统一 |
| `variant` | 盐型 / 水合物 / 酯；`salt` 保留来源原文，`salt_code` 规范化，`strength_basis` 默认 unknown，`base_fraction` 默认 1.0，`interchange` 默认 unknown | `normalize_salts.classify_salt` 分流；`apply_salt_fractions.py` 写折算须 salt 命中且 `strength_basis` 已确认，默认不猜 | 481 个 variant 有 salt 文字但 salt_code 空；50 组 / 105 个 variant 同一已分类 salt_code 下仍有多个 variant（hydrate / ester / 原文盐名差异）；28 组身份字段完全相同的重复 |
| `product` | 一个国家 / 区域的一个包装；身份由「国家 × 剂型 × 规格 × 活性成分」锁定 | `product_component` 用 `(product_id, ord)` 挂 variant；不按商品名去重 | 76,020 个产品无组件（10.3%）；7,118 个产品同一 substance 出现多次、6,568 个产品同一 variant 出现多次（多为不同 ord / 不同规格的联合包装，不能盲去重） |
| `product_name` / `name_key` | L3 归一化查找键；`name_type` 五值；`nickname` / `drug_term` 是另一条按成分的入口 | 同 key 由 `norm` UNIQUE；`collision` 挂 `product_name.key_id` | 5,197 条 LV `colloquial` 挂到产品；885 组 compact 重复（1,787 key）、2,773 个 raw 挂在多个 key；`name_key.lang` 全空 |
| `collision` | 由视图自动推导；`severe` = 多成分，`warning` = 同成分不同 release，`info` = 其余 | **只看 `COUNT(DISTINCT substance_id)` 与 `COUNT(DISTINCT release)`**，加 trade / ≥3 成分的降级条件；不读 variant 的盐型、不读 `substance_aliases.csv`、INNER JOIN product_component 故无组件产品不参与 | 29 个名称键多 salt_code 仍 info / warning；38 个同物异名键仍 severe；75,931 个名称键没有 collision 行 |

**合并候选表的额外风险**：`data/cross_market_merge_candidates.csv` 457 行 = mergeable 178 / uncertain 227 / needs_target 52；178 个 mergeable 中 **low 125 / medium 51 / high 2**，证据分布 existing_override 148、duplicate_name 25、cn2en 2、who_inn 2、mx_inn_map 1。低置信示例：`Condroitín ≈ Chondroitin (0.95)`、`Amilmetacresol ≈ Amylmetacresol (0.93)`、`Tétanos ≈ Tetanus (0.86)`。`auto_merge_substances.py::load_pairs_csv` 只按 `route` / `status` 过滤（默认还要求 pair 双方均为 cn-*），**不读 confidence**；若未来放开 `--allow-non-cn`，这些 low 项会被直接消费——守卫必须把"候选可合并"与"已核验"分开。

## 4. 分优先级问题清单

| 优先级 | 问题 | 现查数字（可复核） | 影响 / 判断 |
|---|---|---|---|
| **P1** | 近似 / fuzzy 映射当确定身份落库，无逐条复核出处 | MX：219/1,513 term via=fuzzy（score 0.900～0.978；97<0.92）；最新 MX ingest `inn_fuzzy=526` 组件；把 fuzzy term 与现库 MX `name_type='inn'` key 相交有 142 term / 390 产品。TW：82 条相似度 mapped/medium（440 次 occ_full），另有 8 条相似度 suggested。候选表：125/178 mergeable 为 low | 同一 substance 可能被错配到别的成分；页面与检索无法区分"人工确认"与"fuzzy 猜中"。优先：先只读复核可疑项，再给映射加 `verified / evidence / reviewer` 字段，未核验的不得按确定成分展示 |
| **P1** | `collision` 不区分同 substance 的盐型 / 水合物 / variant | 同 substance 多 variant：info 1,803 / warning 243；form 不同：info 1,789 / warning 243；≥2 已分类 salt_code：**info 24 / warning 5**；示例 `amlodipine`（besylate / benzoate / 空）、`clindamycin`（phosphate / HCl / 空）、`chlorpromazine`（HCl / pamoate / 空）均 info | 同名同成分、盐型不同被标"只是剂型 / 规格不同"，低于"不可互换"风险；这是视图规则盲区，不是让人手标 collision |
| **P1** | 同物异名仍被判 severe，且与检索层口径不一致 | `substance_aliases.csv` 25 行 / 23 组；64 个名称键混合同组 ≥2 substance（**38 severe / 26 info**）；最高 severe `葡萄糖注射液` = glucose 4,311 + dextrose 1 = 4,312 产品 | `lib/search.py` 用同物异名做检索扩展，`collision` 不知道；同名不同药的噪声 + 卡片警示自相矛盾。建议由别名表派生降级规则（仍非人工标注） |
| **P1** | 身份被重复拆分 + 盐型归一缺口 | `inn_en` 归一化后 113 组 / 332 substance（全英文 82 组、全 cn-* 26 组、混合 5 组；含 147 个 cn-* 行）/ 涉及 17,819 产品；完全重复 variant 28 组 / 57 个 / 1,559 产品；`salt<>''∧salt_code=''` **481 variant / 75,999 产品**（top: hcl 105、hydrochloride 77、sodium 38、monohydrate 22）；未使用 variant 150 | 同一成分多 id 会制造 severe / 跨国对应断裂；盐型未归一使同盐不同写法无法合并；但 15 组同 `inn_zh` 里存在 `luliconazole` vs `lanoconazole` 都叫"卢立康唑"这类错译，**不能用中文名直接合并**；`(substance_id, salt_code)` 粗并也会误伤 438 组中的组合成分变体（如 calcium:non_salt 23 个），必须按完整字段 + 来源证据 |
| **P1** | 无组件的产品被静默排除出碰撞 / 身份链 | 76,020 产品无组件（KR 47,770、MY 17,637、JP 2,708、US 2,314、AU 1,495、CZ 1,267、LV 1,255、FR 1,186、EU 165、MX 121、SG 66、NO 36）；75,931 name_key / 72,951 产品没有 collision 行 | 这些产品只有名称 / 登记信息；若页面或检索把名称命中当成"成分已确认"就是把不确定写成确定。应显示"成分未确认 / 待核验"，并纳入覆盖率与守卫基线（不是 bug 一刀切） |
| **P2** | 来源日期 / 溯源空字段 | `source` 29/48 无 `data_as_of`，关联 42,717 产品（cima 25,395、cofepris_mx 10,878、tga_cmi 4,730、artg_detail 1,559、artg_enrich 144、manual_seed 11）；其中 42,706 只有 `data_as_of_note`，manual_seed 11 产品两个字段都没有；23/48 两个字段都无；`source.url` 空 3（另含 manual_seed）、license / retrieved_at 空 2（mx_ccby_pervolume、cima_combo_fix）。`substance` 溯源 NULL 12,692；`name_lang` NULL 48；`name_key.lang` NULL 374,286（100%） | 审计/页面无法给"截至时点"和"来源未记录"一个可复现的界；`manual_seed` 等 11 个种子产品的日期链最弱 |
| **P2** | `product_name` 层语义漂移 + 名称键质量 | LV `colloquial` 5,197 行 / 2,656 key / 5,197 产品，raw 为 `ORFARIN 5MG TABLET`、`Bepanthen`、`Milgamma 100 mg/100 mg film-coated tablets` 等（更像商品名 / 包装文字）；63 个产品多个 `is_primary=1`（全 hc_dpd/CA）；20 个产品有 trade 但无 primary；127,091 个产品无 primary（CN nhsa 126,716）；compact 重复 885 组 / 1,787 key；2,773 个 raw 挂多个 key | 俗称 / 旧名应指向成分（`nickname`）而非产品；`colloquial` 挂在产品会以非 trade 之身进入 collision 的降级分支；多 primary、重复 compact 令同一名字被拆成多个 key，碰撞与命中不稳定 |
| **P2** | 盐名 / 非典型 substance 混在 substance 层 | 48 个 `name_lang IS NULL` 的 substance 中，按 `substance_id` 词尾可指认 **18** 个含盐 / 酯 / 前药词（`quinine-sulfate`、`fluphenazine-hydrochloride`、`chloroquine-phosphate`、`lithium-citrate`、`gadoxetate-disodium`、`cabozantinib-laurylsulfate`、`venglustat-malate`、`tebipenem-pivoxil`、`denosumab-adet`、`copper-arsenate` 等）；48 个合计 37 个 variant / 54 个产品，ATC 45/48 空、provenance 全 NULL | 少数盐 / 前药被当成独立 substance（可能与 base 撞 severe）；量小，先逐条核，不可批量按词尾合并（有的确是独立 INN） |
| **P3** | 其它一致性 | 7,118 个产品同一 substance 出现多次 / 6,568 个同 variant 重复（不同 ord 或规格）；`variant.strength_basis` unknown 18,184（99.8%）；`interchange` 全 unknown | 同成分重复组件多为合法联合包装（如 Trikafta 的 ivacaftor 150mg+75mg 不同 ord、Femoston 两个 estradiol 成份），不能按 `product_id+variant_id` 去重；`strength_basis=unknown` 表示折算层没有做结论，属正确保守状态，但不要表述成"可折算" |

## 5. 可自动化守卫测试建议（不现在改代码 / 测试）

| 守卫 | 只读断言 | 现查命中（基线） |
|---|---|---:|
| G1 近似映射门禁 | 读 `mx_inn_map.json` / `tw_ingredient_aliases.csv`：`via=fuzzy` 的 term 或 `status=mapped ∧ confidence!=high` 的相似度别名，必须有 `verified=true + evidence + reviewer` 才允许被 ingest 采用；否则 fail | MX 219 term / 526 组件；TW 82 mapped-similarity（440 次） |
| G2 同物异名不判 severe | 用 `substance_aliases.csv` 并查集求组；对每个 name_key 取全部 substance，若同一组出现 ≥2 个，断言 `collision.level != 'severe'`（或 documented exception 清单，由规则派生，不手标） | 38 severe / 26 info（共 64 键） |
| G3 盐型不能静默 info | SQL：`ns=1 AND nsalt≥2 AND level='info'` 必须为 0；`ns=1 AND nform≥2` 的键必须进入显式 review 列表而非静默 info | 24 info（另有 5 warning / 1,789 info 多 form） |
| G4 variant 卫生 | `GROUP BY substance_id,salt,hydrate,ester,salt_code,strength_basis HAVING COUNT(*)>1` 必须 0；`salt<>'' AND salt_code=''` 必须 0 或逐条 review；未使用 variant 必须 0（或白名单） | 28 组 / 57；481 / 75,999 产品；150 |
| G5 合并候选置信门禁 | `cross_market_merge_candidates.csv` 中 `status=mergeable ∧ confidence in (low,medium)` 不得被任何 `--apply` 路径消费；`--pairs` 装载必须校验 confidence；若 assert 只能 `status=mergeable ∧ confidence=high` 才可自动合并 | 178 mergeable 中 125 low、51 medium、2 high |
| G6 身份完整度棘轮 | 按 source 输出 `无组件产品数`、`无 collision 名称键数` 基线；每次写库不得上升（上升须显式批准并改基线）；`product_component` 逐条可回溯到 variant / substance | 76,020 / 75,931；`ingest_run` 记 0 组件分市场 |
| G7 来源完整度 | 每个被产品引用的 `source` 至少 `data_as_of OR data_as_of_note` 非空；`url/license/retrieved_at` 非空；每组 source 的 `data_as_of` 若空须在报告中显式列出 | 42,717 产品只挂 `data_as_of` 空源（42,706 有 note、11 manual_seed 无 note）；23/48 两者皆空；3 源 url 空、2 源 license 空 |
| G8 名称层不变量 | 每产品 `is_primary=1` ≤1（0 可）；有 trade 的产品应有 primary；`product_name.name_type IN ('colloquial','old')` 必须 0（或经批准的迁移表）；`name_key.lang` 回填后不得空 | 63 多 primary；20 有 trade 无 primary；5,197 colloquial；374,286 NULL lang |
| G9 溯源回填棘轮 | `substance` 溯源 NULL 数、`name_lang` NULL 数不得增加；补全前用"来源未记录 / 待核验"呈现，不伪造 | 12,692 NULL / 48 NULL |
| G10 只读 crash test | 在 `ci_checks.py --fast` 中跑本审计 SQL 的只读 smoke：所有断言用 `mode=ro`，不写 `.tmp` / DB；对不确定项输出计数与样本 key，不输出"已确认" | 本次审计本身可作脚本化蓝本 |

> 以上均为**只读断言 / 棘轮**，不手工改 `collision`，不改公开口径；当前命中数即修前基线。

## 6. 未做 / 边界

- 本报告不做任何写操作（无 ingest、无 init_db、无 merge、无 build / sync / verify_live / commit）；所有 SQL 均为 `mode=ro`。
- 未重跑 ingest、未重算 `mx_inn_map.json` / `tw_ingredient_aliases.csv`；MX / TW 的"受影响产品数"是当时的 CSV 统计与现库 name_key 相交的**上界 / 线索**，逐条复核后再谈修法。
- 未对 `data/raw/` 原始数据逐条回放；"是否同一成分"的最终裁定归数据负责人 / 后续工位，本审计只给可复核的命中与风险，不把候选写成结论。
- 不涉及用药建议、剂量换算、替代判断；盐型 / 同物异名风险只用于身份与"不可互换"警示的建模，不等于两药可互换或不可互换的临床结论。
