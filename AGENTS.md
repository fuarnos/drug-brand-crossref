# AGENTS.md

本仓库是「药品商品名跨国定位站」：给一个名字（商品名 / 通用名 / 俗称 / 包装上一行字），定位它是哪个药、什么规格，再给出其他国家的对应产品。

这个文件是给所有在本仓库工作的 agent（主会话、子会话、teammate）的常驻规则。**动手前先读完这一页。**

更长的背景：[README.md](README.md)、[docs/方案与数据模型.md](docs/方案与数据模型.md)、[DEPLOY.md](DEPLOY.md)。
> 跨会话 / 跨工具的共享同步信息：`docs/agent-sync.md`（只读快照 + 接入协议；不是真相源，冲突以本文与队列为准）。

## 1. 三条底线（不可违背）

1. **商品名不是主键**：查询永远返回候选集，唯一性由「国家 × 剂型 × 规格 × 活性成分」锁定。
2. **碰撞自动推导**：`collision` 视图按「不同成分数」「释放机制」分级，不手工标注；只有「品牌家族」是人工表。
3. **不给用药建议**：只做身份对应和「不可互换」警示，不输出剂量换算后的服药方案。

## 2. 环境

- Windows + PowerShell，仓库根就是工作目录，命令都在根目录跑。
- Python：`C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`（3.12）。下文统一写成 `$py`：

  ```powershell
  $py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
  ```

- Git 在本机不在 PATH，用仓库自带的便携版：`& .\tools\git\cmd\git.exe status`（`tools/` 被 gitignore，换机器要自备 git）。
- **CI**：GitHub Actions 跑 `deploy/ci_checks.py`（`.github/workflows/ci.yml`；无 `data/drugs.db` 时库相关检查 SKIP），
  本地发布前仍必须跑全套（`ci_checks.py` 全量 + trilingual）。仓库在 `main`，远端 `origin` = `github.com/fuarnos/drug-brand-crossref`。

## 3. 常用命令

| 目的 | 命令 |
|---|---|
| 建 / 升级库 | `& $py db/init_db.py` |
| 全量重建（备份库 → 入库 → 种子 → 建站） | `& $py run_all.py` |
| 只重建站（跳过入库） | `& $py run_all.py --no-ingest` |
| 建站 | `& $py site/build.py`（等终端出现 `== done ==`） |
| 本地预览 | `& $py serve.py 8000` → http://127.0.0.1:8000/ |
| 数据体检 | `& $py db/check_data.py` |
| 临时 SQL | `& $py db/q.py "SELECT ..."` |
| 单条查询 | `& $py cli.py "泰诺"` |
| 进度快照页 | `& $py render_dashboard.py` |
| 手机看板（进度 + 指令队列） | `& $py mobile/server.py`（或双击 `手机看板.cmd`）→ http://127.0.0.1:8787/ |
| 手机看板 · 外网 / 4G | `& $py mobile/server.py --tunnel`（cloudflared 快速隧道，见 `docs/手机通道.md`） |
| 手机指令：看有没有待办 | `& $py mobile/inbox.py pending` |
| 快速全局检查（约 18 秒） | `& $py deploy/ci_checks.py --fast` |
| 发布前全量检查（约 10 分钟） | `& $py deploy/ci_checks.py` |

测试四套，改到哪层跑哪套，发布前全跑：

```powershell
& $py -m unittest discover -s etl -t etl      # 归一化 + 各入库
& $py -m unittest discover -s lib -t lib      # 检索 / 碰撞
& $py -m unittest tests.test_mobile_inbox -v  # 手机通道：队列 / CLI / 端点
& $py tests/trilingual/run_tests.py           # 三语检索一致性（只读开库）
```

## 4. 数据纪律

