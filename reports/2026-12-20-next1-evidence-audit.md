# NEXT-1 只读审计：产品数据证据卡（2026-12-20）

> 范围：只读审计，不实现、不改库、不 build / sync。数据库 `data/drugs.db`；现查 `product=736,189`、`source=48`、产品实际使用 **23** 个 `source_id`；现产 `site/dist/product/*.html` **145,692** 页、512 桶、`product.html`、`data/product/sources.json`（48 条）。
> 只读口径：审计开工时（约 06:42）`db/q.py:9,14` 是 `sqlite3.connect(DB)`、无 mode=ro，已报 Lead 另单修（收尾时该文件已由他工位修复，本工位全程未动 q.py）。本报告全部数字改用独立只读连接重查：`sqlite3.connect('file:data/drugs.db?mode=ro', uri=True)`。红线：只做身份/来源对应，不给用药建议、不做剂量换算、不改 collision。

## 0. 结论（先看）

- **现状是“来源署名行”，不是“数据证据卡”**：产品页已有来源名/链接、许可文本/链接、源级 `data_as_of`，但没有 **抓取日期、来源类型、字段级来源、缺值原因、源说明**；空值统一显示 `—`（没有剂量时未显示那句要求的“官方数据没有提供”）。
- **48 行 source，23 个在用**：在用来源缺 `url` 1 个（`manual_seed`，11 产品）、缺 `license` 0 个、缺 `license_url` 2 个（`manual_seed`、`nhsa`，共 145,059 产品无许可链接）、缺 `retrieved_at` 0 个、缺 `data_as_of` 6 个（**42,717 产品 = 5.8%**）。现有 `_load_source_meta` 只读 6 列，`retrieved_at` / `data_as_of_note` / `notes` 都没进产物；`sources.json` 每项仅 `name,url,license,license_url,as_of`。
- **字段缺口大头**：strength **151,710（20.6%）**、form_base **16,176（2.2%）**、release=`none` **696,331（94.6%）**、pack **196,384（26.7%）**、MAH **6,625（0.9%）**、approval_id **9,100（1.2%）**、status=unknown **103,583（14.1%）**。这些数字混着“源没这列 / 本站没解析/没映射 / 单条未记载”，**不能统称官方没提供**。
- **已有派生，但库里没有逐字段 provenance 列**：`product` / `product_component` schema 均无 `source/method/confidence` 字段。仅 `product.note` 留有 **702,551 行（95.4%）**非空自由文本（TW 8,241 行有 `規格來源:name_parse/...`，KR 写明“无成分码/未映射”），`corroboration` 有 **6,078 行 / 5,934 产品**（MX 强度回填全在其中）；但两个产品页 loader 都不读 `note`/`corroboration`，用户看不到。
- **先做 v1 最小切片**：新增一份策展的 `data/source_evidence.json`（23 个在用来源的 kind / identifier label / 缺值原因 / 公开 scope），前端用它把 **源级证据卡 + 缺值三分文案** 同时上静态产品页、长尾页与成分页 D7；**逐产品、逐字段的 provenance（规则、置信度、回填来源）留 v2**。v1 不改 DB、不改 ETL 规则，不碰首页。
- **直接可派的 2 个任务**：A=backend 写 metadata JSON + 测试 + 许可文档同步；B=frontend 消费 JSON 改造页面 + 11 语 + 验收。大风险是静态产品页 **145,692 页全变 → 一次发布预计 >50k PUT，须 Lead 批准与 `-DryRun`**。

## 1. 产品页现状（源码 + 现产物）

