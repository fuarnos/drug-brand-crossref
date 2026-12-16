# DATA-3 计数口径与站点影响审计（frontend，只读）

> 工位：frontend · 任务：task-3 · 日期：2026-12-17（北京）
> 性质：**只读审计，不改实现**。本报告只写本文件；未改 `site/build.py` / `data/markets.json` / `data/i18n_zh_hant.json` / `data/release_notes_i18n.json` / README / docs，未写 DB，未 build，未碰 `site/dist` / R2，未 commit。
> 方法：读源码 + AST 静态抽取 i18n 字典（不执行 `build.py`）+ 只读 SQL（`mode=ro`）+ 只读查看现有 `site/dist` 抽样页（不写）。数字为审计时点现查；写库后的真数以库现查为准，本报告**不预测入库后的条数**。

## 结论（先看这里）

1. **「零源码改动」不成立**：只要 16 个有新版源中有市场写库刷新，`site/build.py` 里 About / Coverage 的「来源段 / 缺口说明」硬编码的 **data_as_of 日期与分市场计数**就会与同页 DB 自动列自相矛盾（例：Coverage 表 `Data as of` 列自动变新，Notes 列仍写旧日期）。必须手改；且不是改中文一处，而是 **11 种界面语言**（`zh, en, es, zh-Hant, fr, ko, ja, cs, lv, nb, ms`）全部同步，部分繁体值还在 `data/i18n_zh_hant.json`。
2. **自动派生、无需改逻辑的**：About 的 `about.stats`（产品/成分/name_key/别名/俗称/民间词/易混淆对/ATV 双口径/警示数，全部 `@@…@@` 占位符）、About 的来源覆盖表 `@@COV@@`、Coverage 页的 `Products / Mapped / Spec / Last synced / As of` 五列、产品页与成分页的 `data_as_of`、静态产品页与长尾产品 JSON 的 `data_as_of`、页脚版本/日期与 sitemap lastmod / datapackage date（读 `CHANGELOG.md` 第一节）。这些都随 DB 或 CHANGELOG **自动变**。
3. **必须手改的清单（TL;DR）**：
   - `site/build.py`：约 **17 组 i18n 键 × 11 语**（见 §4A）——`about.{tw,hk,eu,fr,cz,lv,my,no,kr}_source`、`coverage.gap.{cz,jp,lv,kr,my,no}`、法语 `coverage.gap.fr`；若 CN/ARTG 也刷新再加 `about.sources` / `about.gaps` / `about.au_source`。
   - `data/i18n_zh_hant.json`：`about.hk_source`、`about.eu_source`、`about.au_source`、`about.sources`（这 4 个繁体值是 JSON 覆盖，build.py 的无覆盖；`about.gaps` 若 CN 刷新也在此）。
   - `data/markets.json`：**无新市场**，`enabled/order/languages/source_id` 都不动；仅当刷新市场属于有 `data_as_of` 的 11 个（TW/SG/HK/FR/EU/JP/MY/CZ/LV/NO/KR）时同步该字段 + 顶层 `updated`。站点构建**不读**这个 `data_as_of`（只读 enabled/order），它是注册表口径与测试口径。
   - `tests/test_markets_registry.py`：315 行断言 NO=`2026-11-10`、335 行断言 KR=`2026-08-31`；若 NO/KR 日期变了必须同版改测试，否则 `markets-registry` 单测失败。
   - `CHANGELOG.md` 新第一节（建议 `## v1.2.15 — 2026-12-17`，2–5 条）；`data/release_notes_i18n.json` 新增 `v1.2.15`（**11 语 × 每条数=CHANGELOG 该节条数**）+ `_meta.versions/items/generated_at`。
   - `README.md`、`README.en.md`（大量硬编码分市场数字/日期/ATC 百分比/页面数，见 §4E）；`docs/现状.md`、`docs/每日开工卡.md`（两者现在仍停在 **v1.2.12**，早已落后于 CHANGELOG 第一节 v1.2.14，本次刷新一并按现查重写 §1/§2）。
   - **不要改**历史 `CHANGELOG` 旧节、旧 `docs/交接-*`、历史报告。
4. **长尾页不嵌全站日期/总数**：`page()` 对长尾六类（name/drug/combo/maker/atc/cat）用稳定名 `assets/style.css`/`assets/boot.js`、页脚无版本号、HTML 无 `?v=`；只读抽样 `site/dist`：`name/combo/maker/atc/cat` 无 `20xx-xx-xx`、无 `731,078`、无 `?v=`、无 `v1.2.14`。`drug/` 页出现的日期来自 DB `source.data_as_of`（按成分涉及的来源），`product/` 静态页与 `product.html` 长尾 JSON 的 `data_as_of` 也来自 `source` 表（DB 派生）。所以刷新**不会**因为「全站日期/总数」让六类长尾整体变；但 DB 内容本身变了（商品名/成分计数、来源日期），相关长尾页仍会变，A/B 由 release 按实测算，本审计不 build。
5. **同页口径冲突已经存在（刷新前就有的债）**：`about.gaps` 写「中国 146,344 条化学药注册」，现库 CN 产品是 **145,051**；README 的 ATC 覆盖仍写 2026-11-18 的 **44.2% (6,029/13,645) / 67.3% (5,690/8,458)**，现库只读复算为 **41.5% (6,865/16,550) / 69.1% (5,844/8,459)**；`docs/现状.md` 与 `docs/每日开工卡.md` 仍写线上 **v1.2.12**（最新 CHANGELOG 是 v1.2.14）；EU 的 About 文案只写 `2026-11-03`，而 Coverage 页自动列取两源最大值，现库是 `2026-11-06`（EMA）。本次数据版建议顺手把这些一起对齐。

