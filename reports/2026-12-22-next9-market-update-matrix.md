# NEXT-9 市场更新状态只读矩阵（2026-12-22）

> 工位：data-scout｜任务：NEXT-9 [P1]「市场更新状态标准化表 + 是否值得更新判断」｜性质：**只读报告，不是更新授权**。
> 核对时点：**2026-12-22 03:38–03:55 北京（UTC+8）**。数据库只读 `mode=ro`；只写本报告与 `reports/2026-12-22-followup-nl.md`、`docs/跟进提醒.md` 的开工核对记录。
> 未做：写库 / ingest / build / 发布 / commit / 改 `docs/许可清单.md` / 改站点或公开口径 / 付费 / 发申请信。**没有在 12-22 重新探测全部 18 个官方源**；更新判断的「官方最新」依据是 12-17 的 DATA-3 只读审计（`reports/2026-12-17-data3-freshness-audit.md`、同日前瞻 `-freshness-followup.md`）与 12-17 写窗口报告，只对 NL 另做了 12-22 实测（见跟进报告）。

## 0. 结论先行

1. **18 市场全覆盖**：`data/markets.json` 注册表 18 行（17 个 `kind=country` + 1 个 `kind=region` 的 EU 层）；现库 `product` **736,189** 行，按 `COALESCE(country, region)` 分组正好 18 组（EU 为 `country IS NULL, region='EU'` **2,112**）。`source` 表 48 行。数字以 **2026-12-22 现查的 `data/drugs.db`** 为准。
2. **上一轮刷新范围明确**：2026-12-17 DATA-3 写窗口刷新 **13 个市场源**（US、GB、CA、FR、CZ、LV、JP、MY、NO、KR、EU、TW、HK），全库 product **731,078 → 736,189（+5,111）**；**AU、CN、ES、MX、SG 这 5 个市场本轮未刷新**。所以这 5 行的「上次产品数」统一标 **N/A**（不编造 delta），并在备注说明窗口前后未动、本次现查值是多少。
3. **最该先重查/更新的（按证据）**：
   - **已经有官方新版的**：**AU PBS**（官方 schedule 4754 / 2026-12-01，本地 4751 / 2026-10-01；许可可再发布、不得修改）、**ES CIMA**（官方 `totalFilas` 25,574 vs 本地 25,501，+73 行；但许可 🟡，需 Lead 拍板）、**CN NHSA**（官方公告已到截至 2026-11-27 维护，本地 2025-04-04；但许可 🔴 + 无 fetch 通道，当前不可自动更）。
   - **12-17 刚刷新、但按官方节奏现在应重查的高频市场**：**US、GB、TW、MY、LV**（data_as_of 为 12-14～12-16，至 12-22 为 6～8 天；许可 ✅）；**EU**（Union 12-14 / EMA 12-16，量小、每日两次重生成）；**NO**（半月更，数据日 12-08 已 14 天，12-15 新版待核）；**HK**（不定期，12-11 数据日已 11 天，可 1～2 周后再手工核）。
   - **稳/低优先**：**SG、MX**（12-17 官方复核确认未见新版；MX 年度、SG 半年）；**KR**（季度标准码 11-30 / 年度成分 11-05，下一个季度窗口再看）；**FR、CZ、JP**（月度/批次节奏，12-17 刚刷新，下一自然窗口再查）；**CA**（数据 12-15 且 API live，但 🟡 条款旧链接待复核，先复核许可条款再更新）。
4. **许可口径**：沿用 `docs/许可清单.md` 的结论，**本轮没有改变任何市场的许可分级**。18 个市场都在现行口径下对外发布：CN 为 🔴 仅事实字段 + 链接（不再发布原表/快照），ES / MX / CA / AU（TGA 部分）为 🟡 条件性（仅事实字段/链接/非商业等），其余为 ✅ 可再发布（须署名/许可链接/标明修改等）。**没有「许可未明的新市场」可借此放行**（NL 不在 18 市场内，仍 🟡 不入库，见 12-22 跟进报告）。
5. **最大缺口**：`docs/许可清单.md` 的数字仍是 2026-11-30（或首次入库时点）旧值，**至少 14 个市场的引用产品数落后于现库**（见 §4）；DATA-3 报告只留了计数/结构摘要，**没有字段级前后 diff**；「官方是否又有新版」没有在 12-22 重测（只靠 12-17 证据）。

## 1. 口径与定义（先看，避免把 N/A 当 0）

