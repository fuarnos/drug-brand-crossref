# DATA-3 未核实项补充（2026-12-17）

> 工位：data-scout · 任务：task-5（承接 task-1）· 性质：**只读**。
> 查询时点：**2026-12-17 02:54–03:00 北京（2026-12-16 18:54–19:00 UTC）**。
> 只写了本报告；临时探针在 `.tmp/data3_followup_*.py` 与 `.tmp/kr_15067462*`（均 gitignore）；**未写 DB / raw / 实现，未 build/发布/commit**。

## 结论（先看这里）

1. **KR 15067462 新附件已解析到**：最新 `atchFileId=FILE_000000007784724`、`fileDetailSn=1`，`dataNm=…의약품표준코드_20261130`，基准日 **2026-11-30**；HEAD 下载返回文件名 `건강보험심사평가원_약가마스터_의약품표준코드 2026.11.csv`、**55,112,173 B**。**旧硬编码 `FILE_000000007666876` 仍可用但返回 2026.08 旧文件（55,741,167 B）→ 不改 URL 会静默下旧数据**。
2. **KR 15067461 成分文件未变**：`atchFileId=FILE_000000007759104`、`fileDetailSn=1`（与 `etl/ingest_kr.py` 现有 `ING_DOWNLOAD` 一致），`…주성분_20261105`、基准日 2026-11-05，HEAD 3,836,693 B = 本地文件大小。**无需改**。
3. **CA DPD 确认 2026-10-23 后有更新**：流式只读前 262,144 B（约 1,024 条带日期记录，随即关闭连接，未下整包），样本内 `last_update_date` 最大 **2026-12-15**；本地缓存 58,379 行最大 2026-10-23、≥2026-10-24 为 0 行 → **有新数据**（样本内最大 12-15；全量全局最大值未核）。
4. **AU ARTG export 仍未能核实**：用真实浏览器打开 `/artg/`（PowerApps 壳 + Power BI 报表）能加载出报表，但公开 DOM/HTTP 没有"数据截止日 / 最新可导出日期"字段；结果标题 `Search Result_17-Dec-2026_055613` 是报表渲染时刻，不是数据日期。仍需人工在工具里筛选 Medicines 并导出。
5. **EU `ods_products.json` 新版可用**：Range GET 返回 206，前 400 B 为合法 JSON 开头 `{"data":[{"URI":…`，总长 16,893,274 B，`Last-Modified: Mon, 14 Dec 2026 07:51:51 GMT`（仅取 400 B，未下整包）。

---

## (a) 韩国 data.go.kr 15067462 / 15067461

### 证据（页面 + 公开文件信息端点）

- 15067462 页面 https://www.data.go.kr/data/15067462/fileData.do ：
  - `alternateName`/`파일데이터명` = `건강보험심사평가원_약가마스터_의약품표준코드_20261130`；描述末尾写"본 자료는 2026년 11월 30일 기준으로 현행화되었습니다."
  - `dateModified` / `등록일`=2026-12-04；`updtDt=2026-12-04 20:38:47.000`；KOGL 제1유형 未变。
  - 页面"다운로드"按钮：`fileDetailObj.fn_fileDataDown('15067462','uddi:809646c2-7da2-4073-b23f-b0eeff3904d0','','1','1')`
- 15067461 页面 https://www.data.go.kr/data/15067461/fileData.do ：
  - `파일데이터명` = `건강보험심사평가원_약가마스터_의약품주성분_20261105`；`dateModified=2026-11-09`；`updtDt=2026-11-09 10:51:44.000`
  - 按钮：`fn_fileDataDown('15067461','uddi:fe5d37fb-bd8e-4eaf-a211-b35bbc2580e3','','1','3')`

页面 JS（`https://www.data.go.kr/js/biz/datset/script_fileDetail.js`）显示按钮点击后 POST 到 **`/tcs/dss/selectFileDataDownload.do`**（参数 `publicDataPk` / `publicDataDetailPk` / `atchFileId` / `fileDetailSn` / `publicDataTyCode=PR0051`），返回 JSON 里的 `atchFileId`、`fileDetailSn`，随后拼 `https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=<id>&fileDetailSn=<sn>`。该端点公开、无需登录；本次只做 POST 解析 + HEAD，没有下载正文。