---

## 1. 只读基线与复现命令

Python：`C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`；DB 只读连接 `sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`。

审计时点现查（`db/q.py` 等价 SQL）：

| 指标 | 现查值 | SQL |
|---|---:|---|
| product | **731,078** | `SELECT COUNT(*) FROM product` |
| product_name | **942,585** | `SELECT COUNT(*) FROM product_name` |
| name_key | 369,829 | `SELECT COUNT(*) FROM name_key` |
| substance | 16,550 | `SELECT COUNT(*) FROM substance` |
| ATC 非空 substance | 6,865（41.5%） | `SELECT COUNT(*) FROM substance WHERE atc IS NOT NULL AND atc<>''` |
| alias_all | 1,413 | `SELECT COUNT(*) FROM alias_all` |
| nickname（总 / 手工 / T17 合并前） | 396 / 57 / 339 | `SELECT COUNT(*), SUM(source NOT LIKE 'T17%'), SUM(source LIKE 'T17%') FROM nickname` |
| drug_term | 1,017 | `SELECT COUNT(*) FROM drug_term` |
| confusable_pair | 22 | `SELECT COUNT(*) FROM confusable_pair` |
| collision（info / severe / warning） | 249,104 / 37,933 / 1,110 | `SELECT level, COUNT(*) FROM collision GROUP BY level` |
| dose_warning published（high / medium） | 24 / 16 | `SELECT severity, COUNT(*) FROM dose_warning WHERE status='published' GROUP BY severity` |
| ATC 双口径（全 substance / inn_drug） | 41.5%（6,865/16,550） · 69.1%（5,844/8,459） | 见 `site/build.py:_atc_coverage()`，`data/entity_type.csv` 里 `entity_type=inn_drug` |

分市场产品数（审计时点；`SELECT COALESCE(country,region) m, COUNT(*) FROM product GROUP BY m`）：
CN 145,051 · US 110,179 · KR 97,356 · CZ 68,581 · GB 61,051 · AU 44,794 · CA 43,847 · MY 29,956 · ES 25,395 · LV 18,766 · TW 16,457 · FR 15,799 · HK 13,935 · JP 12,442 · MX 10,878 · NO 8,985 · SG 5,511 · EU 2,095。（17 国 + EU 区域层 = **18 市场**，本轮无新市场。）

各主源 `source.data_as_of` / `retrieved_at`（`SELECT source_id,data_as_of,retrieved_at FROM source WHERE source_id=?`）——这是所有「自动日期」的唯一来源：

| source_id | data_as_of | retrieved_at | 16 个有新版源？ |
|---|---|---|---|
| openfda_ndc (US) | 2026-10-23 | 2026-10-25 | ✅ |
| dmd (GB) | 2026-10-19 | 2026-10-25 | ✅ |
| nhsa (CN) | 2025-04-04 | 2025-04-04 | ✅（许可 🔴 待拍板） |
| cima (ES) | NULL (`data_as_of_note='live'`) | 2026-10-25 | ✅（许可 🟡 待拍板） |
| pbs (AU) | 2026-10-01 | 2026-10-25T21:17:54-07:00 | ✅ |
| tfda_tw (TW) | 2026-10-22 | 2026-10-28 | ✅ |
| hk_dh (HK) | 2026-10-23 | 2026-10-29 | ✅ |
| eu_union_register (EU) | 2026-11-03 | 2026-11-10 | ✅ |
| ema_medicines (EU) | 2026-11-06 | 2026-11-10 | ✅ |
| bdpm_fr (FR) | 2026-11-03 | 2026-11-12 | ✅ |
| sukl_dlp (CZ) | 2026-11-01 | 2026-11-11 | ✅ |
| zva_lv_register (LV) | 2026-11-11 | 2026-11-11 | ✅ |
| jp_yakka (JP) | 2026-11-01 | 2026-11-01 | ✅ |
| my_npra_products (MY) | 2026-11-18 | 2026-11-20 | ✅ |
| hira_kr_medprice (KR) | 2026-08-31 | 2026-11-22 | ✅ |
| dmp_fest (NO) | 2026-11-10 | 2026-11-21 | ✅ |
| artg_export (AU) | 2026-10-28 | 2026-10-29 | 未核实 |
| hc_dpd (CA) | 2026-10-23 | 2026-10-26 | 未核实 |
| cofepris_mx (MX) | NULL (`annual`) | 2026-10-25 | 未见新版 |
| hsa_sg (SG) | 2026-08-07 | 2026-10-28 | 未见新版 |