- **市场**：`data/markets.json` 的 18 个条目（US、GB、CA、AU、ES、MX、CN、TW、SG、HK、FR、EU、JP、MY、CZ、LV、NO、KR）。
- **本次产品数**：2026-12-22 只读查询 `product` 的实际行数，按 `COALESCE(country, region)` 分组。**不是 `ingest_run.rows_kept`**（两者在 US、CA、TW、CN、AU-CMI 等处不相等，见 §3/§4）。
- **上次产品数**：取 2026-12-17 DATA-3 写窗口**同一市场口径的 before 快照**（Phase 1：`reports/2026-12-17-data3-write-window.md` §2.1；Phase 2：`reports/2026-12-17-data3-write-window-phase2.md` §2.1）。13 个被刷新市场有这一口径；未刷新的 5 个市场（AU、CN、ES、MX、SG）**无独立 before 快照 → N/A**（报告只写它们在 DATA-3 窗口前后未变，不给 delta）。
  - GB 的 before 市场合计 61,051 = `dmd` 61,048（报告 before）+ `manual_seed` 3（未变）；before 18 市场合计用该口径校验 = **731,078**，after = **736,189**。
- **recently retrieved**：优先取 `source.retrieved_at`（源级抓取日）；如与 `product.retrieved_at` 最大/最小不同，在脚注/§3 说明。**不把 `ingest_run.started_at` 当作抓取日**。
- **data_as_of**：取 `source.data_as_of`（数据口径日）与 `data_as_of_note` 摘要；不把 `retrieved_at` 当数据日，也不凭抓取日推算官方更新日。
- **字段变化摘要**：DATA-3 报告口径（计数、状态分布、组件/变体/成分净增等）。**没有字段级前后快照，因此写「无字段级 diff 报告」不等于「已核对字段完全没变」**；未刷新市场写 N/A。
- **是否允许发布**：按 `docs/许可清单.md` 的许可结论/限制列，转写成现行公开口径（本站已上线的 18 市场）。**不是新的法律意见**。
- **是否值得更新**：综合 (a) 官方是否已有新版的 12-17 探测证据、(b) `data_as_of` 至 2026-12-22 的天数/官方更新节奏、(c) 许可是否允许、(d) 更新入口成本。**「高（重查）」= 建议下个数据窗口先 HEAD/小样本核实是否有新版；不是宣称 12-17 之后官方一定又发了新版**。

## 2. 18 市场更新状态矩阵

### 2.1 数据源 / 官方网址 / 许可 / 日期（每市场一行）

