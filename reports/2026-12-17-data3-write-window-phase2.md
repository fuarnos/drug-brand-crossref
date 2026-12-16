# DATA-3 写库窗口 Phase 2：CA → CZ → KR（2026-12-17，backend）

- 任务：**task-7**（Lead 已授权 Phase 2）｜唯一 DB 写者：backend｜顺序：**CA → CZ → KR**，三源全部完成、全部 `ok`。
- 时间：2026-12-17 03:18–03:33 北京（机器本地 2026-12-16 11:17–11:32 PST）。Phase 1 报告未动。
- 未做：AU-PBS、CN、ES、MX、SG、NL、ARTG；**US 1,622 条旧残行按 Lead 指示保留**；未跑 `run_all.py` / `classify_entity_type.py` / trilingual；未 build、未碰 `site/dist`/R2、未 commit、未改公开文案。
- 证据/临时：`.tmp/refresh-20261217/`（`before2.json`、`after2.json`、`*-fetch/-dryrun/-apply.txt`、`consistency_audit_after_phase2.json`、`after2-*.txt`）。

## 0. 结论先行

1. **Phase 2 备份**：`data/backups/pre-phase2-20261217-1117.db`，831,275,008 B，sha256 `7D4C58F8ED3BC5E258E8E907773D6301ED37E88C6434FFA3239A463500291905` = Phase 1 后现库（逐字节一致），`quick_check ok`。**没有用 1056 备份**。
2. **三源全成**：CA `hc_dpd` **43,847 → 44,029（+182）**；CZ `sukl_dlp` **68,581 → 68,825（+244）**；KR `hira_kr_medprice` **97,356 → 97,968（+612）**。其它 15 个市场/source 行均未动（`diff_snap2.py`：除这三个 source 外 0 变化）。
3. **全库（Phase 1 后 → 最终）**：product **735,151 → 736,189（+1,038）**；product_name **949,134 → 950,207（+1,073）**；product_component 930,414 → 930,824（+410）；name_key 373,480 → 374,286（+806）；name_variant 421,880 → 422,725（+845）；variant 18,198 → 18,222（+24）；substance 16,594 → 16,606（+12）。
4. **校验全绿**：`PRAGMA quick_check=ok`、`foreign_key_check` 0 行；`db/check_data.py` exit 0；`lib/markets.py --check` OK；`deploy/ci_checks.py --fast` **PASS 10 / FAIL 0 / SKIP 5**（66.4s）；`unittest etl` **105 OK**、`lib` **75 OK**、`tests.test_markets_registry` **61 OK**；`db/source_dates.py` exit 0。
5. **`name_key.script` 4 类无 NULL**：latin 228,472 / hangul **107,071（+693）** / han 37,553（+1）/ kana 1,190；NULL=0；`db/consistency_audit_identity.py` **R7=0**（by_pair 0 / samples 0）。
6. **CZ 必核结果**：无组件产品 **1,267 / 68,825**（旧 1,424 / 68,581；有组件 67,558、组件行 91,474；重跑计划与现库一致）；**Q3 仍在**：`strength_basis='salt'=38`、`base_fraction<>1` 38；**Q2 三个 id 全部复现**（`acetic-acid-glacial` CZ 6 组件 / 非 CZ 82；`ethinylestradiol-micronized` CZ 20；`ferrous-sulfate-dried` CZ 4）——**只报告，未做身份合并**；`db/cz_substance_classify.py --check` exit 0：entity_type.csv 13,698 行，CZ 成分覆盖 **905 / 912**（**7 个新 CZ 成分无分类**），未跑 `classify_entity_type.py`、未改 CSV。
7. **测试基线随新快照更新**（非逻辑问题）：`etl/test_ingest_cz.py` 与 `etl/test_ingest_kr.py` 里写死的旧快照/旧库计数按 2026-12-17 实际值更新（详见 §4）；更新后 etl 105 例全过；`test_all_q6_filled_products_keep_components`（Q6 684 个产品）仍通过。
8. **最终 `data/drugs.db`**：831,275,008 B、mtime 2026-12-16 11:27:55（本地）、sha256 `9340F086BCEA3EC31F37A6CD1E9A807871AD167C4C30B5D3ADED0CE27906F960`。D 盘 free 195,909,586,944 B（182.5 GiB）。