> 来源新鲜度与「预计官方新日期」见 `reports/2026-12-17-data3-freshness-audit.md`；本报告只认写库后 `source.data_as_of` 的实际值，不把探测值当已入库值。

---

## 2. 数字 / 日期分类：DB·build 自动派生 vs 必须手改

### 2.1 自动派生（build 时从 DB / CHANGELOG 现算，刷新后自动变）

| 页面 / 产物 | 字段 | 来源（build.py 位置） |
|---|---|---|
| About `about.stats`（11 语） | 产品数、成分数、name_key、别名、手工俗称、drug_term、confusable、severe、ATC 双口径、warn 数 | `_i18n_placeholders()` 3842–3875；`stats` 25611–25644；占位符 `@@PRODUCTS@@` 等 |
| About `about.sources` 内覆盖表 `@@COV@@` | 每市场 Products + Data as of（多源按日期分组列短名） | `_i18n_placeholders()` 3847–3849；`_as_of_cell()` 21714–21744；`source_cover` 25600–25606 |
| About `about.gaps` 的 ATC 两个百分比 / 分子分母 | `@@ATC_ALL_PCT@@ @@ATC_ALL@@ @@ATC_ALL_N@@ @@ATC_DRUG_PCT@@ @@ATC_DRUG@@ @@ATC_DRUG_N@@` | `_atc_coverage()` 3820–3839（**只有这一句是动态，其它数字静态**） |
| Coverage 页表格 | 每市场 Products、Mapped（成分映射人数/百分比）、Spec（规格人数/百分比）、Last synced、Data as of | `build_coverage_page()` 22036–22125：前 4 列来自 `coverage` 视图 / `product`/`product_component` 现查；`Last synced = MAX(product.retrieved_at)`（`coverage` 视图定义）；`Data as of = MAX(source.data_as_of)`（22054–22058） |
| Coverage 页 CN 无商品名计数 | `nt`（如 `163,xxx (xx.x%)`） | 22049–22053 / 22077–22079 现查 `product_name` |
| 商品名页（长尾 `name/`） | 产品概览的产品/成分/市场/剂型数、市场差异、登记详情 | 构建期 DB 查询；无全站数字/日期 |
| 成分页（`drug/`） | 每成分产品数/市场、来源/数据截止 `src_asof` | `build_drug_pages()` 18076–18077 读 `source.data_as_of`/`data_as_of_note`；18543–18546 写入 `asof`（多来源取最新两个） |
| 静态产品页 `product/<pid>.html` | `Data as of`、来源/许可、产品字段 | `_load_source_meta()` 19460–19467；19602/19647 |
| 长尾产品页 `product.html` + `data/product/b-*.json` | `data_as_of`（每产品所属 source） | 19802–19814：`src_asof.get(src,"")` 来自 `source` 表 |
| 首页 / 各顶层页 | 页脚版本+日期、`rel.<ver>` 一句话、关于/统计内嵌字典 | `LATEST_VERSION, LATEST_DATE = _read_latest_release()` 175–185（读 `CHANGELOG.md` 第一节 `## vX — YYYY-MM-DD`）；`_inject_release_liners()` 21417–21432 |
| `/whats-new.html` | 版本列表来自 `CHANGELOG.md`；正文块来自 `data/release_notes_i18n.json` | `build_whats_new()` 16992–17016；11 语块按 `I18N_REQUIRED_LANGS` |
| `sitemap*.xml` / `datapackage.json` / `dataset.jsonld` | `lastmod` / `pkg_date` = `LATEST_DATE`（CHANGELOG） | 24138、24224；`data_as_of` 与许可 URL 来自 `source` 表（24118–24126） |
| 搜索索引 / core.json / manifest | 行数、`v`（`BUILD_V`） | `BUILD_V = _compute_build_v()` = SHA1(`site/build.py`, `data/i18n_zh_hant.json`, `data/i18n_zh_hant_t2s.json`) 106–118；**不含 DB** |
| `data/markets.json` | **站点构建不读 `data_as_of`**（`grep data_as_of lib/` 0 命中；build.py 只从 `source_cover` 取 DB 值；`SHELL_MARKETS` 只读 enabled/order 等）；`data_as_of` 是注册表口径 + 单测口径 | — |

### 2.2 必须手改（硬编码，刷新后不会自动变）

