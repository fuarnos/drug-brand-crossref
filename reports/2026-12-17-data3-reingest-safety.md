# DATA-3 重跑安全审计（2026-12-17，backend，只读）

- 会话：谷段交付 · 工位 **backend**（task-2）｜只读审计：**未写 `data/drugs.db`、未 ingest、未 build、未碰 `site/dist` / R2、未 commit**；唯一落盘是本报告 + `.tmp/_audit_*.py/txt` 小临时文件。
- 审计时刻：北京时间 2026-12-17 02:48–02:55（机器本地 2026-12-16 10:48–10:55 PST）。
- 口径：DB 全部用 `sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)` 现查；脚本行为来自**源码/文档字符串**，未实际重跑任何入库器（耗时一律注明出处或标「未核实」）。

## 0. 结论先行

1. **不要跑 `run_all.py`**。它不只是「清单旧」：① `ingest_pbs.py` **无条件** `DELETE FROM product WHERE country='AU'`，会清掉 AU 的 `artg_export` 32,904 / `tga_cmi` 4,730 / `artg_detail` 1,559 / `artg_enrich` 144 / `manual_seed` 5，而 run_all **不重跑** `ingest_artg_medicines.py`（丢 32,904 条）；② MX 重灌后不补 `ingest_mx_ccby.py`；③ 不刷新 CZ/LV/JP/MY/KR/NO/FR/EU/CN；④ 最后直接跑生产 `site/build.py`（构建归 release）；⑤ **备份轮转会删掉 47 份 `drugs-*.db`（含最新 `drugs-20261129-prev129.db`、`drugs-20261118-pre-q3q2q6.db`，连它刚做的新备份也会被删）**——见 §2。
2. **磁盘上最新的备份不是现在的库**：`data/backups/drugs-20261129-prev129.db` 是 v1.2.9 写前库（sha256 `76145CCA…DAE96`），现库 sha256 `9B0E829E…3783`；两者行数全同，但备份的 `name_key.script` 只有 `latin 333,170 / han 36,659`，现库是 `latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184`。**直接拿它回滚会丢掉 v1.2.9 的 107,562 个 script 标签**。写窗口第一步必须先做一份**新备份**，且命名避开 `drugs-*.db`（如 `pre-refresh-20261217.db`）。
3. **重跑会回退/必须补做的已核实后处理**：GB `fix_dmd_salts.py`；MX `ingest_mx_ccby` + `ingest_mx_pervolume`（+ ingest 前的 `build_mx_inn_map`）；ES `fix_es_combos` + `merge_es_substances`（仅 `--reset` 时前者必需）；CN 若 `--replace` 则 `fix_cn_combos` / `cleanup_cn_data` / `apply_cn_brand_candidates` / `merge_cn_substances`；AU 跑 PBS 则整条 AU 链；任何刷新后都要 `db/source_dates.py`。**CZ 的 Q15/Q6 已折进 `etl/markets/cz.py`（重跑不回退）；但 Q2 三条合并与 Q3 盐基回填没有折进**，且 Q2 的 `acetic-acid-glacial` 已被后来的 KR 入库重新造出（现库 1 条 KR 组件，合并已回退一条）。
4. **不要盲跑的两个非 DB 派生脚本**：`etl/classify_entity_type.py` 会整表重写 `data/entity_type.csv`，覆盖 Q2 追加、Q17 清理后的现状（13,698 行，905 个 CZ 成分全部在表）；`db/q2_merge_substances.py --dry-run` 因 2 个 from 已不存在而直接退出，不能当复核工具用（用 SQL 查 3 个 id 即可）。
5. **KR 的 `name_key.script` 回填已折进代码路径**：KR/NO/CZ/LV/MY 走 `_ingest_common.write_name()` → `normalize_name()` 的修复后规则，新 key 写入时自带 script；旧 key 是 `INSERT OR IGNORE` 不动。重跑**不需要**另跑回填脚本，但验收时要复核 script 分布与 `db/consistency_audit_identity.py` 的 R7=0。
6. **派生快照已陈旧、刷新后要在构建前补**：`data/idx/detail-*.json` 51 个文件全部停在 **2026-11-10 10:42**（早于 KR/NO/CZ/LV/JP/MY/FR 入库），需在 build 前跑 `etl/build_detail_buckets.py`（只写 `data/idx/`，不写 DB；归后续窗口/release）。`data/translations.csv` / `label_translations.csv` / `ingredient_names_i18n.csv` 停在 11-14，且队列 I4 明确「重跑会大改、曾回退」→ **不默认重跑**。
7. **推荐先更新 3 个源（顺序）**：**① MY NPRA（`etl/markets/my.py`）→ ② JP 薬価基準（`etl/markets/jp.py`）→ ③ US openFDA NDC（`etl/ingest_openfda_ndc.py`）**。理由与反例见 §7。

---

## 1. 环境与现查快照（审计当时）

| 项 | 现查值 | 说明 |
|---|---|---|
| `data/drugs.db` | 823,312,384 B（785.2 MiB）· mtime 2026-11-28 08:37:48 · sha256 `9B0E829E78B6D940B8C2F0C5B111B0035AA9EE0931CE61DEE1817D9D1C893783` | `PRAGMA quick_check = ok`，journal_mode=delete；无 `-wal/-shm` |
| 行数 | product **731,078** · product_name **942,585** · product_component **922,345** · name_key **369,829** · name_variant **416,162** · variant **18,163** · substance **16,550** | 18 市场（product.country 17 个 + country=NULL 的 EU 2,095） |
| 备份目录 | 56 个文件 / 23,827,250,553 B（22.2 GiB）；其中 `drugs-*.db` **52** 个 | `data/backups/` |
| 最新备份 | `data/backups/drugs-20261129-prev129.db`，823,312,384 B，mtime 2026-11-21 11:48:15，sha256 `76145CCA77DB93534A28E706C58D7DBB746DC6EF5523D818AF03EC2AA32DAE96` | `quick_check = ok`、`integrity_check = ok`；与 v1.2.9 报告记的写前 sha 一致；**≠ 现库** |
| 备份 vs 现库 | 行数 7 张表逐项相同；name_key.script：备份 `latin 333,170 / han 36,659`，现库 `latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184` | 差 = v1.2.9 script 回填（+hangul/+kana，−latin 同量） |
| 磁盘 | D: free **199,471,730,688 B（185.8 GiB）**，used 824,736,407,552 B；C: free 98.19 GB | 一次副本演练（~0.8 GB）+ SQLite 事务临时空间足够；备份目录已占 22.2 GiB |
| 进程 | 2026-12-16 10:52:36 PST：**无 python.exe / rclone.exe**；无 build / ingest / sync_r2 / run_all 在跑 | 只有本工位自己的 DSH/pwsh 进程 |
| git（审计前既有） | `M .dsh/preset-drug/cordis.patch.yml`、`M docs/谷段需求队列.md`、`?? .dsh/dsh-preset-repair.ps1` | 非本工位改动；本工位未 commit |

source 表「数据源自己的日期」（`data_as_of`，决定先刷谁）：

| source | data_as_of | 产品数 | | source | data_as_of | 产品数 |
|---|---|---:|---|---|---|---:|
| nhsa | **2025-04-04** | 145,048 | | jp_yakka | 2026-11-01 | 12,442 |
| hsa_sg | **2026-08-07** | 5,511 | | sukl_dlp | 2026-11-01 | 68,581 |
| hira_kr_medprice | **2026-08-31** | 97,356 | | bdpm_fr | 2026-11-03 | 15,799 |
| pbs | 2026-10-01 | 5,452 | | eu_union_register | 2026-11-03 | 2,095 |
| dmd | 2026-10-19 | 61,048 | | dmp_fest | 2026-11-10 | 8,985 |
| tfda_tw / openfda_ndc / hc_dpd / hk_dh | 2026-10-22 ~ 10-23 | 16,457 / 110,179 / 43,847 / 13,935 | | zva_lv_register | 2026-11-11 | 18,766 |
| artg_export | 2026-10-28 | 32,904 | | my_npra_products | 2026-11-18 | 29,956 |
| cima / cofepris_mx / tga_cmi / artg_detail / artg_enrich | （空） | 25,395 / 10,878 / 4,730 / 1,559 / 144 | | | | |

（`ema_medicines` 源 0 个产品，仅作 EU 层补名字/状态；EU 产品全在 `eu_union_register`。）

---