- 静态页：`site/build.py:19098-19126 build_product_pages` → `19034-19095 _product_page_body`；数据来自 `18909-18948 _load_product_details`（每产品取首个 component 的 INN/strength、首个主 trade name；复方只显示首成分，不是完整配方）与 `18899-18906 _load_source_meta`（只查 `source_id,name,url,license,license_url,data_as_of`）。
- 静态页实际行（`19076-19095`）：h1 商品名（无则 INN/pid）、市场+状态、KR 提示；`<dl class="pdl">` 内：INN、Strength、Dosage form、Release、Pack size、MAH、Registration/approval no.、Data as of、Source · Licence；随后“不可互换”notice、其他市场同名/同成分列表、品牌页/成分页入口。
- 现在真正展示的来源证据：`asof` = `source.data_as_of[:10]`（空显示 `—`）；来源名优先链 `product.source_url`，否则 `source.url`；许可有 `license_url` 才成链，否则纯文本；`license_url` 缺失时没有提示。`retrieved_at` 未选中、不展示。
- 空值：static `strength/form/release/pack/mah/asof` 空 → `—`；`approval_id` 空 → `product.no_approval`（en `not recorded` / zh `未记录`）；`release='none'` 也显示 `—`。无“官方未提供 / 未解析 / 未知”区分；static 的 status 用 `_status_span_html` 本地化（`18277-18288`），剂型用 `_form_display` 本地化（`17454-17463`）。
- 长尾页：`site/build.py:19129-19169 _product_longtail_page` + `19172-19229 _PRODUCT_LONGTAIL_JS`；`19232-19295 write_product_buckets` 生成 512 桶和 `sources.json`。桶字段：`c, form=(form_base or dosage_form), release=(rel or 'none'), pack, mah, approval_id, status=(st or 'unknown'), data_as_of=源级 as_of, source, name, inn, strength, name_slug, drug_slug`；**无 `retrieved_at`、无 `note`、无 provenance**。JS 读 1 个桶 + `sources.json`，每个空值经 `txt()`（`19183`）一律写 `—`。
- 长尾页与静态页的实质差异：`19199-19203` 直接打印 `rec.status` / `rec.form` / `rec.release` 原码（如 `unknown`/`tablet`，未走现有 `drug.status.*` / `form.*` 翻译）；form 取 `form_base or dosage_form`，故 HK/EU 的 static 为 `—`，长尾为 `unknown`（`product.dosage_form='unknown'`、`form_base=NULL` 的 14,056 / 2,112 条）。长尾页无来源类型、无 `data_as_of_note`（live/annual 丢失）、无字段级说明。
- 成分页现况（同属 NEXT-1，先给接口）：`17512-17516` 读 `data_as_of`/`data_as_of_note`，`17974-17988` 每市场源名最多 2 个且截到 34 字、日期取最新 2 个；`19988-20012` 的 `.mkmeta` 仅一行，移动端隐藏（`10607`）；无来源链接/许可/来源类型/retrieved_at，强度缺口语是 `some records have no stated strength`，不是“官方未提供”。

## 2. 来源元数据现查

### 2.1 `source` 48 行 / 在用 23 源缺失

| 范围 | 行 | name缺 | url缺 | license缺 | license_url缺 | retrieved_at缺 | data_as_of缺 | data_as_of_note缺 | notes缺 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 全表 source | 48 | 0 | 3 | 2 | 13 | 2 | 29 | 29 | 2 |
| 被 product 使用 | 23 | 0 | 1 | 0 | 2 | 0 | 6 | 7 | 0 |

- 在用 23 源：`nhsa 145,048 / openfda_ndc 112,701 / hira_kr_medprice 97,968 / sukl_dlp 68,825 / dmd 61,332 / hc_dpd 44,029 / artg_export 32,904 / my_npra_products 30,006 / cima 25,395 / zva_lv_register 18,865 / tfda_tw 17,179 / bdpm_fr 15,884 / hk_dh 14,056 / jp_yakka 12,590 / cofepris_mx 10,878 / dmp_fest 9,010 / hsa_sg 5,511 / pbs 5,452 / tga_cmi 4,730 / eu_union_register 2,112 / artg_detail 1,559 / artg_enrich 144 / manual_seed 11`。
- 缺 url：`manual_seed`（11）；缺 license_url：`manual_seed`（11）、`nhsa`（145,048）；缺 data_as_of 的 6 源：`cima 25,395`、`cofepris_mx 10,878`、`tga_cmi 4,730`、`artg_detail 1,559`、`artg_enrich 144`、`manual_seed 11`（合计 **42,717 = 5.8%**）。其中 `live` 四源 = 31,828 产品，`annual` 一源 = 10,878；现有页面把 live/annual 全显示成 `—`。
- 所有在用来源 `notes` 非空，但它是内部笔记（夹 ETL 日期、别名、待确认口径），**不得原样上公开页**；应另建可公开、可翻译的 `scope_key`。
- 产品级 `product.retrieved_at`：**0 行空**；但与 `source.retrieved_at` 字符串不同 **78,547 行**，截到日期仍不同 **32,959 行**（TW 17,179、HK 14,056、US 1,622、CIMA 102）。US 1,622 是 2026-10-25 旧快照残留；TW/HK 是抓取日比源日差一天。**“抓取日期”必须用每条产品的 `product.retrieved_at`，不能拿 `source.retrieved_at` 顶替**。
- 文档漂移（矛盾已记）：`docs/许可清单.md:194` 仍写 KR `97,356 / 50,533 / active 65,086 / unknown 32,270 / retrieved_at 2026-11-22 / data_as_of 2026-08-31`；现库是 **97,968 / 50,198 / 65,306 / 32,662 / 2026-12-17 / 2026-11-30**（`docs/每日开工卡.md:48` 的 50,198/97,968 与现库一致）。`data/markets.json` 的 TW/HK/NO 说明日期也仍是旧快照（如 TW 写 2026-10-22，`source.data_as_of=2026-12-16`；HK 写 2026-10-23，库为 2026-12-11；NO 写 2026-11-10，库为 2026-12-08）。任务 A 应以 DB/source 为准同步，不照抄 notes。