### 解析结果（2026-12-17 02:56–02:58 北京）

| 数据集 | 解析到的 atchFileId / fileDetailSn | dataNm / 基准日 | HEAD 下载 URL 结果 |
|---|---|---|---|
| **15067462 标准码（新）** | `FILE_000000007784724` / `1` | `…의약품표준코드_20261130`；`stdrDe=11/30/2026` | 200；`Content-Disposition: attachment; filename="…표준코드 2026.11.csv"`（URL 解码后）；**`Content-Length: 55,112,173`**；类型 `application/octet-stream; charset=UTF-8` |
| 15067462 旧硬编码（对照） | `FILE_000000007666876` / `1` | — | 200；文件名 `…표준코드_2026.08.csv`；**55,741,167 B** ← **旧文件，不是新版** |
| **15067461 成分（对照）** | `FILE_000000007759104` / `1`（与脚本现有 `ING_DOWNLOAD` 完全相同） | `…주성분_20261105`；`stdrDe=11/05/2026` | 200；文件名 `…주성분 2026.11.csv`；**3,836,693 B** = 本地 `hira_yakga_ingredient_20261105.csv` 大小 → **未变** |

> 新标准码文件从 55,741,167 B 变为 55,112,173 B（小 628,994 B）。**行数未核实**（未下载正文；页面 `atchFileCo=312086` 字段语义未确认，不能当行数用）。

### 可复现命令（只解析 id + HEAD，不落大文件）

```python
# Python 3.12；输出 atchFileId 与新文件 HEAD 大小/文件名
import json, urllib.request, urllib.parse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
def resolve(pk, detail_pk, sn="1", hist="1"):
    data = {"publicDataPk": pk, "publicDataDetailPk": detail_pk, "atchFileId": "",
            "fileDetailSn": sn, "publicDataHistSn": hist, "publicDataTyCode": "PR0051"}
    req = urllib.request.Request("https://www.data.go.kr/tcs/dss/selectFileDataDownload.do",
        data=urllib.parse.urlencode(data).encode(), headers={"User-Agent": UA,
        "X-Requested-With": "XMLHttpRequest", "Referer": f"https://www.data.go.kr/data/{pk}/fileData.do"})
    j = json.loads(urllib.request.urlopen(req, timeout=30).read())
    return j["atchFileId"], j["fileDetailSn"]
print(resolve("15067462", "uddi:809646c2-7da2-4073-b23f-b0eeff3904d0"))
# -> ('FILE_000000007784724', '1')
print(resolve("15067461", "uddi:fe5d37fb-bd8e-4eaf-a211-b35bbc2580e3"))
# -> ('FILE_000000007759104', '1')
```

下载 URL（更新 `etl/ingest_kr.py` 时用）：
- 标准码：`https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000007784724&fileDetailSn=1`
- 成分：`https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000007759104&fileDetailSn=1`（不变）

### 对 task-1 报告的修正 / 更新动作

- `etl/ingest_kr.py` 现有 `STD_NAME="hira_yakga_stdcode_20260831.csv"`、`DATA_AS_OF="2026-08-31"`、`STD_DOWNLOAD=…FILE_000000007666876…` **三处都要改**：新 `DATA_AS_OF="2026-11-30"`、新 `STD_DOWNLOAD` 用上面的 `FILE_000000007784724`；落盘文件名可保持约定 `hira_yakga_stdcode_20261130.csv`（官方下载头里的名字是 `…표준코드 2026.11.csv`，由代码另存，不必与头名一致）。
- `ING_NAME` / `ING_DATA_AS_OF="2026-11-05"` / `ING_DOWNLOAD=…FILE_000000007759104&fileDetailSn=1` **保持不变**。
- 新标准码仍只确认了标题/基准日、id、文件名、字节数；**实际行数、字段结构是否变化、成分覆盖率变化未核实**（待真正下载入库窗口看 dry-run）。

## (b) 加拿大 DPD：小样本 last_update_date

