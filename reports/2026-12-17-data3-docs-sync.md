# DATA-3 收尾文档数字同步（DOC-DATA3，2026-12-17）

> 工位：data-scout · 任务：task-11 · 性质：文档同步（只改 4 个文档 + 本报告）。
> 时点：北京时间 2026-12-17（v1.2.15 上线后）。
> **未改**代码 / DB / `site/dist` / 其他文档；**未 commit**。

## 1. 结论

- 已同步 4 个文档到 **v1.2.15** 现状：`README.md`、`README.en.md`、`docs/现状.md`、`docs/每日开工卡.md`（仅 §1）。
- 所有数字按 `data/drugs.db`（`mode=ro`）、`site/dist` 现查复算，并与 `CHANGELOG.md` 第一节、`reports/2026-12-17-data3-release.md`、`reports/2026-12-17-data3-write-window*.md`、`reports/2026-12-17-data3-frontend-sync.md` 交叉核对。**未照抄任务描述中的任何数字**（描述数字全部复现一致，唯一计数差异见 §4 sitemap 口径）。
- `tag` / `GitHub Release` **尚未发生**（release 报告明写「未 commit、未 tag v1.2.15、未发 GitHub Release」），文档写「**待 Lead 收尾**」，没有写成已完成。

## 2. 改了什么（按文件）

| 文件 | 改动摘要 | 规模 |
|---|---|---:|
| `README.md` | 「当前状态」段 + 能力表 20+ 行 + 数据现实表 + TW/HK/EU/JP/CZ/LV/FR/KR/MY/NO/CA/US/GB 叙述 + GB 盐型段 + ATC 双口径段 + Canada 明细表；全部按新库/新构建现状；保留原 CRLF 行尾（改后仍 348 行，未整文件换行尾） | 34 处替换 |
| `README.en.md` | 与中文逐项对应的英文同步（同 34 处）；保留 LF | 34 处替换 |
| `docs/现状.md` | 时点 → 北京时间 2026-12-17；§2 表逐行：版本号唯一来源 / 线上版本 / 产品·商品名 / 市场 / 前五大 / dist / 静态产品页 / sitemap / R2 台账；§3/§4/§5 未动 | §2 整表 + 时点 |
| `docs/每日开工卡.md` | 仅 §1 状态表（标题时点 + 线上版本 / DB / dist / 体积余量 / R2 成本台账 / 已知偏差 / 下一段 / 待批待定）；**§0/§2–§5 一字未改** | §1 |
| `reports/2026-12-17-data3-docs-sync.md` | 本报告 | 新增 |

## 3. 复算了哪些数（命令 / SQL）

只读脚本：`.tmp/docs_sync_numbers.py`、`.tmp/docs_sync_atc.py`、`.tmp/docs_sync_detail.py`、`.tmp/docs_sync_dist.py`（均 `.tmp`、gitignore）。核心复算：

### DB（`sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`）

