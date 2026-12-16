# DATA-3 数据源新鲜度只读复核（2026-12-17）

> 工位：data-scout · 任务：task-1 · 性质：**只读审计，不是更新授权**。
> 查询时点：**2026-12-17 02:48–02:53 北京（2026-12-16 18:48–18:53 UTC）**。所有"官方最新"都是该时点的一次实测；站点随时会再变。
> 查询方式：HEAD / 小体积元数据 GET（最大 603,044 B 的 openFDA `download.json`；其余 HTML/JSON ≤ 500 KB；EMA 只取前 4 KB）。**未下载任何整包数据、未写库、未改实现/raw、未 build/发布/commit**。临时探针只在 `.tmp/data3_*.py`。

## 结论（先看这里）

1. **在用主源 20 个（不含未入库的 NL 与非版本化别名/链接层）中：16 个已确认有新版/新数据，2 个确认未见新版，2 个本轮未能核实。** 已确认有更新的：`openfda_ndc`、`dmd`、`nhsa`、`cima`、`pbs`、`tfda_tw`、`hk_dh`、`eu_union_register`、`ema_medicines`、`bdpm_fr`、`sukl_dlp`、`zva_lv_register`、`jp_yakka`、`my_npra_products`、`hira_kr_medprice`（仅标准码文件）、`dmp_fest`。未见新版：`cofepris_mx`、`hsa_sg`。未核实：`hc_dpd`（CA）、`artg_export`（AU 手工导出）。
2. **最值得先动、且许可不卡的是 US `openfda_ndc`（110,179 产品，官方 2026-12-16）、GB `dmd`（61,048，Release 12.1.0 / 2026-12-14）、JP `jp_yakka`（12,442，2026-12-15 版文件）、TW `tfda_tw`（16,457，2026-12-16）、AU `pbs`（5,452，schedule 4754 / 2026-12-01）、EU（2,095，Union Register 2026-12-14 + EMA 2026-12-16）。** 其中 EU/PBS/TW 入口最省事，适合当写库窗口的第一枪。
3. **三个"脚本会假装成功但其实用旧数据"的坑必须先处理**：
   - `etl/ingest_openfda_ndc.py` 的 `download()` 只要 `data/raw/openfda/download.json` / `ndc-01.json` 已存在就直接返回缓存（没有 `--force`）→ 不清缓存重跑 ingest 仍是 2026-10-23 旧数据。
   - `etl/ingest_dmd.py` 的 `data/raw/dmd/extracted/` 已有旧 `f_amp2_3151026.xml` 等 15 个文件；新 zip 不会被解压，仍读旧 XML → 必须先移走旧 `extracted/`。
   - **硬编码旧文件名/旧附件 id**：CZ（`DLP20261027.zip` 写死在 URL/路径/日期）、JP（4 个 20261101/20261014/20260401 文件名与 `LIST_DATE`）、KR（`STD_NAME ...20260831` 与两个 `FILE_…` 下载 id）、FR/LV/MY（快照目录与日期常量写死）。详见 §4。
4. **需人/Lead 拍板，不建议本轮自动更**：**CN `nhsa`** 官方已更新到"截至 2026-11-27 维护"（本地还是 2025-04-04，影响 145,048 产品），但清单结论仍是 🔴 未找到再发布许可，且仓库没有 fetch 脚本/新快照获取通道未定；**ES `cima`** 官方实时 API `totalFilas` 25,574，本地快照 25,501（**净 +73 行，+0.29%**），但许可仍是 🟡 待确认；**NL** `metadata.csv` 已更新（LM 2026-12-09）但未入库、许可仍 🟡，**不更新**。
5. **CA `hc_dpd` 与 AU `artg_export` 本轮未核实**（见 §3），不要凭"没查到新版"当作没更新；**MX、SG 确认未变**。

---

## 1. 口径与本地基线（现查）

- 数据库：`data/drugs.db`，只读连接 `sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`；`source` 表 **48 行**；`product` 合计 **731,078**。复核脚本 `.tmp/data3_sources.py`（SELECT + `ingest_run` 最近记录）。
- 各源"当前产品数"= `SELECT country, source_id, COUNT(*) FROM product GROUP BY country, source_id`（2026-12-17 现查；EU 层 `country IS NULL`）。合计校验：731,078。
- "本地快照"取 `source.retrieved_at` / `data_as_of` 与 `data/raw/*` 元数据；本地 `source` 的 `retrieved_at` 多在 2026-10-25～11-10（CN 为 2025-04-04）。
- 许可列**沿用 `docs/许可清单.md`（2026-11-30 核对版）的结论**；本轮是元数据/日期探针，**没有逐页重读条款原文**，也未发现数据版本页显示许可变更 → 表述为"沿用，未重新取证"，不等于已复核。
- 探针命令（可重跑；`.tmp/` 被 gitignore）：
  - `& $py .tmp/data3_sources.py`（source/产品数/ingest_run）
  - `& $py .tmp/data3_probe.py api|eu2|members`（openFDA/EMA/EU/TW；FR/CZ/LV/JP；MY/NO/NL/KR）
  - `& $py .tmp/data3_probe.py` 系列之外：`data3_probe2.py details|west|others|gbcn`（细节/ES/MX/PBS/ARTG/CA/SG/HK/dm+d/NHSA）、`data3_probe3.py mx|sg|hk|kr|misc`、`data3_probe4.py mx|ca|kr`、`data3_nhsa.py`（NHSA 公告）。
  - 每个 URL 的原始响应头/日期均在上列脚本 stdout 可复现；下表只摘结论性字段。

## 2. 逐源复核表 A：已确认有新版/新数据（16 个）

