# DATA-3 数据版文案与口径同步（frontend，v1.2.15 数据版）

> 工位：frontend · 任务：task-8 · 日期：2026-12-17（北京）
> 性质：按 task-3 审计清单实现「数据刷新版 v1.2.15」的 frontend 文案/口径同步。**未 build、未碰 `site/dist` / R2、未写 DB、未 commit**；改动限制在任务写权限内。

## 结论（先看这里）

1. **已按写库后的最终库完成 11 语硬编码文案同步**：`site/build.py` 共 **175 处**字符串替换（17 组 i18n 键 × 各语言容器）；另改 `data/i18n_zh_hant.json` 5 个繁体覆盖键（独立 JSON 覆盖，不能只改 build.py）。
2. **最终库口径（只读 SQL 现查）**：`product` **736,189** / `product_name` **950,207** / `product_component` **930,824** / `name_key` **374,286** / `substance` **16,606** / 18 市场（17 国 + EU 区域层）。数据刷新涉及 13 个市场：US/GB/CA/FR/CZ/LV/JP/MY/NO/KR/EU/TW/HK（EU 含 Union Register + EMA 两个 source）。
3. **`data/markets.json` + 测试**：10 个市场 `data_as_of` 与 `updated` 同步到 DB 值；SG 保持 `2026-08-07`；`tests/test_markets_registry.py` 的 NO/KR 断言更新。
4. **`CHANGELOG.md` 顶部新增 `## v1.2.15 — 2026-12-17`（4 条）**；`data/release_notes_i18n.json` 新增 `v1.2.15`（11 语各 **4 条** = CHANGELOG 该节条数）、`_meta` 更新为 versions 103 / items 403 / generated_at `2026-12-17T03:39:14+08:00`。
5. **校验全绿**：`py_compile site/build.py` exit 0；`deploy/i18n_check.py` **FAIL 0**（exit 0；WARN 31 为既有 baseline；`CHANGELOG 103 版 / json 103 版，最新 v1.2.15 译文齐`）；`unittest tests.test_markets_registry` **61 tests OK**（exit 0）；`lib/markets.py --check` **OK**（exit 0）。

## 1. 改动文件清单（git diff 范围核对）

| 文件 | 改动 | 说明 |
|---|---|---|
| `site/build.py` | 175 处字符串替换（sha256 前 `067d7ce0e8ec3db1…` → 后 `662d7a88a4e317e1…`） | 仅 i18n 字面量值，AST 解析/编译通过；被替换的多行为隐式拼接字面量合并为单行，故行级 diff 较大（175 insertions / 736 deletions） |
| `data/i18n_zh_hant.json` | 5 值（10 行 diff） | `about.tw_source`、`about.hk_source`、`about.eu_source`、`about.fr_source`、`about.gaps`；其他字段/键数（560）不动 |
| `data/markets.json` | 11 字段（10 个 `data_as_of` + `updated`；22 行 diff） | SG 不动；`schema_version`/市场条数/顺序/notes 不动 |
| `tests/test_markets_registry.py` | 2 断言（4 行 diff） | 315 行 NO、335 行 KR |
| `CHANGELOG.md` | 顶部新增 v1.2.15 节（7 行） | 4 条；`LATEST_VERSION/LATEST_DATE` 将自动读到 v1.2.15 / 2026-12-17 |
| `data/release_notes_i18n.json` | 新增 `v1.2.15` 11 语 + `_meta`（+73/-3 行） | 保持原 LF 行尾与 2 空格缩进；不重排旧版本 |
| `reports/2026-12-17-data3-frontend-sync.md` | 本报告 | — |

> `.tmp/data3_sync_build.py`、`.tmp/data3_sync_zhhant.py`、`.tmp/data3_sync_release_notes.py`、`.tmp/data3_i18n_check.txt` 为临时脚本/日志（`.tmp/` 被 gitignore）。`.tmp/fr-ingest/fr_dry_run.json` 由 FR 只读 dry-run 刷新（仅 `.tmp`）。

## 2. `site/build.py` 文案同步明细（11 语）