| 指标 | 现查结果 | 复算方式 |
|---|---:|---|
| product / product_name | **736,189 / 950,207** | `SELECT COUNT(*) FROM product`; `... FROM product_name` |
| product_component / name_key / substance / variant | **930,824 / 374,286 / 16,606 / 18,222** | 各表 `COUNT(*)` |
| nickname / drug_term / alias_all | **396 / 1,017 / 1,413** | 各表/视图 `COUNT(*)`；`alias_all=1,413=396+1,017` → README 旧 `1,074` 应为过期数，已改为 1,413 |
| 分市场（降序） | CN 145,051 · US 112,701 · KR 97,968 · CZ 68,825 · GB 61,335 · AU 44,794 · CA 44,029 · MY 30,006 · ES 25,395 · LV 18,865 · TW 17,179 · FR 15,884 · HK 14,056 · JP 12,590 · MX 10,878 · NO 9,010 · SG 5,511 · EU 2,112 | `SELECT COALESCE(country,'EU') m, COUNT(*) FROM product GROUP BY m ORDER BY 2 DESC` |
| GB 来源拆分 | dmd **61,332** + manual_seed **3** = **61,335** | `SELECT source_id, COUNT(*) FROM product WHERE country='GB' GROUP BY source_id` |
| KR 状态 / 有成分 | active 65,306 / unknown 32,662（合计 97,968）；有成分 **50,198 = 51.2%** | `GROUP BY status`；`COUNT(DISTINCT p.product_id) ... JOIN product_component` → 50,198/97,968 |
| KR 来源侧 ATC / 包装 | 有 ATC **69,353 = 70.8%**；包装 **94,392 = 96.3%** | 取 `data/raw/refresh-20261217/kr_manifest.json` `counts_planned`（`reports/2026-12-17-data3-frontend-sync.md` 第 73 行同）；仅用于开工卡「已知偏差」 |
| MY 状态 | active 28,378 / withdrawn 1,628（合计 30,006） | `SELECT status, COUNT(*) FROM product WHERE country='MY' GROUP BY status` |
| NO 产品 | 9,010（品牌）；包装 10,877 | `COUNT(*) WHERE country='NO'`；包装数来自 write-window（`reports/2026-12-17-data3-write-window.md` NO 节 / `source.data_as_of_note`） |
| CZ 无组件 | **1,267** | `SELECT COUNT(*) FROM product p WHERE p.country='CZ' AND NOT EXISTS (SELECT 1 FROM product_component c WHERE c.product_id=p.product_id)` |
| CA 状态 / 有强度 / 名称 | active 14,645 / discontinued 29,379 / withdrawn 5（合计 44,029）；有强度 **43,958 / 44,029 ≈ 99.8%**；`name_variant.source_id='hc_dpd'` 的不同 key **30,364**，其中仅 hc_dpd 出现的 key **28,177** | `GROUP BY status`；`COUNT(DISTINCT p.product_id) ... product_component.strength_value IS NOT NULL`；`name_variant` 分组统计 |
| EU 成分记录 | **2,195** | `COUNT(*) FROM product_component c JOIN product p ON p.product_id=c.product_id WHERE p.country IS NULL` |
| ATC 双口径 | 全部 substance **6,878 / 16,606 = 41.4%**；药物实体 `inn_drug`（且当前库存在）**5,853 / 8,459 = 69.2%** | `substance.atc` 非空计数；`data/entity_type.csv` 中 `entity_type='inn_drug'` 的 substance_id 与 `substance` 交集；与 `site/dist/about.html` 文案一致（`41.4% of all substances (6,878 / 16,606) and 69.2% of drug entities (inn_drug, 5,853 / 8,459)`） |
| GB 盐型 | dm+d 组件 65,914；`variant.salt` 非空变体上的组件 **11,911（18.1%）** | `product_component JOIN product (GB,dmd) JOIN variant ON variant_id WHERE trim(v.salt)<>''`；本次 `fix_dmd_salts` apply「改挂组件 10,596、新建 variant 0」取 write-window 第 134 行 |
| source.data_as_of 抽核 | US 2026-12-16 · GB 2026-12-14 · CA 2026-12-15 · FR 2026-11-30 · CZ 2026-12-15 · LV 2026-12-16 · JP 2026-12-15 · MY 2026-12-15 · NO 2026-12-08 · KR 2026-11-30 · TW 2026-12-16 · HK 2026-12-11 · EU Union 2026-12-14 + EMA 2026-12-16；SG 2026-08-07 · PBS 2026-10-01 · ARTG 2026-10-28（后三者未刷新） | `SELECT source_id, data_as_of, retrieved_at FROM source ORDER BY source_id` |

### 构建产物（`site/dist` 只读扫描）

| 指标 | 现查结果 | 说明 |
|---|---:|---|
| 文件 / 字节 / MiB / 0 字节 | **366,826 / 3,799,795,453 / 3,623.77 / 0** | `os.walk` 统计（`.tmp/docs_sync_dist.py`） |
| 页面族 | name **165,907** · drug **16,371** · combo **21,587** · maker **15,197** · atc **1,166** · cat **16** · product **145,692** | 按 `site/dist/<fam>/` 文件计数；`combo` 含 release 报告所述 12,023 个 noindex 旧 URL 兼容 stub（9,564 正式 + 12,023 = 21,587） |
| sitemap | **5 片 = 232,815 URL**（50,000×4 + 32,815）；索引 `sitemap.xml` **5 条 `<loc>`** | `sitemap-1..5.xml` 的 `<loc>` 合计 232,815；把索引也算进来全部 `sitemap*.xml` `<loc>` 为 232,820 → 文档按「5 片 URL 数」写 **232,815**（见 §4） |
| `core.json` | raw **68,642,976 B**；线上 gzip **13.47 MB** | raw 本地 `stat`；gzip 为 release 报告 / verify 实测（本工位未重跑线上 gzip） |

### 发布 / 验收（引用 release 报告，未重跑线上）

`61/0/0`、Lead 独立复核 exit 0、live=v1.2.15；PUT 158,278 = 主 158,252 + assets 19 + lang-root 7；Deleted 2,124；2026-12 累计 321,897 = 32.19%；A/A′ 0；全量 CI 15 PASS / 0 FAIL / 0 SKIP；首屏 24 扫描 0 未达；lang-root 7 根已修复 v1.2.15（botocore 1.45.1）——均见 `reports/2026-12-17-data3-release.md`。

## 4. 歧义 / 不确定 / 已标注处