## 1. 开工记录

- 写前 DB：sha256 `7D4C58F8…1905`、831,275,008 B、product **735,151**（= Phase 1 的 `after.json`）；`quick_check ok`、fk 0。
- `before2.json`（只读快照）：product 735,151 · product_name 949,134 · product_component 930,414 · name_key 373,480 · name_variant 421,880 · variant 18,198 · substance 16,594；script `latin 228,360 / hangul 106,378 / han 37,552 / kana 1,190`。
- 开窗时无其它 python/rclone 进程在跑；窗口内 DB 唯一写者为 backend。
- 备份：`Copy-Item data/drugs.db data/backups/pre-phase2-20261217-1117.db` → 两份 sha256 都是 `7D4C58F8…1905`，备份 `quick_check ok`；记录在 `.tmp/refresh-20261217/backup-phase2.txt`。

## 2. 结果总表（Phase 1 后 → Phase 2 后）

### 2.1 三个源

| 源（市场） | before | after | Δ | `retrieved_at` 旧→新 | `data_as_of` 旧→新 | ingest_run |
|---|---:|---:|---:|---|---|---|
| `hc_dpd` (CA) | 43,847 | **44,029** | +182 | 2026-10-26 → **2026-12-16** | 2026-10-23 → **2026-12-15** | `hc_dpd-2026-12-16` 58,566 / 44,114 / 14,452 **ok** |
| `sukl_dlp` (CZ) | 68,581 | **68,825** | +244 | 2026-11-11 → **2026-12-16** | 2026-11-01 → **2026-12-15** | `sukl_dlp-2026-12-16` 70,303 / 68,825 / 1,478 **ok** |
| `hira_kr_medprice` (KR) | 97,356 | **97,968** | +612 | 2026-11-22 → **2026-12-17** | 2026-08-31 → **2026-11-30**（成分 2026-11-05 不变） | `hira_kr_medprice-2026-12-17` 97,968 / 97,968 / 0 **ok** |
| **合计** | 735,151 | **736,189** | **+1,038** | | | |

### 2.2 全库表计数与 script（before2 → after2）

| 表 | before2 | after2 | Δ |
|---|---:|---:|---:|
| product | 735,151 | 736,189 | +1,038 |
| product_name | 949,134 | 950,207 | +1,073 |
| product_component | 930,414 | 930,824 | +410 |
| name_key | 373,480 | 374,286 | +806 |
| name_variant | 421,880 | 422,725 | +845 |
| variant | 18,198 | 18,222 | +24 |
| substance | 16,594 | 16,606 | +12（逐源净值：CA +4 → 16,598、CZ +7 → 16,605、KR +1 → 16,606；KR manifest `created_substances=48`，与净 +1 的差额原因本轮未核实） |

- script：`latin 228,360→228,472（+112）`、`hangul 106,378→107,071（+693）`、`han 37,552→37,553（+1）`、`kana 1,190→1,190（0）`；无 NULL。
- 逐源中间快照：CA 后 product 735,333 / product_name 949,316 / product_component 930,685 / name_key 373,557 / name_variant 421,967 / variant 18,214 / substance 16,598；CZ 后 product 735,577 / product_name 949,559 / product_component 931,178 / name_key 373,592 / name_variant 422,023 / substance 16,605 / variant 18,221；KR 后见 §2.2。

## 3. 逐源执行记录

