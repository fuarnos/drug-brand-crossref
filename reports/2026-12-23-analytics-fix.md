# ANTI-6：GoatCounter 主域路径口径与搜索周报修复

> 2026-12-23（北京谷段）｜工位 analytics｜写作用域：`deploy/analytics_report.py`、`tests/test_analytics_report.py`、本报告及 `reports/metrics/search-weekly-20261223.json`、`reports/search-weekly-20261223.md`。
> 未改 DB / `site/` / `data/` / 其他工位文件；未 commit，未发布。

## 0. 结论

- **路径口径已切到主域根**：`https://drugcrossref.com/` 为正式口径，历史 `/drug-brand-crossref` 前缀、旧域名 `fuarnos.github.io` 和绝对 URL 只作兼容归一，不再把旧前缀当唯一。
- **搜索周报已恢复并真实跑通**：`--search-weekly --date 2026-12-23` 已调通 GoatCounter API，区间 **2026-12-17T00:00:00Z → 2026-12-24T00:00:00Z**（生成于 2026-12-22T16:38:09+00:00）；**搜索 8 次 / 8 个不同词，零结果 1 次 / 1 个词，零结果率 12.5%**；API 调用 **10 次**（total 1 + hits 分页 2 + 维度 7）。
- 真实零结果词：**`phenergan poland`**（1 次）。本轮样本只有 1 条零结果，只作为 NEXT-3 / nickname 的线索，不据此直接改库；`tyenol`（拼写变体）、`tylenol`、`维生素c` 等各 1 次。
- 验证：`py_compile` 通过；`--self-test` **22/22**；新增 `unittest` **12/12**；真实周报已写入 `reports/metrics/search-weekly-20261223.json` 与 `reports/search-weekly-20261223.md`。生成文件 token 明文检查 **0 命中**。

## 1. 先找现成方案：外部检索与取舍

