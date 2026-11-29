# 香港（HK）繁中商品名源调研（data-scout，只读，2026-11-30）

> **结论：没有找到「开放许可 + 可批量 + 商品级 + 带 HK 注册号」的繁中商品名源。** 现库 HK **13,935** 个产品、注册号（`HK-xxxxx`）**13,935 个全有**、商品名 **0 条汉字**（`name_key.script` 全 `latin`）；三个现实候选（藥物辦公室說明書/包裝、醫管局藥物名冊、澳門 ISAF 反向）全部不满足「可批量 + 许可清楚」，另两个（台灣 TFDA、WHO INN/Wikidata）只能补**成分**中文名、不能当 HK **商品名**。
> **建议：默认维持现状（英文注册名 + 中文成分名 + 页面明示「官方名單只提供英文」）；HK 繁中商品名若要上站，必须由人拍板 —— 需要人定的三件事见 §4。**
> 本轮**不申请、不发信、不下载大文件、不抓批量、不写库**；未对包装/说明书逐条抽样；未使用任何第三方商业库。

## 1. 现库事实（2026-11-30 只读现查）

| 项 | 现查值 | 说明 / SQL |
|---|---|---|
| HK 产品数 | **13,935** | `SELECT COUNT(*) FROM product WHERE country='HK';` |
| 注册号（`approval_id`） | **13,935 个，唯一 13,935** | `SELECT COUNT(*), COUNT(approval_id), COUNT(DISTINCT approval_id) FROM product WHERE country='HK';` — 格式 `HK-58956`，可作对齐锚点 |
| 商品名（trade） | **13,935 行 / 唯一 `name_key` 11,257** | `SELECT COUNT(DISTINCT n.key_id), COUNT(*) FROM product_name n JOIN product p … WHERE p.country='HK';` — 一个注册号一条商品名；重名合并为 11,257 个 key |
| 原始名变体 | **35,917 行，含汉字 0** | `name_variant` join HK；正则 `[\u3400-\u4dbf\u4e00-\u9fff]` 命中 0 |
| `name_key.script` | **13,935 条商品名行全 `latin`（唯一 `name_key` 11,257 个）/ `han` 0** | 与 data.gov.hk「English Only」一致 |
| 成分行 | 22,302 行（**0 个产品无成分行**） | `product_component`；中文侧现在只有 `substance.inn_zh`（与市场名无关） |
| 对照 TW（同语言不同市场） | **16,453 行汉字名** | 说明「繁中界面 ≠ 有 HK 繁中商品名」；TW 名不能搬到 HK |

> 结论：**HK 侧缺口是「商品名」这一层，不是成分层**；注册号可对齐（这是好消息），但**没有合法的繁中名来源**（这是卡点）。

复跑脚本：`.tmp/data-scout/hk_name_probe.py`、`.tmp/data-scout/hk_name_probe2.py`（均 `sqlite3.connect('file:data/drugs.db?mode=ro', uri=True)`，不写库）。

## 2. 官方源复核（2026-11-30 现查，均为「无中文名字段」）

| 源 | 现查结论 | 证据 |
|---|---|---|
| data.gov.hk 数据集 `hk-dh-dh_do-hk-dh-do-pharmaceutical-product` | 资源名 **“List of Registered Pharmaceutical Products (English Only)”**、`inLanguage=English`、`schema=DrugList.xsd`；notes 列 name / holder / permit no / legal classification / active ingredient(s)（2026-11-17 起加 legal classification），**无中文字段** | CKAN `package_show` API 现查：<https://data.gov.hk/en-data/api/3/action/package_show?id=hk-dh-dh_do-hk-dh-do-pharmaceutical-product> |
| 衞生署藥物辦公室「香港註冊藥劑製品搜尋」 | 页标题「香港註冊藥劑製品搜尋（**只提供英文版本**）」；搜尋表单只有 productName / activeIng / certHolder / HK 註冊編號，无中文名输入或字段 | <https://www.drugoffice.gov.hk/eps/do/tc/consumer/search_drug_database.html> |
| 藥物辦公室「註冊藥劑製品名單」 | 页标题「註冊藥劑製品名單（**只提供英文版本**）」「註冊藥劑製品名單 (只限英文)」 | <https://www.drugoffice.gov.hk/eps/do/tc/consumer/news_informations/reListRPP.html> |
| data.gov.hk 其它数据集 | CKAN `q=pharmaceutical` → **只有 1 个数据集**（即上表那个）；`q=drug` 13 条按标题/notes 抽查无药品中文名数据集 | <https://data.gov.hk/en-data/api/3/action/package_search?q=pharmaceutical&rows=30&fl=name,title> |

