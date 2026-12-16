# DATA-3 写库窗口 Phase 1：刷新 10 个源（2026-12-17，backend）

- 任务：**task-6**，工位 backend，唯一 DB 写窗口（Lead 2026-12-17 02:56 北京开放）。
- 时间：2026-12-17 02:56–03:25 北京（机器本地 2026-12-16 10:56–11:25 PST）。
- 范围：按 Lead 指定顺序 **MY → JP → EU → TW → NO → LV → FR → HK → GB → US**，10 个源全部完成、全部 `ok`。
- **未做**：`run_all.py`、`classify_entity_type.py`、build、`site/dist`、R2、commit、trilingual；未碰 CZ/KR/AU-PBS/CN/ES/MX/CA/SG/NL/ARTG。
- 报告：本文件（唯一报告）；临时/证据在 `.tmp/refresh-20261217/`。

## 0. 结论先行

1. **10/10 源刷新完成**：product **731,078 → 735,151（+4,073）**；product_name **942,585 → 949,134（+6,549）**；product_component **922,345 → 930,414（+8,069）**；name_key **369,829 → 373,480（+3,651）**；name_variant 416,162→421,880（+5,718）；variant 18,163→18,198（+35）；substance 16,550→16,594（+44）。所有源无一掉量（最小 +17 EU，最大 +2,522 US）。
2. **校验全绿**：`PRAGMA quick_check = ok`；`PRAGMA foreign_key_check` **0 行**；`db/check_data.py` exit **0**；`lib/markets.py --check` OK；`deploy/ci_checks.py --fast` **PASS 10 / FAIL 0 / SKIP 5**（72.9s）；`unittest etl` **105 OK**、`unittest lib` **75 OK**、`tests.test_markets_registry` **61 OK**。`name_key.script` 仍 4 类（latin 228,360 / hangul 106,378 / han 37,552 / kana 1,190，无空值）。
3. **新备份已就位**：`data/backups/pre-refresh-20261217-1056.db`，823,312,384 B，sha256 `9B0E829E78B6D940B8C2F0C5B111B0035AA9EE0931CE61DEE1817D9D1C893783` = 写前 `data/drugs.db`（逐字节相等）；`quick_check ok`。命名避开 `drugs-*.db`。**未跑 run_all**，备份目录 57 个文件。
4. **两处必须说明的偏离/修补**：
   - **JP 的 `--apply` 原逻辑只支持空 JP**（`if have: 幂等退出`，实测第一次 apply 输出「JP 已有 12,442 条产品，幂等退出（未写库）」，**未写库**）；历史 rollback 清单**不可用**（其 `substances_added` 的 96 个成分现被 KR 2,176 组件及 LV/MY/NO/CZ 引用，回滚会连带删共享成分）。→ 在 `etl/markets/jp.py` 增 **`--replace-existing`**（只删 `country='JP'` 的 product/product_name/product_component/corroboration；保留共享 substance/variant/name_key），先副本演练（`.tmp/refresh-20261217/jp_rehearsal.db`）再真库 apply，成功。详见 §3.2。
   - **TW / HK 的入库器不更新已有 `source` 行的日期**：apply 后 `tfda_tw`/`hk_dh` 的 `retrieved_at,data_as_of` 仍是旧值（TW 10-28/10-22、HK 10-29/10-23）；核对时发现，已补 SQL 更新为 TW 2026-12-17/2026-12-16、HK 2026-12-17/2026-12-11，并修补 `ingest_hk_druglist.py::_ensure_source`（下次重跑自动更新）。TW 脚本未改（只修了本次数据行）。
5. **US 有 1,622 条旧快照残留**：`ingest_openfda_ndc.py` 只 upsert 不删旧，US 112,701 = 新快照 111,079 + 旧快照 1,622（这些行 `retrieved_at=2026-10-25`，未被新快照覆盖）。这是脚本既有口径（不删），不是异常失败；**是否清理旧残留需 Lead 定**（本轮未删）。
6. **对外口径数字（README/About/CHANGELOG/coverage）还没同步**：本轮只写报告，未改任何公开计数；`data/idx/detail-*.json`（停在 11-10）、`data/entity_type.csv` 等派生未动。下一步需 Lead/release 按新库同步口径并在 build 前重生成派生。

---

## 1. 第 0–1 步：检查、before 快照、新备份

- 开工时进程：只见 `.tmp/data3_followup_ca.py`（另一工位 task-5 的只读联网探针；不写 DB，读其 docstring 确认）；无其它 python/rclone、无 build/sync/run_all 在跑。窗口内 DB 唯一写者是 backend。
- before（`.tmp/refresh-20261217/before.json`，只读连接）：
  - totals：product 731,078 · product_name 942,585 · product_component 922,345 · name_key 369,829 · name_variant 416,162 · variant 18,163 · substance 16,550；`quick_check ok`、fk 0。
  - script：latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184。
  - `db/check_data.py` exit 0（`.tmp/refresh-20261217/before-check_data.txt`）；`deploy/ci_checks.py --fast`：PASS 10 / FAIL 0 / SKIP 5（`.tmp/refresh-20261217/before-ci-fast.txt`）。