| 文件 | 位置 / 键 | 现状硬编码（zh/en 例；其它语言为本地化译文） | 何时必须改 |
|---|---|---|---|
| `site/build.py` | `ABOUT_I18N` + `I18N` + `UI_I18N(zh-Hant)` + `KO/JA/CS/LV/NB/MS_I18N` + `FR_I18N.update` + `MARKET_EXTRA_I18N`：`about.tw_source` | 数据截止 **2026-10-22**（11 语） | TW 刷新 |
| 同上 | `about.hk_source` | **2026-10-23**（11 语；zh-Hant 覆盖在 JSON） | HK 刷新 |
| 同上 | `about.eu_source` | **2026-11-03**（11 语；zh-Hant 在 JSON） | EU 刷新（`eu_union_register` / `ema_medicines`） |
| 同上 | `about.fr_source` + 法语 `coverage.gap.fr` | About **2026-11-03**；法语缺口说明还含 **1 987 produits / 15 799**、**données au 2026-11-03**（其它语言 `coverage.gap.fr` 无日期） | FR 刷新 |
| 同上 | `about.cz_source` + `coverage.gap.cz` | **2026-11-01** + 快照 **DLP20261027**（11 语） | CZ 刷新 |
| 同上 | `about.lv_source` + `coverage.gap.lv` | **2026-11-11**（11 语） | LV 刷新 |
| 同上 | `coverage.gap.jp` | **2026-11-01**（11 语） | JP 刷新 |
| 同上 | `about.my_source` + `coverage.gap.my` | **2026-11-18**（快照 **2026-11-20**）+ **29,956** = **28,333** 已批准 + **1,623** 已注销（11 语；部分语言千分位为空格） | MY 刷新 |
| 同上 | `about.no_source` + `coverage.gap.no` | **2026-11-10**；缺口说明 **8,985** 品牌 / **10,867** 包装（11 语） | NO 刷新 |
| 同上 | `about.kr_source` + `coverage.gap.kr` | **2026-08-31** + active **65,086** / unknown **32,270**；缺口说明另含 **51.9% / 80.8% / 96.3% / 51.9% / 70.8% / 100%**（11 语） | KR 刷新 |
| 同上 | `about.au_source` | ARTG **2026-10-28**（出现 2 次）+ **3,911** 无成分记录产品（11 语；zh-Hant 在 JSON） | **仅 ARTG 导出刷新**时；只刷 PBS 不用改这段（PBS 无硬编码日期/计数） |
| 同上 | `about.sg_source` | **2026-08-07** + accessed **2026-10-28**（11 语；zh-Hant 在 JSON） | 本轮 SG 无新版，不改 |
| 同上 | `about.sources` | 中国：医保库（**2025-04-04 快照**）——10/11 语有 ISO 日期（fr 该键为短标题回落，不显示正文） | 仅 CN 刷新 |
| 同上 | `about.gaps` | 中国 **146,344** 条化学药注册、约 **9%** 仅 CN 专属成分；墨西哥 **29%**（静态；ATC 句动态）。zh-Hant 在 JSON | 仅 CN（或 MX）刷新；同时顺手校正 146,344 vs 现库 145,051 |
| `site/build.py` `PAGE_I18N` | `conf.source_note` | FDA 名单 `content current as of 2026-06-12` | **不随本轮改**（不是 DB 日期；只有 FDA 名单更新才改） |
| `data/i18n_zh_hant.json`（`zh-Hant` 覆盖表） | `about.au_source`、`about.eu_source`、`about.hk_source`、`about.sources`（含旧日期/3,911）；`about.tw_source`/`sg_source`/`fr_source`/`about.gaps`/`conf.source_note` 也有覆盖但 zh-Hant 运行时先被 `UI_I18N["zh-Hant"]` 部分覆盖 | 繁体是**独立一份文案**（`_install_zh_hant` 先读此 JSON，再叠 `UI_I18N["zh-Hant"]`）：hk/eu/au/sources/gaps 必须改 JSON；tw/fr 改 build.py 的 `UI_I18N["zh-Hant"]` 就生效，JSON 同步清理以免以后回退。`_meta.generated_at` 可更新 |
| `data/markets.json` | 11 个市场 `data_as_of`：TW 2026-10-22、SG 2026-08-07、HK 2026-10-23、FR 2026-11-03、EU 2026-11-03、JP 2026-11-01、MY 2026-11-18、CZ 2026-11-01、LV 2026-11-11、NO 2026-11-10、KR 2026-08-31；顶层 `updated: 2026-11-28` | 对应市场刷新后同步；`updated` 改当日；其余字段不动 |
| `tests/test_markets_registry.py` | 315 行 `NO == "2026-11-10"`；335 行 `KR == "2026-08-31"` | NO/KR 的 `markets.json` 日期一改就必须同版改断言 |
| `CHANGELOG.md` | 第一节（现 `v1.2.14 — 2026-12-03`） | 每版必加；驱动页脚/版本/whats-new 版本列表 |
| `data/release_notes_i18n.json` | 最新 `v1.2.14`；`_meta.versions=102`、`items=399`、`generated_at=2026-12-03T07:10:00+08:00` | 每版必加；`deploy/i18n_check.py` 硬拦：最新版必须在 JSON 里且 11 语条数=CHANGELOG 该节条数；`_meta.versions` 必须等于实际版本数 |
| `README.md` / `README.en.md` | §1 当前状态、§2 功能/覆盖表、数据源表、TW/ARTG/CN 明细、ATC 覆盖、PBS schedule 等（见 §4E） | 任何计数/日期变化都要手改；两版同步 |
| `docs/现状.md` / `docs/每日开工卡.md` | §2 当前口径 / §1 当前状态表（版本、线上版本、产品/商品名、市场、前五、dist、静态页、sitemap、R2 台账） | 收尾更新；现均停在 v1.2.12，已过期 |

> 不随刷新变的数字：`about.stats` 里 `@@NICKNAMES@@`（手工 57）等除非 `nickname` 表变；`data/languages.json` 11 语；`data/markets.json` 的 18 市场/顺序/`ui_languages`（本轮无新市场）；`conf.source_note` 的 FDA 日期。