| # | source_id · 市场 | 当前产品数 | 本地快照依据 | 官方最新（2026-12-17 北京实测）与证据 URL | 许可（沿用清单） | 更新入口 / 是否自动发现最新 | 影响量级与风险备注 |
|---|---|---|---:|---|---|---|---|---|
| 1 | `openfda_ndc` · US | 110,179 | `source.data_as_of=2026-10-23`；`data/raw/openfda/download.json` meta.last_updated `2026-10-23`（593,767 B） | **有新版**。GET https://api.fda.gov/download.json （603,044 B）：`meta.last_updated="2026-12-16"`；`results.drug.ndc.export_date="2026-12-16"`；1 个分区 `https://download.open.fda.gov/drug/ndc/drug-ndc-0001-of-0001.json.zip` | ✅ US Gov work / CC0 1.0 | `python etl/ingest_openfda_ndc.py`；**不自动发现缓存更新**：`download()` 命中已有 `download.json`/`ndc-01.json` 即 return → **先移走这两个缓存**（建议整个 `data/raw/openfda/` 改名备份）再跑 | 110,179 量级（最大市场之一）；规范/新增/撤市条数未知。下载约整包 NDC 体量（本地缓存 272 MB），耗时中等 |
| 2 | `dmd` · GB | 61,048 | `data/raw/dmd/nhsbsa_dmd_10.2.0_20261019000001.zip`（16,902,983 B）+ `extracted/` 15 个文件；`source.data_as_of=2026-10-19` | **有新版，落后 8 个周版**。TRUD API（`etl/trud_fetch.py` 同款 `.../keys/<key>/items/24/releases`，key 在 `.env`，不在此抄录）：最新 **Release 12.1.0，releaseDate 2026-12-14**，`nhsbsa_dmd_12.1.0_20261214000001.zip` 16,939,932 B；item 25 supplementary 亦 12.1.0（2026-12-14，892,850 B）。中间版：11.4.0（11-30）、12.0.0（12-07） | ✅ OGL v3.0（沿用） | `python etl/trud_fetch.py --list` → `python etl/trud_fetch.py --item 24 --item 25`（新文件名不同，不会判"已存在"）；`python etl/ingest_dmd.py`。**但 `extracted/` 已有旧 `f_amp2_3151026.xml` → 不会解压新 zip，必须先把 `data/raw/dmd/extracted` 改名/移走**；`find_latest("nhsbsa_dmd_*.zip")` 按名排序，12.1.0 > 10.2.0 会选中新 zip | 61,048 量级；每周更新，本次跨 8 版，SMILES/SNOMED 映射可能有批量变化，重跑后必须 `db/check_data.py` + 看碰撞/名称数变化 |
| 3 | `nhsa` · CN | 145,048（+ `manual_seed` 3） | `data/raw/nhsa/nhsa_codes_20250404.csv`；`source.retrieved_at=2025-04-04`、`data_as_of=2025-04-04` | **有新版**。https://code.nhsa.gov.cn/ 首页公告：**"医保药品分类与代码数据库更新（截至2026年11月27日维护）"**（链接 `search.html?sysflag=1410`），并见 `[2026-12-16] 关于更新医保药品分类与代码数据库药品信息的通知`、以及"截至 2026-11-20 / 11-13 维护"等公告。公开数据页 https://code.nhsa.gov.cn/yp/toPublicGoodsData.html 200（32,845 B，查询界面） | 🔴 未找到再发布许可（仅事实+链接；沿用） | **仓库无 NHSA fetch 脚本**（`ingest_nhsa.py` 只吃本地 `--csv`，默认仍是 `nhsa_codes_20240105.csv` / 参数传新快照）。新快照获取通道、是否需登录、文件格式是否仍兼容 **未核实** | 145,048 量级（CN 最大）；**许可红线 + 取数通道未定 → 需人/Lead 拍板后再谈**。公告日期与附件对应关系未逐一核实 |
| 4 | `cima` · ES | 25,395 | `data/raw/cima/page-001.json` 的 `totalFilas=25501`、`tamanioPagina=200`；`source.retrieved_at=2026-10-25` | **有新数据（小增量）**。GET https://cima.aemps.es/cima/rest/medicamentos?pagina=1&tamanioPagina=1 → `totalFilas=25574`；本地快照 `totalFilas=25501` → **+73 行（+0.29%）**。实时 API 无版本号/全局更新日期；首页 HTML 的 `Last-Modified: 2026-04-15` 是页面模板日期，不是数据截止日 | 🟡 待确认（AEMPS aviso legal：署名+注明更新日期；整库再发布待书面确认；沿用） | `python etl/ingest_cima.py --refresh`（忽略缓存重下；脚本按页抓 `?pagina=N&tamanioPagina=100` 并补单条详情） | 25,395 量级，官方总行 +73；**产品净变化未知**（新增/改规格/撤市可能正负抵消）。许可仍 🟡 → 建议 Lead 按既有事实字段口径拍板 |
| 5 | `pbs` · AU | 5,452 | `data/raw/pbs/api/meta.json`：`schedule_code=4751`、`effective_date=2026-10-01`、`revision_number=3`、`n_items=15,073`、抓取 2026-10-25 | **有新版**。GET https://data-api.health.gov.au/pbs/api/v3/schedules?get_latest_schedule_only=true&limit=1 → `schedule_code=4754`、`effective_date=2026-12-01`、`revision_number=2`、`publication_status=PUBLISHED`；`_meta.info.messages` 仍含原版权声明 | ✅ 可再发布（须保留版权声明、不得修改内容；沿用） | `python etl/fetch_pbs.py --force`（自动取 latest schedule，**不是硬编码月份**；脚本强制 21 s/次限速、429 退避）→ `python etl/ingest_pbs.py` | 5,452 量级（漏 11 月、12 月两期）；约 1.5 万行 items，抓取要数分钟（限速）。风险：429/并发（不要与别的 fetch 并发） |
| 6 | `tfda_tw` · TW | 16,457 | `data/raw/tw/meta_9122.json`：`modified_date=2026-10-22 15:22:47`、`data_as_of=2026-10-22`、`fetched_at=2026-10-28` | **有新版**。GET https://data.gov.tw/api/v2/rest/dataset/9122 → `modifiedDate=2026-12-16 08:58:52`；`license="1"`（OGDL v1.0）；`updateFrequency=每 7 日`；CSV 资源 `resourceQualityCheckTime=2026-12-16 08:59:12`；下载入口仍为 https://data.fda.gov.tw/data/opendata/export/36/csv | ✅ OGDL v1.0（沿用） | `python etl/fetch_tw_tfda.py --force`（元数据驱动、稳定 export URL，自动发现最新）→ `python etl/ingest_tw_tfda.py --write-db --apply --allow-real`（先 dry-run；实际参数名见脚本 argparse） | 16,457 量级（`ingest_run` 曾 rows_kept=17,892，清洗后产品 16,457）；每周更新，约 1 个月新版；全自动、低风险 |
| 7 | `hk_dh` · HK | 13,935 | `data/raw/hk_mo/hk_rpp_resource.xml` 4,297,930 B，文件内 `<lastUpdate>2026-10-23</lastUpdate>`；`source.retrieved_at=2026-10-29` | **有新版**。GET https://www.drugoffice.gov.hk/eps/psi/DrugList.xml （前 600 B + HEAD）：`<lastUpdate>2026-12-11</lastUpdate>`；`Last-Modified: Sun, 13 Dec 2026 17:05:07 GMT`；`Content-Length: 5,196,102`（本地 4,297,930）。CKAN https://data.gov.hk/en-data/api/3/action/package_show?id=hk-dh-dh_do-hk-dh-do-pharmaceutical-product 的 `metadata_modified=2026-11-17` 只是资源包元数据，不是数据日期 | 🟡 data.gov.hk T&C（可免费再用须署名；只发布事实字段，仅名称/成分层；沿用） | **无 fetch 脚本 → 手工下载 XML** 覆盖 `data/raw/hk_mo/hk_rpp_resource.xml`（先留旧档）→ `python etl/ingest_hk_druglist.py`（默认 dry-run）→ `--apply --allow-real` | 13,935 量级；XML 4.3→5.2 MB 增长约 21%，预计名称/成分条目明显增加；源仍无规格/剂型/状态。手工一步但解析入库脚本现成 |
| 8 | `eu_union_register` · EU | 2,095（EU 区域层，`country IS NULL`） | `data/raw/ema_20261111/fetch_meta.json`：`ods_products.json` `source_published=Tue, 03 Nov 2026 08:24:24 GMT`，16,768,535 B | **有新版**。HEAD https://ec.europa.eu/health/documents/community-register/ods/ods_products.json → `Last-Modified: Mon, 14 Dec 2026 07:51:51 GMT`，`Content-Length: 16,893,274`，`ETag: "101c55a-66293508de172"` | ✅ CC BY 4.0（沿用） | 仓库无独立 fetch 脚本记录（快照在 `data/raw/ema_20261111/`）；`python etl/ingest_eu.py --ur <新 ods_products.json> --ema <新 ema_medicines.json>`（默认 `RAW=data/raw/ema_20261107`；用命令行传新路径或替换默认文件）；先 dry-run | EU 产品 2,095 量级；两文件共 ~23.7 MB 级，成本最低。`etl/ingest_eu.py` 里 `data_as_of` 常量 2026-11-03/11-06 写死，入库前应按新响应头/`meta.timestamp` 更新 |
| 9 | `ema_medicines` · EU | （同上，EU 层共用） | `data/raw/ema_20261111/ema_medicines.json` `meta.timestamp=2026-11-06T18:02:08Z` | **有新版**。HEAD https://www.ema.europa.eu/en/documents/report/medicines-output-medicines_json-report_en.json → `Last-Modified: Wed, 16 Dec 2026 17:00:08 GMT`，`Content-Length: 6,858,897`；GET 前 4 KB：`meta.total_records=2778`、`meta.timestamp="2026-12-16T18:02:11Z"`。数据页 https://www.ema.europa.eu/en/medicines/download-medicine-data | ✅ EMA legal notice（可复制/再分发，须署名；沿用） | 同 `ingest_eu.py --ema <新 JSON>`；独立脚本 `etl/ingest_ema_medicines.py` 的 `DATA_AS_OF="2026-10-28"` 是旧常量（如走该脚本需改） | EU 层小（2,095）；注意该 JSON 为每日两次重生成，取到的是 2026-12-16 18:02Z 那一版 |
| 10 | `bdpm_fr` · FR | 15,799 | `source.data_as_of=2026-11-03`、`retrieved_at=2026-11-12`；`data/raw/fr_bdpm_20261112/`（11 文件） | **有新版**。GET https://base-donnees-publique.medicaments.gouv.fr/telechargement → 页面 "Dernière mise à jour le **30/11/2026**"；同页文件条目有 "(Date de mise à jour : **16/12/2026**, 4063 Ko)"；data.gouv API https://www.data.gouv.fr/api/1/datasets/base-de-donnees-publique-des-medicaments-base-officielle/ `last_update=2026-12-16T13:08:30Z` | ✅ Licence Ouverte / etalab 2.0（署名来源+更新日期+不改含义；沿用） | `python etl/markets/fr.py --fetch --force`（默认复用缓存，必须 `--force`；写固定目录 `data/raw/fr_bdpm_20261112/`）→ dry-run/apply。**`RAW` 目录名与 `SOURCE_META["data_as_of"]="2026-11-03"`（第 124 行）写死**：入库会把旧日期写回 `source`，需改为页面实际更新日（或按 fetch_meta 的 `page_last_update` 程序化填入） | 15,799 量级；约 4 周增量；入口现成，小改参数/常量即可 |
| 11 | `sukl_dlp` · CZ | 68,581 | `data/raw/cz_sukl_20261112/DLP20261027.zip`；`source.data_as_of=2026-11-01`（DLP `platnost_od`）、`retrieved_at=2026-11-11` | **有新版**。GET https://opendata.sukl.gov.cz/katalog-otevrenych-dat/databaze-lecivych-pripravku-dlp → 当前唯一链接 **`https://opendata.sukl.gov.cz/soubory/SOD20261215/DLP20261215.zip`**（文本 `DLP20261215.zip`；页面写 `Periodicita aktualizace: Měsíčně`）。本地是 `SOD20261027/DLP20261027.zip` | ✅ SÚKL 开放数据条款（署名+条款链接+不改含义；仅事实表；沿用） | **不可直接跑**：`etl/markets/cz.py` 第 99–102 行 `ZIP_URL`/`ZIP_PATH` 写死 `SOD20261027/DLP20261027.zip`、`RAW=cz_sukl_20261112`；第 676–677 行 `RETRIEVED_AT=2026-11-11`/`DATA_AS_OF=2026-11-01`。先改为从数据集页发现最新 ZIP（或显式改 20261215 参数），再 `--fetch` 新快照 → dry-run/apply；字典 `DLP_datove_rozhrani20260701.csv` 是否仍是当前版**未核实** | 68,581 量级（第三大在用源）；月度跳跃大，规格/名称/状态可能成批变化；必须看 `check_data` 前后条数/碰撞。硬编码旧 URL 是首要风险 |
| 12 | `zva_lv_register` · LV | 18,766 | `data/raw/lv_zalu_20261112/fetch_meta.json`：ZIP Last-Modified 2026-11-11，抓取 2026-11-11T17:58Z；`source.data_as_of=2026-11-11` | **有新版（每日）**。HEAD https://dati.zva.gov.lv/zalu-registrs/export/HumanProducts.xml.zip → `Last-Modified: Wed, 16 Dec 2026 06:40:07 GMT`，`Content-Length: 3,061,184`；状态表 https://dati.zva.gov.lv/zalu-registrs/export/zr-prd-status.csv → `Last-Modified: Wed, 16 Dec 2026 18:31:13 GMT`，`Content-Length: 1,431,827` | ✅ CC0 1.0（沿用） | URL 稳定、`python etl/markets/lv.py --fetch` 自动取当前导出（无版本选择问题）。**但 `RAW=lv_zalu_20261112`（第 127 行）与 `RETRIEVED_AT=DATA_AS_OF="2026-11-11"`（第 832–833 行）写死**：需改成新目录/新抓取日，否则 `source` 日期仍旧 | 18,766 量级；每日更新，近 5 周增量；入口现成，小改常量/目录 |
| 13 | `jp_yakka` · JP | 12,442 | `data/raw/jp_yakka_20261112/` 四 Excel：`tp20261101-01_01/02`、`tp20261014-01_03`、`tp20260401-01_04`；`source.data_as_of=2026-11-01` | **有新版**。GET https://www.mhlw.go.jp/topics/2026/04/tp20260401-01.html （页面 `Last-Modified: Mon, 14 Dec 2026 01:12:31 GMT`，25,119 B）：最新文件 **`tp20261215-01_01.xlsx`（721KB，12月15日現在品目を反映）**、**`tp20261215-01_02.xlsx`（383KB）**、**`tp20261204-01_03.xlsx`（212KB，12月4日現在）**、`tp20260401-01_04.xlsx`（24KB，歯科用，未变）。URL 前缀 `https://www.mhlw.go.jp/topics/2026/04/xls/` | ✅ 公共データ利用規約 PDL 1.0（沿用） | **需先改 `etl/markets/jp.py`**：第 101–104 行 `FILES` 的 4 个文件名 + 第 97 行 `LIST_DATE="2026-11-01"` + 第 88 行 `RAW=jp_yakka_20261112`；改为 20261215/20261204 对应文件名并更新日期后 `--fetch --force` → dry-run/apply。直接跑会重下旧 11-01 文件 | 12,442 量级；药价收载品目，约 6 周增量；改动点集中且明确 |
| 14 | `my_npra_products` · MY | 29,956 | `source.data_as_of=2026-11-18`、`retrieved_at=2026-11-20`；`data/raw/my/`（5 文件） | **有新版**。GET https://data.gov.my/data-catalogue/pharmaceutical_products 内嵌 JSON：`"data_as_of":"2026-12-15 23:59"`、`"last_updated":"2026-12-16 03:00"`、`"next_update":"2026-12-17 12:00"`、`"frequency":"DAILY"`；HEAD https://storage.data.gov.my/healthcare/pharmaceutical_products.csv → `Last-Modified: Tue, 15 Dec 2026 19:00:40 GMT`，`Content-Length: 10,688,711`；cancelled CSV LM 同刻、224,483 B | ✅ CC BY 4.0（沿用） | URL 稳定，`python etl/markets/my.py --fetch --force` 可重下；**但 `DATA_AS_OF="2026-11-18"`、`RETRIEVED_AT="2026-11-20"`（第 88–89 行）、以及 `data/sources/my_npra_products_20261120.csv.gz` 快照名（第 249–252 行）写死**，需改为 2026-12-15/新抓取日后再入库 | 29,956 量级；每日更新，约 4 周增量；脚本会同时改写 `data/sources/` 下 gz 小快照与 licence.md（属实现/数据更新窗口，不在本轮） |
| 15 | `hira_kr_medprice` · KR | 97,356 | `data/raw/kr/hira_yakga_stdcode_20260831.csv`（309,889 行 / 55,741,167 B）；`hira_yakga_ingredient_20261105.csv`（60,750 行 / 3,836,693 B）；`source.data_as_of=2026-08-31`（成分 2026-11-05） | **标准码有新文件**。GET https://www.data.go.kr/data/15067462/fileData.do → og:title/alternateName **`…의약품표준코드_20261130`**，`dateModified=2026-12-04`（页面 등록일/수정일 2026-12-04）→ 新基准日 2026-11-30。`https://www.data.go.kr/data/15067461/fileData.do` → 标题仍 **`…주성분_20261105`**（dateModified 2026-11-09）→ 与本地成分文件同名同版 | ✅ 공공누리 제1유형（KOGL Type 1，须出处；沿用） | **不可直接跑**：`etl/ingest_kr.py` 第 100–104 行写死 `STD_NAME=hira_yakga_stdcode_20260831.csv`、`DATA_AS_OF=2026-08-31`；第 112–115 行下载 URL 写死 `FILE_000000007666876` / `FILE_000000007759104`。新附件 id 由页面 JS 加载，本轮 HTML 未直接出现 `FILE_…` → **必须在有 JS 的页面/抓包重新解析新标准码附件 id 与文件名**；只换成分文件（同版）无需动。解析完后 `--apply --allow-real`（先 dry-run；快照必须放 `data/raw/kr/` 并带 `--allow-real`） | 97,356 量级（最大在用源之一）；标准码季度版（20260831→20261130）；**附件 id/文件大小/行数未核实**，只核实了标题日期。影响大、门槛高 → 排后 |
| 16 | `dmp_fest` · NO | 8,985 | `data/raw/no/fest251.zip` 14,550,258 B；XML `HentetDato=2026-11-10`；抓取 2026-11-21 | **有新版（同一 URL 内容已换）**。HEAD https://www.dmp.no/globalassets/documents/om-oss/distribusjon-av-legemiddeldata/fest/festfiler/fest251.zip → `Last-Modified: Fri, 11 Dec 2026 07:45:04 GMT`，`Content-Length: 14,569,206`（本地 14,550,258）；下载页 https://www.dmp.no/en/about-us/distribution-of-data-on-medicinal-products/electronic-prescription-support-system-fest/downloading-fest-and-safest 仍列 **Version 2.5.1 (zip)**，页面更新节奏仍写每月 1 日/15 日（表中见 15.12.26） | ✅ NLOD 2.0（沿用） | `python etl/ingest_no.py --fetch --force`（**不加 `--force` 会因 ZIP 已存在而跳过**，见 `fetch(force)` 第 463–469 行）→ dry-run/apply。URL 稳定、文件版本号未变，脚本以 XML `HentetDato` 写入 `data_as_of`，无需改硬编码日期 | 8,985 量级；约 4 周增量；文件小（14.6 MB），低风险。`--fetch` 会覆盖 `data/raw/no/fest251.zip`，旧档要留需自行备份 |

