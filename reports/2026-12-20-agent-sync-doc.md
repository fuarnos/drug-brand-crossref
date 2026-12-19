# 2026-12-20 SYNC-1 跨 agent 共享同步信息文档交付报告

> 结论：已新建跨会话 / 跨工具共享同步板，并完成两处单行指针、路径与边界自验。只改授权文件；未 commit / push、未 build / 发布 / 写库、未改站点或首页。

## 1. 改了什么

| 文件 | 改动 |
|---|---|
| [docs/agent-sync.md](../docs/agent-sync.md) | 新建主交付：只读快照（不是真相源）+ 认领表与资源锁 + 真相源地图 + 接入协议 + 更新约定 + 最近变更。共 **91 行**，§1 前 **6 行**，开场白 **60 字**。 |
| [AGENTS.md](../AGENTS.md) | 导语段后、`## 1.` 前只加指定的 1 行指针；`git diff --numstat -- AGENTS.md` = `1 0`。 |
| [docs/现状.md](../docs/现状.md) | §3 表末只加指定的 1 行指针；`git diff --numstat -- docs/现状.md` = `1 0`，保留原文件 CRLF。 |
| [reports/2026-12-20-agent-sync-doc.md](2026-12-20-agent-sync-doc.md) | 本报告，新建。 |

主交付覆盖：§1 现查快照与入口；§2 交付认领表（初始「当前无（无在跑工位）」）与摘要式资源锁；§3 唯一真相源地图；§4 会话两型、读序、人类消息优先、登记 / 写作用域 / 红线 / 收尾与可转发开场白；§5 更新约定；§6 首条 `2026-12-20 — SYNC-1 建立本页`。

未改 `docs/谷段需求队列.md`、`.dsh/`、`site/`、`data/`、`db/`、`lib/`、`etl/`、`deploy/`，未引入依赖或新脚本，未建 schedule / 服务。

## 2. 现查与核对（2026-12-20，北京）

现查时点：**05:40（北京）**。`$py` 定义见 [AGENTS.md](../AGENTS.md) §2；三条查询均为只读 `db/q.py`：

```powershell
& $py db/q.py "SELECT COUNT(*) AS products FROM product"
& $py db/q.py "SELECT COUNT(*) AS product_names FROM product_name"
& $py db/q.py "SELECT COUNT(*) AS markets FROM (SELECT COALESCE(country,'EU') AS market FROM product GROUP BY COALESCE(country,'EU'))"
```

| 查询 | 结果 |
|---|---:|
| `product` | **736,189** |
| `product_name` | **950,207** |
| 市场数（`COALESCE(country,'EU')` 分组后计数） | **18** |

- 另跑分组明细：18 行，17 个国家值 + 空 `country` 归 `EU` 2,112 条；与 `docs/现状.md` §2 的 **736,189 / 950,207 / 18** 一致，无差异。
- 版本只读 [CHANGELOG.md](../CHANGELOG.md) 第一节：`## v1.2.17 — 2026-12-17`（**v1.2.17**）；未跑 `verify_live`。
- 在跑状态：**05:40:32（北京）** 的 `list_agents` 为 `lead`（inactive）与本次一次性文档工位 `sync-doc`（running），无 `backend` / `frontend` / `release` 等交付工位。按 `site/build.py`、`sync_r2.ps1`、`rclone sync`、写库 / ingest 等关键词扫描 `Win32_Process` 的 python / rclone / pwsh 进程：`MATCHED_RELEVANT_PROCESSES=0`。故 §1 记构建 / 写库 / 发布均为 **无**。
- 首页冻结与自动开工状态按仓库记录写入：用户 2026-12-17 冻结首页；`docs/每日开工卡.md` §1 与 `docs/现状.md` 顶部记每日 00:30 任务已暂停、恢复需人工。

## 3. 怎么验的

### 3.1 文档结构、行尾与路径

用临时 Python `-c` 校验（未落盘）：读取 [docs/agent-sync.md](../docs/agent-sync.md)，解析全部 Markdown 链接目标（相对文档目录 `resolve()`）并检查关键路径样式引用。结果：

```text
LINES 91 OPENING_LINES 6 OPENER_CHARS 60
MARKDOWN_LINK_TARGETS_UNIQUE 15 BAD_LINK_COUNT 0
PATTERN_OR_GLOB_REFS 3 RUNTIME_ABSENT ['inbox/commands.jsonl']
REQUIRED_SNIPPETS 24 MISSING 0
NEW_FILE_EOL LF only; no BOM; ends LF
DOC_VALIDATION_EXIT=0
```