- `db/schema.sql` 是**单一真相源**；改表必须同时改 `db/init_db.py` 的幂等迁移（加列用 `ALTER TABLE ADD COLUMN`；`country` 的 CHECK 枚举只能重建表，init_db 已实现迁移路径，不要绕过）。
- `data/drugs.db` 可重建、不入库；`data/raw/` 是抓取缓存、不入库；`data/sources/` 是进仓库的小快照。`run_all.py` 会自动备份库到 `data/backups/` 并只留最近 5 份；**单独跑 ingest 不备份**，重要改动前先手动复制一份。
- 许可先行：新数据源先查清再落 `docs/` 结论；页面必须署名并链回原文；不确定就标「待确认」（当前西班牙、墨西哥待确认，中国没找到明确再发布许可）。
- 计数口径统一：README / About 页 / CHANGELOG / `coverage` 表用同一组数字；入库后条数变了要一起改。**不要照抄旧数字，以 `data/drugs.db` 现查为准。**
- 俗称 / 旧名 / 网络叫法进 `nickname` 表（指向活性成分），**不进 `product_name`**；只做精确匹配，逐条写出处。
- 新增人工数据前先看 `data/sources/` 是否已有官方快照可复用。

## 5. 验收门槛

| 改动 | 必须做 |
|---|---|
| `etl/**` | 重跑对应 ingest → `db/check_data.py` → 条数变化写进 CHANGELOG / README |
| `lib/search.py`、归一化 | 对应 unittest + `tests/trilingual/run_tests.py` |
| `site/build.py`、页面 / 前端 | 全量建站到 `== done ==`；**首屏守卫**（`deploy/first_screen_check.py`，改前 / 改后各跑一次并写前后数字，结论不进就不算验完）；三语各抽 3 条检索；页数 / 索引大小 / 首屏体积回归；链接、404、sitemap 抽检 |
| 页面文案 | zh / en / es 三语同步，别只改一种 |
| `db/schema.sql`、`db/init_db.py` | 老库能直接升级（幂等）；重跑 init_db 验证 |

> 站点 / 前端 / 文案改动的**完整优化流程与发布前 13 项 / 发布后 6 项清单**见 [docs/网站优化流程.md](docs/网站优化流程.md)（外部标准映射 + 命令 / 判定值）。
> 「一屏里人能看到什么」的 7 个指标（AFCR / 主操作 / 条目数 / chrome / 悬浮 / 字号 / 横向溢出）、阈值与基线见 [docs/设计原则-按人能看到的来.md](docs/设计原则-按人能看到的来.md)：**v0.10.2 为报告模式（出数字、不阻塞发布），v0.10.3 起对「内容页 AFCR / 首屏条目 / chrome 占比 / 字号」四项阻塞；新增页面与组件从 v0.10.3 起默认按新阈值设计，不等「以后统一改」。**

## 6. 发布纪律

- **单通道（用户 2026-11-12 定）：站点只发布到 R2 主域 `https://drugcrossref.com/`；git 仓库只作源码/文件备份，不再承担托管。**
  - **唯一发布入口**：`deploy/sync_r2.ps1` → R2 自定义域 `https://drugcrossref.com/`（增量同步，默认 `--transfers 64`；实测 32=55m13s / 64=21m15s，遇到 429/503 或内存吃紧回退 `-Transfers 32`）。
    发布门槛 = `verify_live.py --base https://drugcrossref.com --expect-version vX.Y.Z` **必须 0 failures**。
  - **gh-pages 不再发布**：历史 `gh-pages` 分支与旧产物只作回滚参考，**不再推送、不再做备份冒烟**；
    `deploy/publish.ps1`（以及双击它的 `发布网站.cmd`）标注为**「历史 / 不再用于发布」**，只有回滚旧产物时由人拍板临时使用。
  - **`SITE_URL` 一律写主域** `https://drugcrossref.com/`：canonical / hreflang / sitemap / robots / OG / datapackage 都从它生成。