| 市场 | 主数据源（source_id，产品数） | 官方网址 | 许可结论（分级 / 要点） | retrieved_at（source） | data_as_of（source） |
|---|---|---|---|---|---|
| **US** | `openfda_ndc` 112,701（`medlineplus` 等 0 产品，仅别名/俗名） | <https://open.fda.gov/apis/drug/ndc/> | ✅ 美国政府作品 / 公有领域（署名 FDA/openFDA，留出处） | 2026-12-16（产品 10-25 尚有 1,622 条） | 2026-12-16 |
| **GB** | `dmd` 61,332 + `manual_seed` 3 | <https://isd.digital.nhs.uk/trud/users/guest/filters/0/categories/6> | ✅ OGL v3.0（固定声明 + OGL 链接） | 2026-12-16（seed 10-26） | 2026-12-14 |
| **CA** | `hc_dpd` 44,029 | <https://health-products.canada.ca/api/drug/drugproduct/?lang=en&type=json> | 🟡 非商业再使用 + 注明来源；**条款旧链接待复核** | 2026-12-16 | 2026-12-15 |
| **AU** | 多源：`artg_export` 32,904 / `pbs` 5,452 / `tga_cmi` 4,730 / `artg_detail` 1,559 / `artg_enrich` 144 / `manual_seed` 5（`artg_index` 0 产品） | ARTG：<https://compliance.health.gov.au/artg/>；PBS：<https://data-api.health.gov.au/pbs/api/v3/> | TGA 🟡/🔴 版权（仅事实字段 + 链接、非商业）；PBS ✅ 可再发布（保留声明、不得修改） | export 2026-10-29；PBS 10-25；其余 10-26 | export 2026-10-28；PBS 2026-10-01；其余 —（null） |
| **ES** | `cima` 25,395 | <https://cima.aemps.es/cima/publico/home.html> | 🟡 待确认：事实字段可引用（署名 + 更新日期）；整库再发布待书面确认 | 2026-10-25（产品 max 10-27，含 `cima_combo_fix` 102） | —（null；官方 API 无全局数据日） |
| **MX** | `cofepris_mx` 10,878（6 个 CC-BY 回填源只补浓度，不增产品行） | <https://www.gob.mx/cofepris/documentos/registros-sanitarios-medicamentos> | 🟡 主源 gob.mx 一般条款待确认（仅事实字段 + 链接）；回填源 CC BY 4.0 | 2026-10-25 | —（null） |
| **CN** | `nhsa` 145,048 + `manual_seed` 3 | <https://code.nhsa.gov.cn/yp/toPublicGoodsData.html> | 🔴 **未找到再发布许可**（仅事实字段 + 链接；不再发布原表/快照） | **2025-04-04（source 值；`ingest_run` 显示入库 2026-10-25）** | 2025-04-04 |
| **TW** | `tfda_tw` 17,179 | <https://data.gov.tw/dataset/9122> | ✅ OGDL v1.0（署名） | 2026-12-17（产品 max 12-16） | 2026-12-16 |
| **SG** | `hsa_sg` 5,511 | <https://data.gov.sg/datasets/d_767279312753558cbf19d48344577084/view> | ✅ SODL v1.0（署名 + 许可链接） | 2026-10-28 | 2026-08-07 |
| **HK** | `hk_dh` 14,056 | <https://data.gov.hk/en-data/dataset/hk-dh-dh_do-hk-dh-do-pharmaceutical-product> | 🟡 data.gov.hk T&C（免费再用须署名；**仅名称/成分层**） | 2026-12-17（产品 max 12-16） | 2026-12-11 |
| **FR** | `bdpm_fr` 15,884 | <https://base-donnees-publique.medicaments.gouv.fr/telechargement> | ✅ Licence Ouverte / etalab 2.0（署名 + 更新日 + 不改含义） | 2026-12-16 | 2026-11-30（文件条目另标 12-16） |
| **EU** | `eu_union_register` 2,112（`ema_medicines` 0 产品，交叉核对） | <https://ec.europa.eu/health/documents/community-register/html/index_en.htm>；EMA：<https://www.ema.europa.eu/en/about-us/about-website/download-website-data-json-data-format> | Union ✅ CC BY 4.0；EMA legal notice 可复制/再分发（须署名） | 2026-12-16（两源） | Union 2026-12-14；EMA 2026-12-16 |
| **JP** | `jp_yakka` 12,590 | <https://www.mhlw.go.jp/topics/2026/04/tp20260401-01.html> | ✅ PDL 1.0（出典 + 标明修改） | 2026-12-15 | 2026-12-15 |
| **MY** | `my_npra_products` 30,006 | <https://data.gov.my/data-catalogue/pharmaceutical_products> | ✅ CC BY 4.0（署名 + 标明修改） | 2026-12-17 | 2026-12-15 |
| **CZ** | `sukl_dlp` 68,825 | <https://opendata.sukl.gov.cz/katalog-otevrenych-dat/databaze-lecivych-pripravku-dlp> | ✅ SÚKL 开放数据条款（署名 + 条款链接 + 不改含义；SPC/PIL 不发布） | 2026-12-16 | 2026-12-15 |
| **LV** | `zva_lv_register` 18,865 | <https://data.gov.lv/dati/lv/dataset/latvijas-zalu-registrs> | ✅ CC0 1.0 | 2026-12-16 | 2026-12-16 |
| **NO** | `dmp_fest` 9,010 | <https://www.dmp.no/en/about-us/distribution-of-data-on-medicinal-products/electronic-prescription-support-system-fest/downloading-fest-and-safest> | ✅ NLOD 2.0（署名 + 标明修改） | 2026-12-16 | 2026-12-08 |
| **KR** | `hira_kr_medprice` 97,968 | <https://www.data.go.kr/data/15067462/fileData.do>；<https://www.data.go.kr/data/15067461/fileData.do> | ✅ KOGL 제1유형（须标明出处；可商用/演绎） | 2026-12-17 | 2026-11-30（成分 2026-11-05） |

> 注 1：`markets.json` 里 AU 的 `source_id` 是 `artg_index`（TGA eBS 链接层，现库 **0** 条 product 行）；AU 的 44,794 个产品来自上表列出的 6 个来源。其余市场的 `markets.json.source_id` 与主产品源一致（`extra_source_ids` 多为 ATC/别名/回填，0 产品）。
> 注 2：TW / HK 的 `source.retrieved_at=2026-12-17` 是 12-17 写窗口按北京时间补/写；产品 `retrieved_at` 最大为 2026-12-16，两者不矛盾（见写窗口报告 §3.4 / §3.8）。
> 注 3：CN 的 `source.retrieved_at` 与 `data_as_of` 都是 2025-04-04，但 `ingest_run` 的 started/finished 为 2026-10-25——`source.retrieved_at` 本行不可当作真实抓取日；本报告列原值并标注，不代改。

### 2.2 产品数 / 字段变化 / 发布与更新判断（每市场一行）