### 2.2 字段缺口（总体 + top 市场/来源）

口径：strength 空 = 无任一 `product_component.strength_value IS NOT NULL`；form = `form_base` 空；release 空 = `release='none'`；其余空 = NULL/TRIM 空；status = `unknown`。SQL 见 §7。

| 范围 | n | strength | form_base | release none | pack | mah | approval_id | status unknown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **全体** | **736,189** | **151,710 (20.6%)** | **16,176 (2.2%)** | **696,331 (94.6%)** | **196,384 (26.7%)** | **6,625 (0.9%)** | **9,100 (1.2%)** | **103,583 (14.1%)** |
| CN | 145,051 | 5,101 (3.5%) | 0 | 137,762 (95.0%) | 3 | 0 | 1 | 0 |
| US | 112,701 | 13,692 (12.1%) | 0 | 105,751 (93.8%) | 411 | 0 | 0 | 0 |
| KR | 97,968 | 47,770 (48.8%) | 0 | 94,710 (96.7%) | 3,576 | 0 | 0 | 32,662 (33.3%) |
| CZ | 68,825 | 5,165 (7.5%) | 0 | 62,393 (90.7%) | 1 | 195 | 0 | 0 |
| GB | 61,335 | 9,782 (15.9%) | 3 | 56,593 (92.3%) | 61,335 (100%) | 0 | 1 | 0 |
| HK | 14,056 | 14,056 (100%) | 14,056 (100%) | 14,056 (100%) | 14,056 | 0 | 0 | 14,056 (100%) |
| AU | 44,794 | 6,427 (14.3%) | 5 | 42,533 (95.0%) | 18,422 (41.1%) | 4,730 | 10 | 37,634 (84.0%) |
| MY | 30,006 | 22,510 (75.0%) | 0 | 29,420 (98.0%) | 30,006 (100%) | 0 | 0 | 0 |
| MX | 10,878 | 7,046 (64.8%) | 0 | 10,787 (99.2%) | 10,878 (100%) | 30 | 0 | 4,363 (40.1%) |
| JP | 12,590 | 3,585 (28.5%) | 0 | 12,590 (100%) | 12,590 (100%) | 1,591 | 0 | 0 |
| EU | 2,112 | 2,112 (100%) | 2,112 (100%) | 2,112 (100%) | 2,112 (100%) | 1 | 78 | 143 (6.8%) |

- top 5 来源与 top 5 市场一一对应：`nhsa`（CN）、`openfda_ndc`（US）、`hira_kr_medprice`（KR）、`sukl_dlp`（CZ）、`dmd`（GB）；其余高缺口：LV unknown 14,721（78.0%）、NO approval 9,010（100%）、ES pack 25,395（100%）、SG pack 5,511（100%）、`tga_cmi` strength/pack/MAH/status 均 4,730（100%），approval 缺 5、form_base 有值。
- strength 151,710 = **76,020 条产品完全没有 `product_component` 行** + **75,690 条有 component 但 `strength_value` 全空**；`product_component` 共 930,824 行，其中 `strength_value` 空 128,296 行。release=`none` 只表示未记录释放机制（`site/build.py:19327` 注释明说），不能当“官方明确非缓释”；有值仅 ER 25,384 / DR 13,270 / MR 1,204（共 39,858）。form_base 空 16,176，而原始 `dosage_form` 仅 1 行空——多数是 `unknown`，不是空。
- 现查 `product.source_id` distinct = **23**（派单估“约20”偏少）；`source=48` 行；产品数 736,189 与 `docs/现状.md` 一致；静态产品页 145,692 与现状一致。

## 3. 现有“解析/派生”证据（只列可查到的）