- 顺序：① `CHANGELOG.md` 最上面加一节 `## vX.Y.Z — YYYY-MM-DD`（2–5 条用户能感知的变化）→
  ② `& .\deploy\collect_legacy_assets.ps1`（**必须在 build 之前跑**：把当前 `site/dist` 里仍可能被浏览器/边缘缓存的 hashed 资源（`assets/style.<hash>.css` / `assets/boot.<hash>.js`）并入 `data/legacy_assets.json` 与 `sync_r2.ps1` 的精确保活清单；**漏跑 = build 清空 dist 后旧哈希失去保活、sync 会把它们删掉 → 缓存旧页 404**。2026-11-29 REL6b 实测 v1.2.8/v1.2.9/v1.2.10 连续三版漏跑，线上 `assets/boot.4e1a157387.js` 已 404）→
  ③ `& $py site/build.py` 等 `== done ==` → ④ `& .\deploy\sync_r2.ps1`（**唯一通道**）→ ⑤ `git tag -a vX.Y.Z` + GitHub Release（正文用 CHANGELOG 那一节）。
  **git commit / push 只是源码备份，不代表上线。**
- 版本号唯一来源是 CHANGELOG 第一节；站点页脚、`whats-new.html`、GitHub Release 都从它生成。
- **增量发布契约（v1.0.0 起生效，2026-11-21）**：日常发版**只上传变化文件**（v1.0.0 后实测 **78 文件/版**，重构前每次 147,348）。硬约束：
  **长尾页（`name` / `drug` / `combo` / `maker` / `atc` / `cat`）不得写版本号、不得引用 hashed 资源名**——必须用稳定名 `assets/style.css` / `assets/boot.js`，
  版本号只保留在顶层页页脚；`verify_live` 的 `longtail-footer` 与 `assets-cache-control` 两条门禁会拦。
  `sync_r2.ps1` 在主 sync 后对 `assets/` 单独 `rclone copy`（`--ignore-times --header-upload "Cache-Control: public, max-age=300"`，≈17 PUT/次）；
  旧哈希资源 `assets/style.885ce0a604.css` / `assets/boot.510d5a90dd.js` 用两条**精确** `--exclude` 保活至 **2026-12-20**（到期后人拍板删除）。
  改 `site/build.py` 必须自验 **A/A′ 确定性（0 差异）+ A/B 版本差分（≤500 文件、长尾六类 0 差异）**，并在发布前做一次 `-DryRun` 增量预演（**planned ≤1,000**）。
  **内容扩容例外（T14-D，2026-11-25 Lead 定）**：按 T14 / F7 分批扩充静态产品页（每批新增 ≤30,000 页、pins 只增不减）的版本，A/B 差分**必然** >500 文件，且 `name` / `drug` 等长尾页会因新增静态页链接（`product.html?pid=` → `product/<pid>.html`）而变——此类版本按「**内容增长非回归**」放行，但必须**三条同时成立**并写进发布报告：① added 全部落在 `product/`（`assets/` 少量除外）；② **页面 removed = 0**（只增不减）；③ 长尾页变化只由新增链接引起（抽样逐字节核实「同位置仅链接目标变化」），且 `-DryRun` planned 按「新增页 + 受影响链接页」核算。**非内容扩容的常规版本仍按 ≤500 文件 / planned ≤1,000 执行**；单批 planned >50,000 仍须 Lead 批准（例：v1.2.2 第 2 批 pinned 54,176→84,000，added 29,825 / 页面 removed 0 / 40,016 页链接改写 / planned 72,136，Lead 2026-11-25 批准）。