**由此确定：现有官方开放数据通道（data.gov.hk + 藥物辦公室网页）都不提供繁中商品名，且 XML 字段结构里没有该字段。**

## 3. 候选评估（2–3 + 2 个对照；四维 = 许可 / 字段 / 批量 / 风险）

| # | 候选 | 许可 | 字段（含注册号可对齐？） | 批量可得性 | 风险 | 结论 |
|---|---|---|---|---|---|---|
| A | **衞生署藥物辦公室：產品說明書 / 包裝標籤**（官方页与厂商文书，香港包装常见中英并列） | 🔴/🟡 **未找到再发布许可**：药物办公室站点版权 + 各注册持有人版权；未见 open data 或可批量再发布条款 | 中文商品名**常有但不保证**——`《藥劑業及毒藥規例》` 标签规定只要求标示名称/成分/注册号等，**未要求商品名中英双语**（只有用量/用法/频次等须中英清晰；配发标签可「中文或英文」）；可对齐的是**注册号**，但中文名本身需从文书抽取 | **无批量包**：最多 ≈1.4 万份逐份 PDF/标签，需下载 + OCR/解析；本轮未抽样，覆盖率未知 | **高**：版权不清、覆盖率未知、易错配（同名不同产品）、工程重 | 🔴 **本轮不采用**（只可人工抽样核对，不能做批量映射） |
| B | **醫院管理局藥物名冊（HA Drug Formulary）** | 🔴 页脚 **© Hospital Authority. All rights reserved**；非开放许可 | **英文通用名/品牌名**（如 `ABATACEPT`、`ADALIMUMAB (HUMIRA / AMGEVITA / HYRIMOZ)`），**无 HK 注册号**；自费药物名单同样只有英文通用名 | 无导出/API；且只覆盖公立医院名册（远小于 13,935） | 中-高：非商品名、无法按注册号对齐、许可不明 | 🔴 **不作源**；连「英文名→中文通用名」都用不上（覆盖窄） |
| C | **澳門 ISAF「澳門特區藥品」查詢（反向映射）** | 🟡 **无批量再发布许可**：2026-11-18 书面答复——资料只在药监局网站查询页发布、「**并未计划以其他方式发布资料**」（`docs/跟进提醒.md`）；网站版权保留 | 中文/葡文/英文商品名 + **澳門**註冊編號；**注册号体系与 HK 不同，不能按注册号对齐**，只能按品牌名/INN 模糊对齐 | **不可批量**：Next.js 动态检索、未发现公开 API（`reports/hk-mo-audit.md` §2） | **高**：许可 + 对齐 + 抓取灰区（三重） | 🔴 **不能作 HK 繁中名来源**；只保留链接层（已随 v0.15.0 上线） |
| D | 台灣 TFDA 許可證資料集（对照） | ✅ OGDL v1.0（已入库 `tfda_tw`） | 中文品名 + **台灣**許可證字號；已入库 **16,457 产品 / 16,453 行汉字名** | 可批量（已批量） | 低（许可），但**市场不对**：TW 注册号 ≠ HK 注册号，中文名也不同（如 TW「普拿疼」/ HK「必理痛」类差异） | ⚪ **不能替代 HK 源**；只证明「同语言 ≠ 同市场名」 |
| E | WHO INN 中文名（已在仓 `data/who_inn_names.csv`）/ Wikidata 中文标签（对照） | WHO INN = CC BY-NC-SA 3.0 IGO（非商业 + 相同方式共享）；Wikidata = CC0 | 只有**成分通用名**，不是**商品名**；Wikidata 品牌级中文名约 28 条量级（2026-11-07 评估） | 已有/可得，但量级与语义都不对 | 低-中（许可）+ 产品层不适用 | ⚪ **只补成分中文名**；不能补 13,935 个商品名 |