- **TW 规格来自品名解析**：`etl/ingest_tw_tfda.py:24-25,423,671-695`——单成分且 `medium` 才写；现库 17,179 产品中 8,209 有 strength（47.8%），这 8,209 全部对应 `product.note` 的 `規格來源:name_parse/medium`；note 共 8,241 行带 name_parse（含 32 条 low，low 未写入强度）。页面只显示数值，不显示“来自品名解析、置信度有限”。
- **FR 品名补足规格**：`etl/markets/fr.py:1420-1438`（composition 无剂量且单成分、品名只有唯一规格才补；`strength_source` 只在内存，不落库）。现库 FR 15,884，有 strength 13,921（87.6%）、缺 1,963；`docs/archive/handover/交接-20261113.md:34` 记录当时 1,987/15,799 来自品名补足——历史值，现库无逐行标记，无法重算。
- **JP 剂型从品名派生 + 识别码语义**：`etl/markets/jp.py:34-35,434,1275-1282,1502-1505`——品名尾缀优先、`区分` 兜底；现库 12,590 全有 form_base，其中 `other` 1,691（13.4%），但“名派生 vs 区分兜底”的逐条方式未保存。**JP 的 `approval_id` 12,590 行全部是 `薬価基準収載医薬品コード`（医保收载代码），不是批准号**；现页却标 `Registration / approval no.`（例 `site/dist/product/JP-1115403D3019.html`），v1 必须改标签，别把它当批准号。
- **MX 规格多为回填**：`etl/ingest_mx.py:6` 及 `docs/许可清单.md:62` 明说 COFEPRIS 注册清单无浓度列；现库强度 3,832/10,878（35.2%，缺 7,046）。这 3,832 个全部在 `corroboration` 有记录：`etl/ingest_mx.py` 3,123（ISSSTE/PROFECO）、`etl/ingest_mx_ccby.py` 584 个 distinct 产品、`etl/ingest_mx_pervolume.py` 125（合计 3,832）。`ingest_mx_ccby.py:18-22` 明说 `product.source_id` 仍写 COFEPRIS，浓度出处写 `corroboration`；现产品页只链 COFEPRIS，不显示回填来源。
- **KR 无成分码/规格留空**：`etl/ingest_kr.py:14-21,466-475`；现库有组件 50,198/97,968（51.2%），strength 缺 47,770（48.8%）；`product.note` 有“HIRA 无成分码（成分覆盖 52.0%，本品目未映射，留空不猜）”。`approval_id` 97,968 行是 품목기준코드（品目码）、非 허가번호，static 已把标签改为 `product.item_code`（`site/build.py:19070-19075`）；status 只有 active 65,306 / unknown 32,662，unknown 是“不在 HIRA 药价表”，**不是撤销批文**。
- **其他派生（旁证）**：NO 9,010 条源里只有活动条目，现库 active 8,811 / discontinued 160 / withdrawn 39 是包装级下线标记派生（`data/markets.json:674`）；无注册号、`approval_id` 全空（`etl/ingest_no.py:70,865`）。US 状态由 `listing_expiration_date` 与 today 比较得 active/discontinued（`etl/ingest_openfda_ndc.py:316-319`）。MY 剂型从商品名+通用名派生（`etl/markets/my.py:26`；`docs/许可清单.md:146`）。
- **schema 事实**：`db/schema.sql:104-148` 的 `product`（仅有 `source_id, source_url, retrieved_at, note`）与 `product_component`（仅 ord/variant/strength/ per_volume）没有任何逐字段 provenance；`substance` 有 method/confidence（`64-69`）不等于产品字段。影响：① 同一行“Strength”可能是官方字段、品名解析、回填或空，页面无法自证；② FR/JP 派生占比不可重算，MX 多源回填只能靠 corroboration 反查；③ 直接拿 `product.note` 做 UI 不可行（自由文本，TW 插入位置不同，部分写库截 500 字），v2 必须结构化。

## 4. 缺值三分口径与 11 语 key 建议

**判定层级（从强到弱，禁止把本站缺口说成官方缺口）：**

| 代码 | 页面文案（en / zh） | 使用条件与现库例 |
|---|---|---|
| `source_absent` | Official data does not provide this field / 官方数据没有提供此字段 | 仅当来源字段表/许可登记/ETL 头注释明说没有该列：HK strength/form/release/pack/status（`许可清单.md:98,100`；14,056）；EU strength/form/release/pack（`schema.sql:24`；2,112）；AU `artg_export` status（`:79`；32,904）；NO approval（`:70,865`；9,010）；KR 허가번호/在售状态（`:14-20`；品目码≠批准号）；JP pack 与“批准号”（`jp.py:27-28`；12,590；品目码标签见下）；MX 只能限定为“COFEPRIS 主清单无浓度列”，不可泛称所有官方数据 |
| `not_parsed` | Not parsed by this site (the source may contain it) / 本站尚未解析（来源可能提供此字段） | 来源有该列/可能给出，本站解析或映射不到：TW strength 空 8,970（品名解析仅 medium 写入）；KR strength 空 47,770（一般名码 join 不上，仅 51.2% 有组件）；FR strength 空 1,963（不能证明源缺，只知品名补足未命中）。这些不得写 official_absent |
| `unknown`（含 per-record 未记载） | Not recorded in the current dataset (not proof that the source lacks it) / 当前收录未记载（不等于官方未提供） | 默认值：release=`none` 696,331；pack/mah/approval 的散点空值；AU `tga_cmi` 的 status unknown（4,730；仓内未证明是“无该列”）；US 1,622 旧快照、CIMA 102 条日期差等。KR status=unknown 另用 `product.kr_status_note` 解释“不在药价表≠撤销”，不要显示成“已注销” |