---

## 3. 覆盖页 / About 的「数据截止日期」到底从哪来

1. **Coverage 页 `Data as of` 列**：`build_coverage_page()` 用 `source_cover`（`COALESCE(p.country,p.region)` + `source.data_as_of`，按国家分组）取 **`max(data_as_of)`**（22054–22058）；`Last synced` 列是 `coverage` 视图 `MAX(p.retrieved_at)`；`Products / Mapped / Spec` 实时查 `product` / `product_component`。→ **只有 DB 里的 `source.data_as_of` 和 `product.retrieved_at` 被 backend 写新，页面才自动变**；如果入库只改产品不改 `source.data_as_of`/`retrieved_at`，自动列也会保留旧日期（需 backend 确认）。
2. **About 的 `@@COV@@` 表**：同用 `source_cover`，但用 `_as_of_cell()` 把同一国家的多个来源按日期分组并列（例：EU 显示 `2026-11-03 (European Commission / Union Register) + 2026-11-06 (EMA)` 形式；Coverage 页 EU 列只显示最大值 `2026-11-06`）。**同一个市场在 Coverage 页与 About 页的日期口径本来就不同**（max vs 分组列），改文案时别把两者当同一个值。
3. **About 的来源段 `about.*_source` 与 `about.sources`**：**纯静态 i18n 字符串**，不读 DB。`about.eu_source` 写 `2026-11-03`（没写 EMA 11-06）→ 刷新后必须手工与 DB 新值对齐；`about.sources` 的 CN `2025-04-04` 同理。`about.gaps` 同理静态。
4. **Coverage 页 Notes 列 `coverage.gap.*`**：**纯静态 i18n 字符串**（`_cov_notes_html()` 只负责折叠样式，不取数）。其中 `coverage.gap.{cz,jp,lv,kr,my,no}` 与法语 `coverage.gap.fr` 写死了日期/计数（清单见 §2.2），其它市场 notes 作定性说明、无日期/计数，刷新后不会过期。
5. **成分页（`drug/`）与产品相关日期**：`src_asof` 由 DB `source` 表读（18076–18077、18543–18546、19460–19467、19802–19814）；会随 `source.data_as_of` 自动变。`conf.source_note` 的 `2026-06-12` 是 FDA Name Differentiation Project 名单日期，源不是本轮 DB 刷新源，保持。
6. **版本日期**：`LATEST_DATE` 来自 `CHANGELOG.md` 第一节；sitemap lastmod、datapackage `date`、`whats-new` 版本日期、页脚都跟它走——**写新 CHANGELOG 节即自动变**，不用改代码。

**会过期的点**：① build.py 的 source/gap 静态文案；② `data/i18n_zh_hant.json` 的繁体独立覆盖；③ `data/markets.json` 的 `data_as_of`（不渲染但注册表/测试会与 DB 不一致）；④ README/README.en/现状/开工卡；⑤ `about.gaps` 的 146,344（现在就与 145,051 不一致）；⑥ EU 在 About 文案（11-03）vs Coverage 自动列（11-06）的既有口径差；⑦ README ATC 覆盖数字已经旧（44.2/67.3 vs 现算 41.5/69.1）。

---

## 4. 「数据刷新版」frontend 改动清单（预计下一版，按顺序）

> 最终哪些源写库由 Lead/backend 定；下表按「若该市场被刷新」列出。数字一律写库后现查填入，不照抄本报告旧值。

### 4A. `site/build.py`（+ `data/i18n_zh_hant.json`）必须手改点

刷新后逐源核对这些键（键名与存储位置）：