## 2. 为什么不能跑 `run_all.py`（逐项证据）

`run_all.py` 头部注释仍写「建库 → 美国 → 英国 dm+d → 西班牙 → 墨西哥 → 澳洲 PBS → 人工种子 … → 静态站」，最后一步 `run("site/build.py")`。

| # | 问题 | 证据 |
|---|---|---|
| 1 | **PBS 清空全 AU** | `etl/ingest_pbs.py` L149–155：`DELETE FROM product_component/product_name WHERE product_id IN (SELECT … country='AU')` + `DELETE FROM product WHERE country='AU'`，无条件、在任何 `--limit` 判断之前。run_all 随后只重跑 `ingest_tga_cmi`、`ingest_artg_index`、`ingest_artg_enrich`、`ingest_artg_details`，**不跑 `ingest_artg_medicines.py`** → `artg_export` 32,904 条没有恢复路径；`seed_manual.py` 虽在 run_all 里，但 artg_export 是真丢。 |
| 2 | **MX 重灌后不补后处理** | run_all 只跑 `ingest_mx.py`，随后只跑 `ingest_mx_pervolume.py`；**不跑 `ingest_mx_ccby.py`**（963 条浓度回填/`corroboration` 会被 `ingest_mx.py` 的 `DELETE FROM corroboration WHERE product_id IN (… MX)` 清掉）、不跑 `build_mx_inn_map.py`、不跑 `merge_es_substances.py`。 |
| 3 | **备份轮转吃掉历史备份（含最新）** | `run_all.py` L45：`keep = sorted(bdir.glob("drugs-*.db"))[:-5]`，按**字典序**留最后 5 个。实测 52 个 `drugs-*.db` 的字典序最后 5 个是 `drugs-before-v052-20261029.db`、`drugs-before-v052b-…`、`drugs-before-warnes-…`、`drugs-before-warnverify-…`、`drugs-before-whoinn-merge-…`（'b' > '2'）。**会被删的 47 个包含全部 `drugs-2026*`，含 `drugs-20261129-prev129.db`、`drugs-20261118-pre-q3q2q6.db`，以及 run_all 自己刚生成的 `drugs-20261217-*.db`**。 |
| 4 | **越权** | run_all 末尾直接生产 `site/build.py`（构建只归 release；本窗口也不允许）。 |
| 5 | **清单旧** | 不含 CN 入库、CZ/LV/JP/MY/KR/NO/FR/EU、ARTG export；也没有 `fix_es_combos` / `merge_es_substances` / `q2/q3` 等后处理。 |
| 6 | **并非「只跑旧市场所以新市场不受影响」** | 它仍会跑 `db/init_db.py`、`data/seed_*`、`normalize_salts`、`seed_warnings`、`ingest_chembl_atc`、`ingest_fda_confusable`、`source_dates` 等全局/种子脚本，对全库有写；且改动后直接 build。 |

**结论：本次刷新只手工逐源执行需要的 ingest + 该源的后处理，禁止 `run_all.py`；也不要用它的 `backup_db()`。**

---

## 3. 重跑风险总览（会删什么 / 会不会回退人工修补）

### 3.1 入库器的删除范围（读源码所得，均为 `--apply` 或直接运行时的行为）

| 脚本 | 删除范围 | 备注 |
|---|---|---|
| `etl/ingest_openfda_ndc.py` | 无 DELETE；`INSERT OR REPLACE` product/component、`INSERT OR IGNORE` name | 只增改：源里消失的产品仍是旧行（陈旧残留，不会掉）；无 `--db`/`--allow-real`，直写 `data/drugs.db` |
| `etl/ingest_dmd.py` | 无 DELETE；`INSERT OR REPLACE` | 同上，源里消失的 GB 产品留旧行；重跑会把 GB 组件按 VTM base variant 写回 → `fix_dmd_salts` 的盐 variant 挂接被覆盖 |
| `etl/ingest_nhsa.py` | 默认**无 DELETE**（只 upsert）；`--replace` 才 `DELETE FROM product WHERE country='CN' AND source_id='nhsa'` + 删全库孤儿 variant/substance/name_key/name_variant | `--replace` 的孤儿清理是**全库**范围；默认重跑不清理旧快照的产品 |
| `etl/ingest_cima.py` | 默认无 DELETE、`INSERT OR REPLACE`；`--reset` 才 `DELETE FROM product WHERE country='ES'` | `--reset` 删的是 **ES 全部**（当前全为 `cima` 源）；脚本 L1382–1385 另有全局孤儿 variant/substance 清理（在 ES 写入后） |
| `etl/ingest_mx.py` | **无条件** 删 MX 的 product_name / product_component / corroboration / product，再清全库孤儿 variant/substance | `--limit N` 也会先删光全 MX 再插 N 条 → **`--limit` 只能对副本用**；`--clean` 是「只删 MX 后退出」 |
| `etl/ingest_pbs.py` | **无条件** 删 **AU 全部 source** 的 product/component/name | 见 §2#1 |
| `etl/ingest_tga_cmi.py` | 删 `source_id='tga_cmi'` 的 product/component/name | 只动自己 source |
| `etl/ingest_artg_index.py` | 删 `artg_entry WHERE source_id='artg_index'` | 只写 `artg_entry`，不建 product |
| `etl/ingest_artg_enrich.py` | 删 `source_id='artg_enrich'` 的 product/component/name | |
| `etl/ingest_artg_details.py` | 删 `source_id='artg_detail'`，并删同品牌同成分的「低质量旧记录」（CMI 无规格 / ARTG 名称层 / 人工种子，L145） | 依赖前面的 CMI/名称层/种子已就位；顺序不能提前 |
| `etl/ingest_artg_medicines.py` | `--apply`：删 `source_id='artg_export'` 后重插，并删无引用的 name_key/name_variant | 需 `--apply --allow-real`（另有 `--limit`，勿对真库用） |
| `etl/ingest_ca_dpd.py` | **无条件** 删 `country='CA'` 的 product/component/name | 无 `--db`、无 `--allow-real`、无删除开关；`--limit` 也先删全 CA（在切片前执行）→ 只可副本 |
| `etl/ingest_tw_tfda.py` | `--write-db --apply`：删 `source_id='tfda_tw'` 后重插 | 真实库需 `--allow-real`；`--dry-run` 是默认 |
| `etl/ingest_sg_hsa.py` | `--apply`：删 SG（`country='SG'` / `source_id='hsa_sg'`）后重插 | 真实库需 `--allow-real`；SG 只有这一个 source |
| `etl/ingest_hk_druglist.py` | `--apply`：删 `source_id='hk_dh'` 后重插 | 真实库需 `--allow-real` |
| `etl/ingest_eu.py` | `--apply`：删 `region='EU' AND source_id='eu_union_register'` 后重插 | 真实库需 `--allow-real`；manifest 回滚只删本次写入 |
| `etl/markets/fr.py` `cz.py` `lv.py` `my.py` `ingest_kr.py` `ingest_no.py` | `--apply`：删 `country=<本国> AND source_id=<本源>` 后重插 | 真实库均需 `--allow-real`；各有 `--rollback --manifest`（默认 manifest 见 §4 注意） |
| `etl/markets/jp.py` | `--apply`：按 product_id 逐条先删后插（manifest 记 old→new） | 真实库需 `--confirm-real-db`（不是 `--allow-real`）；默认只跑副本 `/--prepare-copy` |
| `etl/fix_dmd_salts.py` | 只改 GB 组件挂接/建盐 variant（`--apply --confirm-real-db`）；`--rollback` | 幂等；不会清别国 |
| `etl/cleanup_cn_data.py` | `--apply --allow-real`：CN 重复产品删除前快照到 `cleanup_cn_deleted_product`，可 `--rollback` | 只 CN |
| `etl/apply_cn_brand_candidates.py` | 只增补 product_name/name_key/name_variant/source，`--rollback` 精确撤销 | 默认 dry-run；真实库 `--apply --allow-real` |
| `etl/fix_es_combos.py` | `--apply`：删它补的复方 product/product_name/product_component 后重插 | 默认 dry-run；真实库 `--apply --allow-real` |
| `etl/merge_es_substances.py` | `--apply`：UPDATE 组件 variant → 删重复 variant/substance | **没有 `--allow-real` 护栏**（`allow-real` 不在文件里）→ 必须自己先 `--dry-run` 确认、确认是副本还是真库；默认 dry-run |