## 3. 逐源复核表 B：未见新版 / 未能核实 / 未入库但已更新

| source_id · 市场 | 当前产品数 | 本地快照 | 官方探测结果与证据 | 结论 | 许可（沿用清单） | 更新入口 / 备注 |
|---|---:|---|---|---|---|---|
| `cofepris_mx` · MX | 10,878 | 抓取 2026-10-25；`data/raw/mx/manifest.json` 中 2026 Alopáticos 链接为 `file/1110057/Alop_ticos_2026.pdf`（本地 510,797 B） | GET https://www.gob.mx/cofepris/documentos/registros-sanitarios-medicamentos （345,989 B）：最新 Alopáticos 仍是 **2026** → `file/1110057/Alop_ticos_2026.pdf`，无 2027 条目。HEAD 该 PDF：`Last-Modified: Mon, 19 Oct 2026 20:06:22 GMT`、`Content-Length: 510,797` = 本地大小；另 4 个 2026 类别 PDF（Herbolarios 309,920 / Homeopaticos 305,437 / Huerfanos 309,848 / Remedios Herbolarios 310,396）HEAD 大小也与本地同名文件逐一相同 | **未见新版**（主源 Alopáticos 未变；仅核 2026 五个 PDF 的大小+日期，**未下载比对哈希**；revocados/cancelados/prórrogas 附件未逐项核） | 🟡 待确认（gob.mx 一般条款；沿用） | 不更新。若日后出新 PDF，还需先跑 `extract_cofepris_*.py` 抽取再 `ingest_mx.py`，不是单一 ingest |
| `hsa_sg` · SG | 5,511 | `source.data_as_of=2026-08-07`、`retrieved_at=2026-10-28`；半年更 | GET https://data.gov.sg/datasets/d_767279312753558cbf19d48344577084/view 内嵌 JSON：`schema:datePublished="2026-08-07T09:43:28Z"`、`schema:dateModified="2026-08-07T09:43:28Z"` = 本地 `data_as_of`；`poll-download` 只是生成新签名 URL，不带新日期。CKAN `package_show` 403 | **未见新版**（仍 2026-08-07 版） | ✅ SODL v1.0（沿用） | 不更新；下一版发布时间以官方为准，不预测 |
| `hc_dpd` · CA | 43,847 | `source.data_as_of=2026-10-23`、`retrieved_at=2026-10-26`；`data/raw/ca/dpd/` 9 端点 | HEAD https://health-products.canada.ca/api/drug/drugproduct/?lang=en&type=json → **200，`Content-Length: 15,131,527`，无 `Last-Modified`、无 `ETag`**；本地 `drugproduct.json` 16,134,208 B 是 `json.dumps` 重写后的格式，**不可直接与官方字节数比**。canada.ca 说明页 GET 超时（仓库脚本头部也记：本机对 canada.ca `/content` 路径常超时）；open.canada.ca "DPD - All Files" `metadata_modified=2025-05-28` 不是当前数据日期 | **未核实**（API 活着，但无法判定是否有新版） | 🟡 非商业再用+注明来源；条款旧链接待复核（沿用） | 不自动更新。下次需用可访问的网络看官方说明页/导出包日期，或小范围抽最新 `last_update_date`（整包 15 MB 本轮未下） |
| `artg_export` · AU | 32,904（另有 `artg_detail` 1,559 / `artg_enrich` 144 / `tga_cmi` 4,730 链接层） | 2026-10-28 在 https://compliance.health.gov.au/artg/ 手工导出（`data/raw/artg_20261028/README.md`：最新注册日 2026-10-28） | GET https://compliance.health.gov.au/artg/ → 仅 PowerApps 空壳 HTML（36 KB，无导出清单/日期/下载链接）；无法从 HTML/HEAD 判定官方最新可导出日期 | **未核实**（需要人在浏览器打开该工具重导，或官方另发通知） | 🟡/🔴 TGA 站点版权：仅事实字段+署名、非商业（沿用） | 不自动更新；如要更新须人工在 GUI 重新导出 CSV → 新 `data/raw/artg_<日期>/` → `ingest_artg_medicines.py`。`artg_index`/`artg_detail`/`artg_enrich`/`tga_cmi` 为 live/链接层，无版本号可探，未逐条抓 |
| `cbg_meb_nl` · NL（**未入库**） | 0（`data/raw/nl/` 干跑缓存） | 许可清单记 2026-11-20 复核：`metadata.csv` LM 2026-11-18 05:32:35 GMT，16,456,324 B | HEAD https://www.geneesmiddeleninformatiebank.nl/metadata.csv → 200，`Last-Modified: Wed, 09 Dec 2026 05:44:55 GMT`，`Content-Length: 16,402,266`，比上次复核又新了（文件还变小了）；许可无变化证据。本轮未查是否回信 | **官方有新文件，但不更新**（未获批，禁止入库/上线/开 nl） | 🟡 待确认（GIP 无许可、Gebruiksvoorwaarden 不明；沿用） | **不动**。继续等 CBG-MEB 回复；`etl/markets/nl.py` 仅干跑 |