- 结论：这是仓库内部、单文件的 GoatCounter 只读报表脚本，缺口在“本仓路径别名 + 词聚合 + 分页”，**保留标准库 `urllib` 实现即可，无需新增依赖**。
- 考虑过但不采用：
  1. [`rafaljanicki/goatcounter-mcp-server`](https://github.com/rafaljanicki/goatcounter-mcp-server)：Python/FastMCP 封装的 MCP 工具服务，面向 LLM 工具调用；引入 MCP 栈和额外运行依赖，不能直接产出本仓的 `search-weekly-*.md/json`、零结果聚类及路径兼容，故不采用。
  2. [`DazWilkin/goatcounter-exporter`](https://pkg.go.dev/github.com/DazWilkin/goatcounter-exporter)：Go / Prometheus exporter（Apache-2.0），适合容器指标抓取；不能生成本仓的搜索词/零结果周报，也与“无新增依赖”的静态报表脚本不匹配，故不采用。
- 保留并校准官方方案：[GoatCounter JSON API](https://www.goatcounter.com/help/api)（v0）。其 [OpenAPI](https://www.goatcounter.com/api.json) 明确 `/stats/hits` 的 `limit` 最大 100、用 `exclude_paths` 翻页、`daily` 已弃用（对应 `group`）。本轮直接沿用既有标准库 client，并修分页。

## 2. 根因与实测证据

| 位置 | 原问题 | 修复 |
|---|---|---|
| 顶部常量 / 元数据 | `SITE_PATH_PREFIX = "/drug-brand-crossref"` 是已停用的 GitHub Pages 项目子路径，周报/日报元数据仍写旧值 | 新增 `SITE_URL = "https://drugcrossref.com/"`、`LEGACY_SITE_PATH_PREFIX`；`site_path_prefix=""` 仅保留兼容字段，元数据同时写 `site_url` / `legacy_site_path_prefix` |
| `aggregate` | 直接把 `hit["path"]` 原样存入；事件只按 `path.startswith("search-"/"search0-")` 粗筛，带旧前缀的事件会漏掉 | 所有 hit 先 `normalize_path()`；搜索事件统一用 `_classify_search_event()` 识别（根路径、旧前缀、旧域名、绝对 URL 均可） |
| 搜索词解析 / 汇总 | `_search_term()` 不剥 `?lang=…&q_len=…`，历史 11-11 JSON 中实际有 `search-tylenol?lang=zh&q_len=7`；同一词的不同语言/长度变体被当作不同词，`top` 也不合并计数 | 取 URL path 后解码去查询串，按 `term` 累加；`distinct_queries`、`distinct_zero`、零结果率均按归并后的词/次数口径计算 |
| `GoatCounter.hits()` | 传 `limit=500`（API 上限 100，实际一次只回 100 行），且忽略 `more`，会漏低频事件；只改路径仍无法完整恢复周报 | 改为 `limit=100` + `group=day`，`more=true` 时以 **CSV 单参数** `exclude_paths=…` 翻页取全；重复页/无新 id 明确报错，避免死循环。实测 API 对重复 key 的 `doseq` 写法不翻页（仍重叠 99/100），CSV 写法第二页 0 重叠 |
| `analyze_russia` | 正常路由判断仍依赖旧 `SITE_PATH_PREFIX`；扫描器正则把所有 `%XX` URL 编码误判为可疑（旧报告曾把正常中文路径列为扫描器特征）；局限说明仍写 GitHub Pages | 正常路由改用 `is_site_route()`；扫描器检查先 URL 解码再匹配（`%2eenv` 仍可命中，正常中文路径不再误报）；局限说明改为主域单域 |
| 自检 / 测试 | 原有 self-test 只有 8 条裸根路径 fixture，无法防路径回归 | `--self-test` 扩为 22 项；新增独立 `tests/test_analytics_report.py`（12 用例，全部内存 fixture，不联网） |

## 3. 具体改动（`deploy/analytics_report.py`）

- 常量：`SITE_URL`、`SITE_HOSTS`、`LEGACY_SITE_HOSTS`、`LEGACY_SITE_PATH_PREFIX`、`HITS_PAGE_SIZE=100`、`MAX_HITS_PAGES=500`；`SITE_PATH_PREFIX` 保留为空字符串元数据字段。
- 路径归一：`_strip_legacy_path_prefix()` 只在路径边界剥离 `/drug-brand-crossref`（或裸 `drug-brand-crossref/`，不误伤 `/drug-brand-crossrefish/…`）；`normalize_path()` 保留 `?query#fragment`，兼容主域绝对 URL 和旧 `https://fuarnos.github.io/drug-brand-crossref/…`；`is_site_route()` 只认根相对/旧站路径，裸 `wp-admin.php` 不算正常路由。
- 搜索词：`_event_path()` + `_classify_search_event()` 统一处理 `search-*` 与 `search0-*`；`summarize_search_events()` 用字典按词累加，**不再按原始事件串去重**；`_search_term()` 仍保留给兼容调用。
- 周报输出：`_meta` 增加 `site_url` / `legacy_site_path_prefix`，`notes` 说明历史前缀与查询串口径；Markdown 顶部补“站点口径”一行；range/generated_at 保持不变。
- `self_test()`：覆盖主域根 `/zh/`、旧前缀 `/drug-brand-crossref/zh/`、旧根 `/drug-brand-crossref`、主域/旧域名绝对 URL、前缀边界、正常路由判断、聚合分类、`?lang&q_len` 去重、零结果计数/率与聚类。

### 新增测试覆盖（`tests/test_analytics_report.py`）

- 新主域根 `/`、`/zh/`、`https://drugcrossref.com/zh/?q=x#frag`；
- 历史前缀 `/drug-brand-crossref`、`/drug-brand-crossref/zh/`、旧域名绝对 URL、前缀边界不误伤；
- `aggregate()` 混合 root / legacy 的 `search-*`、`search0-*` 归类，路径归一；
- 搜索词 `?lang=zh&q_len=…`、URL 编码、绝对 URL 变体合并计数；零结果次数、去重数、零结果率；
- `/stats/hits` 100 条分页、`exclude_paths` CSV、`more=true` 且无新 id 的异常守卫；
- 周报 `_meta` / notes / Markdown 口径；token 打码不含明文；百分号编码正常路径不被误判为扫描器。

## 4. 验收命令与结果

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $py -m py_compile deploy/analytics_report.py tests/test_analytics_report.py
& $py -X utf8 deploy/analytics_report.py --self-test
& $py -X utf8 -m unittest tests.test_analytics_report -v
```

- `py_compile`：exit 0。
- `--self-test`：`== analytics_report self-test: 22/22 passed ==`。
- `unittest`：`Ran 12 tests ... OK`（全部通过）。
- 生成物：
  - `reports/metrics/search-weekly-20261223.json`
  - `reports/search-weekly-20261223.md`

### 真实 API 运行

```powershell
& $py -X utf8 deploy/analytics_report.py --search-weekly --date 2026-12-23
```

- 站点 code：`drug-brand-crossref`（非 token）；标准输出 token 沿用脚本既有打码，未输出明文。
- 区间：`2026-12-17T00:00:00Z` → `2026-12-24T00:00:00Z`；`generated_at=2026-12-22T16:38:09+00:00`（即北京 2026-12-23 00:38:09）。
- 结果：搜索 **8** 次 / 不同查询 **8** 个；零结果 **1** 次 / **1** 个词；零结果率 **12.5%**；API 调用 **10** 次。
- Top 搜索词：`dapagliflozin`、`imatinib`、`phenergan poland`、`tadalafil`、`tyenol`、`tylenol`、`vc`、`维生素c`（各 1 次）；零结果词：`phenergan poland`（1 次）。
- 真实 API 验证了 `/stats/hits` 两页翻页（首次 100 行 `more=true`，CSV `exclude_paths` 后取完；总调用 10 = total 1 + hits 2 + 7 维度），且新报告已按主域根口径与去查询串后的词输出。

### token 明文检查

- 用内存读取的 `.env` token 对比生成的两个周报文件：`plaintext_hits=0`；Markdown 中也无 token 字段（周报原 schema 不含 token），未打印/落盘明文。
- 本报告未抄录 .env 内容。

## 5. 剩余 / 交接

- 本轮只手动生成了 `2026-12-23` 这一期周报，**未新建定时任务**、未改需求队列、未改调度配置；后续可由谷段按同一命令周期复跑。
- 真实零结果样本仅 1 条（`phenergan poland`，1 次），适合作为 NEXT-3 / nickname 扩充的初始线索，不宜直接据此下优先级或改库。
- 语言/国家维度仍是 GoatCounter 的浏览器/系统语言与 locations 汇总，不能精确把单个搜索词归到 `/es`、`/zh`、`/zh-hant` 页面；周报 notes 已保留该限制。
- 本轮未跑日报（避免额外大量 cross_tab API 调用）；日报代码路径由 fixture / 单测覆盖，后续需要完整访问分析时再运行普通模式。