### 3.2 已知人工修补 / 后处理与本次刷新的冲突（逐条核实）

| 项 | 现状证据 | 重跑会不会回退 | 处置 |
|---|---|---|---|
| **GB 盐型恢复** `etl/fix_dmd_salts.py` | run_all 在 `ingest_dmd` 后无条件 `--apply --confirm-real-db`；脚本只处理 GB dmd、要求当前 variant 是 base | 会：`ingest_dmd` 只建 base variant 并写组件 | 每次跑 `ingest_dmd.py` 后**必须**补 `fix_dmd_salts.py --apply --confirm-real-db`；验收 `variant.strength_basis` / 盐 variant 组件数（未核实具体应得计数，跑前现查记基线） |
| **CZ Q15 / Q6（684 产品 / 5,695 组件）** | Q15 的 `NAME_MAP`（15 条）+ `NON_SUBSTANCE`（15 条）已移入 `etl/markets/cz.py`，`db/q6_cz_component_fill.py` 改为 import；报告 2026-11-19 只读模拟：CZ 有组件 66,473→67,157、无组件 2,108→1,424，与现库一致；`etl/test_ingest_cz.py` 8 例 | **不会**（已折进 ETL） | 正常 `cz.py --apply --allow-real`；跑后复核「CZ 无组件 1,424」；**不要**再跑 `db/q6_cz_component_fill.py`（历史一次性 CLI，会重复/冲突未核实） |
| **CZ Q2 三条成分合并** | `etl/markets/cz.py` 里 grep `glacial/micronized/dried` = 0，未折进。现库：`acetic-acid-glacial` **又存在**（1 个 KR 产品的 1 条组件；`acetic-acid` 下另有 41 条 KR + 6 条 CZ 等），`ethinylestradiol-micronized`、`ferrous-sulfate-dried` 不存在 | **会再被造出**（已回退 1/3：KR 入库造的 `acetic-acid-glacial`）；CZ 重灌若再遇限定词名也可能重建 | 重跑后查 3 个 id（SQL 见 §5），存在的按历史 `q2_merge_substances.py` 口径处理（注意它 `--dry-run` 现在会因 2 个 from 不在而报错退出，不能直接跑）；要不要把已回退的 KR 那条并入是**身份决定，需 Lead 确认**，本审计不改 |
| **CZ Q3 盐基表 40→68、38 个 variant `strength_basis='salt'` / `base_fraction≠1`** | `cz.py` 里无 `base_fraction/strength_basis`；现库 variant 18,163 行全部 `base_fraction` 非空（18,125 个为 1.0 + 38 个 <1），`strength_basis='salt'` 恰 38 | **未核实是否丢**：Q3 写的是 `variant` 列，`cz.py` 只删 product、复用既有 variant_id；若 variant 复用则不丢；若触发孤儿清理/换 id 则丢 | 重跑后 SQL 复核 `strength_basis='salt'` 是否仍 38、`base_fraction<>1` 是否仍 38 行；掉了就 `db/q3_apply_salt_map.py --apply --allow-real --manifest <新>`（只填 `base_fraction=1.0` 的行，幂等；旧 manifest 是 `data/sources/salt_fraction_manifest_20261118.json`） |
| **KR `name_key.script` 回填（v1.2.9）** | 现库分布 `latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184`；KR/NO 经 `_ingest_common.write_name()`（`INSERT OR IGNORE INTO name_key (…, script, lang) … nm.script`），CZ/LV/MY 同；`normalize_name.py` 的 `_HANGUL_RE/_KANA_RE` 已修（2026-11-28 commit） | **不会**：新 key 写入时已带正确 script；老 key 被 IGNORE 不动。**仅当用 11-28 前的旧代码/旧副本**才会写出旧值 | 不需要另跑回填。验收：script 分布 4 类计数不退、`db/consistency_audit_identity.py`（只读）R7=0（命令见 §5，先用 `--help` 确认参数） |
| **`data/entity_type.csv`（Q2 追加 908 行 → Q17 删 3 → 13,698 行）** | 实际表是 `data/entity_type.csv`（不是 `data/sources/entity_type.csv`）；`data/sources/entity_type_cz_20261117.csv` 是 908 行 provenance 快照。现查 13,698 数据行；905 个现存 CZ 成分 **905/905 在表** | **会**：`etl/classify_entity_type.py` 只读 DB→**整表重写** CSV（默认规则分类），会覆盖人工分类的 908 行 | **不要直接重跑**。若刷新新增 CZ 成分需补分类：先备份 CSV，再 `db/cz_substance_classify.py --check` / `--merge-into-entity-type`（该脚本才写 CSV，只读默认）；其它市场新增 substance 不在表里的缺口先登记、别动整表 |
| **MX 浓度后处理** | `ingest_mx.py` 重跑清 MX + 清 MX corroboration + 清孤儿 variant/substance；`data/mx_inn_map.json`（10-25）与 `data/mx_pervolume_candidates.csv`（10-27）是生成物 | **会**：不要指望 ingest_mx 单跑保全浓度；`build_mx_inn_map` 是 ingest 的输入（新通用名先重生成），`ingest_mx_ccby --apply`、`ingest_mx_pervolume --apply --allow-real` 是 ingest 之后的叠加 | MX 刷新按 §5 顺序：`build_mx_inn_map.py` → `ingest_mx.py` → `ingest_mx_ccby.py --apply` → `ingest_mx_pervolume.py --apply --allow-real` → `merge_es_substances.py`（dry-run→apply） |
| **ES 组合修补 / 西语成分合并** | `fix_es_combos.py` 专补 CIMA `multicomponente` 等没入库的 208 条缺项（从缓存详情 + `data/es_combo_candidates.csv`）；`merge_es_substances.py` 把 `mx-es-*`/ES 专属西语成分并入英文 INN | `ingest_cima --reset` 会删掉 fix_es_combos 补的产品 → **必须补**；不 `--reset` 时旧产品还在、但新增缺项不会自动补、新西语专属成分不会自动合并 | `ingest_cima.py`（预够不够用 `--reset` 见 §4）→ `fix_es_combos.py --apply --allow-real` → `merge_es_substances.py --dry-run` 后再 `--apply` |
| **CN 后处理链** | `fix_cn_combos.py`（复方补成分，先删该产品全部 component 再重建，默认 dry-run）；`cleanup_cn_data.py`（form_base/规格/重复/批文，只 CN，有 journal/rollback）；`apply_cn_brand_candidates.py`（补 179 个 trade 名）；`merge_cn_substances.py`（cn-* 成分并入 INN）；`build_cn_aliases.py`（→ `data/cn_aliases_final.csv`） | 默认 upsert 重跑**不会**回退已写列（但也不会移除旧产品）；`--replace` 全删重插 → 上述 CN 侧补丁**全部要按序重跑**（未逐项模拟，标未核实项：cleanup 幂等性/build_cn_aliases 是否被 ingest 自动消费） | 本次不建议 CN `--replace`（快照 2025-04-04 也很旧，等新快照再评估）；若必须：ingest_nhsa → fix_cn_combos → cleanup_cn_data → apply_cn_brand_candidates → merge_cn_substances → build_cn_aliases → 全局归一化 |
| **AU 全链** | 见 §2#1；`artg_export` 32,904 是 AU 最大源；AU 另有 `manual_seed` 5 | 跑 `ingest_pbs.py` **必然整 AU 重建** | 只有备齐 artg_20261028 CSV（112.6MB，缓存仍在）并愿意跑完 6 步才动 PBS；否则先不刷 PBS |
| **JP 质量修补** | `jp.py` 引用 `data/sources/jp_fuzzy2_fix_20261115.csv`（`FUZZY2_VERIFIED_CSV`，自检断言非空）、`jp_substance_add_20261115.csv`、`jp_inn_map*.csv`；报告 2026-11-15 撤销清单 `data/sources/jp_ingest_manifest_20261115.json` | **不会**：已折进 jp.py 且 self-check 把关 | 正常 `jp.py`；跑后 `--self-check` |
| **FR 独有 INN 补种** `etl/markets/fr_inns.py` | 独立脚本（`--apply`，无 `--allow-real`）；给 FR 独有 INN 补 seed | FR `--apply` 只删 `bdpm_fr` 产品、不删 substance；**预计不回退**（未实测） | 重跑后 `python etl/markets/fr_inns.py --dry-run` 查看是否已满足；不默认跑 |
| **全局归一化/回填（route_backfill、normalize_*、apply_salt_fractions、apply_inn_zh、fix_pseudo_combos、chembl_atc、wikidata_atc）** | 多数为一次性 apply（有 manifest/journal），字段落在全库的 product/variant/substance 上；`route_backfill` 只填空（现查：KR route 空 46,832、MY 29,956、HK 13,935、EU 2,095；KR 是 11-22 入库后没跑过 route_backfill 的样子）；`apply_salt_fractions.py` 用 40 行旧表，Q3 是 68 行复核表 | **对重插的市场，未折进入库器的派生列可能回到源值**（如新 product.route=NULL、新 variant.salt_code=''）。逐脚本是否折进 ETL **未核实** | 不默认全跑；刷新后逐个 `--dry-run` 看新增量再决定（见 §5 分级） |