| 市场 | 上次产品数（12-17 before） | 本次产品数（12-22 现查） | Δ（上次→本次） | 字段变化摘要（报告口径；无字段级 diff） | 允许发布（现行口径） | 值得更新？（建议 + 依据） |
|---|---:|---:|---:|---|---|---|
| **US** | 110,179 | **112,701** | **+2,522** | 新快照 kept 111,079（旧 110,179）；DB 112,701 = 111,079 + **1,622 旧快照残留**（retrieved_at 10-25，未清）；variant +30、substance +28；无字段级 diff 报告 | 是（美国政府作品；署名 FDA/openFDA） | **高（下窗口先重查）**：data_as_of 12-16（6 天）、高频大市场；12-17 后未再核，许可最清晰、量最大；**更新前需 Lead 定 1,622 残行保留/清理口径** |
| **GB** | 61,051（dmd 61,048 + seed 3） | **61,335** | **+284** | Release 10.2.0→12.1.0；dmd 61,048→61,332；branded 24,646→24,702（+56）；`fix_dmd_salts` 改挂 10,596 组件；variant +5、substance +16；无字段级 diff | 是（OGL v3.0 固定声明 + 链接） | **高（重查）**：周更数据 12-14（8 天），12-17 刚更 Release 12.1.0；许可清；周版节奏下应查下一版 |
| **CA** | 43,847 | **44,029** | **+182** | drugproduct 58,379→58,566 行；DB 44,029（`ingest_run rows_kept=44,114`，与 DB 差 85，报告未解释）；中间净增 substance +4、variant +16；无字段级 diff | 是*（限非商业 + 署名；条款旧链接待复核） | **中（先复核许可条款）**：DPD API live，数据截至 12-15（7 天）；🟡 非商业 + 条款待复核 → 条款核清前不自动更 |
| **AU** | N/A（未刷新） | **44,794** | —（不计算；DATA-3 窗口前后未动） | N/A（未刷新；无前后对比） | 是*（TGA 仅事实字段 + 链接/非商业；PBS 不修改） | **高（仅 PBS，已确认新版）**：12-17 官方 `schedule_code=4754 / 2026-12-01`，本地 PBS 4751 / 2026-10-01 → 可先更新 PBS（5,452，许可 ✅）。**ARTG export（32,904）未核实最新导出日、需人工 GUI 重导、TGA 版权 🟡/🔴 → 暂缓**；TGA 链接层无版本号 |
| **ES** | N/A（未刷新） | **25,395** | —（不计算；窗口前后未动） | N/A（未刷新） | 是*（仅事实字段 + 署名/更新日期；整库待确认） | **有增量但先拍板（🟡）**：12-17 官方 API `totalFilas` 25,574 vs 本地 25,501（**+73 行 / +0.29%**，不等于产品净增 73）；data_as_of 未填；许可 🟡 → 是否按既有事实字段口径更新由 Lead 定，不自动更 |
| **MX** | N/A（未刷新） | **10,878** | —（不计算；窗口前后未动） | N/A（未刷新） | 是*（主源仅事实字段 + 链接；回填源 CC BY 4.0 署名） | **低/不值得（未见新版）**：12-17 核 5 个 2026 类 PDF 与本地同大小/同日期、无 2027；年度、许可 🟡 → 不更新，下轮再看 |
| **CN** | N/A（未刷新） | **145,051**（nhsa 145,048 + seed 3） | —（不计算；窗口前后未动） | N/A（未刷新） | 是*（**仅事实字段 + 链接；不得再发布原表/快照**；明示未找到许可） | **过期最久但当前不可更（🔴 + 无 fetch 通道）**：data_as_of 2025-04-04（**627 天**）；12-17 官方公告已到「截至 2026-11-27 维护」；仓库无 NHSA fetch 脚本、新快照通道/格式未核实 → 需 Lead/人先解决许可与取数，**不自动更** |
| **TW** | 16,457 | **17,179** | **+722** | 新快照 72,178 行 × 28 列；components 31,288；strength_rows_written 8,209；components_no_variant 8；706 条无组件丢弃；未匹配成分 token 573 distinct 未新建；无字段级 diff 报告 | 是（OGDL v1.0；署名） | **高（重查）**：周更数据 12-16（6 天）、12-17 刚更；元数据驱动全自动、许可清；573 未匹配 token 是覆盖遗留，不阻塞主更新 |
| **SG** | N/A（未刷新） | **5,511** | —（不计算；窗口前后未动） | N/A（未刷新） | 是（SODL v1.0；署名 + 许可链接） | **低/稳定（确认未见新版）**：12-17 官方仍 `2026-08-07`（137 天）；半年更 → 等官方下一版，不值得现在动 |
| **HK** | 13,935 | **14,056** | **+121** | XML 4,297,930→5,196,102 B；14,278 行→14,056 产品（丢弃 222 无匹配成分）；components 22,783；源仍无规格/剂型/状态（字段未变）；无字段级 diff | 是*（data.gov.hk T&C；仅名称/成分层 + 署名） | **中（可 1–2 周后再手工核）**：lastUpdate 12-11（11 天），不定期；12-17 刚刷新 +121（XML +21%）；无自动 fetch，需人工下载 XML |
| **FR** | 15,799 | **15,884** | **+85** | 11 个 BDPM 文件全量（CIS_bdpm 15,884 行）；新快照状态 active 13,631 / discontinued 1,250 / withdrawn 999 / unknown 4；无字段级 diff 报告 | 是（Licence Ouverte 2.0；署名 + 更新日 + 不改含义） | **中/低（月度，下一窗口再查）**：`data_as_of=11-30`（页面日，22 天；文件条目 12-16），12-16 刚刷新；月度节奏，不急；保留更新日期/派生标注 |
| **EU** | 2,095 | **2,112** | **+17** | Union 2,112；active 1,558 / withdrawn 411 / unknown 143；components 2,195；name_key +14、name_variant +15；EMA 补充源 0 产品；无字段级 diff | 是（Union CC BY 4.0；EMA legal notice；均署名） | **高（低成本重查）**：Union 12-14（8 天）、EMA 12-16（6 天，每日 2 次重生成）；量小、许可清 → 适合优先当窗口冒烟 |
| **JP** | 12,442 | **12,590** | **+148** | 12,590 品目（替换旧 12,442）；components 10,465（旧 10,403，+62）；active 11,855 / 経過措置 735；name_key +92；无 `ingest_run`（manifest 为证）；无字段级 diff | 是（PDL 1.0；出典 + 标明修改） | **中（下一批可排）**：data_as_of 12-15（7 天），12-15 刚更；清单多期更新、许可清；更新前按官方新文件名改脚本常量（上次已做过 20261215 版） |
| **MY** | 29,956 | **30,006** | **+50** | approved 28,378（+45）/ cancelled 1,628（+5）；components 20,483（旧 19,650）；无字段级 diff 报告 | 是（CC BY 4.0；署名 + 标明修改） | **高（重查）**：每日更新，data_as_of 12-15（7 天），12-17 刚写；许可清 |
| **CZ** | 68,581 | **68,825** | **+244** | components 91,474（旧 90,981）；无组件 1,267（旧 1,424）；新成分 7；Q2 三个成分 id 复现（未合并）；无字段级 diff 报告 | 是（SÚKL 条款；署名 + 链接 + 不改含义；SPC/PIL 不发） | **中/低（月度）**：data_as_of 12-15（7 天），12-16 刚刷新；月度节奏，下一个自然月窗口再查；无组件 1,267 与 Q2 是待决策遗留，不是新版信号 |
| **LV** | 18,766 | **18,865** | **+99** | 41,008 包装→18,865 注册号；components 21,145（旧 21,033）；active 4,546 / unknown 35,369 / withdrawn 289 / discontinued 804；无字段级 diff | 是（CC0 1.0） | **高（重查）**：每日更新，data_as_of 12-16（6 天），12-16 刚写；CC0、URL 稳定、脚本可自动发现 |
| **NO** | 8,985 | **9,010** | **+25** | packages 10,877（+10）；components 12,506（旧 12,420）；active 8,811 / discontinued 160 / withdrawn 39；不存价格/SmPC 正文；无字段级 diff | 是（NLOD 2.0；署名 + 标明修改） | **中-高（半月更，已到新周期）**：data_as_of 12-08（14 天）；官方每月 1/15 更新，12-15 版可能已发（12-17 后未再核）；许可清、包小 |
| **KR** | 97,356 | **97,968** | **+612** | components 117,146；有成分 50,198 / 无成分 47,770；active 65,306 / unknown 32,662（旧 65,086 / 32,270）；manifest 新成分 48（substance 净 +1，差未核实）；无字段级 diff | 是（KOGL 제1유형；须出处） | **低（季度/年度，不优先）**：data_as_of 11-30（22 天，표준코드 季度）、成分 11-05（年度）；下次季度版再查；成分覆盖 51.2%（50,198/97,968）与 48 新成分派生缺口另列，不当新版依据 |