- **日期缺值另分三种**，由 `source.data_as_of_note` 驱动而非 `—`：`live`（4 源/31,828 产品）→ `product.evidence.live_no_date`；`annual`（`cofepris_mx`/10,878）→ `product.evidence.annual_no_date`；两者都不是 → `product.evidence.undated`。抓取日永远取 `product.retrieved_at`，与 data_as_of 分两行。
- **字段有值也要标派生**：仅上已证实、可按源×字段声明的：TW strength=`derived:name_parse`（medium；置信度有限，`product.note` 可验收）；FR strength 可附“可能由品名补足”仅任务级声明，逐行无法证明，v1 不显示逐行 derived；JP form=`derived:name/kubun`（全源）；MX strength 源说明“注册清单 + 补充目录回填”，逐行回填留 v2。KR item_code、JP NHI code 不是 approval no，源×字段的 `identifier_label` 必须覆盖。
- **i18n 现状现查**：`PRODUCT_I18N` 25 键 ×9 语（`site/build.py:15688-15871`）；`NB_I18N`/`MS_I18N` 另各含全部 24 个 `product.*` 键（例 nb：`product.kicker=Produktpost`, `product.summary=Én produktpost…`, `product.no_approval=ikke registrert`, `product.source=Kilde`, `product.asof=Data per`；ms：`Rekod produk` / `Sumber` / `Data sehingga` / `tidak direkodkan`）。现 `site/dist/assets/i18n.nb.js`、`i18n.ms.js` 实测含译值。注意：`_install_nb_ms`（`:8688-8703`）对缺键静默补英文且只打印数量，`_assert_i18n_complete` 只查键集；**新 key 必须显式进 `PRODUCT_I18N` 的 9 语 + `NB_I18N` + `MS_I18N`，不能靠回退**。产品页是长尾壳，语言菜单 `LONGTAIL_LANGS` 只列 9 语（`:1611-1620`），nb/ms 需靠 `?lang=nb|ms`/浏览器/localStorage 进入（仍能显示 `product.*`）；v1 不新增菜单也可，文案必须 11 语可切。

**v1 新增 key（22 个；复用现有 `product.source` / `product.licence` / `product.asof` / `product.item_code`）：**
`product.evidence.{title,source_type,retrieved_at,official,derived,not_provided,not_parsed,unknown,live_no_date,annual_no_date,undated,confidence}`；`product.kind.{registry,reimbursement,marketed,dictionary,other,unconfirmed}`；`product.scope.{registration_only,reimbursement_only,price_list_leaving}`；`product.jp_item_code`。

| 关键句 key | en（HTML 兜底也给这句） | zh |
|---|---|---|
| evidence.title | Data evidence | 数据证据 |
| evidence.source_type | Source type | 数据源类型 |
| evidence.retrieved_at | Retrieved on | 抓取日期 |
| evidence.official | Provided by the official source | 官方数据提供 |
| evidence.derived | Derived by this site | 本站解析/派生 |
| evidence.not_provided | Official data does not provide this field | 官方数据没有提供此字段 |
| evidence.not_parsed | Not parsed by this site (the source may contain it) | 本站尚未解析（来源可能提供此字段） |
| evidence.unknown | Not recorded in the current dataset (not proof that the source lacks it) | 当前收录未记载（不等于官方未提供） |
| evidence.live_no_date | Live catalogue — no single as-of date | 实时目录，无单一数据截止日 |
| evidence.annual_no_date | Annual list — no single consolidated as-of date | 年度清单，无单一汇总截止日 |
| evidence.undated | No as-of date recorded | 未记录数据截止日 |
| evidence.confidence | Confidence: {level} | 置信度：{level} |
| product.jp_item_code | NHI price-listing item code | 医保收载品目代码 |
| kind.* | Registration database / Reimbursement list / Marketed-product catalogue / Medicines dictionary / Other / Source type unconfirmed | 注册库 / 医保目录 / 在售产品目录 / 药品字典 / 其他 / 来源类型待确认 |
| scope.registration_only | Registration/listing does not prove current sale. | 登记/收载不等于当前在售。 |
| scope.reimbursement_only | Price/reimbursement listing is not a registration approval or proof of current sale. | 医保/价格目录不等于注册批文或当前在售。 |
| scope.price_list_leaving | Absence from the price list does not mean approval withdrawal or discontinuation. | 不在药价表内不等于撤销批文或停售。 |

其余 9 语（es、zh-Hant、fr、ko、ja、cs、lv、nb、ms）按同一 key 集由 frontend 补译；zh-Hant 走现有 PRODUCT_I18N 表，nb/ms 必须各自显式补，不留英文兜底。

## 5. 来源类型归类（23 个在用；证据原文/行号）