- 备份（先 `New-Item .tmp/refresh-20261217`，再 Copy-Item）：
  - `data/backups/pre-refresh-20261217-1056.db` · 823,312,384 B · sha256 `9B0E829E78B6D940B8C2F0C5B111B0035AA9EE0931CE61DEE1817D9D1C893783` · `quick_check ok`；与写前 `data/drugs.db` sha256 相同。
  - 没有使用 `drugs-20261129-prev129.db`（缺 v1.2.9 script 回填）。
- 写窗口结束 `data/drugs.db`：**831,275,008 B**（+7.96 MB）、mtime 2026-12-16 11:11:45（本地）、sha256 `7D4C58F8ED3BC5E258E8E907773D6301ED37E88C6434FFA3239A463500291905`。D 盘 free 199.47 GB → 196.89 GB（183.4 GiB），仍充足。

## 2. 结果总表（before → after）

### 2.1 各源产品数（按 `country, source_id` 现查，前后快照对比）

| # | 源（市场） | before | after | Δ | `source.data_as_of` 旧→新 | `source.retrieved_at` 旧→新 |
|---|---|---:|---:|---:|---|---|
| 1 | `my_npra_products` (MY) | 29,956 | **30,006** | +50 | 2026-11-18 → **2026-12-15** | 2026-11-20 → **2026-12-17** |
| 2 | `jp_yakka` (JP) | 12,442 | **12,590** | +148 | 2026-11-01 → **2026-12-15** | 2026-11-01 → **2026-12-15** |
| 3 | `eu_union_register` (EU) | 2,095 | **2,112** | +17 | 2026-11-03 → **2026-12-14** | 2026-11-10 → **2026-12-16** |
| 3b | `ema_medicines` (EU 补充源，0 产品) | 0 | 0 | 0 | 2026-11-06 → **2026-12-16** | 2026-11-10 → **2026-12-16** |
| 4 | `tfda_tw` (TW) | 16,457 | **17,179** | +722 | 2026-10-22 → **2026-12-16** | 2026-10-28 → **2026-12-17** |
| 5 | `dmp_fest` (NO) | 8,985 | **9,010** | +25 | 2026-11-10 → **2026-12-08** | 2026-11-21 → **2026-12-16** |
| 6 | `zva_lv_register` (LV) | 18,766 | **18,865** | +99 | 2026-11-11 → **2026-12-16** | 2026-11-11 → **2026-12-16** |
| 7 | `bdpm_fr` (FR) | 15,799 | **15,884** | +85 | 2026-11-03 → **2026-11-30** | 2026-11-12 → **2026-12-16** |
| 8 | `hk_dh` (HK) | 13,935 | **14,056** | +121 | 2026-10-23 → **2026-12-11** | 2026-10-29 → **2026-12-17** |
| 9 | `dmd` (GB) | 61,048 | **61,332** | +284 | 2026-10-19 → **2026-12-14** | 2026-10-25 → **2026-12-16** |
| 10 | `openfda_ndc` (US) | 110,179 | **112,701** | +2,522* | 2026-10-23 → **2026-12-16** | 2026-10-25 → **2026-12-16** |
|  | **10 源合计 / 全库** | 731,078 | **735,151** | **+4,073** | | |

\* US：新快照写入 111,079 行；另 1,622 行为旧快照留存（`retrieved_at=2026-10-25`）见 §3.10。其余源的市场计数不变：CN 145,051、KR 97,356、CZ 68,581、AU 44,794、CA 43,847、ES 25,395、MX 10,878、SG 5,511、GB 另有 `manual_seed` 3、CN/GB `manual_seed` 等非目标源全部未动（`diff_snap.py` 核对：除上表 11 个 source 外无任何 source 行变化）。

### 2.2 全库表计数与 script（before → after）

| 表 | before | after | Δ |
|---|---:|---:|---:|
| product | 731,078 | 735,151 | +4,073 |
| product_name | 942,585 | 949,134 | +6,549 |
| product_component | 922,345 | 930,414 | +8,069 |
| name_key | 369,829 | 373,480 | +3,651 |
| name_variant | 416,162 | 421,880 | +5,718 |
| variant | 18,163 | 18,198 | +35（GB +5、US +30，新成分/变体） |
| substance | 16,550 | 16,594 | +44（GB +16、US +28） |