| 触发刷新源 | `site/build.py` 键（11 语表都要改） | 旧值（zh/en）→ 改成 |
|---|---|---|
| `tfda_tw` | `about.tw_source` | `2026-10-22` → 新 `source.data_as_of` |
| `hk_dh` | `about.hk_source` | `2026-10-23` → 新日期；**同时改 `data/i18n_zh_hant.json` 同名键** |
| `eu_union_register` / `ema_medicines` | `about.eu_source` | `2026-11-03` → 新日期（建议写清 Union Register 日期，必要时并列 EMA 日期）；**同时改 `data/i18n_zh_hant.json`** |
| `bdpm_fr` | `about.fr_source`（11 语）+ 法语 `coverage.gap.fr`（`1 987 / 15 799`、`2026-11-03`） | 官方新更新日 → 新 `source.data_as_of`；法语 grep 数字按新库算（`strength/pack` 命中数由 build/库算） |
| `sukl_dlp` | `about.cz_source` + `coverage.gap.cz` | `2026-11-01`、`DLP20261027` → 新日期/新快照名；zh-Hant 在 `UI_I18N["zh-Hant"]` |
| `zva_lv_register` | `about.lv_source` + `coverage.gap.lv` | `2026-11-11` → 新日期；zh-Hant 在 UI_I18N |
| `jp_yakka` | `coverage.gap.jp` | `2026-11-01` → 新日期 |
| `my_npra_products` | `about.my_source` + `coverage.gap.my` | `2026-11-18`、`2026-11-20`、`29,956`、`28,333`、`1,623` → 全部按新库（status active/unknown 或 approved/cancelled 口径以入库脚本为准）；11 语数字本地化格式（fr 用空格等）逐语核 |
| `dmp_fest` | `about.no_source` + `coverage.gap.no` | `2026-11-10`、`8,985`、`10,867` → 按新库（品牌数/包装数查 product/pack 口径）；11 语 |
| `hira_kr_medprice` | `about.kr_source` + `coverage.gap.kr` | `2026-08-31`、`65,086`、`32,270`、`51.9% / 80.8% / 96.3% / 51.9% / 70.8% / 100%` → 按新库现算；11 语 |
| `artg_export`（本轮未核实） | `about.au_source` | `2026-10-28`、`3,911` → 若人工重导则改；**同时改 `data/i18n_zh_hant.json`**；`pbs` 刷新不影响这段 |
| `nhsa`（本轮待拍板；若批） | `about.sources`（CN `2025-04-04`）+ `about.gaps`（`146,344`、`~9%`） | 按新日期/新库；zh-Hant 在 JSON；ko 等所有语言都要改 |
| `cima`（若批） | 无需改 build.py 硬编码（ES 无 about.*_source/日期文案）；自动列与 README 改 |
| `openfda_ndc` / `dmd` / `pbs` | 无需改 build.py 硬编码（无 source 日期/计数文案）；自动统计/覆盖列自动变 |

字典位置（AST 定位，行号为审计时点）：`I18N` 194–918（含 `about.fr_source` en/es/zh：227/478/722）；`FR_I18N` 925–1267 + `FR_I18N.update({…})` 1268–1532（法语的 `about.*_source`、`coverage.gap.{cz,jp,lv,fr}` 等）；`FR_PREP_KEYS` 1537–1551；`COVERAGE_I18N` 1831–2000（基础 4 语 `coverage.gap.{cz,jp,lv}`）；`UI_I18N` 2018–2945（`zh-Hant` 的 `about.{tw,sg,cz,lv,fr}_source`、`coverage.gap.fr` 等，优先于 JSON）；`ABOUT_I18N` 3170（基础 en/es/zh `about.*_source` / `about.sources` / `about.gaps`）；`KO_I18N` 3883、`JA_I18N` 4588、`CS_I18N` 5294、`LV_I18N` 5996、`NB_I18N` 6703、`MS_I18N` 7456（全键表，各自覆盖同名键）；`MARKET_EXTRA_I18N` 8262（my/no/kr 的 `home.*`+`coverage.gap.*`+`about.*_source`，9 语：en/es/zh/zh-Hant/fr/ko/ja/cs/lv；nb/ms 在各自全键表里）。

**语言同步硬要求**（AGENTS §5 / `deploy/i18n_check.py` / `_assert_i18n_complete()`）：改一个键就要 11 语全改，不能只改 zh/en/es；否则 `i18n_check` 或 build 期断言 FAIL。改完 `site/build.py` 或 `data/i18n_zh_hant.json` 会改变 `BUILD_V`（内容哈希，106–118 行）→ 顶层页/`assets/i18n*.js`/`app.js`/`boot.js`/`manifest.json` 的 `?v=` 变；**长尾六类 HTML 不含 `?v=`**（见 §5），所以不会因 `BUILD_V` 让 35 万长尾页全变。建议（非本轮实施）：后续可把这些日期/计数改为 `@@占位符@@` 从 DB 注入，根治年年手改 11 语；本轮按现有做法手改即可。

### 4B. `data/markets.json`

- 无新市场 → 市场条数 18、顺序、`enabled`、`languages`、`ui_languages` 都不动。
- 仅在对应市场 `source.data_as_of` 变了时，改该市场条目的 `data_as_of`（有该字段的 11 个：TW/SG/HK/FR/EU/JP/MY/CZ/LV/NO/KR；US/GB/CA/AU/ES/MX/CN 无此字段，不用加）与顶层 `"updated": "2026-11-28"` → 写库/发布日。
- NO/KR 改日期要同步 `tests/test_markets_registry.py:315/335`（否则 `unittest:markets-registry` 挂）；其余市场测试不断言该字段。
- 站点构建**不受**此文件 `data_as_of` 影响；它只影响注册表口径与测试。

### 4C. `CHANGELOG.md` 新第一节（建议 4 条，用户能感知；版本号/日期以 release 实际为准）

```markdown
## v1.2.15 — 2026-12-17

- **数据刷新**：同步 __ 个数据源的新版快照（列出实际刷新市场），全库产品 __ → **__ 条**、商品名 __ → **__ 条**；市场仍为 18 个（17 国 + EU 区域层）。
- **市场页数字更新**：覆盖页与 About 的数据截止日期、分市场条数与覆盖率已按新库刷新（例：__ 市场 __ → __ 条，数据截至于 ____-__-__）。
- **来源与许可说明同步**：__ 个市场的来源段与覆盖缺口说明已按新快照更新，11 种界面语言同步。
- **身份对应规则与「不可互换」警示不变**：只做商品名/通用名/俗称到成分与规格的对应，不给用药建议、不做剂量换算、不判断可替代。
```