> 与 2026-11-28 的评估一致（`reports/2026-11-28-lang1b-backfill-assessment.md` §2.3：官方三处 English only；HA 是英文通用名且 © All rights reserved；包装/第三方不满足开放+批量）。本轮**新增**的是：① 现库注册号 13,935 全有、可作对齐锚点；② HA 自费药物名单实测只有英文通用名、无注册号；③ 澳门「无批量许可 + 注册号体系不同」两条硬伤分开写清；④ 台湾 TFDA 只能证明「同语言不同市场」；⑤ 标签法规定位（商品名不强制双语）。

## 4. 推荐与「需要人拍板」的具体项

### 推荐（按成本/风险排序）

- **A（默认，零新源、零许可风险，现状）**：HK 继续用**英文注册名**；中文侧只给**成分中文名**（`substance.inn_zh`）；覆盖页/矩阵明示「HK 官方註冊名單只提供英文、不含中文商品名」。→ **不需要任何改动，也不新增名字行**（对索引零压力）。
- **B（若产品坚持要繁中商品名）**：由人批准，向**衞生署藥物辦公室**发正式书面数据申请，索取「**HK 註冊編號 ↔ 中文商品名**」对照（登记证书本身中英双语，数据在官方手里），并明确再发布范围（按 data.gov.hk T&C 或书面许可 + 署名）；同时问一句**能否直接在 `DrugList.xml` 增补中文字段**（最小工程、可长期自动更新）。
- **C（不推荐）**：说明书/包装 PDF 抽取（覆盖未知、版权不清、工程重）；第三方商业药品库（不付费、许可不明）；澳门反向（无许可 + 不可按注册号对齐）。**均不采用。**

### 需要人拍板的三件事（本工位不替人定）

1. **是否接受「HK 无繁中商品名」的现状**（= 方案 A，零成本）。
2. **若要做：是否批准向衞生署藥物辦公室发正式数据申请？**（谁发、用哪个邮箱——是否复用 SMC 邮箱；本工位不申请、不发信。）
3. **若批准并拿到数据**：中文名入库会新增 ≈1.4 万名字行，`data/idx/core.json` 预计 **raw 88.6% / gzip 86.2%**（超 85% 线，见 `reports/2026-11-28-lang1b-backfill-assessment.md` §4）→ 是否**同版做 T10 索引按文字系统分片**；不做分片就入库，会把索引推到护栏边缘。

> 三项已按「一条建议行」追加到 `docs/谷段需求队列.md` 待办区（HK-TC1）。

## 5. 本轮未做 / 边界

- 未申请、未发信、未下载大文件、未抓批量、未写库（DB 全部 `mode=ro`）。
- 未对包装/说明书逐条抽样，因此**「中文名覆盖率」标「未抽样、待确认」**，不写成结论。
- 未使用第三方商业库 / 镜像站（含 `trial.medpath.com` 之类「港药注册记录」转载页：来源与许可均不明，按「不用第三方镜像」处理）。
- 未改 `docs/许可清单.md`（HK 现源许可结论不变：data.gov.hk T&C 🟡，§2.9）；若日后新增源，先按 §5 维护流程登记许可再入库。

## 6. 证据与复跑

- 现库：`.tmp/data-scout/hk_name_probe.py`、`.tmp/data-scout/hk_name_probe2.py`（只读）。
- 官方：CKAN `package_show` / `package_search`（上表 URL）、藥物辦公室搜尋页与名單页（上表 URL）。
- 立法会答复（标签规定，2026-07-15）：<https://www.info.gov.hk/gia/general/202607/15/P2026071500306p.htm>
- HA 药物名册 / 自费药物名单：<https://www.ha.org.hk/hadf/tc/Drug-Formulary.html>、<https://www.ha.org.hk/hadf/tc/Drug-Formulary/List-Of-Self-Financed-Items-Available-At-Ha-Pharmacy-Departments.html>
- 澳门：`reports/hk-mo-audit.md` §2、`docs/跟进提醒.md`（2026-11-18 答复）、`docs/许可清单.md` §2.9 / §3
- 前次评估：`reports/2026-11-28-lang1b-backfill-assessment.md` §2.3 / §4 / §6-L4

## 7. 一句话交接

HK 繁中商品名是**产品级缺口**：注册号可对齐，但**没有开放可批量的繁中名源**；默认维持英文名 + 中文成分名，是否向衞生署申请（以及是否同版做索引分片）**待人拍板**。