- `name_key.script`：before `latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184` → after `latin 228,360 / hangul 106,378 / han 37,552 / kana 1,190`。4 类齐全、无 NULL；hangul 持平，kana +6（JP 新 key），han +893。
- `variant.strength_basis='salt'` 仍 **38**（Q3 未回退）；未动 `entity_type.csv`、`variant.base_fraction`。

## 3. 逐源执行记录（命令、观察、异常）

> 全部在仓库根用 `$py`（指定 python 3.12）执行，`$env:PYTHONIOENCODING='utf-8'`。原始输出在 `.tmp/refresh-20261217/<src>-*.txt`；新 manifest 统一 `data/raw/refresh-20261217/*_manifest.json`，**没有覆盖任何 tracked 旧 manifest**。

### 3.1 MY —— `etl/markets/my.py`
- 改代码：`RETRIEVED_AT 2026-11-20→2026-12-17`、`DATA_AS_OF 2026-11-18→2026-12-15`；`data_as_of_note` 改为「Last updated 2026-12-16 03:00；数据截止 2026-12-15」；新快照名 `data/sources/my_npra_products_20261217.csv.gz` / `..._cancelled_20261217.csv.gz` / `my_npra_products_20261217.license.md`（旧 20261120 三件不动，未覆盖）。
- fetch：`& $py etl/markets/my.py --fetch --force` → exit 0；products 10,688,711 B sha256 `b03940989c7d0376…`（LM Tue, 15 Dec 2026 19:00:40 GMT）、cancelled 224,483 B `0901cd8cd32fa592…`；approved_rows **28,378**（旧 28,333）、cancelled_rows **1,628**（旧 1,623）；`fetch_meta.fetched_at 2026-12-16T18:57:15Z`。新 gz 2,830,968 B / 51,346 B 写入 `data/sources/`（新文件，git 显示 ?? 3 个新文件）。
- dry-run：`--dry-run` exit 0 → 预计 30,006 产品、name_key 27,282；成分映射 44.4%、规格覆盖 25.0%。
- apply：`--apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/my_manifest.json` exit 0：product 731,078→**731,128**（+50），MY 29,956→**30,006**，product_name +50，name_key +195，name_variant +223，写入组件 20,483，耗时 15.3s。
- 核对：`ingest_run my_npra_products-2026-12-17` rows_in/kept **30,006** status **ok**；source 2026-12-17 / 2026-12-15（note 已新）。

### 3.2 JP —— `etl/markets/jp.py`（含 **`--replace-existing` 新分支**）
- 改代码：`RAW` → `data/raw/jp_yakka_20261215`；`LIST_DATE 2026-11-01→2026-12-15`；`FILES` → `tp20261215-01_01.xlsx`（内用）/ `tp20261215-01_02.xlsx`（注射）/ `tp20261204-01_03.xlsx`（外用）/ `tp20260401-01_04.xlsx`（歯科，未变）；`--self-check` 的品目数/行数基线 12,442→**12,590**。新增 `--replace-existing`：已有 JP 时，仅删 `country='JP'` 的 corroboration / product_component / product_name / product；不删共享 substance、variant、name_key；已有 source 行时 `UPDATE source SET retrieved_at=?, data_as_of=?`（=LIST_DATE）；manifest 的 `new_name_key_ids` 改为只记本次真正新增的 key（旧代码会记全部 key）。默认行为不变（无 flag 时仍有 JP 就幂等退出）。
- fetch：`& $py etl/markets/jp.py --fetch --force` exit 0（3.4s）：naisho 738,027 B/7,176 行 · chusha 392,053 B/3,518 · gaiyo 216,743 B/1,868 · shika 24,492 B/28 → **12,590 品目**；列表页日期标记「令和８年12月15日」；许可证据写入新 raw 的 license/。
- `--self-check`：初次因硬编码旧基线 12,442 出现 2 个 FAIL（实际 12,590），更新 jp.py 自检基线后 **exit 0 / 0 项失败**。
- `--prepare-copy` exit 0 → `.tmp/jp-ingest/drugs_jp_copy.db`；`--dry-run` exit 0（86.21s）：12,590 品目、component 10,465、预计 name_key 新建 92、substance 新增 0；active 11,855 / 経過措置 735。
- **首次真库 apply 的危险发现**：先跑 `--apply --confirm-real-db ... --manifest data/raw/refresh-20261217/jp_manifest.json` 返回 exit 0 但输出「JP 已有 12,442 条产品，幂等退出（未写库）」→ **无副作用、未写入任何行**（检查 DB 仍 12,442）。历史 rollback 清单 `data/sources/jp_ingest_manifest_20261115.json` 经只读核查：`substances_added` 96 个成分目前被 KR 2,176 组件、LV 21、MY 19、NO 15、CZ 7 组件引用，2 个 name_key 与非 JP 共享 → **不能拿它回滚/清空重来**。→ 改走新 `--replace-existing`。
- 副本演练：`Copy-Item data/drugs.db .tmp/refresh-20261217/jp_rehearsal.db` → `--apply --replace-existing --db .tmp/refresh-20261217/jp_rehearsal.db --manifest .tmp/refresh-20261217/jp_manifest_rehearsal.json` exit 0：「先删旧 JP product 12,442 / component 10,403 / product_name 12,442 / corroboration 0；已写入 product 12,590 · component 10,465 · substance 0 · name_key 92 · name_variant 103」；副本 `quick ok`、fk 0、product 731,276、script 4 类；其它市场计数不变。
- 真库 apply：`& $py etl/markets/jp.py --apply --replace-existing --confirm-real-db --db data/drugs.db --manifest data/raw/refresh-20261217/jp_manifest.json` exit 0，输出与副本逐项相同；真库 totals：product 731,276 / product_name 942,783 / product_component 923,240 / name_key 370,116 / name_variant 416,486，fk 0、quick ok。JP **12,442→12,590**；source `2026-12-15 / 2026-12-15`。**JP 脚本没有 ingest_run 写入（历史上也没有 jp_yakka 的 ingest_run 行，现查 0）**，以 manifest + 计数为证。
- manifest：`data/raw/refresh-20261217/jp_manifest.json`（`replaced` 旧计数、`new_name_key_ids` 92、committed=true）。