- **注册库（13）**：`sukl_dlp`（source.notes「捷克药品注册库 DLP 事实表」）；`hc_dpd`（许可:85「DPD Open API（DIN 级）」）；`artg_export` / `artg_detail` / `artg_enrich`（许可:79 / 77 / 78「ARTG Medicines / Public Summary / index enrichment」）；`my_npra_products`（许可:146「Approved / Cancelled …注册号、注册日、到期日」）；`zva_lv_register`（notes「拉脱维亚国家药品注册库」）；`tfda_tw`（名称「全部藥品許可證資料集」+ `data/markets.json:313` / `about.tw_source`，`site/build.py:1331`）；`bdpm_fr`（许可:128「上市状态/MAH/注册号」）；`hk_dh`（许可:98「註冊藥劑製品名單」）；`cofepris_mx`（许可:62「药品注册清单」）；`hsa_sg`（source.name「Listing of Registered Therapeutic Products」+ markets:350「在册名册≠在售」）；`eu_union_register`（source.notes「EU 中心审批…法律注册表」/许可:109）。
- **医保目录（4）**：`nhsa`（source.name / 许可:48「国家医保局 医保药品分类与代码数据库」）；`jp_yakka`（许可:180「医保收载品目，不是注册库」）；`hira_kr_medprice`（许可:192 + `etl/ingest_kr.py:14`「医保药价清单」）；`pbs`（许可:74「PBS…补贴处方药」）。
- **药品字典（1）**：`dmd`（source.name「NHSBSA dm+d」+ `etl/ingest_dmd.py:3`「NHSBSA dm+d Release」；dm+d=Dictionary of medicines and devices；仓内未像注册库那样明文分类）。
- **其他（3）**：`dmp_fest`（notes「处方链数据服务…只有活动条目」、许可:157 非注册库）；`tga_cmi`（notes「只覆盖有 CMI 的药品」、许可:75「CMI 目录」）；`manual_seed`（许可:92「人工核对种子…逐条来源」；无 url）。
- **待确认（2，不硬归）**：`openfda_ndc`（name/`etl/ingest_openfda_ndc.py:1`「NDC 目录」；倾向“在售/上市产品目录”，但仓内无注册库/在售类型原句）；`cima`（许可:55「CIMA（nregistro/vtm/dosis/atcs）」+ notes `live`；倾向注册库，无类型原句）。
- 计数核对：13+4+1+3+2=23。`data/markets.json` 现有 `kind` 仅 `country`/`region`（如 :9、:430），不是来源类型；`source` 表无 kind 列。v1 将以上分类写入 `data/source_evidence.json`，两项待确认先走 `unconfirmed` 并在页面显示“来源类型待确认”，等 Lead 定后再改。

## 6. v1 证据卡设计（可直接交 frontend）

**信息架构（产品页 static 与长尾同构）**：保留“身份字段” `pdl`（INN/Strength/Dosage form/Release/Pack/MAH/Identifier）；把现有 `Data as of`、`Source · Licence` 从身份 `dl` **移入紧接其后的 `<section class="evidence" id="evidence">`**，置于 `product.notice`（不可互换）和同名/同成分列表之前，不新增折叠才能看的内容。证据卡 6 行：① Source（机构+数据集，链接=产品级 `source_url` 优先、否则 `source.url`，`rel=noopener`）；② Source type（kind；待确认显示 unconfirmed）；③ Data as of（源级 `data_as_of`；空时按 note 显示 live/annual/undated）；④ Retrieved on（**产品级 `product.retrieved_at`** 日期部分）；⑤ Licence（`license` 文本；有 `license_url` 才链，无链不编）；⑥ Scope（按 `scope_key` 的限定句，如“登记≠在售”“不在药价表≠撤销”）。每条身份字段的 dd 在值为空时显示 `not_provided` / `not_parsed` / `unknown` 对应短句（不是 `—`）；字段有源级派生标签时在 dt 旁加小徽标（TW strength、JP form、JP/KR identifier label）。
**长尾数据改造**：`_load_source_meta` 增读 `data_as_of_note`（扩键 `as_of_note`），并 merge `data/source_evidence.json`（`kind`, `identifier_label`, `scope_key`, `missing`, `derived`, `public_note` 可选）；`write_product_buckets` 桶内增 `retrieved_at`（每条产品）、无其他必需新字段；`sources.json` 每项保持向后兼容的 5 旧键 + `kind/as_of_note/scope_key/missing/derived/identifier_label`；`_PRODUCT_LONGTAIL_JS` 使用新字段，不再把空值无差别 `txt()` 成 `—`，status/form/release 走现有 `drug.status.*` / `form.*` / release 标签（当前为原码）。**static**：`_load_product_details` 增选 `p.retrieved_at`；`_product_page_body` 用同一元数据渲染 evidence section 与缺值文案。**成分页**：把 D7 的 `.mkmeta` 升级为同款可见证据块/至少可点开的来源明细，显示源名全称（可链接）、kind、data_as_of（含 live/annual）、retrieved_at 最新值、licence；移动端不能只藏在被隐藏的一行省略号里。**不展示** `source.notes` / `product.note` 原文本；只展示策展的 `scope_key`/`public_note`。**不改** 首页任何模板/CSS/JS/i18n、不动 collision、不输出建议/换算。