---

## 4. 18 市场刷新入口 / 参数 / 幂等 / 缓存（源码与文档字符串；耗时注出处）

> 通则：除注明外，`--dry-run` 只读、不写库；`--apply`（或直接运行的老脚本）写库。**`--limit` 对 ingest_mx / ingest_ca_dpd / ingest_pbs 也会先删全市场**——`--limit` 只在副本上用。所有 `.tmp/<x>-ingest/` 是脚本自带工作目录（写权限需要）。

| 市场（source） | 抓取/刷新入口 → 本地缓存 | 写库命令（真实库守卫） | 删除范围 / 幂等 | 重跑后必须补 | 耗时量级（实测出处） |
|---|---|---|---|---|---|
| **US** `openfda_ndc` 110,179 | 无 fetch 子命令；需替换 `data/raw/openfda/ndc-01.json`（272MB；当前缓存 2026-10-23）；脚本无缓存时会尝试下载 | `etl/ingest_openfda_ndc.py`（无 `--db`/无 `--allow-real`） | 无 DELETE，只 upsert；旧行残留；可重入 | 无市场专属；全局派生按 §5 | 未核实（全量 110k、272MB JSON） |
| **GB** `dmd` 61,048（+manual 3） | `etl/trud_fetch.py`（`.env` 的 `TRUD_API_KEY`；`--list` 只看）→ `data/raw/dmd/nhsbsa_dmd_*.zip` + `extracted/`（246.5MB） | `etl/ingest_dmd.py`（无守卫） | 无 DELETE；重跑把 GB 组件写成 VTM base variant | **`etl/fix_dmd_salts.py --apply --confirm-real-db`** | 未核实 |
| **CN** `nhsa` 145,048（+manual 3） | 无自动 fetch：`etl/extract_nhsa_pdf.py` / `etl/merge_nhsa_parts.py` 或提供 CSV（现 `data/raw/nhsa/nhsa_codes_20240105.csv`，437.6MB） | `etl/ingest_nhsa.py [--csv][--snapshot][--db]`；`--replace` 才是全删重插（默认 upsert） | 默认无 DELETE；`--replace` 删 `CN+nhsa` + 全库孤儿 → CN 后处理链全要补 | 若 `--replace`：§3.2 CN 链 | 未核实 |
| **ES** `cima` 25,395 | `etl/ingest_cima.py` 自动下载（128 页 + ~1,800 条 ATC 详情）；`--refresh` 忽略缓存重下 → `data/raw/cima/page-*.json` + `atc/`（30.6MB） | `etl/ingest_cima.py [--reset] [--no-atc] [--db X]`（无守卫；`--db` 可指副本） | 无 `--reset`：只 upsert（旧行残留）；`--reset`：删 ES 全部 → 需 fix_es_combos + merge | 有 `--reset`：`fix_es_combos.py --apply --allow-real` → `merge_es_substances.py --dry-run/--apply`；无 reset 也建议对 merge 做 dry-run 看新成分 | 未核实（联网抓取占大头） |
| **MX** `cofepris_mx` 10,878 | `etl/mx_discover.py --download alop` → `extract_cofepris_alop.py` → `extract_cofepris_status.py` → `fetch_mx_catalogs.py` → `build_mx_inn_map.py`；缓存 `data/raw/mx/`（94.8MB） | `etl/ingest_mx.py [--db X]`（无守卫；**总是删全 MX**）；`--clean` 只删 | 无条件清 MX + corroboration + 孤儿 → 必须全套后处理 | ingest **前** `build_mx_inn_map.py`；ingest 后 `ingest_mx_ccby.py --apply` → `ingest_mx_pervolume.py --apply --allow-real` → `merge_es_substances.py`（dry-run→apply） | 未核实 |
| **AU-PBS** `pbs` 5,452 | `etl/fetch_pbs.py [--force]`（20 秒/次限速）→ `data/raw/pbs/api/*.json` | `etl/ingest_pbs.py`（无守卫） | **无条件删全 AU（6 个 source 全没：pbs / artg_export / tga_cmi / artg_detail / artg_enrich / manual_seed）** | 整条 AU 链：`ingest_tga_cmi.py` → `ingest_artg_index.py` → `data/seed_manual.py` → `ingest_artg_enrich.py` → `ingest_artg_details.py` → `ingest_artg_medicines.py --apply --allow-real --csv-dir data/raw/artg_20261028 --manifest <新>` | fetch ≈1 分钟（run_all 注释：3 次请求×20 秒）；其余未核实 |
| **AU-CMI** `tga_cmi` 4,730 | `etl/fetch_tga_cmi.py [--force]` → `data/raw/tga_cmi/cmi.json` | `etl/ingest_tga_cmi.py`（无守卫） | 只删 `tga_cmi` 源 | 无专属；若刚跑过 PBS，按上面顺序重跑 | 未核实 |
| **AU-ARTG 名称层** `artg_index`→`artg_entry` | `etl/fetch_artg_index.py [--force]`（断点续抓，30 条/页）→ `data/raw/artg/medicine_index.jsonl` | `etl/ingest_artg_index.py`（无守卫） | 只删 `artg_entry`（不写 product） | 无 | 未核实 |
| **AU-ARTG enrich** `artg_enrich` 144 | 无抓取，`artg_index` 后直接跑 | `etl/ingest_artg_enrich.py`（无守卫） | 只删 `artg_enrich` 源；依赖品牌种子已就位 | 无 | 未核实 |
| **AU-ARTG 详情** `artg_detail` 1,559 | `etl/fetch_artg_details.py [--all|--brands|--limit] [--workers N]` → `data/raw/artg/details.jsonl`（默认只消费品牌；`--all` ≈29GB，别跑） | `etl/ingest_artg_details.py`（无守卫） | 删 `artg_detail` 源 + 同品牌同成分低质量旧记录 | 顺序：在 tga_cmi / enrich / 种子之后 | 抓取慢；未核实 |
| **AU-ARTG export** `artg_export` 32,904 | 无自动 fetch：官方导出 CSV，现 `data/raw/artg_20261028/ARTG_Medicines_{1991-2020,2021-2026}.csv`（112.6MB） | `etl/ingest_artg_medicines.py --apply --allow-real --db data/drugs.db --csv-dir data/raw/artg_20261028 --manifest .tmp/artg-ingest/artg_write_manifest.json`（有 `--rollback`） | 删 `artg_export` 源后重插；可回滚 | 无（run_all 里缺它 → 跑 run_all 即丢） | apply 10.4s 事务 / 16.7s 墙钟（artg-20261030-ingest.md）；VACUUM 6.4s |
| **CA** `hc_dpd` 43,847 | `etl/fetch_ca_dpd.py [--force]`（9 端点全量）→ `data/raw/ca/dpd/*.json`（74.4MB） | `etl/ingest_ca_dpd.py [--limit]`（无守卫/无 `--db`） | **无条件删全 CA**；`--limit` 也先删全 CA → 只可接受不可演练 | 无市场专属；全局派生按 §5 | 未核实 |
| **TW** `tfda_tw` 16,457 | `etl/fetch_tw_tfda.py [--force] [--format csv]` → `data/raw/tw/`（146.4MB） | `etl/ingest_tw_tfda.py --write-db --apply --allow-real --db data/drugs.db [--csv data/raw/tw/tfda_36.csv]`（`--rollback <manifest>`） | 删 `tfda_tw` 源后重插 | 若出现未匹配成分 token：跑 `etl/build_tw_aliases.py`（输出 `data/tw_ingredient_aliases.csv`，依赖 `.tmp/tw-ingest/` 的 dry-run 明细）→ 再 ingest；注意 ingest 会写 `data/tw_ingest_dryrun.csv` | 未核实 |
| **SG** `hsa_sg` 5,511 | 无 fetch：手动替换 `data/raw/sg/hsa_registered_therapeutic_products.json`（9.8MB，as_of 2026-08-07） | `etl/ingest_sg_hsa.py --apply --db data/drugs.db --allow-real [--src …]`（`--dry-run`/`--rollback`） | `--apply`：删 SG 后重插（SG 仅此一源） | 无专属 | 全流程约 16s（sg-ingest-apply.md） |
| **HK** `hk_dh` 13,935 | 无 fetch：手动替换 `data/raw/hk_mo/hk_rpp_resource.xml`（5.4MB） | `etl/ingest_hk_druglist.py --apply --db data/drugs.db --allow-real [--xml …]` | 删 `hk_dh` 源后重插；`--rollback <manifest>` | 无专属 | 写库 2.8s 事务 / 4.2s 墙钟；幂等重跑 2.6s（hk-ingest-prep.md） |
| **EU** `eu_union_register` 2,095（region=EU） | 无 fetch：手动刷新 `data/raw/ema_20261107/{ods_products.json,ema_medicines.json}`（23.6MB） | `etl/ingest_eu.py --apply --allow-real --db data/drugs.db --manifest <新>`（默认 `.tmp/eu-ingest/eu_manifest.json`；`--rollback --manifest`） | 删 `region='EU' AND source_id='eu_union_register'` 后重插 | 无专属；`ingest_ema_medicines.py` 是另一份旧 EMA 脚本，当前产品不在它名下 → **不要**替换主路径 | apply 1.19s（eu-ingest-write-20261111.md） |
| **FR** `bdpm_fr` 15,799 | `etl/markets/fr.py --fetch [--force]` → `data/raw/fr_bdpm_20261112/`（11.6MB；默认复用缓存，要新快照必须 `--force`） | 副本：`--prepare-copy` → `--apply --db .tmp/fr-ingest/drugs_fr_copy.db --manifest …`；真库：`--apply --allow-real --db data/drugs.db --manifest <新>`；`--rollback --allow-real --db … --manifest …` | 删 `FR+bdpm_fr` 后重插；manifest 只删本次写入 | 无必补；`fr_inns.py --dry-run` 条件性 | apply 6.3–6.8s（fr-apply-ready.md / fr-db-window.md） |
| **CZ** `sukl_dlp` 68,581 | `etl/markets/cz.py --fetch` → `data/raw/cz_sukl_20261112/DLP20261027.zip`（9.6MB；是否默认跳过已存在缓存**未核实**，用前先归档旧 raw） | `--dry-run` / `--self-check`；真库：`--apply --allow-real --db data/drugs.db --manifest <新路径>`；`--rollback --allow-real --db … --manifest …` | 删 `CZ+sukl_dlp` 后重插；**默认 manifest 是 tracked 的 `data/sources/cz_ingest_manifest_20261116.json` → 必须显式传新路径** | Q15/Q6 已折进；复核 Q2（3 个 id）/Q3（salt 38 行）；entity_type 不重跑 | 未核实 |
| **LV** `zva_lv_register` 18,766 | `etl/markets/lv.py --fetch` → `data/raw/lv_zalu_20261112/`（4.5MB） | `--dry-run` / `--self-check`；真库：`--apply --allow-real --db data/drugs.db --manifest <新路径>`；`--rollback …` | 删 `LV+zva_lv_register` 后重插；默认 manifest 是 tracked 的 `data/sources/lv_ingest_manifest_20261116.json` → 显式传新路径 | 无专属 | dry-run 7.9s（2026-11-12-lv-zalu-acquisition.md）；apply 未核实 |
| **JP** `jp_yakka` 12,442 | `etl/markets/jp.py --fetch [--force]` → `data/raw/jp_yakka_20261112/`（1.5MB，1 日生效版；注意 `LIST_DATE` 常量仍是 2026-11-01，新版是否要改常量**未核实**） | `--prepare-copy`（→ `.tmp/jp-ingest/drugs_jp_copy.db`）/ `--dry-run` / `--self-check`；**真库必须 `--apply --confirm-real-db --db data/drugs.db --manifest <新>`**（默认 `.tmp/jp-ingest/jp_ingest_manifest.json`）；`--rollback <manifest>` | 按 product_id 先删后插；manifest 记 old→new | 无必补（fuzzy2/INN 清单已折进，self-check 校验） | dry-run 55.4s（2026-11-15-jp-dryrun.md）；apply 未核实 |
| **MY** `my_npra_products` 29,956 | `etl/markets/my.py --fetch [--force]` → `data/raw/my/`（11.1MB，每日更新） | `--dry-run`；真库：`--apply --allow-real --db data/drugs.db --manifest <新路径>`；`--rollback --allow-real …` | 删 `MY+my_npra_products` 后重插；**默认 manifest 会覆盖 tracked 的 `data/sources/my_npra_ingest_manifest_20261120.json` → 显式传新路径** | 无专属 | apply 13.3s（2026-11-20-my-ingest.md） |
| **KR** `hira_kr_medprice` 97,356 | `etl/ingest_kr.py --fetch [--force]` → `data/raw/kr/`（92.6MB，两个 CSV，文件名带旧日期 `…20260831.csv / …20261105.csv` 硬编码 → 新快照要先处理文件名/常量，**未核实**） | `--dry-run` / `--self-check`；真库：`--apply --allow-real --db data/drugs.db --manifest <新>`（默认 `data/raw/kr/kr_ingest_manifest_<RETRIEVED_AT>.json`）；`--rollback --allow-real …` | 删 `KR+hira_kr_medprice` 后重插 | script 已折进（见 §3.2）；复核 Q2 已回退项与全局归一化 | apply 43.8s（2026-11-22-kr-ingest-plan.md） |
| **NO** `dmp_fest` 8,985 | `etl/ingest_no.py --fetch [--force]` → `data/raw/no/fest251.zip`（14.6MB） | `--dry-run` / `--self-check`；真库：`--apply --allow-real --db data/drugs.db --manifest data/sources/no_ingest_manifest_<新日期>.json`；`--rollback --allow-real …` | 删 `NO+dmp_fest` 后重插；默认 manifest 按当天日期生成（新文件，但也落在 tracked 的 `data/sources/`） | 无专属 | 未核实 |

