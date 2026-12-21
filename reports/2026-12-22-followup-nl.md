# 许可跟进台账 2026-12-22：NL CBG-MEB 复审（12-09 节点）/ 上海节点未到 / KR 复核

日期：2026-12-22（北京，UTC+8）｜执行：data-scout｜性质：**只读核对**
边界：只读 web + `data/drugs.db`（`mode=ro`）；未登录、未发邮件、未访问私人邮箱、未写库、未 ingest、未 build/发布/commit、未改许可结论或公开口径。只写本报告与 `docs/跟进提醒.md` 的开工核对记录 / 表内状态。

## 0. 结论先行

| # | 事项 | 2026-12-22 结论 | 对本站的影响 |
|---|---|---|---|
| 1 | 荷兰 CBG-MEB · GIP 再发布许可（数据集 UUID `87bf9724-971f-5bfc-82de-f2aef049bbd4`） | **12-09 复审节点已过（今日为节点后第 13 天）；今日只读复核：`dct:license` 仍为 `licentieonbekend`，没有变化。** FDS 生产 + 模拟两份 DCAT 记录均为 `Licentie onbekend`（链接 `http://standaarden.overheid.nl/owms/terms/licentieonbekend`），`dct:License` / `dct:license` 同值；`data.overheid.nl` 原条目仍 404、`cbg-meb.nl/disclaimer` 仍 404。GIP 英文入口 200，**无许可声明**，页面写「The last update was on **16-12-2026**」（每周更新、显示约两周前状态）；`metadata.csv` HEAD 200（`Last-Modified: Wed, 09 Dec 2026 05:44:55 GMT`、`Content-Length: 16,402,266`），与 12-17 复核值一致。**公开网页检索未见新的许可公告或答复；agent 无申请邮箱权限，无法确认 `Geneesmiddelgebruik@cbg-meb.nl` 收件箱是否回信 → 只能记「收件箱未确认」** | 维持 🟡 待确认；**NL 不入库、不上线、不开 `nl` 语言**（`product` NL 行 = 0） |
| 2 | 上海市医保局 政府信息公开 `SQMB2F30661120261029001` | **下一节点 2026-12-24 未到**（今日 12-22，距今 2 天）→ 只记「未到」，不催办、不改 11-26「到期未确认」结论 | 不改状态，不标完成、不记逾期 |
| 3 | 韩国 MFDS `15095677` 书面咨询（附带复核） | 草稿发送清单仍未勾选 SMC 邮箱项 → **仍未发送**（与 11-26 一致，无到期节点） | 不阻塞 KR Route B（HIRA 数据已上线） |

一句话：**今日没有新增许可、没有可核实的公开答复；荷兰数据集许可元数据仍为「许可未知」，结论不变；上海节点未到。**

## 1. 荷兰 CBG-MEB GIP：`dct:license` 是否有变化 → 没有

核对时点：2026-12-22 03:38–03:45 北京（2026-12-21 19:38–19:45 UTC）。`web_fetch` 单次 GET、无 cookie、无登录；仅 `metadata.csv` 用 PowerShell `Invoke-WebRequest -Method Head`（未下载正文）。