### 3.3 EU —— `etl/ingest_eu.py`（Union Register + EMA）
- 下载新快照（Python urllib，存 `data/raw/refresh-20261217/eu/`，写 `fetch_meta.json`）：
  - `ods_products.json`：16,893,274 B（HTTP 200，LM **Mon, 14 Dec 2026 07:51:51 GMT**，ETag `"101c55a-66293508de172"`，sha256 `9ae808904e2cfdb8…`）。
  - `ema_medicines.json`：6,858,897 B（LM Wed, 16 Dec 2026 17:00:08 GMT，sha256 `9cfa42328e38cdda…`；`meta.timestamp=2026-12-16T18:02:11Z`，`meta.total_records=2,778`）。
- 改代码：`RAW` 默认 → `data/raw/refresh-20261217/eu`（并显式 `--ur/--ema`）；`SOURCES[eu_union_register].data_as_of 2026-11-03→2026-12-14` + note 写「Last-Modified（2026-12-14 07:51:51 UTC）」；`SOURCES[ema_medicines].data_as_of 2026-11-06→2026-12-16` + note 写「meta.timestamp = 2026-12-16T18:02:11Z」。
- dry-run：`& $py etl/ingest_eu.py --dry-run --ur data/raw/refresh-20261217/eu/ods_products.json --ema data/raw/refresh-20261217/eu/ema_medicines.json --db data/drugs.db` exit 0（1.26s）→ 将写产品 **2,112**、成分 2,195、name_key 新 14、name_variant 新 15；状态 active 1,558 / withdrawn 411 / unknown 143；product_id 冲突 2,095（本次会替换旧 EU）。
- apply：`... --apply --allow-real --db data/drugs.db --ur … --ema … --manifest data/raw/refresh-20261217/eu_manifest.json` exit 0（1.45s）：删旧 EU 行 2,095 → 写 product 2,112、corroboration 2,091、name_key 14、name_variant 15、product_name 2,112、product_component 2,195、ingest_run 1。
- 核对：`ingest_run eu_union_register-2026-12-16` 2,112/2,112 ok；`eu_union_register` 2026-12-16 / **2026-12-14**（note 新）；`ema_medicines` 2026-12-16 / **2026-12-16**（note 新）。EU 2,095→**2,112**（+17）。