**写非 DB 文件的脚本（需要写权限范围）**

- `data/raw/`：所有 `--fetch`（trud_fetch、mx_discover、fetch_pbs/tga_cmi/artg_*/ca_dpd/tw_tfda、fr/cz/lv/jp/my/kr/no 的 `--fetch`、ingest_cima `--refresh`）以及 `etl/fetch_mx_catalogs.py` 等抽取脚本；raw 不入 git。
- `.tmp/`：所有经干的写库脚本的演练副本与工作目录（`<market>-ingest/`、`manifest`、dryrun CSV）；不入 git。
- **tracked 数据文件（会被 apply 改，git 会脏）**：
  - manifest：`data/sources/cz_ingest_manifest_20261116.json`、`lv_ingest_manifest_20261116.json`、`my_npra_ingest_manifest_20261120.json`、`no_ingest_manifest_<date>.json`（默认路径，**一律显式 `--manifest` 指到 `data/raw/refresh-20261217/…` 新路径以免覆盖旧回滚清单**）；KR 默认在 `data/raw/kr/`（ignored）。
  - `data/tw_ingest_dryrun.csv`、`data/tw_ingredient_aliases.csv`（TW）；`data/mx_inn_map.json` 与 `reports/mx_inn_unmatched.csv`（build_mx_inn_map）；`data/es_combo_candidates.csv`（fix_es_combos `--build-candidates`）；`data/mx_pervolume_candidates.csv`（只读候选）；`data/entity_type.csv`（只经 `db/cz_substance_classify.py`，不要跑 classify_entity_type）。
  - 派生：`data/idx/detail-*.json`（`etl/build_detail_buckets.py`，51 文件）；`data/translations.csv`、`label_translations.csv`、`ingredient_names_i18n.csv`（`build_translation_tables.py`，**不默认跑**）。
- DB：`data/drugs.db`（+ SQLite 事务临时文件）。`site/dist`、R2：本窗口不碰；刷新验收后由 release 走 build/发布。

---

## 5. 重跑后「必须补跑 / 条件性 / 不要跑」清单

