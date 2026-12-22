# ui-sort 就绪判定修复（ANTI-1B 分片稳定态）

日期：2026-12-23 · 工位：frontend · 共享任务：task-2 · 改动文件：`deploy/ui_sort_smoke.py`、新增 `tests/test_ui_sort_readiness.py`、本报告

## 结论

- **根因**：ANTI-1B 后普通搜索不再自动加载 core，`POOL_READY` 已为真、结果已渲染，但 `ui_sort_smoke.py` 的 `READY_JS` 只认 `IDX_READY`，导致 8 条数据层在结果已出现时仍超时报 `IDX_READY 仍为假`。
- **修复**：`READY_STATE_JS` 统一判定：`IDX_READY` 为真（legacy / core 已加载） **或** 普通分片稳定态 `POOL_READY && !IDX_P` 且当前查询 `shardsForQuery(norm(splitDose(q)[0]))` 所需分片都已进入 `POOL_FILES`（避免同页连续提交不同首字母查询时读到上一题的旧结果）；`?legacy=1` 仍要求 `IDX_READY`。探针输出 `ready/ready_mode/pool_ready/idx_ready/idx_pending/legacy/missing_shards`，错误提示区分分片/legacy/显式 core 加载中，不再一律报 core 超时。新增 `--legacy` 选项做兼容验证。
- **真浏览器结果（现有生产 `site/dist`，未改 dist/build.py）**：
  - 默认（分片稳定态）：**规则层 7/7 PASS；数据层 8/8 PASS（FAIL 0 / ERROR 0，观察 WARN 6 条不阻塞）**，退出 0；8 条全部 `ready_mode=shard, pool_ready=true, idx_ready=false, idx_pending=false`。
  - legacy（`--legacy --only plavix,tylenol`）：规则层 7/7 PASS；数据层 2/2 PASS，`ready_mode=core, idx_ready=true, legacy=true`，退出 0。
- **单测**：`tests/test_ui_sort_readiness.py` 7 tests OK（分片稳定态就绪、缺分片阻塞、`IDX_P` 阻塞、legacy 等 core/就绪、无分片零结果、错误提示字段）。
- 未 commit / 未 build / 未发布 / 未改 `site/build.py` 或 `site/dist`。

## 改了什么

1. `READY_STATE_JS`（替代原 `READY_JS` 单行表达式）：返回结构化就绪态；`READY_JS = READY_STATE_JS + ".ready"`。`PROBE_JS` 复用同一段状态逻辑并带出就绪字段。
2. `check_case()`：等 `READY_JS`（可按 `legacy` 参数加 `&legacy=1`），就绪后再等结果表行；未就绪/无结果时用 `readiness_error_detail()` 报准确原因（分片未 `POOL_READY`、所需分片未入 `POOL_FILES`、显式 core 仍在加载、legacy core 未完成）。
3. `run()` / `main()`：新增可选 `--legacy`；`--index-timeout` / `--no-data` 帮助文案同步为「检索索引就绪（分片稳定态或 legacy core）」；JSON 输出增加就绪字段。
4. 新增 `tests/test_ui_sort_readiness.py`（只用 Node VM 验证 `READY_STATE_JS` 真值表与错误提示，不启动浏览器）。

## 验证命令与结果

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

& $py deploy/ui_sort_smoke.py --dist site/dist --json .tmp/anti1-frontend/ui-sort-after.json
# == 汇总：规则层 7/7 PASS；数据层 PASS 8 / FAIL 0；观察 WARN 6 条（不阻塞），耗时 4.4s
# exit=0；JSON 8/8：ready_mode=shard, pool_ready=true, idx_ready=false, idx_pending=false

& $py deploy/ui_sort_smoke.py --dist site/dist --legacy --only plavix,tylenol `
      --json .tmp/anti1-frontend/ui-sort-legacy.json
# == 汇总：规则层 7/7 PASS；数据层 PASS 2 / FAIL 0；观察 WARN 2 条（不阻塞），耗时 3.8s
# exit=0；JSON：ready_mode=core, idx_ready=true, legacy=true

& $py tests/test_ui_sort_readiness.py
# Ran 7 tests in 0.628s — OK

& $py deploy/ui_sort_smoke.py --no-data
# 规则层 7/7 PASS；词表一致（87 词）
```

- 默认 8 条查询会依次切换到不同首字母分片（plavix/glucophage/cipralex/viagra/imodium/tylenol/amlodipine/泰诺），也验证了同页连续提交时 `POOL_FILES` 检查不会误读旧结果。
- 证据 JSON / 日志：`.tmp/anti1-frontend/ui-sort-after.json`、`.tmp/anti1-frontend/ui-sort-legacy.json`、`.tmp/anti1-frontend/ui-sort-after.log`。

## 未验项

- 未重跑全套 `deploy/ci_checks.py` / 发布流程（留给 Lead / release 工位）。
- `--deep-link` 数据层可运行（单测 1 条通过），但 deep-link 模式下规则层在初始页立即执行、`app.js` 尚未加载，原本就不是完整规则检查路径；本任务未改该行为。