### 3.1 CA `hc_dpd` —— 成功
- 备份旧 raw：`data/raw/ca/dpd` → `.tmp/refresh-20261217/ca_dpd-old-20261023/`（10 文件，74,424,153 B）。
- `& $py etl/fetch_ca_dpd.py --force` **exit 0**：9 端点全下（meta.retrieved_at `2026-12-16T11:22:08-08:00`）——drugproduct **58,566** 行（旧 58,379）、activeingredient 121,191、form 63,056、route 67,365、status 58,566、packaging 58,566、schedule 59,550、therapeuticclass 48,347、company 5,252；写 `data/raw/ca/dpd/*.json` + meta.json。新缓存 `drugproduct.json` 的 `last_update_date` 最大值 = **2026-12-15**（min 2025-03-22；2026-12 有 588 行）。
- `& $py etl/ingest_ca_dpd.py` **exit 0**（无条件删全 CA 后重插；无 `--db`/无 rollback，按 task 仅在真库跑）：counts `rows 58,566 · kept 44,114 · skip_no_ingredient 371 · skip_class 7,341 · skip_extract 1,169 · skip_homeopathic 5,571`；**CA 43,847 → 44,029（+182）**；fk 0、quick ok。
- source：ingest 后 `retrieved_at=2026-12-16`、`data_as_of=2026-12-16T11:22:08-08:00`（脚本写抓取时间、note=live）；随后 `db/source_dates.py` 按「所有产品 last_update_date 最大值」改为 **data_as_of=2026-12-15**（note 清空）。ingest_run 见 §2.1。
- 中间 totals：product 735,333（+182）；variant +16、substance +4；script latin +77。未做手工清理/其它改动。

### 3.2 CZ `sukl_dlp` —— 成功；Q2 复现已登记
- **页面核对**（`cz_probe.py`）：数据集页只列 1 个 ZIP `https://opendata.sukl.gov.cz/soubory/SOD20261215/DLP20261215.zip`（HEAD 200、9,784,755 B、LM Tue, 15 Dec 2026 14:14:31 GMT）与 1 个字典 `DLP_datove_rozhrani20260701.csv`（HEAD 200、13,356 B、LM 2026-08-25）；**字典仍是当前版，未换**。
- **改 `etl/markets/cz.py`**：`ZIP_URL→…/SOD20261215/DLP20261215.zip`；`RAW→data/raw/cz_sukl_20261215`；`ZIP_PATH→RAW/DLP20261215.zip`；`RETRIEVED_AT 2026-11-11→2026-12-16`（fetch_meta 抓取时间 2026-12-16T19:23Z）；`DATA_AS_OF 2026-11-01→2026-12-15`；`data_as_of_note` 改为「DLP 快照 DLP20261215 的 dlp_platnost.platnost_od=15.12.2026（platnost_do=31.12.2026）；抓取 2026-12-16」。`DICT_URL` 不变；旧 `cz_sukl_20261112/` 原样保留，旧 tracked manifest 未覆盖。
- **`--fetch` exit 0**：新 raw `data/raw/cz_sukl_20261215/`：DLP20261215.zip 9,784,755 B sha256 `04b118143a4b645d…`；DLP_datove_rozhrani20260701.csv 13,356 B sha256 `cd1f0d1893796b7a…`；license/ + fetch_meta.json。解包核对：30 个文件，`dlp_platnost.csv` 仅一行 **platnost_od=15.12.2026 / platnost_do=31.12.2026** → 以此定 DATA_AS_OF=2026-12-15。
- **`--dry-run` exit 0（6.4s）**：预计 products **68,825**、products_with_component 68,819、components 94,382、products_excluded_fsmp_pzlu 1,478、trade_names 6,445、name_keys_est 6,440、substances_new_est 136（估算）；成分命中 98.5%（Q15 NAME_MAP 821 行、non-substance 摘掉 86 行、miss 1,431）。
- **`--apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/cz_manifest.json` exit 0（36.5s）**：旧 CZ 行删 68,581 → 新 **68,825**（+244）；实际新成分 **7**；counts_after：product 735,577、product_component 931,178、product_name 949,559、name_key 373,592、name_variant 422,023、substance 16,605、variant 18,221。ingest_run `sukl_dlp-2026-12-16` rows_in 70,303 / kept 68,825 / rejected 1,478 ok；source `retrieved_at=2026-12-16`、`data_as_of=2026-12-15`（note 新）；manifest 新路径。
- **跑后必核（SQL 现查）**：
  - CZ **无组件 1,267** / 有组件 **67,558** / 组件行 **91,474**（旧：1,424 / 67,157 / 90,981；均与新快照一致，重跑计划同值）。
  - **Q2 三个 id 全部复现**（新 CZ 入库重造）：`acetic-acid-glacial`（1 variant；CZ 组件 **6**、非 CZ 82）、`ethinylestradiol-micronized`（1 variant；CZ 20、非 CZ 0）、`ferrous-sulfate-dried`（1 variant；CZ 4、非 CZ 0）；三个目标成分 `acetic-acid` / `ethinylestradiol` / `ferrous-sulfate` 也都在。**按 task 只报告，未自行做身份合并**（`q2_merge_substances.py --dry-run` 之前已知会因 2 个 from 已不存在而报错，本轮未跑）。
  - **Q3 未回退**：variant 18,221；`strength_basis='salt'` **38**；`base_fraction<>1` **38**；两者同时 38 → 未跑 q3 补丁。
  - **entity_type**：`& $py db/cz_substance_classify.py --check` exit 0 → entity_type.csv 总行 13,698（唯一 id 13,698）；库内 `sukl_dlp` 成分 **912**，覆盖 **905 / 912**（新增 7 个未分类）；CSV 中库内已无的 id 155（历史遗留，未变；Q17 口径 0）。**未跑 `etl/classify_entity_type.py`、未写 CSV**。
  - Q6 回归测试仍过（684 个 Q6 manifest 产品都有组件）。