> 其他已接入 `source` 行的别名/ATC/种子源（`chembl_atc`、`wikidata_atc_p267`、`fda_tml`、昵称类等）不是有固定发布节奏的市场主源，**本轮未逐源探新版**；`manual_seed` 为人工种子，无"新版"概念。`source` 表 48 行中非主源未在两张表逐一列出的，均在未核查范围。

## 4. 硬编码 / 缓存风险清单（更新前必须处理）

| 脚本 / 位置 | 现状（本轮读到的事实） | 不改会怎样 | 更新前动作 |
|---|---|---|---|
| `etl/ingest_openfda_ndc.py` `download()` 与第 262/277 行 | `if dest.exists() and dest.stat().st_size > 0: return dest`；无 `--force`；本地 `download.json` 2026-10-23 版、`ndc-01.json` 旧 | 重跑 ingest 秒完成但数据完全是旧版，`source.retrieved_at` 却刷新 → **静默假更新** | 写库窗口开始前把 `data/raw/openfda/download.json`、`ndc-01.json`、`ndc-01.zip`（如存在）移走/改名备份，再跑；跑完核对 `source.data_as_of=2026-12-16` 与 ingest 日志行数 |
| `etl/ingest_dmd.py` 第 127–137 行 | `extract_dir=data/raw/dmd/extracted`，其中已有旧 `f_amp2_3151026.xml` 等 15 个文件；仅当没有任何 `f_amp2_*.xml` 时才解压新 zip | 新 zip 已下载但解压被跳过，仍读旧 release XML → **静默旧数据** | 先把 `data/raw/dmd/extracted` 改名/移走，再跑 `ingest_dmd.py`；确认 stdout `release: nhsbsa_dmd_12.1.0_20261214000001.zip` |
| `etl/markets/cz.py` 第 99–102、676–677 行 | `ZIP_URL=…/SOD20261027/DLP20261027.zip`、`ZIP_PATH=…/DLP20261027.zip`、`RAW=cz_sukl_20261112`、`RETRIEVED_AT=2026-11-11`、`DATA_AS_OF=2026-11-01` | `--fetch` 仍下旧 ZIP 或报错/读到旧数据；`source` 日期写旧值 | 改为从数据集页解析最新链接（当前为 `SOD20261215/DLP20261215.zip`），同步改 RAW/日期常量或参数化；字典文件是否仍适用另行确认 |
| `etl/markets/jp.py` 第 88、97、101–104 行 | `RAW=jp_yakka_20261112`、`LIST_DATE=2026-11-01`、`FILES` 四个文件名写死 `tp20261101-01_01/02`、`tp20261014-01_03`、`tp20260401-01_04` | `--fetch` 重下 11 月旧 Excel；入库写 11-01 | 把 naisho/chusha 改 `tp20261215-01_01/02`、gaiyo 改 `tp20261204-01_03`、shika 保持 `tp20260401-01_04`，更新 `LIST_DATE` 与目录名 |
| `etl/ingest_kr.py` 第 100–104、112–115 行 | `STD_NAME=…20260831.csv`、`DATA_AS_OF=2026-08-31`、`STD_DOWNLOAD=…atchFileId=FILE_000000007666876…`、`ING_DOWNLOAD=…FILE_000000007759104…`；页面 15067462 标题已是 `…_20261130` | 读旧 CSV 或下载失败/下到旧附件；`source.data_as_of` 仍旧 | 在有 JS 的官方页面重新取 15067462 最新附件名/ATCH id（本轮纯 HTML 未暴露 `FILE_…`）；更新 `STD_NAME`/`DATA_AS_OF`/`STD_DOWNLOAD`；15067461 保持 20261105；先 dry-run 核行数 |
| `etl/markets/fr.py` 第 108、124 行 | `RAW=fr_bdpm_20261112`、`SOURCE_META["data_as_of"]="2026-11-03"`；`--fetch` 不带 `--force` 会复用缓存 | 旧文件复用或新数据配旧日期（官方页面已更新到 30/11/2026、文件 16/12/2026） | 跑 `--fetch --force`；把 `data_as_of` 改为页面 `Dernière mise à jour`（fetch_meta 的 `page_last_update`）实际值；旧目录备份 |
| `etl/markets/lv.py` 第 127、832–833 行 | `RAW=lv_zalu_20261112`、`RETRIEVED_AT=DATA_AS_OF="2026-11-11"` | 新下载覆盖到旧目录但 `source` 日期仍旧 11-11 | 改 RAW/日期为新抓取日（ZIP LM 2026-12-16）；`--fetch` 的 URL 本身无需改 |
| `etl/markets/my.py` 第 88–89、249–252 行 | `RETRIEVED_AT=2026-11-20`、`DATA_AS_OF=2026-11-18`；输出 gz 名写死 `…_20261120.csv.gz` | 新 CSV 配旧 `data_as_of`，且覆盖/混淆旧快照名 | 更新为 `data_as_of=2026-12-15`（官方 JSON 的 23:59 口径）、新抓取日；快照名同步改日期 |
| `etl/ingest_eu.py` 第 70、105、116 行 | `RAW=data/raw/ema_20261107`；`data_as_of` 常量 2026-11-03、2026-11-06；但命令行有 `--ur`/`--ema` | 默认读旧快照或写旧日期 | 传新快照路径（新日期目录），并把两个 `data_as_of` 改成新响应头/meta.timestamp；`etl/ingest_ema_medicines.py` 的 `2026-10-28` 常量如用旧脚本路径也需改 |
| `etl/ingest_no.py` 第 463–469、129–130 行 | `fetch(force=False)`：`ZIP_PATH` 存在且未 `--force` 就跳过；`RAW=data/raw/no`、`ZIP_PATH=data/raw/no/fest251.zip` | `--fetch` 不带 `--force` 会打印"已存在，跳过"并继续用旧 14,550,258 B 包 | 用 `--fetch --force`；先留旧 ZIP 备份；`HentetDato` 从 XML 自动读 |
| `etl/ingest_hk_druglist.py` | 只有 ingest（默认 dry-run），无 fetch；默认读 `data/raw/hk_mo/hk_rpp_resource.xml` | 无自动新版 | 手工下载 `https://www.drugoffice.gov.hk/eps/psi/DrugList.xml` 到该路径（旧档先备份），检查 `<lastUpdate>2026-12-11</lastUpdate>` 后 dry-run→`--apply --allow-real` |
| `etl/ingest_tw_tfda.py` / `etl/fetch_tw_tfda.py`、`etl/fetch_pbs.py` | TW 元数据驱动、PBS `get_latest_schedule_only=true` 自动发现；PBS 21 s 限速 | 无硬编码旧版风险；PBS 并发/频繁调用会 429 | `fetch_tw_tfda.py --force`、`fetch_pbs.py --force`（单进程，耐心等限速）；入库前先 dry-run |
| `etl/ingest_nhsa.py` / `etl/ingest_mx.py` | NHSA 默认读 `data/raw/nhsa/nhsa_codes_20240105.csv`（历史参数）；MX ingest 读 `cofepris_alopaticos.csv` 等预处理产物而非 PDF | NHSA 直接跑会读更旧文件；MX 出新 PDF 也不能只跑 ingest | NHSA 等许可/取数决策后显式 `--csv` 新快照；MX 目前无需动作 |