| # | URL | HTTP | 本次实测内容 | 判定 |
|---|---|---|---|---|
| A | <https://catalogus.datastelsel.nl/details?s=http%3a%2f%2fdata.overheid.nl%2fdataset%2f87bf9724-971f-5bfc-82de-f2aef049bbd4>（FDS **生产**目录） | 200 | 标题 `Geneesmiddeleninformatiebank`；`Licentie` = `Licentie onbekend` → `http://standaarden.overheid.nl/owms/terms/licentieonbekend`；`Rechtenhouder` = College ter Beoordeling van Geneesmiddelen；`Toegang` = Openbaar / `accessRights` = PUBLIC；`dcat:landingPage` = `https://www.geneesmiddeleninformatiebank.nl/`；法定依据 Artikel 53 Geneesmiddelenwet；联系点 `Geneesmiddelgebruik@cbg-meb.nl`；页脚「Laatst bijgewerkt: 19 uur geleden」（是目录页面缓存时间，不是数据日期） | **许可未知（未变）** |
| B | <https://catalogus.simulatie.datastelsel.nl/details?s=http%3a%2f%2fdata.overheid.nl%2fdataset%2f87bf9724-971f-5bfc-82de-f2aef049bbd4>（FDS **模拟**目录，同一 UUID） | 200 | 同样写 `Licentie onbekend` / `dct:license` = `.../licentieonbekend`；`accessRights` = PUBLIC；`rightsHolder` = CBG；页面同样写「Laatst bijgewerkt: 19 uur geleden」 | **旁证：未变** |
| C | <https://data.overheid.nl/dataset/87bf9724-971f-5bfc-82de-f2aef049bbd4> | **404** | 「Dataset niet gevonden」 | 原条目仍不可达（与 11-11、11-26 一致；沿用 FDS 同 UUID 镜像） |
| D | <https://www.cbg-meb.nl/disclaimer> | **404** | 空正文 | 与 11-11、11-26 一致 |
| E | <https://db.cbg-meb.nl/ords/f?p=111:1:0:::SESSION:P0_DOMAIN%2cP0_LANG:H%2cEN>（GIP 英文**官方入口**） | 200 | 页面说明 GIP 由 CBG-MEB 管理、收录荷兰所有已获批药品的官方产品信息；**每周更新、显示约两周前状态**，**「The last update was on 16-12-2026」**；提供 `metadata.csv` 数据文件链接；**可见正文无许可/再使用声明** | 数据仍在更新（16-12-2026 口径），**无新增许可声明** |
| F | <https://www.cbg-meb.nl/service/copyright>（CBG-MEB 网站 **Copyright** 页） | 200 | 「Voor deze website geldt de Creative Commons zero-verklaring (CC0 1.0). Veel teksten mag u gebruiken zonder onze toestemming.」；同时说明图片一般不能用、带版权标注的文字不能用；**未提及数据集、GIP 数据文件或 `metadata.csv`** | **本次另见（此前台账未列）的网站级版权声明；只写「deze website / teksten」，不是数据集级许可，不足以推翻 DCAT 的 `licentieonbekend`** |
| G | <https://www.geneesmiddeleninformatiebank.nl/metadata.csv>（HEAD） | 200 | `Last-Modified: Wed, 09 Dec 2026 05:44:55 GMT`；`Content-Length: 16,402,266`；`Content-Type: application/octet-stream` | 与 12-17 复核的 LM / 字节数一致；官方有新文件 ≠ 获再发布许可 |
| H | <https://www.geneesmiddeleninformatiebank.nl/>（GET，含 https→http 跳转测试） | 失败 | `web_fetch`：跨源 301 到 `http://www.geneesmiddeleninformatiebank.nl`；改取 http 连接超时；PowerShell https HEAD/GET 报「无法连接到远程服务器」 | **入口首页本次抓取失败**；以可访问的 E（db.cbg-meb.nl 官方英文入口）与 A/B 目录为主证，不影响许可判定 |
| I | 公开检索（`web_search`：`site:cbg-meb.nl Geneesmiddeleninformatiebank licentie open data` 等） | — | 见 FDS 页面、GIP 入口、CBG 新闻页等；**未见针对本许可请求的答复函、许可公告或 `licentieonbekend` 变更为 CC0/CC BY 的公开页** | **「检索未见」不是穷尽性证明**；不能据此推断拒答或未回复 |

### 1.1 为什么维持 🟡、不改表为「已答复/已获许可」

1. 数据集级 DCAT 仍明写 ** licentie onbekend **。按 2026-11-11 已登记的 data.overheid.nl 口径，许可未知 = 「geen hergebruik licentie / Open data? Nee」→ 不是开放数据。
2. CBG-MEB 的 `/service/copyright` 是**网站文本**的 CC0 1.0 声明（且明确有图片、已标版权文本的例外），**没有把 GIP 数据集/数据文件纳入**。本次不据此改变分级，也不把「网站 CC0」推定为「GIP 数据文件 CC0」；若 Lead/人认为该页可作依据，应另行做许可评估/确认（不在本轮自行改口径）。
3. 请求信 2026-11-11 已发、无退信但未确认投递/受理（沿用台账）。**发件系统接受 ≠ 对方已收到/受理**。agent 没有 `Geneesmiddelgebruik@cbg-meb.nl` 邮箱访问权限，仓库也未见 11-26 后的回信落盘；因此**不能确认收件箱有/无答复**，只能写「收件箱未确认」，不写「对方拒答」或「逾期未复」。
4. `metadata.csv` 仍在更新（LM 2026-12-09）且 GIP 入口显示数据更新到 16-12-2026；这证明**官方数据在更新**，不构成再发布授权，按既有口径仍不抓、不写、不上线。