### 3.3 KR `hira_kr_medprice` —— 成功
- **改 `etl/ingest_kr.py`**：`STD_NAME → hira_yakga_stdcode_20261130.csv`；`DATA_AS_OF → 2026-11-30`；`STD_DOWNLOAD → https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000007784724&fileDetailSn=1`；`RETRIEVED_AT 2026-11-22→2026-12-17`（北京抓取日，用于 run_id/retrieved_at）。`ING_NAME / ING_DATA_AS_OF=2026-11-05 / ING_DOWNLOAD=…FILE_000000007759104…` 均未动。
- **`--fetch --force` exit 0**：新标准码 `data/raw/kr/hira_yakga_stdcode_20261130.csv` **55,112,173 B / 312,086 行** sha256 `2bc6df4e657bdf8d…`（19.9s；旧 55,741,167 B/309,889 行）；成分文件重下后同旧：3,836,693 B / 60,750 行 sha256 `0df509cfc612dfd4…`（10.4s）。新文件落 `data/raw/kr/` 根；旧 `data/raw/kr/20261122/` 原样保留；fetch_meta 更新。
- **`--dry-run` exit 0（20.3s）**：items **97,968**（旧 97,356）、成分行 117,146、active 65,306 / unknown 32,662、有成分 50,198 / 无成分 47,770、待建 substance 48。
- **`--apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/kr_manifest.json` exit 0（65.9s）**：旧 KR 行删 97,356 → **97,968**（+612）；manifest `created_substances=48`（现查 substance 16,605→16,606 仅净 +1，差额原因未核实）；counts_after：product **736,189**、product_name 950,207、product_component 930,824、name_key 374,286、name_variant 422,725、substance 16,606、variant 18,222。ingest_run `hira_kr_medprice-2026-12-17` 97,968/97,968/0 ok；source `retrieved_at=2026-12-17`、`data_as_of=2026-11-30`、note「표준코드 2026-11-30（분기）/ 주성분 2026-11-05（연간）」；manifest 新路径。
- **跑后核对**：KR 97,968 ✓；script 4 类 `latin 228,472 / hangul 107,071 / han 37,553 / kana 1,190`、**NULL=0**（hangul 从 106,378 增至 107,071，未退化）✓；`& $py db/consistency_audit_identity.py --json .tmp/refresh-20261217/consistency_audit_after_phase2.json` exit 0 → **R7 name_key.script 与实际字符集不符 = 0**（by_pair 0、samples 0；JSON 已存）✓。
- Q2 复核（只报告）：KR 刷新后三个 id 的组件数与 CZ 写后相同（`acetic-acid-glacial` CZ 6 / 非 CZ 82；`ethinylestradiol-micronized` 20 / 0；`ferrous-sulfate-dried` 4 / 0），未新增扩散；Q3 仍 38/38。