## 5. 建议的「本窗口可更新清单」（排序）与「不更新 / 需人拍板清单」

> 排序综合：官方新鲜度 × 影响面 × 许可是否不卡 × 改动量。**这是只读审计的建议，不是本次执行记录**；真正更新须由 Lead/backend 在唯一 DB 写窗口按 AGENTS §4/§7 先备份 `data/drugs.db`、后跑 `db/check_data.py` 并同步 CHANGELOG/README/About 计数。

### A. 本窗口建议更新（13 项，按推荐顺序；EU 含 2 个 source_id）

| 顺序 | 源 | 一句话理由 | 先做什么 |
|---:|---|---|---|
| 1 | **US `openfda_ndc`** | 110,179 最大市场之一，官方 12-16 新版，许可最干净 | 移走 `data/raw/openfda` 旧缓存 → `ingest_openfda_ndc.py`；核对 `source.data_as_of=2026-12-16` |
| 2 | **GB `dmd`** | 61,048，官方 Release 12.1.0，跨 8 个周版 | `trud_fetch.py --item 24 --item 25` 下新版 → 移走 `data/raw/dmd/extracted` → `ingest_dmd.py`；看 release 12.1.0 日志 |
| 3 | **EU `eu_union_register` + `ema_medicines`** | 2,095，改动最小，适合当窗口冒烟测试 | 下 2 个新 JSON（~16.9 MB + ~6.9 MB）→ 传 `ingest_eu.py --ur/--ema` 新路径；同步两日期 |
| 4 | **TW `tfda_tw`** | 16,457，官方 12-16，元数据驱动全自动 | `fetch_tw_tfda.py --force` → dry-run/`ingest_tw_tfda.py --write-db --apply --allow-real` |
| 5 | **AU `pbs`** | 5,452，12-01 schedule 4754，入口自动发现 | `fetch_pbs.py --force`（限速 21 s/次）→ `ingest_pbs.py` |
| 6 | **NO `dmp_fest`** | 8,985，14.6 MB 小包，12-11 更新，URL 稳定 | `ingest_no.py --fetch --force` → dry-run/apply |
| 7 | **JP `jp_yakka`** | 12,442，官方 12-15 新 Excel，改动点明确 | 改 `etl/markets/jp.py` 4 个文件名 + `LIST_DATE` → `--fetch --force` → dry-run/apply |
| 8 | **LV `zva_lv_register`** | 18,766，每日更新，CC0，URL 稳定 | 改 RAW/日期常量（或参数化）→ `etl/markets/lv.py --fetch` → dry-run/apply |
| 9 | **MY `my_npra_products`** | 29,956，每日更新，CC BY 4.0，官方 data_as_of 12-15 | 改 DATA_AS_OF/RETRIEVED_AT/快照名 → `etl/markets/my.py --fetch --force` → dry-run/apply |
| 10 | **FR `bdpm_fr`** | 15,799，官方 30/11 更新（部分文件 16/12），Licence Ouverte | `fr.py --fetch --force` + 把 `data_as_of` 改为页面实际值 → dry-run/apply |
| 11 | **HK `hk_dh`** | 13,935，XML `<lastUpdate>2026-12-11</lastUpdate>`，增幅约 21% | 手工下 XML 替换 → dry-run → `ingest_hk_druglist.py --apply --allow-real` |
| 12 | **CZ `sukl_dlp`** | 68,581，新 ZIP `DLP20261215.zip`，但旧 URL 写死、月度跳变大 | 改 URL/日期常量或做页面发现 → `--fetch` 新目录 → dry-run/apply；核对字典文件 |
| 13 | **KR `hira_kr_medprice`** | 97,356，标准码标题已 `_20261130`，但附件 id 未解析、硬编码多、量级最大 | 先解析新标准码附件名/ATCH id → 改 `STD_NAME`/`DATA_AS_OF`/`STD_DOWNLOAD` → 新快照 dry-run 核行数 → apply |