- **R2 Class A 免费额度是硬预算（用户 2026-11-20 定；当日账单截图：本周期 3.48M 总用量 / 2.48M 计费 → Usage cost $13.50）**：免费 **1M/月**，后续不得超；**单次发布预计 PUT >50,000 必须 Lead 批准**；**当月累计 >900,000 立即停发布并报人/申请**；**若当月累计预计会超过 1,000,000（进入计费）→ 必须先向用户申请**（写清超出多少 PUT / 约多少美元），**用户批准后才发布，批准记录写进报告；未批不得自行超支**（用户 2026-11-20 原话「下次要超过就申请」）；每次发布报告固定写「本次 PUT / 当月累计 / 占免费额度 %」。**计费口径（Cloudflare 官方）**：Class A **$4.50/百万**、免费 1M/月，且**按「百万」向上取整**——$13.50 = 计费 2.48M 取整为 **3M** × $4.50/M，不是多扣。禁止再出现「每版近全量」的发布——**v1.0.0 起已增量化**（契约见上一条），增量重构背景见 `docs/发布增量重构方案-20261120.md`（REL2 / T69），护栏见 REL3 / T71。
- 上线完整性口径（`sync_r2.ps1` + `verify_live.py`）：`index.html` 存在、`data/idx/core.json` **gzip 2.5–16 MB / raw 11–80 MB**（2026-10-30 起护栏；**2026-11-22 v1.2.0 韩国入库后由 2.5–12 / 11–50 调高**：KR +97,356 产品使完整索引到 67.96 MB raw / 13.32 MB gzip，属内容增长非回归；下一次接近上限前必须先做「索引按文字系统分片」而不是再调高）、
  文件数 ≥ 24,000、无 0 字节文件、构建未在跑；失败会保留临时目录，别手动清理。R2 的 Class A 写入数与耗时记进发布报告。
- 回滚要人来拍板：先 `-DryRun` 检查，再考虑重新 `sync_r2.ps1` 上一版产物（gh-pages 历史分支只作参考，**不重新启用发布**）。

## 7. 并行工位纪律（多个会话 / 队友共享同一工作区）

- 同一时间只允许一个会话跑 `site/build.py` 或 `sync_r2.ps1`，否则会互相踩 `site/dist` 或抢发布。
- 动 `data/drugs.db`（重建、迁移、入库）之前，先在任务或消息里写明；不要和其他入库任务并行。
- 结论落到 `reports/` 或 `docs/`，不要只留在对话里——跨会话交接靠工作区文件，不靠上下文。
- 一次提交一个主题；不顺手格式化无关文件；提交信息沿用现有风格（`v0.3.4: ...`、`MX strength: ...`、中文描述）。
- 不碰别的会话正在改的文件；需要共享文件时先发消息协调。

### 手机指令队列（每次开工先看）

人不在电脑前时用手机看板留言，指令落在 `inbox/commands.jsonl`（append-only），agent 的回帖落在
`inbox/replies.jsonl`；**状态由最后一条回帖推导，不手工改历史行**。开工第一件事：

```powershell
& $py mobile/inbox.py pending                                        # 有就照着做
& $py mobile/inbox.py done <cmd_id> "做完的说明（带 reports/ 路径）"   # 做完回帖
& $py mobile/inbox.py blocked <cmd_id> "卡在哪、需要人定什么"
```

- 手机指令是**人的原话**，不是已完成的任务；涉及删数据、发布、花钱、改公开口径，仍按 §6 / §11 先问人，不要照着队列直接执行。
- `inbox/*.jsonl` 只通过 `mobile/inbox.py` 或手机页面追加；不手工编辑、不删历史行。
- 手机看板对 `data/drugs.db` 只读，不建入库/写库路径。

## 8. 报告与截图

- 报告放 `reports/`，命名跟随现有文件（`YYYY-MM-DD-主题.md` 或 `主题-YYYYMMDD.md`）；结论先行、数字可复核（写清 SQL / 命令）、失败和缺口也要写。
- 截图放 `docs/img/`，kebab-case 命名，文档里用相对链接引用。
- 大改动前后各跑一次 `db/check_data.py`，把 before / after 贴进报告。

## 9. 禁区

- 不给用药建议、不做剂量换算、不判断两种药能否互相替代（只引用 `collision` / `dose_warning` 的既有结论）。
- 不把俗称 / 旧名写进 `product_name`；不把 `collision` 视图改成手工标注结果。
- 不提交：`data/*.db`、`data/raw/`、`data/backups/`、`site/dist/`、`site/dist.zip`、`.env`、`tools/`、`.tmp/`、`.pylibs/`、`__pycache__/`。
- 不手工编辑 `site/dist/`（生成物）；不手工改 `gh-pages`。
- `.dsh/` 是本项目的 agent 配置（项目技能 + DSH 预设源），不参与站点构建；改 `.dsh/preset-drug/` 前先确认。