### A. 任何成功刷新后都必须（强依赖）

| 步骤 | 命令 | 说明 |
|---|---|---|
| 每个源的后处理 | 见 §4 各行「重跑后必须补」 | GB→fix_dmd_salts；MX→ccby/pervolume（+前置 build_mx_inn_map）；ES(--reset)→fix_es_combos；AU(PBS)→整条 AU 链；CN(--replace)→CN 链 |
| 数据截止日 | `& $py db/source_dates.py --db data/drugs.db` | 从缓存/source.notes 解析各源自己日期写回 `source.data_as_of`；幂等；只改 source 表 |
| 体检 | `& $py db/check_data.py`（exit 0）；`& $py lib/markets.py --check`；`& $py deploy/ci_checks.py --fast`（基线 10 PASS/0 FAIL/5 SKIP） | 前后各跑一次并贴 before/after 到报告 |
| 测试 | `& $py -m unittest discover -s etl -t etl`；`& $py -m unittest discover -s lib -t lib`；`& $py -m unittest tests.test_mobile_inbox -v`；`& $py tests/trilingual/run_tests.py` | 三语测试只读开库，可能 >10 分钟 |
| 行数/一致性 | 自定只读 SQL（见 §6） | per-country/per-source 计数差、孤儿 FK、quick_check、script 分布、R7 |

### B. 条件性补跑（先 `--dry-run` 看新增量，再决定；不要默认全跑）

| 脚本 | 触发条件 | 安全写法 / 备注 |
|---|---|---|
| `etl/normalize_salts.py` | 新增了带盐 variant/新 salt 写法 | `--dry-run` 先看；写：`--apply --confirm-real-db`（有 rollback/verify） |
| `etl/apply_salt_fractions.py` / `db/q3_apply_salt_map.py` | 新盐 variant 要填 `base_fraction`；或 Q3 复核发现被回退 | `q3 --apply --allow-real --manifest <新>` 只填 `base_fraction=1.0` 的行（幂等）；`apply_salt_fractions` 用 `--verify` 先查 |
| `etl/route_backfill.py` | 想补齐新入库市场的空 route（现在 KR 46,832 空、MY/HK/EU 全空） | 只填空值，`--dry-run` 先看；`--apply --allow-real`；不是本次必须 |
| `etl/normalize_strength.py`；`normalize_units_mass.py`；`normalize_units_batch2.py` | 刷新后出现旧单位写法/单位未归一行 | 都支持 `--dry-run`，写需 `--apply --allow-real`（有 manifest/rollback）；先看 diff 行数，未核实是否已被各 ingest 内联 |
| `etl/normalize_form_v2.py` | 新剂型原文没被入库器归一 | `--dry-run` 看；`--apply --allow-real`（有 journal/rollback） |
| `etl/apply_inn_zh.py` | 新 substance 缺 `inn_zh`（现 3,109/16,550 有值） | `--dry-run` 看；`--apply`（有 manifest/rollback） |
| `etl/ingest_chembl_atc.py --apply --allow-real-db`；`etl/ingest_wikidata_atc.py --apply` | 新 substance 要补 ATC（run_all 只含 chembl） | 只补空值；先 dry-run |
| `etl/fix_pseudo_combos.py --dry-run` | 刷新后是否又出现 base+salt 伪复方（10-30 曾 `--apply --allow-real`） | 有 issue 再评估 `--apply --allow-real --manifest`；未核实是否已折进入库器 |
| `etl/merge_es_substances.py --dry-run` / `etl/merge_cn_substances.py --dry-run` / `etl/auto_merge_substances.py --dry-run` | 新入库又造出西语/中文/重复成分 | 先 dry-run 看清单；写库前备份；`merge_*` 无 `--allow-real` 护栏，务必确认 `--db` 指哪 |
| `etl/markets/fr_inns.py --dry-run` | FR 重跑后独有 INN 是否已覆盖 | 前次为一次性补种；未核实 |
| `etl/provenance.py --status`、`etl/drift_check.py` | 只读巡检 | 可选 |
| `data/seed_manual.py` / `seed_families.py` / `seed_nicknames.py` / `seed_warnings.py --apply --confirm-real-db` / `ingest_us_terms.py` / `ingest_community_terms.py` / `ingest_cn_slang.py --apply` + `clean_drug_terms.py --apply` / `ingest_fda_confusable.py` | 只有删到了它们写的行才要补：AU 全清后 `seed_manual.py` 必须；其余表不被市场 ingest 删，通常**不必** | 若重跑 `ingest_cn_slang` 必须紧接 `clean_drug_terms --apply`（顺序反了黑话会复活，run_all 注释） |

### C. 不要盲跑 / 不要跑

- `run_all.py`（§2）；`db/init_db.py` 本次无需（未改 schema；要与 ingest 并行更不要）。
- `etl/classify_entity_type.py`：会整表重写 `data/entity_type.csv`（覆盖 13,698 行现状/905 CZ 人工分类）。
- `db/q6_cz_component_fill.py`：历史一次性；Q15 已折进 cz.py。
- `etl/build_translation_tables.py`：队列 I4 未决（重跑会 +28,093/−19,864 行、曾回退），不默认重跑；如要动先生成 diff 评估三语回归。
- `etl/markets/nl.py`：无 `--apply`（荷兰许可未落地），不在本次 18 市场刷新范围。
- 各 `db/migrate_country_*.py`：国家枚举已就位，不需再迁移。
- `etl/markets/_ingest_common.py` 无 CLI；`etl/build_detail_buckets.py` 只能由后续站点窗口/release 跑（**它只写 `data/idx/`，归本窗口之外，别在写库窗口顺手做**）。

### D. 给后续窗口（不属本审计的写权限）的派生数据提醒

- `data/idx/detail-*.json` 51 个文件全部 **2026-11-10 10:42**，早于之后入库的 CZ / LV / JP / MY / NO / KR 等市场（现 DB 最后一次入库是 2026-11-22 的 KR）。刷新后由后续窗口/release 在 build 前跑 `& $py etl/build_detail_buckets.py`（只读 DB → 写 `data/idx/detail-*.json`），否则新 key 的「详情」桶缺失（旧报告：降级为成分页链接）。
- `site/build.py` 会从 DB 重建 `data/idx/core.json`、页面等（属 release）；刷新完不 build 则站点仍是旧数据——不得把「DB 已更新」当「已上线」。

---

## 6. 本次刷新的安全执行 playbook（给下一个「写库窗口」照抄；本轮未执行）

> 前提：Lead 已开放唯一 DB 写窗口；窗口内只有 backend 写 DB；release 不 build、不同步 R2；不跑 `run_all.py`。所有命令在仓库根用 PowerShell，`$py` = 制定 python；先 `$env:PYTHONIOENCODING='utf-8'`。