> 若只想做一个"小而稳"的批次：**3 → 4 → 5 → 6**（EU / TW / PBS / NO，均许可清晰、入口明确或仅需传新文件）；若追求最大用户感知：先 **1 → 2 → 7**（US / GB / JP）。所有入库后都要重跑 `db/check_data.py`、核对 `collision`/计数并同步口径，不能只跑 ingest。

### B. 不更新 / 需人拍板（本窗口不自行执行）

| 项 | 状态 | 为什么不动 / 要谁定 |
|---|---|---|
| **CN `nhsa`** | 官方公告已到"截至 2026-11-27 维护"，本地 2025-04-04（145,048 产品） | 许可 🔴 未找到再发布许可 + 新快照获取方式未核实、无 fetch 脚本 → **Lead/人拍板**是否取新快照并沿用"仅事实字段+链原文+明示未找到许可"口径；批前不抓不写 |
| **ES `cima`** | 官方实时 API `totalFilas` 25,574 vs 本地 25,501（+73 行 / +0.29%），25,395 产品 | 许可 🟡 待确认（整库再发布待书面确认）→ 是否按现有事实字段口径更新由 **Lead** 决定；技术入口 `ingest_cima.py --refresh` 现成 |
| **NL `cbg_meb_nl`** | `metadata.csv` LM 2026-12-09（更新了），但未入库 | 许可 🟡 未获批；**不抓不写不上线不开 nl 语言**，等 CBG-MEB 回复 |
| **CA `hc_dpd`** | 未核实是否有新版（API 无 Last-Modified；说明页超时） | 先补核实（更可靠网络/官方页面），再谈更新；许可 🟡 非商业条款旧链接待复核 |
| **AU `artg_export`** | 未核实（PowerApps 空壳，需人工 GUI 重导） | 人工成本 + TGA 版权仅事实字段（🟡/🔴）；本轮不自动动；如人工重导另开任务 |
| **MX `cofepris_mx`、SG `hsa_sg`** | 确认未见新版（MX 五个 2026 PDF 与本地同大小/旧日期；SG 仍 2026-08-07） | 无需动作；下轮再看 |
| 链接层（`artg_index`/`artg_detail`/`artg_enrich`/`tga_cmi` 等） | live/无版本号 | 不适用"新版"更新；本轮未逐条抓取 |

