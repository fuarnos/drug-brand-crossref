# ANTI-1B 前端：日韩详情懒加载 + 跨国映射桶 + 停掉普通搜索 core 自动预取

日期：2026-12-23（北京谷段）· 工位：frontend · 版本目标：v1.2.20 · 写作用域：`site/build.py`、新增 tests、本报告、`.tmp/anti1-frontend/**`

## 结论先行

- **普通搜索、目标国家切换、页面空闲都不再下载整份 `core.json`**：删除了 `ensureCoreInBackground()`、`ensureIndexOnDemand()` 及空闲/可见性定时门控与全部调用点；`ctry` 的 change 只 `startSearch()`；`acUpdate()` 不再为了补全拉 core；普通搜索失败只重试分片/按需桶（不再自动回退 core）。
- **日韩详情走 `detail-manifest.json` 选 1 个 `other` 子片**：按 Python 字符串序（Unicode 码点，含 astral 字符）二分选唯一闭区间子片并缓存；无命中/越界返回 `{}`，安全降级为既有「无记录」面板；仅当 manifest 不可用时才回退旧 `detail-other.json`（backend 已清理该文件，失败时返回 `{}`，不会报错或拉它）。
- **跨国映射改为按 `substance_id` 分桶的轻量 `xmap` 索引（64 桶，FNV-1a 32-bit）**：目标国视图、同成分、品牌家族按需拉 1–4 个桶（通常 1–2 个；每桶最大 3.60 MB raw / 758 KB gzip；全量 64 桶共 115.99 MB raw），不再为这些聚合拉 core（68.64 MB raw / 13.76 MB gzip）。
- **`?legacy=1` 与显式 ATC/大类回退保留**（见文末「仍会加载整份 core 的显式路径」）；未改 DB / etl / data 生成物 / deploy / 首页冻结区 / CHANGELOG。

## 改动清单

1. `site/build.py`（构建期）
   - 新增 `XMAP_BUCKETS=64`、`_xmap_hash()` / `xmap_bucket_of()`、`_encode_xmap_bucket()`、`encode_xmap()`，在 `main()` 索引阶段之后写出：
     - `data/idx/xmap.json`（manifest：`v=1,nb=64,n,buckets[64]{b,f,n,bytes},family{f,n,bytes},bytes`）
     - `data/idx/xmap-00.json` … `xmap-63.json`
     - `data/idx/xmap-family.json`（品牌家族，5,192 B）
   - `detail-*.json` 复制逻辑沿用（自动包含 backend 的 `detail-manifest.json` 与 22 个 `detail-other-00..21.json`）。
2. `site/build.py`（客户端 APP_JS）
   - 新增 `pyStrCmp()` / `pickOtherDetailShard()` / `loadDetailManifest()`；`loadDetailBucket(bucket,key)` 对 `other` 走 manifest 子片缓存（`DET_CACHE` key=`other:<f>`），其它桶不变；点击详情调用 `loadDetailBucket(detBucketOf(e), k)`。
   - 新增 `xmapHash()` / `xmapBucketOf()` / `decodeXmapBucket()`（列式+字典，字段与 core 条目同构；`u` 用 `slugFile(k)` + 稀疏 `ux/uxv` 例外）、`xmapFetchManifest()` / `loadXmapBucket()` / `xmapEnsureRows()` / `xmapEnsureFamily()`。目标国、同成分、旧 countryView、F19 直列、T11 对照、`whySidName` 名字表在分片模式下改用 xmap 行；core 已加载（legacy/显式）时继续用 IDX。
   - 删除 `CORE_BG*`、`ensureCoreInBackground()`、`ensureIndexOnDemand()`、`coreNetAllowsPrefetch()`、空闲回调；`partial` 只在显式 core 加载中（`IDX_P`）成立，分片视图为稳定态；普通分片无匹配首字符时视为真零结果（`POOL_READY=true`），不再为它回退 core。
   - `[data-retry]` 改为重试当前搜索/按需桶（legacy 下仍重试 core）；新增 xmap 错误提示 + 重试。