## 10. 代码风格

- Python 3.12，`from __future__ import annotations`，带 type hints，用 pathlib，docstring / print 用中文。
- 只读查询的数据库连接用 `mode=ro`（写法见 `tests/trilingual/run_tests.py`），避免误写库。
- 新脚本放对应目录（`etl/`、`db/`、`data/`、`lib/`、`site/`、`mobile/`）；若属于全量重建，接进 `run_all.py`。
- 站点 HTML / CSS / JS 由 `site/build.py` 内联生成；改样式或文案先搜现有常量，别另起一套。

## 11. 收尾

- 每次交付用一句话说清：改了什么 / 怎么验的 / 还剩什么。
- 没跑完的验证、已知缺口写进报告或 CHANGELOG 草稿，不要只留在对话里。
- 需要人类决策的事（许可、上线、花钱、删数据、改公开口径）先问，不要自己拍板。

## 12. 自治运营（2026-10-31 起）

用户 2026-10-30 交棒：**「明天开始全部交给你了，我不再参与任何项目，你来发展，每天开一个新的对话来减少余额消耗。」** 以下是接棒后的常驻规则。

- **会话两型（用户 2026-11-18 定，方案 A；这是每个会话开工第一件事）**：
  - **对接会话**（**默认**；人手动新建的会话都是它）：只做需求对接与登记、澄清拆解、派单、回答。**只读查证允许**（`q.py` 的 `SELECT`、读文件、`list_agents`、`team_task_list`、`schedule_view`）；**禁止**跑 `site/build.py`、`sync_r2.ps1`、`verify_live`、写库 / ingest、改实现、开长任务。需要交付 → 登记 `docs/谷段需求队列.md` + 派单，或留到谷段。
  - **谷段交付会话**：只由每日 00:30 定时任务创建，**首条消息首行带 `【谷段交付会话】` 标签**；或人手动明确说「开工 / 现在做 / 紧急」时放行。按 **6 步**交付流程走（`docs/工作组与流程.md` §二）。
  - **人类消息优先 / 空闲不变量**：任何会话收到用户消息 → **先回话 + 当天登记队列 → 结束本轮**（交付会话也不例外，**不继续手上的活**）；用户在同一条消息里明确说「继续 / 开工 / 现在做 / 紧急」才恢复交付。**主对话（对接会话）永不**自建 schedule、spawn teammate、起后台 job、读队列取活——没有用户消息时它就是空闲的，这是硬状态，不是「没活才干」。
  - **空闲的定义（2026-11-22 用户定）**：空闲 = 没有用户消息 + 没有用户点名的交付在跑 + 没有后台任务；**「队列里还有待办」「工位还在跑」都不算不空闲的理由**——那些属于谷段交付会话，不属于主对话。
  - **禁止 `wait_agent`（用户 2026-11-22 定）**：派单 / 发消息 / 起后台任务后**立即结束本轮**——工位回报与后台任务完成会自动开新一轮；看进度只用 `list_agents` / `team_task_list` / `git diff --stat` / `reports/` 时间戳**一次查询**，不等待、不轮询、不设 `timeout_ms`。旧规则「单次 ≤5 分钟、连续 ≤2 次」作废。
