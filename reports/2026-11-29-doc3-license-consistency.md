# DOC-3：许可清单 HK §2.9 / KR §2.16 口径更正 + 跟进提醒今日核对（2026-11-29）

日期：2026-11-29（北京，UTC+8）｜执行：data-scout（共享任务 `task-3`）｜改动：`docs/许可清单.md`（顶部「最后核对」+ §2.9 HK + §2.16 KR）与本报告
边界：**只读查库**（`db/q.py` 的 `SELECT`，脚本内部 `mode=ro` 开库）+ 只读看现站产物 `site/dist/`；**未写 `data/drugs.db`、未改 `data/`、未 build、未发布、未 commit**；`docs/谷段需求队列.md` 未动。

## 0. 结论先行

| # | 事项 | 结论 |
|---|---|---|
| 1 | **DOC-3 两处口径债** | **已更正**：§2.9 HK「页面不启用 / 暂不对外 / About 待补」→ **已启用（v0.9.0，2026-10-30）**；§2.16 KR「均未接入」→ **Route B 已接入 v1.2.0（2026-11-22）**，Route A 仍标未接入（不夸大）。共 **14 处改动**（顶部 1 + §2.9 五句 + §2.16 八句），见 §2 / §3 |
| 2 | **许可结论本身** | **未改**。HK 仍 🟡（DATA.GOV.HK T&C：可免费再使用、须署名、不暗示背书）；KR Route B 仍 ✅（공공누리 제1유형：可商用、可演绎、须出处）；Route A 仍 ✅「이용허락범위 제한 없음」但卡账号。本轮只把「接入/发布**现状**」改成与现库/现站一致，**没有做任何「可以再发布」的新推断**；展示范围沿用既有决定（HK 见 `reports/hk-market-enable.md`，KR 见 `reports/2026-11-22-v112-kr-market.md`） |
| 3 | **数字复核（现查，不照抄旧报告）** | 现库 **731,078 产品 / 18 市场**；HK **13,935**（`source_id` 全 `hk_dh`、`status` 全 `unknown`、成分行 0 条带规格）；KR **97,356**（`source_id` 全 `hira_kr_medprice`；active **65,086** / unknown **32,270**；成分 117,500 行覆盖 50,533 品目 = **51.9%**） |
| 4 | **跟进提醒今日核对** | **今天没有到期节点**（上海下一节点 2026-12-24；NL CBG-MEB 复审 12-09；KR 咨询信仍未发送）→ 按 `docs/跟进提醒.md` 「未到期不动作」规则，**台账未改**，**不催办、不标完成** |
| 5 | **仍缺口** | HK 繁中名待人拍板（现库 13,935 条商品名 **100% latin / 0 条 han**）；KR 英文名 / 成分补齐需 Route A（账号墙）；另有 **4 处同类口径漂移本轮按范围未动**，见 §5 |

一句话：**两处「未启用/未接入」的旧话已经和现库现站对齐，许可结论一个字没动；今天没有到期申请，台账不动。**

## 1. 现查证据（命令 + 输出）