## 6. 缺口与未核实清单（不编数字）

- **CA `hc_dpd`**：只有 HEAD 200 + CL；无 `Last-Modified`/`ETag`，官方说明页超时 → 是否有新版**未核实**。
- **AU `artg_export`**：官方导出工具为 PowerApps 动态页面，纯 HTTP 看不到最新可导出日期 → **未核实**；需要人工用浏览器重导才能比。
- **KR 15067462 新附件**：仅从页面标题/日期确认 `_20261130`；新文件名、`atchFileId`、字节数、行数**未核实**（页面 JS 加载），所以影响量写成"97,356 量级"而非精确差值。
- **MX**：只核了 5 个 2026 类别 PDF 的 HEAD（大小与 LM 与本地一致），没有下载整份比哈希；其他年份/撤销名单/prórrogas/公共采购目录等附件未逐项核 → 只能说"主源未见新版"。
- **ES**：`totalFilas` 是官方清单总行数（+73），不等于最终 `product` 净增 73（入库还有状态/类型过滤及组合修复）；产品级差值**未核实**。
- **CN**：官方公告列表里的公告发布日期与"截至 11-27 维护"的精确对应、附件下载方式（是否需登录、文件格式）**未核实**；只确认首页存在该更新公告。
- **许可**：本轮未重读任何条款页原文；所有许可结论引用 `docs/许可清单.md`（2026-11-30 核对版），"未发现变更"≠"已重新确认"。
- 非主源（ATC/别名/昵称/人工种子等）未逐项探新版。
- 全部"预计影响"都是按当前 `product` 条数的量级估计，**不是入库后的真实条数**；真实变化以写库后 `db/check_data.py` 与 SQL 现查为准。

## 7. 复核要点（给 Lead / 下一个工位）

- 本轮工作区只新增了本报告；临时探针在 `.tmp/data3_*.py`（`.tmp/` 被 gitignore）；**未改** `data/drugs.db`、`data/raw/`、`site/dist`、任何实现；`git status` 里既有的 `.dsh/preset-drug/cordis.patch.yml`、`docs/谷段需求队列.md` 等改动是其他会话的，与本工位无关。**未 commit**。
- 数据写入窗口前请先备份 `data/drugs.db`（AGENTS §4），并遵循"同一时间只一个写库窗口"（§7）。
- 若更新 EU 层：`ingest_eu.py` 默认读 `data/raw/ema_20261107`，务必用 `--ur`/`--ema` 指向新快照，别忘改 `source.data_as_of` 的两条日期常量。
- 建议更新后验收：`db/check_data.py` exit 0；各源 `ingest_run.status='ok'`；`source.retrieved_at/data_as_of` 与官方新日期一致；`git diff --stat` 仅预期文件；README/About/CHANGELOG/coverage 口径同步（按 AGENTS §4/§5）。