### 3.4 TW —— `etl/fetch_tw_tfda.py` + `etl/ingest_tw_tfda.py`
- fetch：`& $py etl/fetch_tw_tfda.py --force` exit 0 → 元数据 `modifiedDate=2026-12-16 08:58:52`，`data_as_of=2026-12-16`；ZIP 10.1 MB（16.3s，sha256 `a56c243a74300473…`）→ 解压 `data/raw/tw/tfda_36.csv` 44.6 MB、**72,178 行 × 28 列**（UTF-8-SIG）。
- dry-run：`& $py etl/ingest_tw_tfda.py --limit 0` exit 0 → 扫描 72,178；产品类候选 21,303；输出 17,885 张证；拒绝 inactive_cancelled 35,599 / otc_draft 324 / non_product_kind 13,481 / inactive_expired 1,119 / no_ingredient 71 / tcm_herb_draft 281；成分 token 覆盖 36,642/38,945 = **94.1%**（别名表 1,470）；**未匹配 distinct 573**、suggested 16、多成分 5,043 行。未匹配清单：`.tmp/tw-ingest/full_dryrun-unmatched.csv`（原样登记，**本轮未新建 substance/未改别名表**，遗留见 §5）。
- apply：`& $py etl/ingest_tw_tfda.py --write-db --apply --allow-real --db data/drugs.db --limit 0 --manifest data/raw/refresh-20261217/tw_manifest.json` exit 0（7.44s）：products **17,179**、components 31,288、components_no_variant 8、variant_fallback 459、products_dropped_no_component 706、product_id_conflicts 0、strength_rows_written 8,209、created_name_keys 1,504、removed_old_products 16,457；ingest_run `tfda_tw-2026-12-16` rows_in 72,178 / kept 17,885 / rejected 54,293 **ok**。
- **异常修复**：apply 后 `source.tfda_tw` 仍是旧 `retrieved_at=2026-10-28, data_as_of=2026-10-22`（脚本 `_ensure_source` 只在缺行时 INSERT，不更新已有行）。核对时发现，**未继续**；随后单事务 `UPDATE source SET retrieved_at='2026-12-17', data_as_of='2026-12-16', data_as_of_note='2026-12-16 元数据 modifiedDate=2026-12-16 08:58:52；weekly（每 7 日與藥證業務管理系統同步）' WHERE source_id='tfda_tw'`（rowcount 1；`.tmp/refresh-20261217/tw_source_fix.py`），复查值正确、quick_check ok。
- 注：dry-run 自动重写了 tracked 的 `data/tw_ingest_dryrun.csv`（19,062 行变更）——为保持 git diff 干净，已 `git checkout -- data/tw_ingest_dryrun.csv` 还原（不影响 DB；它只是 dry-run 预览 CSV）。TW 16,457→**17,179**（+722）。

### 3.5 NO —— `etl/ingest_no.py`
- 先把旧 ZIP 备份到 `.tmp/refresh-20261217/no-fest251-old.zip`；`& $py etl/ingest_no.py --fetch --force` exit 0：下载 **14,569,206 B** sha256 `f728970aed09a479…`（1.05s），替换 `data/raw/no/fest251.zip`。
- dry-run `& $py etl/ingest_no.py --dry-run` exit 0（9.3s）：NO 现有 8,985 → 计划 **9,010 品牌 / 10,877 包装 → 12,506 成分行**；待新建成分 0；active 8,811 / discontinued 160 / withdrawn 39；有规格 8,730；缺成分 36。
- apply：`& $py etl/ingest_no.py --apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/no_manifest.json` exit 0（16.2s）：删旧 NO 行 8,985 → product 732,040（NO **9,010**，+25）、product_component 926,027、product_name 944,305、name_key 371,659、name_variant 418,144；substance 16,550 / variant 18,163 不变；ingest_run `dmp_fest-2026-12-16` 9,010/9,010 ok；source `2026-12-16` / **2026-12-08**（XML HentetDato 自动读，未写旧日期）。
- 测试基线：`etl/test_ingest_no.py::SnapshotCounts` 硬编码 2026-11-10 快照值，全量 etl unittest 出现 1 个 FAIL（品牌 9,010≠8,985）；更新为 2026-12-08 快照实际值（brands 9,010 / packages 10,877 / vms 7,635 / virk 8,672 / hentet 2026-12-08），复跑 **105 OK**。这是快照基线更新，非逻辑缺陷。

### 3.6 LV —— `etl/markets/lv.py`
- 改代码：`RAW` → `data/raw/lv_zalu_20261216`；`RETRIEVED_AT`/`DATA_AS_OF` 2026-11-11 → **2026-12-16**；`data_as_of_note` 改为「导出文件 Last-Modified 2026-12-16（ZIP 06:40 UTC / status 18:31 UTC）；快照抓取 2026-12-16」。
- fetch：`& $py etl/markets/lv.py --fetch` exit 0 → 新 raw：`HumanProducts.xml.zip` 3,061,184 B sha256 `1ec3ea0e49acb07b…`（LM Wed, 16 Dec 2026 06:40:07 GMT）；`zr-prd-status.csv` 1,431,827 B sha256 `734da1b134042389…`（LM 18:31:13 GMT）；license/、fetch_meta.json。
- dry-run：`& $py etl/markets/lv.py --dry-run` exit 0（12.5s）：**41,008 包装 → 18,865 注册号**（旧 18,766）；active 4,546 / unknown 35,369 / withdrawn 289 / discontinued 804；成分映射 92.8%、规格解析 94.9%、ATC 100%。
- apply：`& $py etl/markets/lv.py --apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/lv_manifest.json` exit 0（15.9s）：删旧 LV 18,766 → LV **18,865**（+99），product 732,139、component 926,139、product_name 944,446、name_key 371,708、name_variant 418,241；ingest_run `zva_lv_register-2026-12-16` rows_in 41,008 / kept 18,865 / rejected 22,143 ok；source 2026-12-16 / 2026-12-16。