统一前缀：

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
```

### 1.1 `product` 现查：总量与 HK / KR

```powershell
& $py db/q.py "SELECT country, COUNT(*) AS n FROM product GROUP BY country ORDER BY n DESC"
& $py db/q.py "SELECT COUNT(*) AS total_products, COUNT(DISTINCT COALESCE(country, region)) AS markets FROM product"
& $py db/q.py "SELECT country, COUNT(*) n, SUM(status='active') active, SUM(status='unknown') unknown FROM product WHERE country IN ('HK','KR') GROUP BY country"
& $py db/q.py "SELECT country, source_id, COUNT(*) n FROM product WHERE country IN ('HK','KR') GROUP BY country, source_id"
```

输出（截取 HK / KR；总量 = 18 行之和）：

```text
country | n ... （截取）
HK | 13935
KR | 97356
total_products | markets
731078 | 18
country | n | active | unknown
HK | 13935 | 0 | 13935
KR | 97356 | 65086 | 32270
country | source_id | n
HK | hk_dh | 13935
KR | hira_kr_medprice | 97356
```

> 要点：HK / KR 的 `source_id` **单一来源、无第二来源行**；KR 的 `kr_mfds_15095677`（Route A）**在 `product` 与 `source` 两表都不存在**，所以 §2.16 只能写「Route A 未接入」。

### 1.2 `source` 行（许可字段）

```powershell
& $py db/q.py "SELECT source_id, name, license, license_url, retrieved_at, data_as_of FROM source WHERE source_id IN ('hk_dh','hira_kr_medprice')"
& $py db/q.py "SELECT COUNT(*) AS n FROM source"
```

```text
hk_dh              | DATA.GOV.HK Terms and Conditions（free reuse, attribution required） | https://data.gov.hk/en/terms-and-conditions | 2026-10-29 | 2026-10-23
hira_kr_medprice   | 공공누리 제1유형 (KOGL Type 1) | https://www.kogl.or.kr/info/licenseType1.do | 2026-11-22 | 2026-08-31
n（source 总行数） = 48
```

### 1.3 `ingest_run`（入库记录）

```powershell
& $py db/q.py "SELECT run_id, source_id, started_at, finished_at, rows_in, rows_kept, rows_rejected, status FROM ingest_run WHERE source_id IN ('hk_dh','hira_kr_medprice') ORDER BY started_at"
```

```text
hk_dh-2026-10-29                  | hk_dh              | 2026-10-29 | 2026-10-29T09:23:45 | 14275 | 13935 | 340 | ok
hira_kr_medprice-2026-11-22       | hira_kr_medprice   | 2026-11-22 | 2026-11-21T19:48:15+00:00 | 97356 | 97356 | 0 | ok
```

### 1.4 `coverage` 视图 + 成分行（口径数字）

```powershell
& $py db/q.py "SELECT country, n_products, n_variants, n_active, last_synced FROM coverage WHERE country IN ('HK','KR')"
& $py db/q.py "SELECT p.country, COUNT(*) comps, COUNT(DISTINCT pc.product_id) prods FROM product_component pc JOIN product p ON p.product_id=pc.product_id WHERE p.country IN ('HK','KR') GROUP BY p.country"
& $py db/q.py "SELECT COUNT(*) n_strength FROM product_component pc JOIN product p ON p.product_id=pc.product_id WHERE p.country='HK' AND pc.strength_value IS NOT NULL"
& $py db/q.py "SELECT p.country, k.script, COUNT(*) n FROM product p JOIN product_name pn ON pn.product_id=p.product_id JOIN name_key k ON k.key_id=pn.key_id WHERE p.country IN ('HK','KR') AND pn.name_type='trade' GROUP BY p.country, k.script ORDER BY p.country, n DESC"
```

```text
country | n_products | n_variants | n_active | last_synced
HK | 13935 | 1649 | 0 | 2026-10-29
KR | 97356 | 4686 | 65086 | 2026-11-22
country | comps | prods
HK | 22302 | 13935
KR | 117500 | 50533
n_strength（HK 带规格的成分行）= 0
country | script | n
HK | latin | 13935          ← HK 商品名 100% 拉丁字母，无中文/繁体名
KR | latin | 109471
KR | han | 25
```

### 1.5 注册表（现站 / 站点源码侧）

```powershell
Select-String -Path data/markets.json -Pattern '"code": "(HK|KR)"'   # 行号
```

| 文件 / 行号 | 现查内容 |
|---|---|
| `data/markets.json:353`（HK 块） | `"code": "HK"`、`"source_id": "hk_dh"`、**`"enabled": true`（第 385 行）**、`"order": 88`、`data_as_of=2026-10-23`；notes（第 388 行）：「已启用（**v0.9.0，2026-10-30**）……真实库 13,935 个在册产品……仅名称/持有人/注册号/活性成分层」 |
| `data/markets.json:677`（KR 块） | `"code": "KR"`、`"source_id": "hira_kr_medprice"`、**`"enabled": true`（第 714 行）**、`"order": 160`、`data_as_of=2026-08-31`；notes（第 717 行）：「已启用（**2026-11-22，第 17 个市场**）……공공누리 제1유형……」 |

### 1.6 现站产物（`site/dist` = 线上 v1.2.8 同版）

`site/dist/about.html` 页脚版本标记 = **v1.2.8**（`Select-String -Path site/dist/about.html -Pattern 'v1\.2\.\d+'`）。

| 产物位置 | 现查内容 |
|---|---|
| `site/dist/about.html:79` | HK 署名段 `about.hk_source`：**DATA.GOV.HK Terms and Conditions**（free reuse with attribution; no government endorsement implied）+ **Data as of 2026-10-23** + 「Name/ingredient layer only — no strength, dosage form or registration status」 |
| `site/dist/about.html:86` | KR 署名段 `about.kr_source`：**HIRA 약가마스터（15067462 / 15067461）**、**KOGL Type 1**、Data as of 2026-08-31、「medical-insurance price list, not the full Korean register」 |
| `site/dist/about.html:196-208` | KR 许可块（韩 / 英 / 中三语署名 + `data.go.kr` / KOGL 链接） |
| `site/dist/coverage.html`（`#market-HK` / `#market-KR` 行） | HK 行 **13,935**（成分映射 100.0%）；KR 行 **97,356**（成分映射 51.9% = 50,533/97,356） |
| `site/dist/coverage.html:84` | **仍有一处旧话（本轮不动，见 §5）**：官方查询入口块 KR 条目写「韩国数据需本人注册 data.go.kr，**本站暂不入库**」——与 KR 已入库矛盾，属 `site/build.py` 文案（frontend 权限） |