- 数字在写库后从 `db/q.py` 现查填，**不要照抄本报告或旧值**；条数不变的市场不要写「增长」；若有源被撤市/下线，CHANGELOG 要如实说明。
- 新节一旦写入，页脚 `LATEST_VERSION/LATEST_DATE`、`whats-new` 版本列表、sitemap lastmod、datapackage date 自动跟随。

### 4D. `data/release_notes_i18n.json`

- 新增顶层键 `"v1.2.15"`：`date` 写 `"2026-12-17"`（或实际发布日期）；同时给出 **11 个语言键**：`zh, en, es, zh-Hant, fr, ko, ja, cs, lv, nb, ms`（与 `data/languages.json` 启用语言一致；`deploy/i18n_check.py` 对最新版要求 `LANGS` 全覆盖且**每语列表条数 == CHANGELOG 该节条目数**）。
- 每条是与 CHANGELOG 对应的字符串列表（可带 `**加粗**`，whats-new 渲染器 `_md_inline` 只认行内 markdown）；`zh` 为准，其它语为译/机器译；按惯例加 `"machine_translated": true`（v1.2.14 漏了该字段，校验不查，但建议统一）。
- 更新 `_meta`：`versions` 102 → 103、`items` 399 → 399+本轮条数、`generated_at` 改为生成时间（否则 `i18n_check` 的 `release-meta` WARN）。
- 缺该版本 → `release-latest-missing` FAIL；条数不齐 → `release-latest-incomplete` FAIL；首页「最近更新」一句话取自 `_release_oneliner()`（每语第一条首句），缺语则首页只显示版本+日期。

### 4E. README / 文档（手动，全部按写库后现查）

- **`README.md` 与 `README.en.md`（两版同步）需改的行/块**（行号为审计时点）：
  - `:8` 当前状态：总产品 `731,078`、总商品名 `942,585`、18 市场，以及句中逐市场数字（TW 16,457、HK 13,935、JP 12,442、KR 97,356/65,086/32,270/50,533/51.9%、CZ 68,581、LV 18,766、MY 29,956/28,333/1,623、NO 8,985/10,867 等；en 对应 `:8`）。
  - `:16–33`（en `:16–33`）覆盖勾选表：US 110,179、GB 61,051、CN 145,051、KR 97,356、ES 25,395、MX 10,878、AU 44,794（PBS 5,452 + CMI 4,730 + ARTG 明细 1,559 + 补全 144 + ARTG 32,904 + 5；含 `2026-10-28`）、CA 43,847、TW 16,457、SG 5,511、HK 13,935、FR 15,799（`数据截止 2026-11-03`）、JP 12,442、CZ 68,581、LV 18,766、MY 29,956、NO 8,985、EU 2,095。
  - `:38`（en `:38`）`drug_term` 1,017 / `alias_all` 1,074（现库 alias_all 是 **1,413**，已是旧值，顺手核对）；`:46–47`（en `:46–47`）`成分页 16,350` / `名字页 163,379`（页面数由刷新后 build 自报/ dist 目录数现查，本审计不 build 无法给新值）。
  - `:199–208`（en `:185–194`）数据源表：逐市场「已接入 N 条」+ 日期（US/GB/ES/MX/CN/AU 含 `2026-10-28`/CA `2026-10-23`/TW `2026-10-22`/SG `2026-08-07`/HK `2026-10-23`/FR `2026-11-03`）。
  - `:210`（en `:196`）TW/ARTG/EU/JP/CZ/LV/FR 叙述（TW 16,457、ARTG 2026-10-28、EU 2,095/2,138、JP 12,442、CZ 68,581 2026-11-01、LV 18,766 2026-11-11、FR 15,799 2026-11-03、全库 731,078）；`:212–217`（en `:198–200`）GB 61,051 / AMP 167,533 / 盐型 15,083；`:220–223`（en `:202`）ATC 覆盖 **44.2%（6,029/13,645）/ 67.3%（5,690/8,458）**——现值已旧，按现库/刷新后算（当前 41.5% 6,865/16,550 / 69.1% 5,844/8,459）；`:231–232`、`:204`（en）CN 145,051 / 中成药 98,703；`:319`（en `:261–263` 附近）PBS schedule 4751 / `2026-10-01` / 15,073 items / 5,452 产品（PBS 若刷新到 4754 / 2026-12-01，数字随新库）；`:344`/MX 状态表等仅 MX 变才动。
  - 注：README 是「历史+现状」混写，改时只改现状数字，别改历史叙述（如 v… 时点）。
- **`docs/现状.md`**：`:4` 时点、`:22` 版本号唯一来源（现写 v1.2.12，应改 v1.2.15 及摘要）、`:23` 线上版本/verify/tag、`:24` 产品/商品名、`:25` 市场、`:26` 前五大（CN/US/KR/CZ/GB）、`:27` dist 文件数/体积、`:28` 静态产品页数、`:29` sitemap URL 数、`:30` R2 台账月份/累计（12 月新账本，需按发布报告填）。
- **`docs/每日开工卡.md`**：`:38` 标题时点、`:42` 线上版本整行、`:44` DB 行、`:45` dist 行、`:46` 体积余量/core.json 大小、`:47` R2 成本/台账、`:48` 已知偏差（i18n WARN 等）。收尾时更新。
- （可选、非阻塞）`docs/需求.md:63/169` 还有旧的 731,078 / 942,585 指标引用；属需求历史，可另开 doc 债，不在本轮强制。