字面量存储在：`I18N`（en/es/zh 的 `about.fr_source`）、`ABOUT_I18N`（基础 en/es/zh）、`COVERAGE_I18N`（基础 4 语）、`UI_I18N["zh-Hant"]`、`FR_I18N.update({…})` + `FR_PREP_KEYS`（法语两份重复值都改）、`KO_I18N`、`JA_I18N`、`CS_I18N`、`LV_I18N`、`MARKET_EXTRA_I18N`（my/no/kr 的 9 语）、`NB_I18N`、`MS_I18N`。改后核验 11 语有效值：旧日期/旧计数无残留、新值逐语存在（fr `about.gaps` 现为标题短串、本就不含 CN 数字，未动）。

| i18n 键 | 改动前 → 改动后（zh/en 例；余 9 语同义本地化） | 替换处数 | 依据 |
|---|---|---:|---|
| `about.tw_source` | `2026-10-22` → **`2026-12-16`** | 11（build.py 10 + JSON 1） | DB `tfda_tw.data_as_of=2026-12-16` |
| `about.hk_source` | `2026-10-23` → **`2026-12-11`** | 11（build.py 10 + JSON 1） | DB `hk_dh.data_as_of=2026-12-11` |
| `about.eu_source` | `2026-11-03` → **`2026-12-14`（Union Register）/ `2026-12-16`（EMA Medicines）**（各语用本语言连接词/括号；保留原 `<b>` 强调） | 11（build.py 10 + JSON 1） | DB `eu_union_register=2026-12-14`、`ema_medicines=2026-12-16` |
| `about.fr_source` | `2026-11-03` → **`2026-11-30`** | 12（含 FR_I18N.update + FR_PREP_KEYS + UI zh-Hant）+ JSON 同步 | DB `bdpm_fr.data_as_of=2026-11-30` |
| `coverage.gap.fr` | 法语：`1 987 produits sur 15 799 … données au 2026-11-03` → **`2 029 produits sur 15 884 … données au 2026-11-30`** | 2（FR_I18N.update + FR_PREP_KEYS） | FR 15,884 = DB；2,029 = 新快照 `etl/markets/fr.py --dry-run` 的 `strength.products_strength_from_name`（与原 1,987 同一解析口径；库无 `strength_source` 列；见 §5） |
| `about.cz_source` + `coverage.gap.cz` | `2026-11-01` → **`2026-12-15`**；`DLP20261027` → **`DLP20261215`** | 各 11 | DB `sukl_dlp.data_as_of=2026-12-15`；新快照名 `DLP20261215.zip`（write-window §3.2 同源） |
| `about.lv_source` + `coverage.gap.lv` | `2026-11-11` → **`2026-12-16`** | 各 11 | DB `zva_lv_register.data_as_of=2026-12-16` |
| `coverage.gap.jp` | `2026-11-01` → **`2026-12-15`** | 11 | DB `jp_yakka.data_as_of=2026-12-15` |
| `about.my_source` + `coverage.gap.my` | `2026-11-18` → **`2026-12-15`**；About 快照 `2026-11-20` → **`2026-12-17`**；`29,956`→**`30,006`**、`28,333`→**`28,378`**、`1,623`→**`1,628`**（千分位按各语原格式：逗号/点/空格/NBSP 保留） | 各 11 | DB MY=30,006；`status` active 28,378 / withdrawn 1,628；`retrieved_at=2026-12-17`、`data_as_of=2026-12-15` |
| `about.no_source` + `coverage.gap.no` | `2026-11-10` → **`2026-12-08`**；`8,985`→**`9,010`**、`10,867`→**`10,877`** | 各 11 | DB NO=9,010；write-window：9,010 品牌 / 10,877 包装；`dmp_fest.data_as_of=2026-12-08` |
| `about.kr_source` + `coverage.gap.kr` | `2026-08-31` → **`2026-11-30`**；`65,086`→**`65,306`**、`32,270`→**`32,662`**；缺口说明：`51.9%`→**`51.2%`**（两处）、`约52%`/`~52%`/`약 52%` 等→**`51%`**、`80.8%`→**`99.7%`**；`96.3% / 70.8% / 100%` 重算后不变 | 各 11 | DB KR=97,968；active 65,306 / unknown 32,662；映射 50,198/97,968=51.2%；剂型结构化 50,192/97,968=51.2%；包装 94,392/97,968=96.3%；命中既有主档 = (117,146 − new_ko 313 − new_en 1)/117,146 = **99.7%**；ATC 69,353/97,968=70.8%；MAH 100%（`kr_manifest.json` `counts_planned` + DB 复核） |
| `about.gaps` | 中国化学药注册 `146,344`→**`145,051`**：en/ko/ja/ms `145,051`、es `145.051`、cs/lv/nb `145 051`；zh `14.6 万`→**`14.5 万`**；zh-Hant JSON `14.6 萬`→**`14.5 萬`** | 9（build.py）+ JSON 1 | DB CN=145,051（9% / 墨西哥 29% 未变，不动） |