## 2. §2.9 香港（HK）改动：before → after

保留：来源描述、许可结论（🟡 T&C）、义务（署名句式 + 数据截止 + https 数据集页）、风险（T&C 可复用需署名、元数据陈旧）、数据层限制（无规格/剂型/状态）。
只改「页面是否启用 / 是否对外 / About 是否覆盖」四类句子 + 一句限制说明：

| # | 字段 | before（旧） | after（新，带证据） |
|---|---|---|---|
| 1 | 许可结论 | 「**当前口径 = 仅名称/成分层入库 + 仅内部匹配，页面不启用**；页面启用前须复核 T&C 原文与署名文案（负责人：发布窗口）」 | 「**当前口径（2026-10-30 起）= 仅名称/成分层入库 + 按本 T&C 对外展示事实字段并署名，页面已启用（v0.9.0）**；T&C 原文与署名文案在启用时复核并落入 About（`about.hk_source` 四语）」 |
| 2 | 再发布 | 「**暂不对外**（页面未启用）；启用后只发布事实字段 + 署名……」 | 「**已对外**（页面已启用，v0.9.0）：只发布事实字段 + 署名，不发布 XML 原文、不暗示政府背书（展示范围沿用 2026-10-30 既有启用决定，本轮不改许可结论）」 |
| 3 | About | 「🟡（HK 页面未启用，About 待 task-9/启用窗口补）」 | 「✅（`about.hk_source` 四语：Drug Office / DATA.GOV.HK T&C / 数据截止 2026-10-23 / 仅名称成分层）」 |
| 4 | 证据 | 止于 `hk-mo-audit.md` §1.2 / `hk-ingest-prep.md` §1 | 追加「启用 / 上线记录 `reports/hk-market-enable.md` §5（v0.9.0，2026-10-30）；现库 / 现站复核见本报告」 |
| 5 | 表下说明 | 「HK 数据层限制（**页面启用时必须明示**）」 | 「HK 数据层限制（**页面已明示**：About `about.hk_source` + 矩阵 `matrix.hk_note`）」 |

> 依据：`data/markets.json` HK `enabled=true`（v0.9.0）→ `reports/hk-market-enable.md` §5（2026-10-30 构建到 `== done ==`、About 四语署名、矩阵 `matrix-hk-note`）→ 现站 `site/dist/about.html:79` / `coverage.html#market-HK`。**这不是新许可判断**，只是把已发生的启用事实写回台账。