### 3.7 FR —— `etl/markets/fr.py`
- 改代码：`RAW` → `data/raw/fr_bdpm_20261217`；`SOURCE_META.data_as_of 2026-11-03→2026-11-30`；note 改为「BDPM 下载页 Dernière mise à jour le 30/11/2026（fetch_meta.page_last_update；文件条目另标 16/12/2026）」。**以页面 Dernière mise à jour=30/11/2026 为准**（fetch_meta.page_last_update 同值；文件条目日期 16/12 记在 note）。
- fetch：`& $py etl/markets/fr.py --fetch --force` exit 0（34.7s）：CIS_bdpm 3,174,121 B/15,884 行、CIS_COMPO 2,724,516 B/32,379、CIS_CIP 4,160,084 B/20,950、CIS_GENER 1,218,695 B/10,702；列数异常行全 0；fetched_at 2026-12-16T19:06:43Z。
- dry-run：`& $py etl/markets/fr.py --dry-run` exit 0（6.59s）：预计产品 **15,884**、component 20,245、name_key 新 468、name_variant 新 725、substance 新 0；状态 active 13,631 / discontinued 1,250 / withdrawn 999 / unknown 4。
- apply：`& $py etl/markets/fr.py --apply --allow-real --db data/drugs.db --manifest data/raw/refresh-20261217/fr_manifest.json` exit 0（10.33s）：删旧 FR 15,799 → FR **15,884**（+85），product 732,224、component 926,379、product_name 944,531、name_key 372,176、name_variant 418,966；ingest_run `bdpm_fr-2026-12-16` 15,884/15,884 ok；source 2026-12-16 / **2026-11-30**。

### 3.8 HK —— `etl/ingest_hk_druglist.py`
- 旧 XML 备份到 `.tmp/refresh-20261217/hk_rpp_resource-old.xml`；下载 `https://www.drugoffice.gov.hk/eps/psi/DrugList.xml` → `data/raw/hk_mo/hk_rpp_resource.xml`：**5,196,102 B**（原 4,297,930）、sha256 `b95e8ac7c1a80647…`、HTTP LM Sun, 13 Dec 2026 17:10:07 GMT、`<lastUpdate>2026-12-11</lastUpdate>` ✓（55.1s）。
- dry-run（默认）：14,278 条 → 输出 **14,056 products**（旧 13,935）；丢弃 no_matched_component 222；成分 token 22,783/23,833=95.6%；未匹配 distinct 196；复方 3,633；无规格/剂型/状态 14,056（源无此字段）。
- apply：`& $py etl/ingest_hk_druglist.py --apply --db data/drugs.db --allow-real --manifest data/raw/refresh-20261217/hk_manifest.json` exit 0（4.03s）：products **14,056**、components 22,783、removed_old_products 13,935、created_name_keys 106、created_name_variants 158；ingest_run `hk_dh-2026-12-16` 14,278/14,056/222 ok。
- **异常修复**：apply 后 source 行仍是旧 2026-10-29/2026-10-23（见 §0#4）；已改 `_ensure_source`（已有 source 行时更新 retrieved_at/data_as_of/data_as_of_note），并单事务把当前行更新为 retrieved_at `2026-12-17`、data_as_of `2026-12-11`、note「as when necessary（官方 XML lastUpdate=2026-12-11）」。HK 13,935→**14,056**（+121）。

### 3.9 GB —— `etl/trud_fetch.py` → `etl/ingest_dmd.py` → `etl/fix_dmd_salts.py`
- fetch：`& $py etl/trud_fetch.py --item 24 --item 25` exit 0：两项均 **Release 12.1.0**；下载 `nhsbsa_dmd_12.1.0_20261214000001.zip` 16,939,932 B、`nhsbsa_dmdbonus_12.1.0_20261214000001.zip` 892,850 B；sha256 校验通过。
- **缓存坑处置**：把旧 `data/raw/dmd/extracted/`（10.2.0 的 15 个 XML）移到 `.tmp/refresh-20261217/dmd-extracted-10.2.0/`（可回退）；再 `& $py etl/ingest_dmd.py` exit 0，日志首行 **`release: nhsbsa_dmd_12.1.0_20261214000001.zip`**，新解压 `f_amp2_3101226.xml` 等；counts `{'amp': 167958, 'kept': 61332, 'skip': 0, 'branded': 24702, 'skip_device': 106626}`。GB：dmd 61,048→**61,332**（+284），+ manual_seed 3 = GB 市场 **61,335**（+284）；dmd 产品全部 `retrieved_at=2026-12-16`、全 active（无旧日期残留）。
- 盐型修补：`& $py etl/fix_dmd_salts.py --apply --confirm-real-db` exit 0 → **「apply 完成：新建 variant 0，改挂组件 10596」**；撤销清单 `.tmp/dmd-salt/undo_20261216T191001Z.json`（脚本自带）。`variant` 总数 18,163→18,168（ingest_dmd 自身新变体 +5），substance +16。
- 日期：ingest_dmd 后 `source.dmd.retrieved_at=2026-12-16`、`data_as_of` 为空（脚本 INSERT OR REPLACE source 的既有行为）；随后 `db/source_dates.py` 按最新 zip 名回填 **data_as_of=2026-12-14** ✓。ingest_run `dmd-2026-12-16` rows_in 167,958 / kept 61,332 / rejected 0 ok。
- 注：`fix_dmd_salts` 使用默认 undo 目录 `.tmp/dmd-salt/`（可回滚本次改挂）；ingest_dmd 无事务回滚清单，回滚靠整库备份。