> 注 4：表中「上次产品数」只对 13 个 12-17 刷新市场给出（before 快照）；**AU / CN / ES / MX / SG 的「—（不计算）」不是 0，也不是 delta 0**，只是没有独立 before 口径。它们本次现查数分别是 44,794 / 145,051 / 25,395 / 10,878 / 5,511。
> 注 5：「可发布 = 是*」表示按现行许可分级的**条件性**口径，不是无条件开放；具体义务见 `docs/许可清单.md` 对应行。所有 18 个市场均为既有已上线市场，本轮没有新增市场/新语言/新许可。
> 注 6：US 的 1,622 条旧残行含在当前 112,701 里，所以「+2,522」不是「新快照净增 2,522」；新快照 kept 111,079，与旧快照残留 1,622 合计 112,701（报告口径）。

## 3. 逐源对账（`product` 现查，23 个有产品行的 source_id）

> 命令：`SELECT source_id, COUNT(*) n, MIN(retrieved_at), MAX(retrieved_at) FROM product GROUP BY source_id;`。全部 23 个来源合计 **736,189**。`ingest_run` 最新成功 run 的 `rows_kept` 仅作对照，**不是本表的产品数**。

| source_id | 市场 | product 行数 | source.retrieved_at | source.data_as_of | 最新成功 ingest_run（rows_kept） | 备注 |
|---|---|---:|---|---|---|---|
| `openfda_ndc` | US | 112,701 | 2026-12-16 | 2026-12-16 | `openfda_ndc-2026-12-16`（111,079） | DB 多 **1,622** 条旧快照残留（product.retrieved_at=2026-10-25） |
| `dmd` | GB | 61,332 | 2026-12-16 | 2026-12-14 | `dmd-2026-12-16`（61,332） | 另 `manual_seed` 3（2026-10-26）→ GB 61,335 |
| `hc_dpd` | CA | 44,029 | 2026-12-16 | 2026-12-15 | `hc_dpd-2026-12-16`（44,114） | `rows_kept` 比 DB 多 85，报告未解释 |
| `artg_export` | AU | 32,904 | 2026-10-29 | 2026-10-28 | `artg_export-2026-10-28`（32,904） | 主要 ARTG 产品层；无新版核实 |
| `pbs` | AU | 5,452 | 2026-10-25T21:17:54-07:00 | 2026-10-01 | `pbs-2026-10-25`（5,452） | 12-17 官方已是 schedule 4754 / 12-01 |
| `tga_cmi` | AU | 4,730 | 2026-10-26T13:07:38-07:00 | — | `tga_cmi-2026-10-26`（4,734） | rows_kept 比 DB 多 4（未解释）；只作事实/链接层 |
| `artg_detail` | AU | 1,559 | 2026-10-26 | — | 无 `ingest_run` | 公开摘要事实字段；live（产品行 retrieved_at 为 2026-10-26T13:41:50-07:00） |
| `artg_enrich` | AU | 144 | 2026-10-26 | — | 无 `ingest_run` | 名称匹配补全 |
| `manual_seed` | AU 5 / CN 3 / GB 3 | 11 | 2026-10-26（三市场同） | — | 无（人工种子） | 合计 11；AU 5 + CN 3 + GB 3 |
| `cima` | ES | 25,395 | 2026-10-25 | — | `cima-2026-10-25`（25,293） | 另有 `cima_combo_fix-2026-10-27`（102）→ 25,293+102=25,395；product max retrieved 10-27 |
| `cofepris_mx` | MX | 10,878 | 2026-10-25 | — | `cofepris_mx-2026-10-25`（10,878） | 6 个 CC-BY 回填源 0 产品，未列；只回填强度/佐证 |
| `nhsa` | CN | 145,048 | 2025-04-04 | 2025-04-04 | `nhsa-2025-04-04`（146,344） | 最新 run（2026-10-25 执行）rows_kept 比 DB 多 1,296；库内 `cleanup_cn_deleted_product` 表 **1,296 行**（数量吻合，本轮未进一步核因果）；另 `manual_seed` 3 → CN 145,051 |
| `tfda_tw` | TW | 17,179 | 2026-12-17 | 2026-12-16 | `tfda_tw-2026-12-16`（17,885） | rows_kept − 706 无组件丢弃 = 17,179（报告口径） |
| `hsa_sg` | SG | 5,511 | 2026-10-28 | 2026-08-07 | 无 `ingest_run` | 源数据日=2026-08-07，12-17 官方复核仍同 |
| `hk_dh` | HK | 14,056 | 2026-12-17 | 2026-12-11 | `hk_dh-2026-12-16`（14,056） | 源无规格/剂型/状态；product max retrieved 12-16 |
| `bdpm_fr` | FR | 15,884 | 2026-12-16 | 2026-11-30 | `bdpm_fr-2026-12-16`（15,884） | data_as_of 取页面「Dernière mise à jour 30/11/2026」；文件条目另标 12-16 |
| `eu_union_register` | EU | 2,112 | 2026-12-16 | 2026-12-14 | `eu_union_register-2026-12-16`（2,112） | 同 run 含 `ema_medicines` 交叉核对（0 产品；retrieved/data_as_of 12-16） |
| `jp_yakka` | JP | 12,590 | 2026-12-15 | 2026-12-15 | 无 `ingest_run`（历史也无） | 以 manifest / 写窗口报告为证；替换旧 12,442 |
| `my_npra_products` | MY | 30,006 | 2026-12-17 | 2026-12-15 | `my_npra_products-2026-12-17`（30,006） | — |
| `sukl_dlp` | CZ | 68,825 | 2026-12-16 | 2026-12-15 | `sukl_dlp-2026-12-16`（68,825） | 无组件 1,267；Q2 三成分 id 复现未合并 |
| `zva_lv_register` | LV | 18,865 | 2026-12-16 | 2026-12-16 | `zva_lv_register-2026-12-16`（18,865） | 41,008 包装聚合 |
| `dmp_fest` | NO | 9,010 | 2026-12-16 | 2026-12-08 | `dmp_fest-2026-12-16`（9,010） | 10,877 包装；XML HentetDato 12-08 |
| `hira_kr_medprice` | KR | 97,968 | 2026-12-17 | 2026-11-30 | `hira_kr_medprice-2026-12-17`（97,968） | 成分数据日 11-05；成分覆盖 51.2% |