## 3. §2.16 韩国（KR）改动：before → after

保留：Route A 全部许可结论（「이용허락범위 제한 없음」、账号墙、说明书正文不入库）、Route B 许可结论（KOGL 제1유형）、义务、风险、HIRA 自家门户 🔴、nedrug 只做链接层、`data.mfds.go.kr` 人肉通道。

| # | 位置 | before（旧） | after（新，带证据） |
|---|---|---|---|
| 1 | 标题 | 「2026-11-22 评估；**均未接入**」 | 「2026-11-22 评估；**Route B 已接入 v1.2.0（2026-11-22），Route A 仍未接入**」 |
| 2 | Route B 提要 | 「**Route B（立即可做，零阻塞）**」 | 「**Route B（已做，2026-11-22 入库、随 v1.2.0 上线）**……已入库 **97,356 产品**（`source` 行 `hira_kr_medprice`、`ingest_run` `hira_kr_medprice-2026-11-22`）」 |
| 3 | 表头 | 「来源ID（预留）」 | 「来源ID（Route A 预留 / Route B 实库）」 |
| 4 | Route A 行（来源ID `kr_mfds_15095677`） | 「❌ 未接入」 | 「❌ 未接入（`source` 表无此行，仍卡账号）」——**不夸大**，Route A 确实没接 |
| 5 | Route B 行来源ID | 「`kr_hira_yakga`（Route B）」 | 「`hira_kr_medprice`（Route B；预留名 `kr_hira_yakga`）」——与 `source` / `markets.json` / `ingest_run` 三处现查一致 |
| 6 | Route B 行 About | 「❌ 未接入」 | 「✅ 已接入（v1.2.0，2026-11-22：About 9 语署名 + `LICENCE_HTML` KOGL 块 + 覆盖页 Why + `datapackage.json` attribution）」 |
| 7 | Route B 行证据 | 止于匿名下载实测（200，55,741,167 B） | 追加「入库 `ingest_run` `hira_kr_medprice-2026-11-22`（`rows_kept=97,356`，`status=ok`）；现查证据本报告」 |
| 8 | 表后新增记录块 | — | 新增「Route B 入库 / 上线记录（2026-11-22，v1.2.0；2026-11-29 现查复核）」：`source` 行四字段、`ingest_run`、KR 97,356（active 65,086 + unknown 32,270）、成分 117,500 行 / 50,533 品目（DB 51.9%，来源侧 52.0%）、`markets.json` KR `enabled=true`、About 9 语 + KOGL 块、`coverage.html#market-KR` 97,356；并明写「**许可结论不变**；Route A 仍卡账号、`source` 表无 `kr_mfds_15095677` 行」 |

> 依据：`reports/2026-11-22-v112-kr-market.md`（v1.2.0 注册与站点接入）、`source` / `ingest_run` / `coverage` 现查、`data/markets.json` KR 行、`site/dist/about.html:86` + `coverage.html#market-KR`。

## 4. 跟进提醒今日核对（`docs/跟进提醒.md`）

按该文件第 28–29 行规则：**当天 < 提醒日期 → 不动作，只在有实质变化时更新本页**。今天 2026-11-29：

| 申请 | 最近节点 | 今天状态 | 今日动作 |
|---|---|---|---|
| 上海市医保局 `SQMB2F30661120261029001` | 11-12 / **11-26** 已过「到期未确认」；下一推算上限 **2026-12-24** | **未到期**（12-24 > 11-29），仍等人工核对答复/延期告知 | 不动作、不催办、不标完成 |
| 荷兰 CBG-MEB GIP 再发布许可 | 11-25 首查已过（无答复落盘）；下一个 **2026-12-09** 复审 | **未到期** | 不动作（12-09 再复核 `dct:license`） |
| 韩国 MFDS `15095677` 书面咨询 | 待发 → 发出后 +7 天 / +30 天 | **仍未发送**：`docs/许可请求-韩国KR-韩英双语.md:1` 首行仍写「草稿，**未发送**」；发送清单第 1 项 `- [ ] 用 SMC 邮箱发送`（第 129 行）未勾 | 不催办（等 SMC 邮箱登录态）、不标完成、无日期可填 |