**未动**（核对过）：`about.sg_source`（SG 无新版，2026-08-07 不变）、`about.au_source`（ARTG 未刷新，仍 2026-10-28 / 3,911）、`about.sources`（CN 未刷新，2025-04-04 保留）、`conf.source_note`（FDA 名单 2026-06-12，非 DB 日期）、`coverage.gap.{us,gb,ca,au,es,mx,cn,tw,hk,sg,eu,fr(除法语外)}` 无日期/计数需改。

## 3. `data/markets.json` 与测试

- 顶层 `"updated": "2026-11-28"` → **`"2026-12-17"`**。
- `data_as_of` 同步（其余 9 个市场对象无该字段，保持无）：TW `2026-10-22→2026-12-16`、HK `2026-10-23→2026-12-11`、FR `2026-11-03→2026-11-30`、EU `2026-11-03→2026-12-14`、JP `2026-11-01→2026-12-15`、MY `2026-11-18→2026-12-15`、CZ `2026-11-01→2026-12-15`、LV `2026-11-11→2026-12-16`、NO `2026-11-10→2026-12-08`、KR `2026-08-31→2026-11-30`；**SG 保持 `2026-08-07`**。已逐项对照 DB `source.data_as_of` 全部 match。
- `tests/test_markets_registry.py`：315 行 NO 断言 → `"2026-12-08"`；335 行 KR 断言 → `"2026-11-30"`。
- 说明：`markets.json` 各市场的 `notes` 是中文描述性长文（含历史版本与旧快照数字），本轮按任务口径**只同步结构化字段 `data_as_of` 与 `updated`**，未重写 notes，也未改 notes 中历史数字；不影响构建/测试。

## 4. `CHANGELOG.md` 与 `data/release_notes_i18n.json`

- `CHANGELOG.md` 顶部新节 **`## v1.2.15 — 2026-12-17`**，4 条用户可感知变化：
  1. 13 个市场数据源刷新（US/GB/CA/FR/CZ/LV/JP/MY/NO/KR/EU/TW/HK），全库产品 731,078 → **736,189**、商品名 942,585 → **950,207**，仍 18 市场。
  2. 覆盖页与 About 的日期、计数同步（11 语含繁体中文）。
  3. 分项口径按新库重算（MY 30,006 = 28,378 + 1,628；NO 9,010 品牌 / 10,877 包装；KR 97,968 = 65,306 + 32,662 与覆盖百分比；EU 两日期；CN 145,051）。
  4. 身份对应规则与「不可互换」警示不变。
- `data/release_notes_i18n.json`：新增键 `"v1.2.15"`，`date: "2026-12-17"`，`zh/en/es/zh-Hant/fr/ko/ja/cs/lv/nb/ms` 各 4 条（与 CHANGELOG 该节条数一致），`machine_translated: true`；`_meta.versions` 102→**103**、`_meta.items` 399→**403**、`_meta.generated_at` → **`2026-12-17T03:39:14+08:00`**。

## 5. 最终数值来源（可复核）