## 2. 上海 / 韩国 / 已闭环事项

- **上海市医保局**：下一次提醒日期 **2026-12-24**（延期 20 工作日推算上限），今日 2026-12-22 **未到**。按台账规则「未到期不动作」，只在开工核对记录记「未到」，不催办、不改行状态；11-26「到期未确认（无邮箱/官网查询权限，转人工核对）」保持原结论。
- **韩国 MFDS**：`docs/许可请求-韩国KR-韩英双语.md` 发送清单的「用 SMC 邮箱发送」仍未勾选，草稿首行仍标「未发送」→ 仍待发送，状态无变化；不作到期提醒。
- **澳门 ISAF / 澳大利亚 TGA**：台账已闭环，今日不动作、不重开。

## 3. 本次对 `docs/跟进提醒.md` 的改动（仅记录/表内状态）

- 「开工核对记录」最上方新增 **2026-12-22 开工** 一条（NL 12-09 节点已过并复核；上海 12-24 未到；KR 仍未发送）。
- 表内 **NL CBG-MEB** 行的状态列**追加** 2026-12-22 复审结论（维持待回复 / 收件箱未核实、🟡 不入库、不开 `nl`）。旧日期、旧结论、旧行均未改写。
- 顶部 `最后更新：2026-11-26` 与 `上次更新（表结构来源）：2026-11-11` 是历史头，本次写作用域只含开工核对记录 / 表内状态，**未改这两行**；本次时点以新增的 2026-12-22 开工条与 NL 状态为准。
- 未改 `docs/许可清单.md`（NL 仍 🟡 待确认，无需变）、未改队列、未写库 / 建站 / 发布。

## 4. 复现命令 / SQL

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
# 只读确认 NL 仍未入库、source 表仍 48 行
& $py db/q.py "SELECT COUNT(*) AS nl_products FROM product WHERE country='NL'"
& $py db/q.py "SELECT COUNT(*) AS source_rows FROM source"
# HEAD 元数据（不下载正文）
$ProgressPreference = 'SilentlyContinue'
Invoke-WebRequest -Uri 'https://www.geneesmiddeleninformatiebank.nl/metadata.csv' -Method Head -TimeoutSec 30 -UseBasicParsing |
  Select-Object StatusCode, @{n='Last-Modified';e={$_.Headers['Last-Modified']}}, @{n='Content-Length';e={$_.Headers['Content-Length']}}
# 北京时点
& $py -c "from datetime import datetime,timezone,timedelta; print(datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M %A'))"
```

本次实测输出：`nl_products = 0`；`source_rows = 48`；`metadata.csv` → 200 / `Last-Modified: Wed, 09 Dec 2026 05:44:55 GMT` / 16,402,266 B；北京时点 2026-12-22 03:40 周二。

## 5. 缺口与给 Lead 的提示

- **未做**：未访问私人邮箱/登录态页面；未发信、未催办；未下载 `metadata.csv` 正文（只 HEAD）；未改许可分级；未对 `cbg-meb.nl/service/copyright` 作法律解释或改公开口径。
- **缺口**：邮箱是否有回信仍只能由人开申请邮箱确认；公开检索不能穷尽所有答复渠道。
- **给 Lead 一句**：NL 12-09 复审已补记（许可未变）；`/service/copyright` 的网站级 CC0 文本是本次唯一新线索，**但未覆盖 GIP 数据集，不应直接据此放行 NL**；是否请人/法务确认或设下一次人工节点，由 Lead 定。上海 12-24 未到，按规则不提前催办。