> 另：`eu_union_register` 同市场的 `ema_medicines` source 行 0 产品；`source` 表 48 行中其余行是别名、ATC、分类或零产品补充源，不是市场产品数来源。

## 4. 对账差异 / 数据质量缺口（不掩盖）

1. **`docs/许可清单.md` 计数过期（未改；不在本工位写范围）**：清单最后核对 2026-11-30，之后 12-17 DATA-3 刷新了 13 个市场，以下文字数已落后于 DB。**本矩阵的「本次产品数」一律用 DB 现查，不用清单旧数；许可分级仍沿用清单**：

   | 市场 | `docs/许可清单.md` 现文数字（多为 11-30 或入库时点） | 2026-12-22 DB 现查 | 说明 |
   |---|---:|---:|---|
   | US | 110,179 | 112,701 | 含 1,622 旧残行 |
   | GB | 61,048（dmd） | 61,332（dmd）/ 61,335（GB 含 seed 3） | — |
   | CN | 146,344（nhsa 快照） | 145,048（nhsa）/ 145,051（含 seed 3） | 差额与 `cleanup_cn_deleted_product` 1,296 行吻合 |
   | ES | 25,293 | 25,395 | — |
   | CA | 43,847 | 44,029 | — |
   | HK | 13,935 | 14,056 | — |
   | FR | 15,799 | 15,884 | — |
   | EU | 2,095 | 2,112 | — |
   | CZ | 68,581 | 68,825 | — |
   | LV | 18,766 | 18,865 | — |
   | NO | 8,985 | 9,010 | — |
   | JP | 12,442 | 12,590 | — |
   | MY | 29,956 | 30,006 | — |
   | KR | 97,356（Route B 行） | 97,968 | — |

   （TW / SG / AU 的清单行未写具体引用产品数，或写出值已与本次相符；MX 10,878 与 SG 5,511 与 DB 相符，未列。）**建议单开文档同步任务更新 `docs/许可清单.md` 的计数（不改许可结论）**；本轮不碰。