### Step 0 · 开工检查（5 条）

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
Get-Date
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|rclone' } | Select-Object ProcessId,Name,CommandLine
# 期望：没有别的 python/rclone；若有→停，先问
Get-PSDrive D | Select-Object Used,Free          # 期望 free > 5 GB（现 185.8 GiB）
& $py db/q.py "SELECT COUNT(*) FROM product"     # 记 before：期望 731,078
& $py db/check_data.py *> .tmp/data3-before-check.txt; "check_data exit=$LASTEXITCODE"
& $py deploy/ci_checks.py --fast *> .tmp/data3-before-ci.txt; "ci exit=$LASTEXITCODE"
& .\tools\git\cmd\git.exe status --short          # 记下既有脏文件，别把别人改动算自己的
```
（`db/q.py`/`check_data.py`/`ci --fast` 只读；before 报告建议写到 `.tmp/refresh-20261217/`。）

### Step 1 · 新备份 + sha256（必做；命名避开 `drugs-*.db`）

```powershell
New-Item -ItemType Directory -Force data\backups | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$bk = "data\backups\pre-refresh-$stamp.db"     # 不要叫 drugs-*.db（run_all 轮转会删）
Copy-Item data\drugs.db $bk
Get-FileHash data\drugs.db,$bk -Algorithm SHA256 | Format-Table Hash,Path -AutoSize
& $py -c "import sqlite3,sys; p=sys.argv[1]; c=sqlite3.connect(f'file:{p}?mode=ro',uri=True); print(c.execute('pragma quick_check').fetchone())" $bk
# 把两份 sha256 与字节数写进窗口报告；另备份会被覆盖的 tracked 派生文件：
Copy-Item data\entity_type.csv .tmp\refresh-20261217\ -ErrorAction SilentlyContinue   # 若打算动 entity_type.csv 先留底
```
**只有两份 sha256 相等才继续**；`data/backups/` 里已经没有等于现库的副本（§1）。旧 manifest（cz/lv/my/no/jp）保留不动，新 manifest 统一写到 `data\raw\refresh-20261217\<market>_manifest.json`（不覆盖 tracked 历史回滚清单）。

### Step 2 · 单源演练（副本）——能做副本的必须做

```powershell
New-Item -ItemType Directory -Force .tmp\refresh-20261217 | Out-Null
Copy-Item data\drugs.db .tmp\refresh-20261217\rehearsal.db
# 通用模式：能 --db 的脚本先对副本 dry-run → apply → 校验 → rollback（检验回滚闭环）
& $py etl\markets\my.py --dry-run --db .tmp\refresh-20261217\rehearsal.db
& $py etl\markets\my.py --apply --db .tmp\refresh-20261217\rehearsal.db --manifest .tmp\refresh-20261217\my_manifest.json
& $py etl\markets\my.py --rollback --db .tmp\refresh-20261217\rehearsal.db --manifest .tmp\refresh-20261217\my_manifest.json
# 其它有 --db 的：fr(先 --prepare-copy)/cz/lv/jp(--prepare-copy)/kr/no/eu/cima/ingest_nhsa/ingest_mx/ingest_sg_hsa/ingest_hk_druglist/ingest_tw_tfda/ingest_artg_medicines
```
- **没有 `--db`、且会删全市场/直写 `data/drugs.db` 的 7 个**：`ingest_openfda_ndc.py`、`ingest_dmd.py`、`ingest_pbs.py`、`ingest_tga_cmi.py`、`ingest_artg_enrich.py`、`ingest_artg_details.py`、`ingest_ca_dpd.py` —— 不能对副本演练；只能「新备份 + 单源串行 + 跑前记录该源行数/关键计数」。**不要**用 `--limit` 对真库试（`ingest_ca_dpd` / `ingest_pbs` 的 `--limit` 在删除之后，照样删全市场）。若要演练它们，另开副本工作区并临时改 DB 常量属改实现，本审计不建议。
- 每次 apply 都用**新 manifest 路径**；apply 前记录该源「产品/组件/名称」计数与要复核的修补指标（GB：variant 盐组件数；ES：ES 计数与复方；MX：有浓度组件数；CZ：有/无组件数 + salt 行数；KR：script 分布）。

### Step 3 · 正式 apply（逐源串行，做完一个验一个再下一个）

命令模板（按 §4 换成目标源；以下示例 MY，其余源用对应行）：

```powershell
# 1) 源级 dry-run 先看：新增/删除/跳过统计（如 my.py --dry-run / jp.py --dry-run / kr --dry-run）
# 2) 写库（真实库必须带守卫 flag；manifest 用新路径）
& $py etl\markets\my.py --apply --allow-real --db data\drugs.db --manifest data\raw\refresh-20261217\my_manifest.json
# 3) 立刻看该源退出码/自身摘要；失败→ 先按该源 --rollback --manifest …（或按 Step 5 整库回滚）
```
顺序规则：**先做不需要「清全市场再补齐」的源；把 AU-PBS / MX / CN --replace 这类高耦合源放最后且单独排窗口**。每次只动一个市场、一次事务提交后再下一个。记录每个源的 `rows_in / kept / rejected`（ingest_run）与关键指标 change。
写库前后可随时 `& $py db/check_data.py`（只读）。

### Step 4 · 刷新后收尾（同一窗口内）

```powershell
# 后处理：按 §4「重跑后必须补」逐源执行（GB 示例）
& $py etl\fix_dmd_salts.py --apply --confirm-real-db
# 数据源日期 + 一致性
& $py db\source_dates.py --db data\drugs.db
& $py db\q.py "PRAGMA quick_check"
& $py db\q.py "PRAGMA foreign_key_check"            # 期望 0 行
& $py db\check_data.py *> .tmp\refresh-20261217\after-check.txt; "check_data exit=$LASTEXITCODE"
& $py lib\markets.py --check
& $py deploy\ci_checks.py --fast *> .tmp\refresh-20261217\after-ci.txt; "ci exit=$LASTEXITCODE"   # 基线 10 PASS/0 FAIL/5 SKIP
& $py -m unittest discover -s etl -t etl
& $py -m unittest discover -s lib -t lib
& $py -m unittest tests.test_mobile_inbox -v
& $py tests\trilingual\run_tests.py
```

复核 SQL（只读，逐项记 before/after）：

```sql
-- 1) 各国/各源条数（对比 §1 基线；每个刷新源单独看差）
SELECT COALESCE(country,region) AS m, source_id, COUNT(*) FROM product GROUP BY 1,2 ORDER BY 1,3 DESC;
-- 2) 全表计数 + 完整性
SELECT (SELECT COUNT(*) FROM product) p,(SELECT COUNT(*) FROM product_name) pn,
       (SELECT COUNT(*) FROM product_component) pc,(SELECT COUNT(*) FROM name_key) nk,
       (SELECT COUNT(*) FROM name_variant) nv,(SELECT COUNT(*) FROM variant) v,(SELECT COUNT(*) FROM substance) s;