**结论：今天无到期节点 → `docs/跟进提醒.md` 保持原样（未改一行）**，本轮不产生新的许可跟进；本报告仅作为「已核对」的记录，台账的到期判定仍以该文件为准。

## 5. 复核时发现的同类漂移（**本轮按范围未动**，建议 Lead 另开一单）

DOC-3 范围只含 §2.9 / §2.16，以下 4 处仍是旧口径，留证据不擅自扩大改动：

1. **§2 标题**：「现 `source` 表 **38 行**」→ 现查 **48 行**（命令见 §1.2）。
2. **§2.11 欧盟成员国**：标题「（2026-11-12 评估；**均未接入**）」与 FR / CZ / LV 三行「❌ 未接入（v0.11.x 计划）」→ 现库 **FR 15,799 / CZ 68,581 / LV 18,766** 已入库（`source` 行 `bdpm_fr` / `sukl_dlp` / `zva_lv_register`），`coverage` 亦有对应行。
3. **§2.13 挪威**：标题「（2026-11-21 深化评估；**未接入**）」→ 现库 **NO 8,985**（`source` `dmp_fest`，NLOD 2.0）。
4. **§3「韩国 MFDS」行 + 站点文案**：§3 仍写 Route B「可立即入库」；`site/dist/coverage.html:84` 官方入口块仍写 KR「本站暂不入库」——前者是台账（`docs/`，需另单），后者是 `site/build.py` 文案（**frontend 权限**，本工位不碰）。

另：`docs/许可清单.md` §6「本月待办」里「KR 写库窗口（Route B）」等仍为未勾选状态，属历史台账，是否勾销由 Lead 决定（本工位不自行标完成）。

## 6. 仍缺口（数据面，不属 DOC-3）

- **HK 繁中名**：现库 13,935 条 HK 商品名 **script 全为 latin（0 条 han）**（§1.4 命令）——数据源本身只给英文注册名；是否补官方中文名、以什么通道补，**待人拍板**（页面已明示「仅名称/成分层、在册≠在售」，不影响现有功能）。
- **KR 英文名 / 成分补齐**：需 Route A（`data.go.kr` `15095677`，账号墙）或 MFDS CSV（`data.mfds.go.kr` 人肉通道）；成分码只覆盖 52% 品目（DB 51.9%）是**来源边界**，按数据纪律不臆造。
- 两者都**不阻塞**现有站点；KR 咨询信仍是 Route A 的前置，等 SMC 邮箱登录态。

## 7. 自验与复现

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
# 现查数字（全部只读）
& $py db/q.py "SELECT country, COUNT(*) AS n FROM product GROUP BY country ORDER BY n DESC"
& $py db/q.py "SELECT source_id, license, license_url, retrieved_at, data_as_of FROM source WHERE source_id IN ('hk_dh','hira_kr_medprice')"
& $py db/q.py "SELECT run_id, source_id, rows_kept, status FROM ingest_run WHERE source_id IN ('hk_dh','hira_kr_medprice')"
# 改动范围核对（只应出现 docs/许可清单.md + 本报告）
& .\tools\git\cmd\git.exe status --porcelain -- docs/许可清单.md reports/2026-11-29-doc3-license-consistency.md
& .\tools\git\cmd\git.exe diff --stat -- docs/许可清单.md
```

自验结论：`docs/许可清单.md` 只改 3 个位置（顶部「最后核对」1 处 + §2.9 五句 + §2.16 八句），逐句 diff 与 §2 / §3 表一致；未触碰 `data/`、`site/`、`deploy/`、其他工位文件。

_本报告为只读复核 + 台账更正，不含任何写库、构建或发布动作。_