3. 新增测试：`tests/test_anti1_perf.py`、`tests/anti1_frontend_fixture.js`。

## 设计说明

### detail-other 分片选择

契约：`detail-manifest.json` `{"v":1,"buckets":{"other":[{f,first,last,n,bytes}, ...]}}`，按 Python 字符串序连续不重叠切分。
客户端 `pyStrCmp(a,b)` 用 `Array.from` 按 Unicode 码点比较（避免 JS UTF-16 对 astral 字符排序与 Python 不一致），`pickOtherDetailShard()` 对 `first/last` 做闭区间二分；`key < first` 或 `> last` 或落在分片间隙 → `null` → `loadDetailBucket` 返回 `{}`（`detPanelHTML` 显示既有 `a1.none` + 成分页链接，不抛错、不请求整份旧文件）。只有 manifest 拉取/校验失败时才 catch 到旧 `data/idx/detail-other.json` 回退；旧文件不存在时 catch 返回 `{}`。

### 跨国映射桶（为什么 64 桶）

- 32 桶原型：最大单桶 6.1 MB raw；64 桶：最大 3.60 MB raw / 0.76 MB gzip，典型 1 个桶即可覆盖一个成分（多成分按 `vs` 分别落入对应桶，桶内按 key 去重）。全量 64 桶 115.99 MB raw / 24.20 MB gzip（分布：中位 1.68 MB raw / 364 KB gzip）。
- 桶号 = FNV-1a 32-bit over UTF-8 `substance_id` % `nb`（Python/JS 同算法，`xmapBucketOf('',64)=0`）；每个条目按 `vs`（为空时 `v`）的每个成分入桶，无成分条目不入桶。
- 桶文件是列式 JSON：`k,d,dp` 同 core 的大小写模式压缩；`x,xz,s,f,fs,vs,v,c,t,n,g,gn,m,eo,rl,sl,wi,l,cu,db,nc` 只保留渲染需要字段（无 `atc/ml/mu/mn` 等大列）；`u` 和 core 一样由 `slugFile(k)` 推导 + 稀疏 `ux/uxv` 例外（astral/>80 字符等）；空列省略。客户端 `decodeXmapBucket()` 解出的对象可直接交给既有 `flatRowHTML/r1RowHTML/f19TargetTable/brandHTML` 等渲染函数。
- 品牌家族单独 `xmap-family.json`（仅 4 族/9 行，5.2 KB），仅当前结果出现 `e.g` 时拉取。
- 当前视图需要聚合时才取桶：选了目标国，或存在 `exact/compact` 命中（同成分区块）；普通模糊命中不拉 xmap 桶。

## 请求前后（实测字节/路径）

**改前基线（旧产物 / 源码）**：`core.json` 68,642,976 B raw / gzip 13,764,619 B；`detail-other.json` 32,397,317 B。普通搜索分片出结果后经 `ensureCoreInBackground()`（9 s 安静期 + `requestIdleCallback`）自动请求 `data/idx/core.json`；换目标国 `ensureIndexOnDemand()` 立即请求整份 `core.json`；详情点击 `data/idx/detail-other.json` 整份 32 MB。

**改后（本地静态服务 `http://127.0.0.1:8765/`，overlay =`.tmp/anti1-frontend/dist` + 旧 dist 模板；浏览器网络面板）**：