1. **sitemap 计数**：5 个分片合计 **232,815** URL；若连索引 `sitemap.xml` 的 5 条 `<loc>` 一起数，`sitemap*.xml` 共 232,820 条。任务口径与 release 报告（「5 片 / 232,815 URLs」）一致，按 232,815 写；在 `docs/现状.md` 注明「索引另有 5 条 `<loc>`」。
2. **GB 盐型口径**：task-1 时 README 旧稿写「已恢复 15,083 个 GB 组件（覆盖 2.0% → 25.0%，新建 127 variant）」是 2026-10 初版口径；本次 v1.2.15 复跑 `fix_dmd_salts.py` 实际输出「改挂 10,596 个 GB 组件，新建 variant 0」。DB 现查 `variant.salt` 非空的 GB dm+d 组件 **11,911 / 65,914 = 18.1%**（按组件计）。两种「覆盖率」定义可能不同（历史 25.0% 可能按 VMP/其他口径），**未复算旧定义**；README 中把 15,083 / 25.0% 明确标为历史初版数值，现数用 11,911 / 18.1%，未混用。若日后要统一盐型 KPI，需 backend 定义口径。
3. **CA 入库行数**：write-window phase2 记 `drugproduct 58,566 行 · kept 44,114 · skip_no_ingredient 371 · skip_class 7,341 · skip_extract 1,169 · skip_homeopathic 5,571`，最终 `product` 表 CA = **44,029**（与 kept 44,114 差 85，原因本报告未展开，见 `reports/2026-12-17-data3-write-window-phase2.md` §3.1）；README 以 DB 现查 **44,029** 为准，排除项列 7,341 / 5,571 / 1,169 / 371。
4. **GB AMP 口径**：`ingest_dmd` 日志 `counts {'amp': 167958, 'kept': 61332, 'skip_device': 106626}`；GB 市场另有 `manual_seed` 3 条 → 文档区分「dm+d 61,332 + 人工种子 3 = 61,335」，并写「167,958 AMP → 过滤器械后 61,332」。
5. **README 能力表两处未改**：「首搜索引分片 68 MB → ~150 KB（gz）」保持原近似表述（`core.json` 现 raw 为 68,642,976 B ≈ 68.6 MB，仍约 68 MB；~150 KB 分片 gz 未复测）；`nickname 396`、`drug_term 1,017` 复算一致未改。`alias_all` 旧 1,074 已按现查改 **1,413**（见 §3）。
6. **README 数据现实表未新增行**：原表只有 US/UK/ES/MX/CN/AU/CA/TW/SG/HK 10 行；KR/FR/JP/CZ/LV/MY/NO/EU 的现数在原「当前状态」段和 TW 段后长段落中更新，未改表结构。AU/PBS/ARTG/MX/SG 未刷新，相关数字（44,794、5,452、32,904、10,878、5,511、2026-10-28、2026-08-07、PBS schedule 4751 / 15,073 行）**故意保留**并已核 `source.data_as_of` 未变。
7. **历史版本叙述**：保留 v0.7.0 / v0.9.0 / v0.11.0 / v0.12.0 / v0.13.0 / v0.18.0 / v1.1.0 / v1.2.0 等版本标签，只把括号里的现状数字换成新库值；ATC 段与盐型段的历史说明保留但加「曾 / 当时 / 历史初版」限定。**未改** CHANGELOG、历史报告。
8. **未改的旧状态残留（明确列出，供 Lead 决定是否另派）**：`docs/现状.md` §3 表「任何历史报告…441 份」未复算（本轮只动 §2 与顶部时点）；`docs/每日开工卡.md` §0–§5 流程规则/示例基线（如「190 文件编译」）按任务要求一字未改。`docs/现状.md` 的「每日 00:30 自动开工任务暂停」沿用上一版表述（本轮未收到恢复指示）。
9. **开工卡「已知偏差」** 采用任务事实：KR 成分 51.2% / ATC 70.8% / 包装 96.3%、CZ 无组件 1,267、US 含 1,622 旧快照残留、TW 规格解析置信度有限、未刷新源日期；全量 CI 15 PASS/0 FAIL/0 SKIP、首屏 24 扫描 0 未达 引自 release 报告。未写入旧版 `i18n WARN` / trilingual allowlist / KR-2 / T20 等上一版条目（已过期或未在本轮事实中复测），改以当前 release 报告为准。
10. **R2 体积占比**：「dist 3,623.77 MiB ≈ 3.54 GiB ≈ 35.4% of 10 GiB」是仅按 `site/dist` 体积的估算；R2 实际账单口径以 Cloudflare 为准。D 盘余量本轮未复测，已在文档写「未复测」。

## 5. 故意不改清单

- `CHANGELOG.md`、`reports/*`（除本报告）、`docs/许可清单.md`、`docs/谷段需求队列.md`、`docs/交接-*`、`.dsh/*`、代码/DB/`site/dist`/R2：一律未碰。
- `README.md` / `README.en.md` 中的历史版本句、墨西哥/澳洲的方法论与旧数据说明（未刷新）、`run_all` 等命令块、测试项数、设计底线、俗称/民间叫法规则、CN 中成药排除说明等：保持原样。
- `docs/每日开工卡.md` 的 §0 开工三步、§2 本日必做、§3 红线、§4 省 token、§5 需要人时：**一字未改**。
- `README.md` 的历史首轮盐型数字（15,083 / 25.0%）没有删，只降格为历史口径；ATC 历史分母（8,447→8,458 / 13,648→13,645）同样保留为历史备注。
- `docs/现状.md` §3「441 份」、§5 归档规则等未在写权限/要求内，未改。

## 6. 收尾状态

- `git diff --stat` 仅 4 个目标文档变化（README.md 78 行级 / README.en.md 62 行级 / docs/现状.md 20 行级 / docs/每日开工卡.md 18 行级），本报告为新增未跟踪文件；没有 commit。
- 任务完成回报见给 Lead 的 `send_message`（≤200 字）。