### 3.10 US —— `etl/ingest_openfda_ndc.py`
- **先移走旧缓存**：`data/raw/openfda/` → `.tmp/refresh-20261217/openfda-old-20261023/`（含旧 download.json 593,767 B / ndc-01.json 243,585,205 B / ndc-01.zip 27,834,424 B）。
- `& $py etl/ingest_openfda_ndc.py` exit 0（无 `--limit`；无 `--db`，只能真库）：自动重下 `data/raw/openfda/download.json` **603,044 B**、`ndc-01.json` **247,774,028 B**（API 为 1 个 NDC 分区 zip，脚本解压）；日志 `partitions: 1 ~27 MB`、`[1/1] 138945 records ndc-01.json`；counts `{'in': 138945, 'kept': 111079, 'skip_type': 24263, 'skip_dup': 1135, 'skip_extract': 2468}`。新 `download.json` meta.last_updated 见 source_dates 读回 2026-12-16 ✓。
- 核对：US 110,179→**112,701**（+2,522）；其中新快照行 **111,079**（全 active，`retrieved_at=2026-12-16`）+ **旧快照残留 1,622**（`retrieved_at=2026-10-25`，脚本只 upsert 不删，见 §0#5）；ingest_run `openfda_ndc-2026-12-16` rows_in 138,945 / kept 111,079 / rejected 25,398 ok。`variant` +30、`substance` +28。`source.openfda_ndc` 经 `INSERT OR REPLACE` 后 dates 清空，再经 `db/source_dates.py` 回填 **retrieved_at 2026-12-16 / data_as_of 2026-12-16** ✓（读 `ndc-01.json` 头部 last_updated）。
- 未对 US 做任何手工删除/清理旧残留。

## 4. 收尾校验（写后）

| 检查 | 命令 | 结果 |
|---|---|---|
| 完整性 | `PRAGMA quick_check` | `ok` |
| 外键 | `PRAGMA foreign_key_check` | **0 行** |
| 数据体检 | `& $py db/check_data.py` | **exit 0**（输出 `.tmp/refresh-20261217/after-check_data.txt`） |
| 市场注册表 | `& $py lib/markets.py --check` | **OK: 注册表校验通过** |
| 快速 CI | `& $py deploy/ci_checks.py --fast` | **PASS 10 / FAIL 0 / SKIP 5**（72.9s；`.tmp/refresh-20261217/after-ci-fast.txt`） |
| etl 单测 | `& $py -m unittest discover -s etl -t etl` | **105 OK**（39.9s；更新 NO 快照基线并重跑后） |
| lib 单测 | `& $py -m unittest discover -s lib -t lib` | **75 OK**（15.3s） |
| 注册表单测 | `& $py -m unittest tests.test_markets_registry` | **61 OK**（0.9s） |
| source 日期 | `& $py db/source_dates.py --db data/drugs.db` | exit 0；dmd→2026-12-14、openfda_ndc→2026-12-16；其它 source 行与 before 相同 |
| 前后快照 diff | `.tmp/refresh-20261217/{before,after}.json` + `diff_snap.py` | 仅 10 源（+ema 行）变化，其它 0 变化（见 §2） |

- `db/source_dates.py` 在 US 之后运行一次；之后没有再改 DB 内容（只改了测试文件、还原了 TW 预览 CSV）。`check_data.py`/`ci --fast` 均在最终 DB 状态下跑过。
- 备份文件仍 `sha256 9B0E…` 原样；D 盘 free 196,892,635,136 B（183.4 GiB）。

## 5. 改动文件清单（供 Lead 验收/后续提交；**未 commit**）

**etl 实现/测试（7 个 tracked 文件，`git diff --stat -- etl`：+74/−41）**
- `etl/markets/my.py`：新抓取日/数据日/新快照名/license md 名/note。
- `etl/markets/jp.py`：新 RAW/LIST_DATE/4 个文件名；self-check 基线 12,590；**新增 `--replace-existing` 刷新分支、已有 source 行 dates 更新、manifest 新增 key 计数修正**。
- `etl/ingest_eu.py`：RAW 默认新目录；Union 2026-12-14 / EMA 2026-12-16 的 data_as_of 与 note。
- `etl/ingest_hk_druglist.py`：`_ensure_source` 已存在 source 时更新 retrieved_at/data_as_of/note。
- `etl/markets/lv.py`：新 RAW/日期/note。
- `etl/markets/fr.py`：新 RAW；data_as_of 2026-11-30 + note（页面实际更新日）。
- `etl/test_ingest_no.py`：NO 快照计数基线（2026-11-10 → 2026-12-08：9,010 / 10,877 / 7,635 / 8,672）。