## 4. 收尾校验与测试基线更新

| 检查 | 命令 | 结果 |
|---|---|---|
| source 日期 | `& $py db/source_dates.py --db data/drugs.db` | exit 0；hc_dpd → 2026-12-15、sukl_dlp 2026-12-15、hira_kr_medprice 2026-11-30；其它 source 行未变 |
| 前后快照 | `.tmp/refresh-20261217/{before2,after2}.json` + `diff_snap2.py` | 仅 CA/CZ/KR 三个 source 变化（见 §2）；quick ok、fk 0 |
| 完整性 | `PRAGMA quick_check` / `PRAGMA foreign_key_check` | `ok` / **0 行** |
| 数据体检 | `& $py db/check_data.py` | **exit 0**（`.tmp/refresh-20261217/after2-check_data.txt`） |
| 市场注册表 | `& $py lib/markets.py --check` | **OK: 注册表校验通过** |
| 快速 CI | `& $py deploy/ci_checks.py --fast` | **PASS 10 / FAIL 0 / SKIP 5**（66.4s；`.tmp/refresh-20261217/after2-ci-fast.txt`） |
| etl 单测 | `& $py -m unittest discover -s etl -t etl` | **105 OK**（更新基线后；`.tmp/refresh-20261217/after2-unittest-etl-2.txt`） |
| lib 单测 | `& $py -m unittest discover -s lib -t lib` | **75 OK** |
| 注册表单测 | `& $py -m unittest tests.test_markets_registry` | **61 OK** |
| R7 一致性 | `& $py db/consistency_audit_identity.py --json …` | exit 0；**R7=0** |

**测试基线更新（两条，均为快照计数，不是逻辑缺陷）**
- `etl/test_ingest_cz.py`：旧基线是 2026-11-22 的「重跑计划 1,268 / 现库 1,424」；DLP20261215 写后改用实际值——`CZ_NO_COMPONENT 1268→1267`、`CZ_WITH_COMPONENT 67313→67558`、`CZ_COMPONENTS 91184→91474`、`CZ_DB_NO_COMPONENT 1424→1267`、`CZ_DB_WITH_COMPONENT 67157→67558`、`CZ_DB_COMPONENTS 90981→91474`；`products_components_skipped 1265→1261`、`products_without_ingredient 3→6`；测试名 `..._at_1268`→`..._at_1267`。**Q6 684 产品保留测试仍通过**。
- `etl/test_ingest_kr.py::SnapshotCounts`：items 97,356→**97,968**、STD 行 309,889→**312,086**、with_code 50,595→**50,323**、missing 69→**133**、status (65,086, 32,270)→**(65,306, 32,662)**；ingredients 20,465 / ING 行 60,750 不变。
- 首次跑 etl 单测因此出现 4 个 FAIL（1 CZ + 3 KR），更新后 105 OK；`ci --fast` 复跑全绿。

## 5. 改动文件清单（供 Lead 验收；未 commit）