- **15 个唯一 Markdown 目标全部存在**：规则、队列、现状、开工卡、CHANGELOG、流程、当前最新交接、reports/、决策、mobile/inbox.py、inbox/README.md、DB、schema、markets.json、languages.json。
- 关键仓库路径（`data/drugs.db`、`db/q.py`、`site/build.py`、`db/schema.sql`、`data/markets.json`、`data/languages.json`、`mobile/inbox.py`、`docs/交接-20261217.md`、`data/raw/`、`data/backups/`、`site/dist/`、`tools/`、`reports/`）均存在；`.env` 只做存在性检查、未读取内容。
- **唯一不存在的运行时路径是 `inbox/commands.jsonl`**：`inbox/` 当前只有 `README.md`；[inbox/README.md](../inbox/README.md) 明确「第一次有指令时这两个文件才会出现」，正文已注明。跳过的模式：`docs/交接-YYYYMMDD.md`、`SITE_OUT=.tmp/<名字>`；`data/*.db` glob 有匹配。
- 文档 **91 行 ≤ 260**；§1 前 6 行（≤10）；代码块开场白 60 字（≤60）；新文件纯 LF（CRLF 0）、无 BOM、结尾有换行。

### 3.2 Git 改动与范围

开工基线（编辑前）`git status --short` 已有：

```text
 M .dsh/preset-drug/cordis.patch.yml
 M "docs/谷段需求队列.md"
?? .dsh/dsh-preset-repair.ps1
```

收尾 `git status --short`（含本报告；Git 终端对中文路径的八进制转义此处按可读路径展示）：

```text
 M .dsh/preset-drug/cordis.patch.yml
 M AGENTS.md
 M docs/现状.md
 M docs/谷段需求队列.md
?? .dsh/dsh-preset-repair.ps1
?? docs/agent-sync.md
?? reports/2026-12-20-agent-sync-doc.md
```

相对开工基线，**新增改动仅 4 个授权文件**：`AGENTS.md`、`docs/现状.md` 各改 1 行；`docs/agent-sync.md`、本报告新建。`.dsh/` 两处与队列改动为开工前已有，未触碰。

`git diff --stat`（未含未跟踪的两个新文件）：

```text
 .dsh/preset-drug/cordis.patch.yml | 1 +
 AGENTS.md                         | 1 +
 docs/现状.md                      | 1 +
 docs/谷段需求队列.md              | 2 ++
 4 files changed, 5 insertions(+)
```

- `& .\tools\git\cmd\git.exe diff --numstat -- AGENTS.md` → `1 0 AGENTS.md`；`git diff -- AGENTS.md` 仅新增指定指针一行，下一行仍为空行，再是 `## 1.`。
- `& .\tools\git\cmd\git.exe diff --numstat -- docs/现状.md` → `1 0 ...`；仅新增指定指针行。
- 未触碰保护对象：开工前后 `docs/谷段需求队列.md` 的 SHA-256 均为 `9AB2F26183DBE095EF76BB7EFD32F0267271D850EE84B75CD710E749A8C4719A`（大小 373,465 B、mtime 不变；其 diff 仍是基线已有的 2 行 SYNC-1 登记）；`data/drugs.db` 的 SHA-256 均为 `9340F086BCEA3EC31F37A6CD1E9A807871AD167C4C30B5D3ADED0CE27906F960`（831,275,008 B、mtime `2026-12-16T19:27:55.7407994Z` 不变）。
- 未执行 `site/build.py`、`deploy/sync_r2.ps1`、`deploy/verify_live.py`、ingest 或写库；`git status` 无 `site/dist` 与 `data/drugs.db` 路径（两者为忽略项）。

## 4. 还剩什么 / 边界

1. **下次刷新**：由下一次谷段交付会话收尾按 §5 刷新 §1、§2，并记 §6；当前每日 00:30 自动开工已暂停，需人工恢复，不能假定会自动刷新。过时数字按页面约定标「已过期，待现查」。
2. **是否接进收尾检查表**：把「刷新本页」写进既有收尾检查表属于规则改动，本任务未做、也未改任何规则或检查表；是否接入待 Lead / 用户决定。
3. **调度器实态**：本子工位调用 `schedule_view` 被拒（子工位不能用 scheduled tasks）；「已暂停、恢复需人工」据 `docs/每日开工卡.md` §1 与 `docs/现状.md` 顶部记录，未独立读取调度器状态，Lead 验收时可另行核对。
4. **Lead 收尾**：SYNC-1 的队列勾选 / 验收、报告索引等授权外文件留给 Lead；未 commit、未 push、未发布。