PRAGMA quick_check; PRAGMA foreign_key_check;
-- 3) script 必须仍是 4 类且计数不退（现基线）
SELECT script, COUNT(*) FROM name_key GROUP BY 1 ORDER BY 2 DESC;
--   期望 latin 225,608 / hangul 106,378 / han 36,659 / kana 1,184（新增 key 会加入相应类别，不应出现 NULL 或 hangul 掉回 latin）
-- 4) CZ：Q15/Q6 后组件覆盖应为 无组件 1,424 / 有组件 67,157（Q15 报告只读模拟口径，重刷后按源变）
SELECT COUNT(*) FROM product p WHERE p.country='CZ' AND NOT EXISTS (SELECT 1 FROM product_component c WHERE c.product_id=p.product_id);
-- 5) Q2 三条是否复现（期望三条全 0；现库 acetic-acid-glacial=1 已回退）
SELECT substance_id,(SELECT COUNT(*) FROM variant v WHERE v.substance_id=s.substance_id) var_n
FROM substance s WHERE substance_id IN ('acetic-acid-glacial','ethinylestradiol-micronized','ferrous-sulfate-dried');
-- 6) Q3 盐基是否还在（现基线：strength_basis='salt'=38；base_fraction<>1 的 variant 数 = 38）
SELECT COUNT(*) FILTER (WHERE strength_basis='salt') salt_v, COUNT(*) FILTER (WHERE base_fraction<>1) frac_v, COUNT(*) FROM variant;
-- 7) GB 盐 variant 组件（跑 fix_dmd_salts 前后同 SQL 对比；见 fix_dmd_salts --verify）
-- 8) MX 浓度覆盖（跑后应与 ccby/pervolume 后基线同量级，不能只剩 ingest_mx 的原始值）
SELECT COUNT(*) FROM product_component c JOIN product p USING(product_id) WHERE p.country='MX' AND c.strength_value IS NOT NULL;
-- 9) entity_type.csv：应仍 13,698 数据行、905 个 CZ 成分全在表（不要被整表重写）
-- 10) 旧库/新库 sha256 与备份；git status 只应出现你有意改的数据文件（manifest 未覆盖旧文件）
```

### Step 5 · 回滚（两条路，优先顺序）

1. **单源 / 事务级回滚**（首选，保留其它源成果）：用该源的 `--rollback --manifest <本次 manifest>`（FR / CZ / LV / JP / MY / KR / NO / EU / ingest_artg_medicines / ingest_tw_tfda / ingest_hk_druglist / ingest_sg_hsa 有 `--rollback --manifest`；fix_es_combos / cleanup_cn_data / apply_cn_brand_candidates / q2 / q3 / q6 / fix_dmd_salts / apply_salt_fractions / normalize_* 等各有自己的 `--rollback`（见各自 docstring）；`ingest_openfda_ndc` / `ingest_dmd` / `ingest_pbs` / `ingest_tga_cmi` / `ingest_ca_dpd` 等没有事务回滚，只能走第 2 条整库回滚）。先 `--rollback` 演练或直接执行后立即复核计数。
2. **整库回滚**（多源串行后无法逐源干净回滚时）：关闭所有写入进程 → 用 Step 1 的新备份**原子替换** `data/drugs.db`（先保留坏库副本，例如 `Move-Item data\drugs.db data\drugs.broken-<stamp>.db`，再 `Copy-Item $bk data\drugs.db`；核对 sha256 == Step 1 + `PRAGMA quick_check` + 计数 == before）。**不要用 `drugs-20261129-prev129.db` 当回滚点**（会退 v1.2.9 script 回填）。
3. 回滚后重跑 `db/check_data.py` / `ci_checks --fast`，把失败与回滚记进窗口报告；连续失败即停。

---

## 7. 推荐先更新的 3 个源（顺序 + 理由 + 反例）

| 顺序 | 源 | 命令入口 | 为什么排这里 | 要注意 |
|---|---|---|---|---|
| **①** | **MY NPRA**（`my_npra_products`，29,956） | `etl/markets/my.py --fetch --force` → `--dry-run` → 副本 `--apply` → `--rollback` → 真库 `--apply --allow-real --manifest <新>` | 每日更新、as_of 2026-11-18（相对最易过期）；入口新（11-19）、`--db` 副本可完整演练+manifest 可回滚；只删 `MY+my_npra_products` 一个源；实测 apply 13.3s；无已知未折进的人工修补 | 默认 manifest 会覆盖 tracked `data/sources/my_npra_ingest_manifest_20261120.json` → 显式传新路径；新版 CSV 列/Schema 变化未核实 |
| **②** | **JP 薬価基準**（`jp_yakka`，12,442） | `etl/markets/jp.py --fetch --force`（确认 `LIST_DATE`/文件名是否要变）→ `--self-check` → `--prepare-copy --dry-run` → 副本演练 → 真库 `--apply --confirm-real-db --db data/drugs.db --manifest <新>` | 月度更新（现 11-01 版，12 月可能已有新版）；质量修补（fuzzy2/INN 映射）已折进并有 self-check 把关；12k 小体量、副本流程完整（`--prepare-copy`/`--dry-run`）、apply 有 manifest old→new 可回滚；顺手验证「`--confirm-real-db` 不是 `--allow-real`」这条分支 | 不是 `--allow-real`；`--fetch` 是否只认旧目录名/需改常量未核实；apply 耗时未核实 |
| **③** | **US openFDA NDC**（`openfda_ndc`，110,179） | 替换 `data/raw/openfda/ndc-01.json`（270MB 级下载，耗时未核实）→ `etl/ingest_openfda_ndc.py` | 最大英语市场、as_of 2026-10-23 偏旧；**结构上最安全**：无 DELETE、无市场级后处理依赖（只 upsert；旧行残留是可接受的陈旧而非丢数据）；先做①②把窗口流程走顺，再动 110k 大源 | 无 `--db`、无 `--allow-real` → **不能副本演练**（只能新备份 + 单源直写）；必须全新备份后才跑；不要对真库 `--limit 1` |

**为什么不是 CZ/KR/ES/MX/AU 打头**：CZ（68,581）Q15/Q6 虽已折进，但 Q2/Q3 未折且 Q2 已有回退实例，要先设计复核；KR（97,356）刚入库、apply 43.8s、脚本与名字层改动最大；ES `--reset`/MX/CN `--replace` 是全删重插 + 一串后处理；AU-PBS 会清空 AU 全部 6 个 source 的 44,794 条（必须整链重跑 6 步、artg_export 才补得回）。这些放「窗口后半、单源隔离、单独备份点」再做。

---

## 8. 未核实 / 缺口

- 耗时：除 §4 引报告/注释的实测值外，其余（US/GB/CN/ES/MX/CA/TW/KR apply 以外、NO、CZ/LV/JP apply、各 fetch 下载耗时）**未实测、未核实**。
- 「各 ingest 是否已经把 normalize_salts / normalize_strength / normalize_units_* / route_backfill / apply_inn_zh / fix_pseudo_combos 的规则内联」——**未逐脚本核实**；本报告按「先 `--dry-run` 看新增量」处理，没有断言必跑。
- 各源**新版快照的数据形状/列名是否变**（MY、JP、KR、CZ、LV、FR、US 等）未核实；本次没有联网抓任何源；`--fetch` 在新快照上是否成功、文件名硬编码（`RAW` 带 `20261112`、KR CSV 名带 `20260831/20261105`、`LIST_DATE=2026-11-01`、CZ zip `DLP20261027.zip`）是否需要改代码，**均未核实**——fetch 前先整体复制旧 `data/raw/<src>/` 留档，新文件放新目录/新 manifest。
- `fix_es_combos` 补的 208 条中现库实际产品数、`ingest_mx_ccby` 963 条回填在现库还剩多少、GB 盐 variant 的应得组件数：未逐条现查（留给写窗口记 before/after）。
- `etl/markets/fr_inns.py`、`etl/build_cn_aliases.py` 的输出是否被入库器自动读取、CN 的 `cleanup_cn_data` 在最新快照上是否仍幂等：**未核实**。
- `db/consistency_audit_identity.py` 的 R7 具体 CLU 未在本轮跑（只读可跑）；`variant base_fraction` 现查 38 个 <1、`base_fraction=1.0` 18,125，`strength_basis`：`unknown` 18,125 / `salt` 38。
- 本审计**未改任何实现**、未修任何数据；上面的命令是「下一个写库窗口」的待执行 playbook，不是已经执行的结果。

---

## 9. 证据索引（命令可复核）

- 只读连接：`sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`；备份同法 `file:data/backups/drugs-20261129-prev129.db?mode=ro`。
- 报告文件：`reports/2026-11-29-l129-script-backfill.md`（备份 sha、script 分布 before/after、R7）；`reports/2026-11-19-q15-q17-cz-etl-fold.md`（Q15 折进、只读模拟 1,424/67,157、Q17 13,701→13,698）；`reports/2026-11-18-write-window-q3q2q6.md`（Q2 3 对 / Q3 38 variant / Q6 684 产品 5,695 行）；`reports/2026-11-17-q2-cz-substance-classify.md`（908 行写进 `data/entity_type.csv`；重跑 classify 会覆盖）；`reports/2026-11-15-jp-dryrun.md`（JP 修补落表 + 55.4s）；`reports/2026-11-22-kr-ingest-plan.md`（43.8s）；`reports/2026-11-20-my-ingest.md`（13.3s）；`reports/2026-11-13-fr-apply-ready.md`（6.3–6.7s）、`2026-11-14-fr-db-window.md`（6.78s）；`reports/artg-20261030-ingest.md`（10.4s）；`reports/sg-ingest-apply.md`（~16s）；`reports/hk-ingest-prep.md`（写 2.8s/重跑 2.6s）；`reports/eu-ingest-write-20261111.md`（1.19s）；`reports/2026-11-12-lv-zalu-acquisition.md`（dry-run 7.9s）；`docs/谷段需求队列.md` I4（translations 快照重跑会大改/回退）。
- 关键源码位置：`run_all.py` L45（备份轮转）、L56–59、L101–140；`etl/ingest_pbs.py` L149–155；`etl/ingest_ca_dpd.py` L370–379；`etl/ingest_mx.py` L371–413（`--limit` 之后仍删 MX、`--clean` 退出）；`etl/ingest_cima.py` L1238–1241（`--reset`）；`etl/ingest_nhsa.py` L1761–1775（`--replace`）；`etl/markets/cz.py` L1039–1052（apply 删 CZ+source）；`etl/markets/_ingest_common.py` L141–160（write_name 写 script）、L234–266（rollback 只删本次）；`etl/normalize_name.py` L98–118（`_HAN_RE/_KANA_RE/_HANGUL_RE`）；`etl/seed_manual.py` L147–155（INSERT OR REPLACE 种子）；`etl/classify_entity_type.py` 整表写 `data/entity_type.csv`；`db/cz_substance_classify.py`（`--check`/`--merge-into-entity-type`/`--entity-csv`）；`etl/build_detail_buckets.py`（写 `data/idx/detail-*.json`，报告 `a1-detail-buckets.md` L160–161）。
- 本轮 `.tmp` 只读证据：`_audit_db1.py`…`_audit_db5.py`、`_audit_cli2_u8.txt`（全部脚本 CLI/文档摘要）、`_audit_paths_u8.txt`、`_audit_manifest_u8.txt`、`_audit_usage_u8.txt`、`_audit_writers_u8.txt`、`_audit_post_u8.txt`（可复核，非交付物）。