- **DB 只读现查**（`sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`）：
  - 总数：`SELECT COUNT(*) FROM product` 736,189；`product_name` 950,207；`product_component` 930,824；`name_key` 374,286；`substance` 16,606。
  - 分市场：CN 145,051 / US 112,701 / KR 97,968 / CZ 68,825 / GB 61,335 / AU 44,794 / CA 44,029 / MY 30,006 / ES 25,395 / LV 18,865 / TW 17,179 / FR 15,884 / HK 14,056 / JP 12,590 / MX 10,878 / NO 9,010 / SG 5,511 / EU 2,112。
  - `source.data_as_of`：tfda_tw 2026-12-16、hk_dh 2026-12-11、eu_union_register 2026-12-14、ema_medicines 2026-12-16、bdpm_fr 2026-11-30、sukl_dlp 2026-12-15、zva_lv_register 2026-12-16、jp_yakka 2026-12-15、my_npra_products 2026-12-15、dmp_fest 2026-12-08、hira_kr_medprice 2026-11-30、hc_dpd 2026-12-15、openfda_ndc 2026-12-16、dmd 2026-12-14。
  - MY `status`：active 28,378 / withdrawn 1,628；`source.retrieved_at`（MY）= 2026-12-17。
  - KR `status`：active 65,306 / unknown 32,662；有成分品目 50,198；剂型结构化 50,192；包装 94,392；有 ATC 品目 47,303（站点 mapped 视角；缺口说明沿用来源侧指标 69,353/97,968=70.8%）。
- **KR 来源侧指标**：`data/raw/refresh-20261217/kr_manifest.json` → `counts_planned`：products 97,968、components 117,146、products_with_component/with_strength 50,198、products_with_pack 94,392、form_present 50,192、products_with_atc 69,353、products_with_mah 97,968、method_new_ko 313、method_new_en 1、method_exact 92,356、method_salt 15,300、method_paren 8,537、method_kr_alias 412、method_tokens 143、method_inn_alias 26、method_spelling 58。命中既有主档 = 117,146 − 313 − 1 = 116,832 → 99.7%。
- **FR 品名补足数 2,029**：执行 `& $py etl/markets/fr.py --dry-run`（只读，8.66s；仅刷新 `.tmp/fr-ingest/fr_dry_run.json`）→ `strength.products_strength_from_name=2029`、`products_strength=13865`、`products=15884`；与旧口径 1,987（2026-11-13 报告 §4-1：库无 `strength_source` 列，取最终解析器 dry-run）同源。DB 只读校验：dry-run 前后 `data/drugs.db` 大小/修改时间不变（831,275,008 B / 2026-12-16 11:27:55），未写库。

## 6. 校验命令与结果

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $py -m py_compile site/build.py                    # exit 0
& $py deploy/i18n_check.py                           # exit 0；FAIL 0 / WARN 31 / INFO 43
#   → 有效字典 11 语各 699 键；release notes: CHANGELOG 103 版 / json 103 版，最新 v1.2.15 译文齐；缺 0 版
& $py -m unittest tests.test_markets_registry        # Ran 61 tests ... OK（exit 0）
& $py lib/markets.py --check                         # OK: 注册表校验通过（exit 0）
```

另用只读 Python 脚本重建 11 语运行时有效字典（含 `data/i18n_zh_hant.json` 覆盖与 `UI_I18N["zh-Hant"]` 优先级）逐键核验：
- 所有目标键新日期/新计数存在，旧日期/旧计数在目标键中 0 残留（唯一例外：fr `about.gaps` 现为既有标题短串 `Lacunes connues`，本就不含 CN 数字）。
- `markets.json` 11 个 `data_as_of` 与 DB `source.data_as_of` 全 match（EU 对 `eu_union_register`）。
- `CHANGELOG` v1.2.15 节 4 条；`release_notes_i18n.json` 11 语均 4 条；`_meta` 103 / 403。

**未做（按任务边界）**：未 build（`SITE_OUT` 也未跑）、未写 `site/dist`、未碰 R2、未写 DB、未 commit。README / README.en / docs/现状.md / docs/每日开工卡.md 不在本任务写权限内，仍待文档/收尾同步（见 task-3 清单 §4E）；`data/markets.json` 的 `notes` 描述文字未重写。