**数据/快照/证据（未提交，按窗口写权限）**
- `data/drugs.db`（新 sha256 `7D4C58F8…291905`，831,275,008 B）。
- `data/backups/pre-refresh-20261217-1056.db`（新备份）。
- `data/sources/my_npra_products_20261217.csv.gz`、`…cancelled_20261217.csv.gz`、`my_npra_products_20261217.license.md`（MY 新快照，git ??；旧 20261120 三件未动）。
- `data/raw/refresh-20261217/eu/{ods_products.json,ema_medicines.json,fetch_meta.json}`；`data/raw/refresh-20261217/*_manifest.json` 8 个（my/eu/jp/no/tw/lv/fr/hk；GB 的盐型 undo 在 `.tmp/dmd-salt/undo_20261216T191001Z.json`，GB/US 无 apply manifest）。
- 新 raw：`data/raw/my/`（覆盖+fetch_meta）、`data/raw/jp_yakka_20261215/`、`data/raw/tw/`（tfda_36.csv/zip/meta 新）、`data/raw/no/fest251.zip`（旧在 .tmp）、`data/raw/lv_zalu_20261216/`、`data/raw/fr_bdpm_20261217/`、`data/raw/hk_mo/hk_rpp_resource.xml`（旧在 .tmp）、`data/raw/dmd/`（12.1.0 zip×2 + 新 extracted/；旧 zip 仍在、旧 extracted 在 .tmp）、`data/raw/openfda/`（新 download.json/ndc-01.json；旧整目录在 .tmp）。
- `.tmp/refresh-20261217/`：before/after.json、各步 stdout、JP 副本 `jp_rehearsal.db`、旧缓存备份。
- **已还原**：`data/tw_ingest_dryrun.csv`（dry-run 自动重写；`git checkout --` 还原，不属交付）。
- 其它 git 既有脏文件（`.dsh/preset-drug/cordis.patch.yml`、`docs/谷段需求队列.md`、`.dsh/dsh-preset-repair.ps1` 及别的工位 reports）非本工位改动。

## 6. 遗留 / 需要 Lead 决策

1. **US 1,622 条旧快照残留**（`retrieved_at=2026-10-25`，新快照不再覆盖）是否清理？清理会删 1,622 个旧 `product_id` 及其子行，可能影响旧 URL/碰撞；本轮按脚本口径保留未删。建议 Lead 定：保留（陈旧但可查）或另开小窗口安全删（先备份 + manifest）。
2. **TW 未匹配成分 token 573 个（distinct）/ suggested 16**（覆盖 94.1%）：未新建 substance、未改 `data/tw_ingredient_aliases.csv`；清单 `.tmp/tw-ingest/full_dryrun-unmatched.csv`。如要提升覆盖，走 `etl/build_tw_aliases.py` 流程另开任务。
3. **计数口径未同步**：README / About / CHANGELOG / coverage 的对外数字、`docs/交接-20261217.md`、需求队列等按 AGENTS 需在发布前更新为现库值（product 735,151 / product_name 949,134；18 市场口径含 EU 层变化）。本窗口未改公开文案/未 build/未跑 trilingual（按 Lead 指示）。
4. **派生数据未重生成**：`data/idx/detail-*.json`（停在 11-10，早于本次 10 源刷新）需在 build 前由 release/后续窗口跑 `etl/build_detail_buckets.py`；`data/entity_type.csv` 未动（不能跑 classify_entity_type）；`build_translation_tables.py` 未跑（I4 未决）。`site/dist` 仍是旧库内容，**未上线**。
5. **JP `--replace-existing` 是本次新增代码**（已用于真库；默认行为不变）；若 Lead 验收要求「不改实现」，则该改动需保留（否则下次 JP 无法刷新）；建议保留并纳入后续单测（本轮未新增测试文件，`etl` 105 例与自检全过）。
6. **JP 没有 ingest_run 行**（脚本从不写）；EU `corroboration` 2,091 条按脚本重写；GB `dmd` 的 `data_as_of_note` 为空（原也为空，源日期在 data_as_of=2026-12-14），均非异常。
7. **Phase 1 外未动**：CZ、KR、AU-PBS、CN、ES、MX、CA、SG、NL、ARTG 全部未刷新；等 Lead 确认是否开 Phase 2 后再做，本工位未自行继续。