| 动作 | 实际请求（`data/idx/`） | 字节（raw） | core.json |
|---|---|---|---|
| 首页空闲 10.5 s | 仅静态资源 | — | **未请求** |
| 普通搜索 `?q=Tylenol`（en） | `manifest.json`、`shard-t-4.json`、`xmap-09.json`、`xmap-40.json`、`xmap-family.json` | manifest 51,291；shard 893,123；family 5,192；2 个 xmap 桶 | **未请求** |
| 普通搜索 `?q=泰诺`（zh） | `manifest.json`、`shard-cjk-t-0.json`、`xmap-01/09/27/44.json`、`xmap-family.json` | shard 536,143；xmap 合计 9,581,343（最多 4 桶） | **未请求** |
| 在上述页面切目标国（`country=US` / `AU`，不刷新） | **零新增请求**（xmap 行已含全部市场的 `c` 列表，本地过滤重绘；R1 显示 60 行 / 2436 记录组） | — | **未请求** |
| 点详情（`#1 body`，other 桶第 0 片） | `detail-manifest.json`（5,743）、`detail-other-00.json` | detail 1,499,841（≤2 MB） | 未请求 |
| 点详情（`ワーファリン颗粒0 2%`，other 桶末片 last 边界） | `detail-manifest.json`、`detail-other-21.json` | detail 916,505 | 未请求 |
| 首页 / 搜索页 console | 0 errors（仅本地 goatcounter 不计数 warning） | — | — |

- backend 交付的 detail manifest：22 片，key 合计 116,140，字节合计 32,413,193，单片最大 1,499,993（≤1.5 MB），全部子片 ≤2 MB；测试 `test_real_detail_manifest_contract_if_present` 与 JS 夹具逐片校验首尾边界/严格递增/可选回自身片。
- 真数据等价性：用旧 core 解出的全量条目对 12 个样本成分 × 5 个国家（US/KR/JP/CN/GB）做目标国筛选对比 xmap 桶筛选：60 组 key 集合 **0 差异**；最大桶 18,300 行逐字段 roundtrip **0 mismatch**。