### 4F. 实施后应跑的验证（本轮未跑；由实施/发布工位执行）

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $py deploy/i18n_check.py                  # 11 语键集/条数/release notes 合规
& $py -m unittest tests.test_markets_registry -v   # markets.json 日期断言
& $py db/check_data.py                      # 写库体检
# 静态 grep：旧日期/旧计数不应再出现在会被渲染的 i18n 字符串里（历史注释/CSS注释除外）
# 由 release 执行：collect_legacy_assets.ps1 → site/build.py → first_screen_check.py（改前/改后各一次，写前后数字）
# → trilingual 三语抽查各 3 条 → 页数/索引大小/首屏体积 → 链接/404/sitemap → A/B/AA' → sync_r2 → verify_live
```

---

## 5. 长尾页是否嵌了会随刷新大面积变化的字段（只读代码 + 抽样）

**结论：没有全站日期/全站总数/版本号，只有 DB 派生的局部数据。**

- `page()`（16599–16768）：`shell_top = nav_coverage`（顶层页 True）；长尾页 `css_href="assets/style.css"`、`boot_href="assets/boot.js"`（稳定名，无 hash、无 `?v=`）；页脚 `foot_news` 对长尾只输出链接文字 `What's new`，**不写 `LATEST_VERSION · LATEST_DATE`**；语言切换器只用 `LONGTAIL_LANGS`（9 语固定）。顶层页才有版本页脚、hashed 资源、11 语 hreflang。
- 现有 `site/dist` 只读抽样（v1.2.14 产物）：`name/vokanamet.html`、`combo/…`、`maker/maker-51692e3919.html`、`atc/J01XD.html`、`cat/asthma-copd.html` 均**无** `20xx-xx-xx` 日期、无 `731,078`、无 `?v=`、无 `v1.2.14`。`drug/glycopyrrolate.html` 的日期是 `2026-08-31 / 2026-10-22 / 2026-10-23 / 2026-11-18`（KR/TW/HK/MY 来源的 `src_asof`，来自 `source` 表，随库自动变）；`product/GB-15089511000001104.html` 的 `2026-10-19` 是该产品 `source.data_as_of`（DB 派生）。
- 风险面：**不是**「全站日期/总数」导致 35 万页全变；但刷新改了 DB 内容本身（商品名新增/改名、成分的 `src_asof` 和计数、每市场覆盖数字、name 页的产品概览计数与登记详情）会让对应长尾页变化。发布 release 做 A/B 时应按「数据刷新版」实际 diff 核算（`removed=0`/新增页等规则照 AGENTS §6）；本审计不 build、不给文件数预测。
- 另：改 `site/build.py`（或 `data/i18n_zh_hant.json`）会改 `BUILD_V` → 顶层页 `?v=`、`assets/i18n*.js`、`assets/app.js`、`assets/boot.js`、`manifest.json` 变；长尾六类 HTML 不含 `?v=`，不会因此整体变。

---

## 6. 缺口 / 风险 / 未做

- 本审计**未 build、未写库、未改实现、未跑全量 CI/首屏守卫**；所有「入库后新值」未知，报告只给字段与取数方法，未编造。
- 16 个有新版源最终刷新哪些由 Lead/backend 定（CN 许可 🔴、ES 许可 🟡、KR 附件 id 未解析、CA/ARTG 未核实等见 freshness 报告）；清单按条件给全，实际按刷新集合勾选。
- `deploy/i18n_check.py` 只查键集与条数，**不查文案里的日期/数字是否最新**；旧日期残留不会被 CI 自动拦，需要本清单人工/脚本核对（建议写库后 `grep` 旧日期/旧计数 + 逐语 review）。
- 部分语言把千分位写成空格/点（如 fr/cs/lv「65 086」），扫描/替换时别只匹配英文逗号格式；`zh-Hant` 的 `about.hk_source/eu_source/au_source/about.sources/about.gaps` 在 `data/i18n_zh_hant.json`，不在 build.py 的基础 zh 中，容易漏。
- `data/markets.json` 的 `data_as_of` 目前站点不用，不同步不会让页面错但会让注册表/测试与 DB 矛盾；尤其 NO/KR 单测断言旧日期。
- 既有口径债（非本次刷新引入，但是「同一组数字」验收会看到）：`about.gaps` 146,344 vs 现库 145,051；README ATC 44.2%/67.3% vs 现算 41.5%/69.1%；README `alias_all` 1,074 vs 现库 1,413；`docs/现状.md`/`docs/每日开工卡.md` 仍 v1.2.12；EU About 11-03 vs Coverage 自动 11-06。建议同版收口或在报告中明示。
- 未把 `.tmp/` 脚本或临时文件落盘；本报告是唯一新增文件。