2. **`ingest_run.rows_kept` ≠ `product` 行数**：US（111,079 vs 112,701，+1,622 旧残行）、CA（44,114 vs 44,029，-85，未解释）、TW（17,885 vs 17,179，-706 无组件丢弃）、CN（146,344 vs 145,048，-1,296 清理表）、AU CMI（4,734 vs 4,730，-4 未解释）。**不得把 rows_kept 当产品数**；本报告已统一用 DB `COUNT(*)`。
3. **`source.retrieved_at` 语义不一致**：CN 行是 2025-04-04（看起来写的是快照日，`ingest_run` 为 2026-10-25）；TW/HK 的 source 是 12-17、产品最大 12-16（北京时间跨日/补写）；ES source 10-25、产品最大 10-27（另有 `cima_combo_fix` 102）；US 产品 retrieved_at 跨 10-25 与 12-16。**源级字段不等于「每个产品行的抓取日」**。
4. **无字段级变化历史**：DATA-3 只留下计数/状态分布/组件与 name_key 净增，没有对每个字段逐项 before/after；本报告「字段变化摘要」只写报告里能核到的，**不声称「字段完全没变」**。若要把 NEXT-9 做成长期自动表，需要从下一次写库开始保存每源 before/after 计数 + 字段空值率/结构哈希。
5. **官方新鲜度未在 12-22 全部重测**：12-17 的探测是针对当时官方页面的实测；12-18～12-22 可能又有新版。本矩阵「值得更新」是**排期建议**，真正更新前仍需按 `market-ingest` 在写窗口先做只读 HEAD/小样本确认，再按许可执行。**没有自动把 12-17 的「未见新版」当永久结论**。
6. **ML/AU 特殊**：`markets.json` AU 主 `source_id=artg_index` 没有产品行（实际产品在 `artg_export` 等 6 源），自动生成矩阵时若只 `JOIN markets.source_id` 会漏掉 44,794 中的大部分；本报告按市场 `country`/`region` 聚合解决。
7. **NL 不在 18 个市场内**：截至 2026-12-22，`product` 无 NL 行（0），未入库/未上线/未开 `nl`；`cbg_meb_nl` 不在 `source` 表（48 行未含它）。12-22 复审详见 `reports/2026-12-22-followup-nl.md`。