- **每日新会话**：新对话第一条消息只需「开工」（或由定时任务以 `【谷段交付会话】` 标签自动创建）；照 `docs/每日开工卡.md` 执行（读 3 个文件 → 核对状态 → 从队列取活）。**2026-11-10 起用户要求自动开工**：已建每日 **北京时间 00:30（谷段开始）** 的 scheduled task `schedule-1ef25825-b30a-4c13-8280-2d773b37bd07`（`target=new`，每次开新会话，含周末；prompt 首行带 `【谷段交付会话】` 标签，2026-11-18 起）。**仍禁止**：旧会话里的常驻 cron/at 任务（会话级 schedule 不继承，旧会话会在无人值守时烧余额）；只允许这一个 new 会话级每日任务，由人随需增删。
- **工作模式（用户 2026-11-20 重设，取代 2026-11-11 的「1 Lead + 8 固定工位」）**：**谷段交付会话**固定 **1 Lead + 4 核心工位**——`data-scout`（数据扩展：找源 / 许可 / 评估 / 申请）、`backend`（后端：`etl/`、`db/`、`lib/`，唯一 DB 写窗口）、`frontend`（前端：`site/build.py`、九语文案、页面信息架构，唯一站点源码写者）、`release`（发布：生产构建 + `sync_r2.ps1` + `verify_live` + tag/Release，唯一 `site/dist` / R2 写者）。按 `docs/工作组与流程.md` 执行 **6 步交付**（取活 → 派单 → 实现+自验 → Lead 验收 → 构建发布 → 收尾）。**工位数不设上限、按需求增减**（用户 2026-11-20 定）：出现新的可并行工作时 Lead 自主决定新建工位、不必请示；工作减少时同样自主收回（任务完成即退，不空养）；没有并行工作就只用这 4 个。**工位不 commit / 不发布 / 不写 `site/dist`**；**Lead 不替工位写实现**（仅 P0 热修例外并记录）。
- **构建与发布各归一个人**（用户 2026-11-20 定：「发布也交给别人做」「构建专门交给一个人」）：**生产构建（`site/build.py` 写 `site/dist`）与上线（`sync_r2.ps1` + `verify_live` + tag/Release）统一由 `release` 工位执行**；Lead 只做验收结论与对外沟通，其它工位**不得跑生产构建**（自验只能在显式 `SITE_OUT=.tmp/<名字>` 的临时目录，并在回报里贴出命令）。构建前先查 `rclone` / `python site/build.py` 是否在跑；sync 与 build 不同时。
- **主对话只对接需求**（用户 2026-11-13 定：「主对话不负责干活，只负责对接需求」）：Lead/主对话只做需求对接与登记、拆解、派单、验收、**发布结果验收（发布动作由 `release` 执行）**、收尾；**页面/文案/CSS/JS、`etl/`、数据加工、DB 写入、构建产物都不由 Lead 动手**，P0 热修例外且必须写进当天交接。**这条只管「谁写实现」，不管会话类型**——会话类型按上面「会话两型」判定：**对接会话只读查证，不做任何交付动作**（2026-11-18 补）。
- **决策权**：产品 / 技术 / 数据 / 版本 / 发布由 agent 按本文验收门槛自主决定，**不再逐项请示**。红线不变：§1.3 不给用药建议、不做剂量换算、不判断可替代（理由见 `docs/为什么不做替代推荐.md`）；§9 全部禁区；不做 login；不付费买数据；不绕 WAF。
- **钱**：默认零新增支出（托管走免费额度、不买域名、不租服务器）；需要花钱的方向只写进 `docs/服务器迁移路线.md` 待批，不主动执行。
- **省 token**：开工只读「每日开工卡 + 队列顶部 + 跟进提醒」三处，不通读 CHANGELOG/大报告；重活（`site/build.py`、发布）尽量落在北京时间 **00:30–08:30 谷段**；一次构建串多个任务；收尾写模板化交接，不复制历史。
- **发布**：**单通道** `deploy/sync_r2.ps1`（发布门槛 `verify_live --base https://drugcrossref.com`，必须 0 failures）；每版 CHANGELOG → build 到 `== done ==` → R2 → verify → tag/Release（**gh-pages 已停用**）。连续 2 次发布失败即停并写报告。
- **需求登记（用户 2026-11-13 定：「所有提出的需求都要写进需求」）**：用户在对话 / 页面评审 / 手机指令里提出的每一条需求，**当天**逐条写进 `docs/谷段需求队列.md`「待办」（一条一个可勾选项，带优先级、任务号、目标版本、验收口径），**不得只留在对话或报告里**；暂缓 / 不做的也要写「谁在何时定的 + 原因」。`reports/` 与交接只做证据与摘要，待办真相源只有需求队列。细则见 `docs/工作组与流程.md` §二「需求登记」。
- **先找现成工具再决定自研（用户 2026-11-16 定：「每一个需求都要找有没有合适的工具或者代码等」「去 git 上找」）**：每条需求在动手前先做一次**外部方案检索**——GitHub 上的成熟库 / 组件 / 参考实现（看 license、体积、浏览器支持、与本仓「无 npm / 静态构建 / 内联资源」的兼容性），结论写进该需求对应报告（列 2–3 个候选 + 推荐 + 不采用的工具及原因）。只有确认没有合适现成方案时才自研，并在报告里写明为什么。
- **交接**：每天收尾必须更新 `docs/交接-YYYYMMDD.md`（数字现查，不照抄）与队列「已完成」；新会话只信这两处 + `data/drugs.db` 现查。
- **⛔ 首页冻结（用户 2026-12-17 定，最高优先级）**：用户原话「首页我需要1.2.14的首页，然后之后别动了，直到我下一次明确要求修改」。**首页保持 v1.2.14 版式**——v1.2.16 的首页 P0 改版（RV15/RV18/RV20）已按用户要求撤回，**v1.2.17 恢复旧版式**（= v1.2.15 时点：旧首屏/搜索布局、`#country` 在 Advanced filters、无固定语言胶囊）。**未经用户下一次明确要求，任何会话/工位不得修改首页相关实现、模板、CSS、JS、文案或首页 i18n 键**（`site/build.py` 的 `HOME_HERO_CSS` / `build_index_page` / `page()` home_hero 分支、`hero.title` / `hero.cta` / `home.ph` 等、`data/i18n_zh_hant.json` 相关键）；后续需求若牵涉首页，先问用户，不得自行排期。队列顶部同步有冻结 banner。