## 测试命令与结果

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $py -m py_compile site/build.py tests/test_anti1_perf.py        # OK
& $py tests/test_anti1_perf.py                                    # 4 tests OK；JS 夹具 118 assertions PASS
& $py tests/next2b_why_disclosure_check.py                        # 60 assertions PASS，ALL PASS（未回归）
& $py tests/next2_why_check.py                                    # 102 assertions PASS，ALL PASS（未回归）
& $py tests/test_detail_row_fields.py / test_spec_grouping.py / test_detail_other_shards.py / test_longtail_langs.py / test_markets_registry.py  # 全部 OK
$env:PYTHONUTF8='1'; & $py deploy/i18n_check.py --json .tmp/anti1-frontend/i18n_check.json
# counts: fail=0, warn=31, info=43（WARN 可接受 31）
# 首页冻结区（HOME_HERO_CSS / build_index_page / page() / 229 行 home.* i18n）对 HEAD 逐字节 IDENTICAL
# node --check 提取的 APP_JS / 构建产物 assets/app.js：OK
```

- 新增测试内容：xmap 桶生成/确定性/多成分入桶/字段/u 例外/家族；`detail manifest` 闭区间边界、astral 码点、间隙/越界安全 `{}`、真实 manifest 全片边界；`loadDetailBucket` 只拉 manifest + 1 子片并缓存、间隙不 fetch、manifest 失败才回退旧文件；静态断言 `ensureCoreInBackground`/`ensureIndexOnDemand`/`requestIdleCallback` 已无、`ctry change` 不含 core/loadIndex、普通分片 catch 不回退 core、`?legacy=1` 保留。
- `deploy/first_screen_check.py`（home/results/coverage × 390×844 + 1440×900）：
  - 改前（`site/dist`）：6 次扫描 `ok_gate`，0 FAIL / 0 WARN；home AFCR 0.92/1.00，results 0.89/0.97，coverage 0.88/0.90；0 溢出、0 unstable。
  - 改后（`.tmp/anti1-frontend/dist`，`--baseline .tmp/anti1-frontend/first-before.json`）：6 次扫描 0 组不达标、0 项未达、WARN 0、不稳定 0 组、baseline 退化 0 项；各页指标与改前逐项相同（home AFCR 0.92/1.00，results 0.89/0.97，coverage 0.88/0.90；0 溢出）。

## 构建与回归

- 临时完整构建：`SITE_OUT=<repo>\.tmp\anti1-frontend\dist python site/build.py`；开始 08:43:55，结束 08:52:52（8.96 分钟）；日志 `== done ==`；**未写 `site/dist`**（构建前确认无其它 build/rclone 进程）。临时产物 total 4219.8 MB（145,692 static product + 165,907 name + 16,371 drug 等页）。
- 临时产物：`data/idx/xmap.json` + 64 桶 + family 已落盘（xmap 各桶合计 115,983,430 B + family 5,192 B = 115,987,511 B，与独立编码文件 **66/66 sha256 相同**）；`detail-manifest.json` + `detail-other-00..21.json` 已由构建复制进 `data/idx`（22/22 字节一致，旧 `detail-other.json` 不在产物中）；`assets/app.js` 包含 `pickOtherDetailShard`/`xmap.json`、不含 `ensureCoreInBackground`/`ensureIndexOnDemand`，`node --check` 通过。
- 首页冻结区源码逐字节未变（HOME_HERO_CSS / build_index_page / page() / 229 行 `home.*` i18n 对 HEAD IDENTICAL）；生成物 `index.html` 归一化 `?v=<BUILD_V>` 后与旧 `site/dist/index.html` **0 差异**（原文件仅 `?v=` 变）；`assets/style.74d6c73249.css` / `style.css` 字节一致。
- 说明：完整构建/发布/`sync_r2`/`verify_live`/A-A′ 双构建确定性/A-B 版本差分/全套 `ci_checks.py`/三语全套回归/链接与 sitemap 未在 frontend 工位跑（release/Lead 验收阶段执行）。

## 仍会加载整份 core 的显式路径（逐项，均非普通搜索/换国家/空闲）

1. `?legacy=1`：页面加载即走旧 `loadIndex()`（保留回滚开关）。
2. 显式 ATC 码查询且快车道未接管（`startSlowLane` 的 `atcQuery` 分支；`renderATC()`/`renderCategory()` 在 `!IDX_READY` 时的旧整表回退）：只在用户输入 ATC 码/大类词、且 `cats.json`/`atc-ing.json` 产物不可用或无切片时发生。正常站点上 ATC 码有切片时由 `renderATCFast` 处理，不拉 core；普通药名搜索永不进入这些分支。
3. 不存在其它自动触发：`ensureCoreInBackground` / `ensureIndexOnDemand` 已删除，`acUpdate` 不再 `loadIndex`，分片失败只显示错误 + 重试。

## 未验项 / 风险

- **产物体积增量**：64 个 xmap 桶合计 115.99 MB raw（旧 `detail-other.json` 已由 backend 清理，净增约 116 MB）；单次访问典型 1–2 个桶（实测 `Tylenol` 2 桶、`泰诺` 多候选 4 桶 ≈ 9.6 MB raw），中位 1.68 MB raw / 364 KB gzip，最大 3.60 MB raw / 758 KB gzip。未做 R2 上传/DryRun/预算核算（release 工位）。
- `xmap` 桶解出的条目没有 `atc/ml/mu` 字段；目标国/同成分/家族渲染不使用这些字段（已由等价性测试覆盖结果 key 集合）。ATC 聚合走显式旧路径，不在 xmap 行上渲染。
- 普通搜索仍只加载首字符分片（原 P2 设计）；拼音/typo 跨分片兜底依赖 core 搜索层，停掉自动 core 后不再触发（与本次「不自动拉 core」约束一致，记录为已知行为变化）。
- 临时完整构建已完成并记录（见上）；生产构建与发布留给 release 工位。浏览器网络证据来自本地 overlay 静态服务（`.tmp/anti1-frontend/dist` 新资源/数据 + 旧 dist 模板；构建完成后 `index.html` 归一化 0 差异）；未做真实 CDN/弱网环境验证。