**Phase 2 新增改动（4 个 tracked 文件）**
- `etl/markets/cz.py`：ZIP_URL / RAW / ZIP_PATH / RETRIEVED_AT / DATA_AS_OF / data_as_of_note。
- `etl/ingest_kr.py`：STD_NAME / DATA_AS_OF / STD_DOWNLOAD / RETRIEVED_AT。
- `etl/test_ingest_cz.py`、`etl/test_ingest_kr.py`：快照/现库计数基线。
- （Phase 1 的 `etl/markets/{my,jp,lv,fr}.py`、`etl/ingest_eu.py`、`etl/ingest_hk_druglist.py`、`etl/test_ingest_no.py` 改动仍在、本轮未再改。）

**数据/证据**
- `data/drugs.db` → sha256 `9340F086BCEA3EC31F37A6CD1E9A807871AD167C4C30B5D3ADED0CE27906F960`，831,275,008 B。
- `data/backups/pre-phase2-20261217-1117.db`（新；= Phase 1 后现库；备份目录现 58 个文件）。
- `data/raw/ca/dpd/`（9 端点新缓存 + meta；旧在 `.tmp/refresh-20261217/ca_dpd-old-20261023/`）。
- `data/raw/cz_sukl_20261215/`（DLP20261215.zip + 字典 + license + fetch_meta；旧 raw 保留）。
- `data/raw/kr/hira_yakga_stdcode_20261130.csv`、`data/raw/kr/hira_yakga_ingredient_20261105.csv`、`data/raw/kr/fetch_meta.json`（旧 20261122 子目录保留）。
- `data/raw/refresh-20261217/{cz_manifest.json,kr_manifest.json}`（新 manifest；未覆盖 tracked 旧 manifest；CA 无 manifest，回滚靠 1117 整库备份）。
- `.tmp/refresh-20261217/`：before2/after2、diff_snap2.py、consistency_audit_after_phase2.json、各步日志、旧 raw 备份。
- 本报告 `reports/2026-12-17-data3-write-window-phase2.md`；**Phase 1 报告未改**。
- 其它 git 既有脏文件（`.dsh/...`、`docs/谷段需求队列.md`、别的工位 reports、Phase 1 的 `data/sources/my_npra_products_20261217.*`）非本工位本轮改动。

## 6. 遗留 / 需要 Lead 决策

1. **CZ Q2 三个合并已复现**：`acetic-acid-glacial`（CZ 6 / 非 CZ 82）、`ethinylestradiol-micronized`（CZ 20）、`ferrous-sulfate-dried`（CZ 4）。按 task 只报告、未做身份合并。是否按 2026-11-18 口径重新合并（re-point 组件到 `acetic-acid` / `ethinylestradiol` / `ferrous-sulfate` 并删重复成分）需 Lead 决定；`db/q2_merge_substances.py --dry-run` 现会因 2 个 from 已被合并过而退出，不能直接当检查器用；本轮**未改**这三个成分。
2. **entity_type 覆盖缺口**：CZ 刷新引入 7 个新成分，`data/entity_type.csv` 覆盖 905/912（总行 13,698）。未跑 `classify_entity_type.py`（会整表覆盖）；若要补，走 `db/cz_substance_classify.py --merge-into-entity-type` 并经 Lead 批准；当前不影响 `check_data`。
3. **KR 新成分 48 个**的 `inn_zh` / ATC 等派生未补（未跑 `apply_inn_zh` / `chembl_atc` / `normalize_*` 等条件性脚本）；Q3 与 `variant.base_fraction` 未变（38）。
4. **US 1,622 条旧残行**按 Lead 指示本轮保留未清；AU-PBS、CN、ES、MX、SG、NL、ARTG 仍未刷新（不在本轮范围）。
5. **对外口径与派生未同步**：README/About/CHANGELOG/coverage 与 `docs/交接-20261217.md` 未改；`data/idx/detail-*.json`（11-10 起未重生成）等派生数据待 release 在 build 前处理；未 build、未上线、未跑 trilingual。
6. 测试基线已写死为 2026-12-17 快照值（CZ 1,267 / 67,558 / 91,474；KR 97,968 等）；下次数据窗口再变需同步，否则 etl 单测会按预期报 FAIL。