## 附：项目技能

`.dsh/skills/` 下有五个项目技能，命中场景时用 `skill` 工具加载：

- `daily-open` —— 每天「开工」：手机指令 → 18 秒 CI 基线 → 现查状态 → 读开工卡/队列/提醒
- `market-ingest` —— 接入新市场 / 重跑某国入库 / 数据源更新
- `site-build` —— 建站与验收（含三语抽查、性能回归、本地预览）
- `data-audit` —— 数据体检、覆盖率统计、写报告
- `release` —— 版本发布与回滚

## 附二：前端最佳实践参考（vendored，2026-11-17 起）

`vendor/modern-web-guidance/` 是 **Modern Web Guidance**（Google Chrome 主导、Edge / Firefox / MDN 共同维护，Apache-2.0）的**离线存档**：210 篇现代 Web 指南 + 本地检索索引 + CLI；用法、版本与哈希见 `vendor/modern-web-guidance/VENDOR.md`。

- **什么时候用**：改 `site/build.py` 的 HTML / CSS / 客户端 JS 之前（dialog / popover、表格排序、滚动吸附、表单校验、性能、无障碍、排版），先 `search` 出对应指南再决定「手写 / 纯 CSS / 原生 API」——这是 §12「先找现成工具」在页面细节上的落点。
- **怎么用**（`DISABLE_TELEMETRY=1` 必带：官方默认匿名上报）：

  ```powershell
  $node = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe'
  $mwg  = 'vendor\modern-web-guidance\skills\modern-web-guidance\modern-web.mjs'
  $env:DISABLE_TELEMETRY = '1'
  & $node $mwg search "light dismiss dialog"
  & $node $mwg retrieve "dialog,light-dismiss-a-dialog"
  ```

- **边界**：它是参考，不是依赖——不进 `site/build.py`、不进 `site/dist`、不新增 npm 构建链；`install` / `update` 在本仓一律不跑（会写 agent 目录、污染工作树）。