- 官方端点：`https://health-products.canada.ca/api/drug/drugproduct/?lang=en&type=json`（HEAD 200，`Content-Length: 15,131,527`，`Content-Type: application/json; charset=utf-8`，无 `Last-Modified`/`ETag`）。
- `&limit=3` 等参数被忽略（仍返回 `Content-Length: 15,131,527`），所以改用**流式读前 262,144 B 后立即 close**（未保存、未下整包）：
  - 读到 **1,024 条**带 `last_update_date` 的记录；
  - 样本内最大 **2026-12-15**；其他近期值（样本 top）：`2026-12-15, 2026-12-11, 2026-12-02, 2026-11-30, 2026-11-26, 2026-11-20`；最小 2025-03-22。
- 本地对照（`data/raw/ca/dpd/drugproduct.json` 只读）：58,379 行全部有日期，min 2025-03-22，**max 2026-10-23**；`>= 2026-10-24` 0 行、2026-12 0 行。
- **结论：2026-10-23 之后有更新，已确认有新数据。** 口径边界：这是**头部样本**，不是全量排序后的全局最大值；全量最新日期、行数变化未知（需整包/整段读才知，不在本轮范围）。官方 `canada.ca` 说明页本机仍超时（GET 15 s `TimeoutError`），open.canada.ca 数据集 `Drug Product Database - All Files` 的 `metadata_modified=2025-05-28`/资源 `last_modified=2025-05-28` 是旧元数据，不能用于判断数据新旧。
- 可复现：`.tmp/data3_followup_ca.py`（远端流式样本）与 `.tmp/data3_followup_kr2.py`（本地缓存统计）；注意端点不支持 limit，**不要直接 `urllib.urlopen(...).read()` 整读**。

## (c) AU ARTG export 日期：仍「未核实」

- 纯 HTTP：`https://compliance.health.gov.au/artg/` 仍只有 PowerApps 壳 HTML（36 KB，无导出清单/日期）。
- 真实浏览器（Playwright）打开：页面加载出 Power BI iframe，能看到 `ARTG Search Visualisation Tool`、默认 `Search Results (98524 ARTG entries)`、结果标题 `Search Result_17-Dec-2026_055613`，以及搜索/筛选控件（`Medicines`、`Advanced Search` 页导航存在）。但：
  - 该标题时间对应报表加载时刻（澳东时间 2026-12-17 05:56:13），**不是数据截止日期**；
  - DOM 中**没有任何**"数据截止日 / 最新注册日期 / 最新可导出日期"字段（snapshot 已保存于浏览器临时目录备查）；
  - 98,524 是**默认全类别**搜索计数，不是药品数也不是我们的导出口径。
- **结论：公开 API/页面拿不到最新导出日期，AU `artg_export` 的"官方最新日期"继续「未核实」。** 若要确认，需人工在 Power BI 报表切到 `Medicines` 页并像 2026-10-28 那样手工导出（本轮没有导出/没有下载数据）。本轮未尝试逆向认证接口或绕任何限制。

## (d) EU ods_products.json 新版可用性

- `GET https://ec.europa.eu/health/documents/community-register/ods/ods_products.json`，请求头 `Range: bytes=0-399` → **HTTP 206**，`Content-Range: bytes 0-399/16893274`，`Last-Modified: Mon, 14 Dec 2026 07:51:51 GMT`，`Content-Type: application/json`；响应前 400 B 为 `{"data":[{\r\n"URI":"http://ec.europa.eu/health/documents/community-register/html/ho26270.htm","Type":"Orphan designation","Category":"Centrally authorised"...` → **新版文件可正常读取、可用**（本轮只读 400 B，未下整包）。
- `ema_medicines` 的 HEAD 与 `meta.timestamp=2026-12-16T18:02:11Z` 沿用 task-1 实测，本轮未重测。

## 复核命令与文件

- `.tmp/data3_followup_kr.py`：读取 15067462/15067461 页面、按钮参数、旧下载 URL HEAD、DCAT。
- `.tmp/data3_followup_kr2.py`：读取 `script_fileDetail.js` 的 `fn_fileDataDown`、本地 CA 缓存日期统计。
- `.tmp/data3_followup_kr3.py`：POST `selectFileDataDownload.do` 解析新 `atchFileId` 并 HEAD 新/旧下载 URL（仅元数据，不下载正文）。
- `.tmp/data3_followup_ca.py`：open.canada.ca 资源列表、CA DPD 流式 262,144 B 样本、EU Range 400 B。