## 5. 是否值得落表 / 落页（NEXT-9 下一步评估，仅建议）

- **可以先自动化（只读）**：市场注册表 + 按市场/源 `COUNT(*)` + `source.retrieved_at/data_as_of` + 最近成功 `ingest_run`。这些可直接由 `data/markets.json` + `data/drugs.db` 生成；但**「上次产品数」必须先持久化 before 快照**（本次只有 12-17 报告里的临时快照，不能倒推 5 个未刷新市场的历史）。
- **不能自动拍的**：`是否值得更新` 里的官方最新版判断需要每次实测官方（或读带时间戳的探测缓存）；`许可是否允许` 是法律/口径结论，必须来自 `docs/许可清单.md` 的人工核对，不该由抓取脚本自动改。建议展示时带「探测时间 + 数据日 + 许可结论日期」。
- **不建议现在就落公开页/改公开口径或写库**：NEXT-9 当前只要求先只读生成；本矩阵的许可列是内部摘要，公开页若直接展示「允许发布/不值得更新」会引入新的口径风险。建议先作为内部报告/内部只读表使用，待 Lead 验收后再决定是否落表或页面。
- **如果下一轮继续**：优先补 (i) `docs/许可清单.md` 计数同步（14 行旧数），(ii) 下一写窗口保存每源 before/after 与字段级摘要，(iii) 把 12-17 官方探测缓存（URL/HEAD/日期）作为可重跑输入，而不是把 12-17 的结论写死。

## 6. 可复现命令 / SQL

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
# 1) 18 市场产品数（总和应 = 736,189；EU 用 region，country 为 NULL）
& $py db/q.py "SELECT COALESCE(country, region) AS market, COUNT(*) AS n FROM product GROUP BY 1 ORDER BY n DESC"
& $py db/q.py "SELECT COUNT(*) AS total_products, COUNT(DISTINCT country) AS countries FROM product"
# 2) source 表日期与许可原文（source 表无 country 列；许可分级见 docs/许可清单.md）
& $py db/q.py "SELECT source_id, retrieved_at, data_as_of, data_as_of_note FROM source ORDER BY source_id"
& $py db/q.py "SELECT COUNT(*) AS source_rows FROM source"       # 48
# 3) 逐源产品数与抓取日范围
& $py db/q.py "SELECT source_id, COUNT(*) n, MIN(retrieved_at), MAX(retrieved_at) FROM product GROUP BY source_id ORDER BY source_id"
# 4) 最近 ingest_run（对照，不作为产品数）
& $py db/q.py "SELECT source_id, run_id, started_at, rows_in, rows_kept, status FROM ingest_run ORDER BY started_at DESC"
# 5) 异常口径抽查
& $py db/q.py "SELECT retrieved_at, COUNT(*) FROM product WHERE country='US' GROUP BY 1"
& $py db/q.py "SELECT COUNT(*) FROM cleanup_cn_deleted_product"   # 1296
& $py db/q.py "SELECT COUNT(*) AS nl_products FROM product WHERE country='NL'"  # 0
```

- 只读连接：`sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)`（`db/q.py` 已用 `mode=ro`）。
- 市场注册表：`data/markets.json`（`updated=2026-12-17`，18 条）——本报告没有修改。
- 许可来源：`docs/许可清单.md`（最后核对 2026-11-30；分级/义务/证据列未改）；数据计数为 2026-12-22 DB 现查，两者差异已在 §4 明示。
- 历史口径：`reports/2026-12-17-data3-write-window.md`、`reports/2026-12-17-data3-write-window-phase2.md`；官方新鲜度：`reports/2026-12-17-data3-freshness-audit.md`、`reports/2026-12-17-data3-freshness-followup.md`。
- 本次未改：`data/drugs.db`、`data/markets.json`、`docs/许可清单.md`、`site/build.py`、`site/dist`、`docs/谷段需求队列.md`、`CHANGELOG.md`。未 commit/build/发布。