**元数据合同（任务 A 产物，建议放新文件 `data/source_evidence.json`，避免旧 ingest `INSERT OR REPLACE source` 覆盖新列/免 DB 迁移）：**
`{"schema":1,"sources":{"hk_dh":{"kind":"registry","identifier_label":"approval","scope_key":"registration_only","missing":{"strength":"source_absent","form":"source_absent","release":"source_absent","pack":"source_absent","status":"source_absent"},"derived":{}}, "...":{}}}`。`kind ∈ registry|reimbursement|marketed|dictionary|other|unconfirmed`；`missing` 只写有证据的 源×字段，未写默认 `unknown`；`identifier_label ∈ approval|item_code|jp_item_code`（KR 现有 item_code、JP 新 jp_item_code）；`derived` 只放源级可证规则（可按字段给 `rule_key/confidence`，不伪装成逐行 provenance）。23 个在用源全要条目；48 行中未用源可暂不写，读时兜底 unconfirmed。

**可派单任务（≤2）：**
- **A · backend / 数据证据注册表（1 人，先做）**：写 `data/source_evidence.json`、`tests/test_source_evidence.py`、同步 `docs/许可清单.md`（来源类型节 + 至少修正 KR/FR 现查计数与 §2.9/§2.16 旧日期说明；不改许可结论）。验收：JSON 合法、23/23 在用 source_id 全覆盖、kind 枚举合法、待确认仅 openfda_ndc/cima、`missing` 不把 TW/KR strength 标 source_absent、单测通过；不改 DB、不 build、不发布。风险：分类口径需 Lead 确认；回滚=删 JSON/测试并回退文档。
- **B · frontend / 产品页+长尾+成分页（1 人，依赖 A）**：只写 `site/build.py`（如需 `data/i18n_zh_hant.json` 另协调，现 PRODUCT_I18N 已内联 zh-Hant，优先内联 9 语 + NB_I18N/MS_I18N）。验收：static `/product/<pid>.html` 与 `product.html?pid=` 都出现可读证据区；抽 ≥3 页 × 3 语（建议 HK/ EU 无值页、TW 派生页、MX 回填页、JP 代码页）与 DB / 许可清单逐项一致；缺字段不空白、不误称官方未提供；`nb/ms` 实显译值非英文；无首页 diff；不产生 `dose` 建议/换算；用临时 `SITE_OUT=.tmp/...` 自验（frontend 不跑生产 build），由 `release` 在批准后跑全量 build + A/A′ + 首屏/链接/sitemap + `-DryRun`。风险：145,692 静态页全部改动，预计 PUT >50k，**先让 Lead 批额度和 dry-run**；i18n 缺 nb/ms 会静默英文；长尾原码变译名可能改变既有快照断言，需同步验证；回滚=回退 `site/build.py` + A 的 JSON 后重建上一版（无 DB 回滚）。
- **v2（明确留后）**：给 product/product_component 加结构化 provenance（如 `product_field_provenance` 表：product_id/field/ord/source_id/method/rule/confidence/decided_at），ETL 写入并在产品页逐字段显示；补 FR/JP 方法计数、MX corroboration 明细、KR 成分码缺口原因；把 identifier 字段（品目码/医保码）与批准号拆开存；将 `source_evidence` 升为 DB 真源或视图。v1 不碰 schema，先发布“来源级卡 + 源×字段声明 + 三分缺值”。

## 7. 复核命令与 SQL 口径

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
@'
import sqlite3
con = sqlite3.connect('file:data/drugs.db?mode=ro', uri=True)  # 本审计全量用独立只读连接；开工时 q.py 尚未修
# 总量 / 23 源：SELECT COUNT(*) FROM product; SELECT COUNT(*) FROM source; SELECT COUNT(DISTINCT source_id) FROM product;
# 缺口定义：strength=无任一 pc.strength_value NOT NULL；release='none'；其它 IS NULL 或 TRIM=''；status='unknown'
print(con.execute("""SELECT COUNT(*),
 SUM(NOT EXISTS(SELECT 1 FROM product_component pc WHERE pc.product_id=p.product_id AND pc.strength_value IS NOT NULL)),
 SUM(form_base IS NULL OR TRIM(form_base)=''), SUM(release='none'),
 SUM(pack IS NULL OR TRIM(pack)=''), SUM(mah IS NULL OR TRIM(mah)=''),
 SUM(approval_id IS NULL OR TRIM(approval_id)=''), SUM(status='unknown') FROM product p""").fetchone())
# source 缺失：对每列 SUM(列 IS NULL OR TRIM(列)='')，全表 / WHERE EXISTS(SELECT 1 FROM product p WHERE p.source_id=s.source_id)
# 逐市场/来源：把 COUNT 与上式各 SUM 放同一 SELECT，GROUP BY COALESCE(country,region) / source_id
# 产品抓取日差：SELECT COUNT(*) FROM product p JOIN source s USING(source_id) WHERE substr(p.retrieved_at,1,10)<>substr(s.retrieved_at,1,10);
'@ | & $py -
```

- 复核补充：静态页数 `(Get-ChildItem site/dist/product -Filter *.html -File).Count` = **145,692**；桶数 `Get-ChildItem site/dist/data/product -Filter b-*.json` = **512**；`site/dist/data/product/sources.json` 的 48 项只有 5 键。TW 注：`SELECT COUNT(*) FROM product WHERE country='TW' AND note LIKE '%規格來源:name_parse%'`=8,241（medium 8,209 / low 32）；`SELECT COUNT(*) ... WHERE country='MX' AND EXISTS (SELECT 1 FROM corroboration c ...)` 可重算 3,832 与 `verified_by` 分组（3,123 / 584 / 125）。`corroboration` 总行 `SELECT COUNT(*),COUNT(DISTINCT product_id) FROM corroboration` = 6,078 / 5,934。

## 8. 外部方案检索（只作参考，不引入依赖）

- 检索词与渠道（2026-12-20，Web search）：① `data provenance card UX pattern dataset source date license schema.org Dataset`；② `schema.org Drug product dataset provenance dateModified license sourceOrganization`；③ `site:github.com provenance metadata card dataset source license component UI` + `schema.org Dataset ... documentation`。只作设计参考，不安装包/不引 JS 依赖。
- 候选 1 **Schema.org Dataset 词表**（https://meta.schema.org/Dataset ；https://schema.org/Dataset）：`sourceOrganization / license / dateModified / isBasedOn` 可对齐来源卡字段和未来 JSON-LD。**推荐只借用词表**，不做全量 JSON-LD 输出：它是 dataset 级，不是逐字段 provenance；145,692 页逐个加 Dataset JSON-LD 会增大产物，v1 用现有 HTML/dl 即可。
- 候选 2 **OASIS DPS Data Provenance Metadata 1.0**（https://docs.oasis-open.org/dps/prov-meta/v1.0/csd02/prov-meta-v1.0-csd02.pdf）：提供版本/生成期间/前版日期等正式词。**不采用**：治理/数据集交换级，过重且无 UI 组件，不能承载本任务逐字段来源；只借“区分 data_as_of 与 retrieved/生成期”的思想。
- 候选 3 **openbench-ai dataset-card 提交**（https://github.com/lakshaychhaba0001-sys/openbench-ai/commit/5e4f6fd120b95e80a696477ef6a7f1039a10306f ）：实现“所有记录共有 license/source 时先放在 dataset-card，缺失再占位”的 UX。**不采用为依赖**：benchmark 数据集 Python CLI、非前端组件、非药品逐字段；仅印证“共享元数据一卡 + 例外”的方向。结论：**自研最小静态证据卡**，无 npm/无新依赖，符合仓库内联静态约束。

## 9. 未解决 / 需 Lead 决策（≤5）

1. 两个来源类型待确认：`openfda_ndc`（倾向在售/上市产品目录）与 `cima`（倾向注册库）是否按此定稿；其余 21 个分组是否认可（尤其 `dmp_fest` 归其他、`dmd` 归药品字典）。
2. 缺值公开口径的边界：是否接受 v1 仅对 HK/EU/AU `artg_export`/NO/KR 허가번호/JP pack 等有明文证据的源×字段写“官方数据没有提供”；MX strength 是否允许带“主清单不载浓度、回填未命中”限定句，TW/KR 解析缺口一律写“本站尚未解析”。
3. JP `approval_id` 标签改为医保收载代码、KR 品目码语义是否在 v1 立即修（建议是）；是否在 v2 拆字段/改 schema（v1 不做 DB 迁移）。
4. 发布预算：静态产品页 145,692 页改模板会全量变化，单次 PUT 预计 >50,000，须按 AGENTS §6 Lead 批准并安排 release 的 `-DryRun`/当月额度核对；是否拆批或接受一次性发布。
5. `product.note` / `source.notes` 是否确认“仅内部、不上页面”，v1 用策展 scope/原因码替代；若需公开原始 notes，先做内容清理与 11 语评审。
