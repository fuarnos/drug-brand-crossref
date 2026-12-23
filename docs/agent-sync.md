# 跨会话 / 跨工具的共享同步板

> **只读快照，不是真相源。** 供 DSH 其他会话、工位及其他 AI 工具共用。
> 待办 → [docs/谷段需求队列.md](谷段需求队列.md)；规则 → [AGENTS.md](../AGENTS.md)；版本 → [CHANGELOG.md](../CHANGELOG.md) 第一节；数字 → 现查 `data/drugs.db`。
> 冲突以真相源为准，快照会过期。快照时点：**2026-12-23 08:20（北京，谷段收尾）**。维护：谷段交付会话收尾。

## 1. 当前状态快照

| 项 | 值 | 来源 / 现查 |
|---|---|---|
| 线上版本 | **v1.2.20** — 2026-12-23（日韩详情按 manifest 22 片懒加载 + 跨国对照按 `substance_id` 64 桶按需加载、停掉普通搜索/换国家/空闲整份 core 预取；搜索统计周报恢复；tag `v1.2.20` → `a66ad5e2f46` / Release `493324786`） | [`CHANGELOG.md`](../CHANGELOG.md) 第一节 `## v1.2.20 — 2026-12-23`；`reports/2026-12-23-v1220-release.md` |
| 数据 · 截至 2026-12-23（北京） | `product` **736,189**；`product_name` **950,207**；市场 **18**（`COALESCE(country,region)` 口径）；本段写库 = 0 | 只读 `db/q.py` 现查，与 [docs/现状.md](现状.md) §2 一致；命令见下 |
| ⛔ 首页冻结 | 保持 **v1.2.14 版式**；未经用户下一次明确要求，不得改首页实现、模板、CSS、JS、文案或首页 i18n | 用户 2026-12-17 定；[AGENTS.md](../AGENTS.md) §12、[队列顶部冻结 banner](谷段需求队列.md) |
| 每日 00:30 自动开工 | **运行中（active）**：2026-12-23 00:30 北京自动开出本轮会话；下次 **2026-12-24 00:30（北京）**（`schedule-1ef25825-b30a-4c13-8280-2d773b37bd07`） | 开工 `schedule_list` 现查：`status=active`、`scheduledAtLocal=2026-12-24T00:30:00+08:00` |
| 构建 / 写库 / 发布 | **无在跑**；v1.2.20 已上线（2026-12-23 02:19 北京）：`verify_live` **61/0/0**（Lead 独立复核 61/0/0）、全量 CI **15/0/0**、A/A′ 0、A/B 197≤500、首屏 24 扫描 0 退化；本次 PUT **221**、12 月累计 **485,216 = 48.52%**；无 DB 写入。⚠️ 下版前处理 **INFRA-R2-1**（runtime 缺 botocore，本次 lang-root 经官方 helper 补 7 PUT） | `reports/2026-12-23-v1220-release.md`；Lead 独立 `verify_live --expect-version v1.2.20 --compare-dist` 通过（exit 0 / 0 failures / 0 warnings） |
| 自有代码许可 | **MITNC-1.0（MIT + NO CLAUDE）**，SPDX `LicenseRef-MITNC-1.0`；仅覆盖自有代码，数据按来源逐个许可；非 OSI 开源 | [LICENSE](../LICENSE)；<https://github.com/the-shop/mitnc> |
| 下一个入口 | 先看 [docs/谷段需求队列.md](谷段需求队列.md) 顶部；状态摘要看 [docs/现状.md](现状.md)；下一步建议 = **INFRA-R2-1** 发布依赖/预检 → **ANTI-7** 防漂移 → NEXT-3/4/5 等（按 PLAIN-1 人话路线） | 待办唯一真相源；不复制待办 |
| 需要用户拍板 | **ANTI-2** collision 公开口径；**LEGACY-1** 两条到期旧哈希最终删除；其余待批 / 待定只看 [队列顶部](谷段需求队列.md)。上海医保局申请已由用户 2026-12-22 告知已回复、不考虑 → **关闭，取消 12-24 节点** | [queued](谷段需求队列.md) · [跟进提醒](跟进提醒.md) |

数据现查（`$py` 见 [AGENTS.md](../AGENTS.md) §2；均为只读 `db/q.py`）：

```powershell
& $py db/q.py "SELECT COUNT(*) AS products FROM product"
& $py db/q.py "SELECT COUNT(*) AS product_names FROM product_name"
& $py db/q.py "SELECT COUNT(*) AS markets FROM (SELECT COALESCE(country,region) AS market FROM product GROUP BY COALESCE(country,region))"
```

## 2. 谁在写：认领表 + 资源锁

**当前认领（交付工位，advisory）**

| 任务 | 会话 / 工位 | 写作用域 | 开始（北京） | 状态 |
|---|---|---|---|---|
| 当前无在跑（2026-12-23 已收尾；今日工位交付完成，见 §6） | — | — | — | — |

**硬规则**（摘自 [AGENTS.md](../AGENTS.md) §7 / §12 与 [docs/工作组与流程.md](工作组与流程.md) §三）：

- `data/drugs.db` 同一时间只一个写窗口，默认 `backend`。
- `site/build.py` 源码同一时间一个写者，默认 `frontend`；临时工位按任务 `write_scopes`。
- 生产构建与上线只 `release`，且串行；其它工位不得生产构建，自验构建只能写显式 `SITE_OUT=.tmp/<名字>` 的临时目录，并在回报里贴出命令。
- ⛔ 首页冻结：保持 v1.2.14 版式；未经用户下一次明确要求，不得改首页实现、模板、CSS、JS、文案或首页 i18n，也不得自行排期涉及首页的需求。
- 工位不 commit / 不发布 / 不写 `site/dist`；Lead 不替工位写实现（仅 P0 热修例外，须记入当天交接）。
- `write_scopes` 以任务派单为准。

**认领 / 释放**：动手前在表内加一行，并在队列条目写明任务 / 工位 / 写作用域；收尾更新状态。表是 advisory，不替代任务 `write_scopes`。

## 3. 唯一真相源地图

| 想知道什么 | 去看 |
|---|---|
| 规则 / 底线 / 验收 / 发布 | [AGENTS.md](../AGENTS.md) |
| 待办（唯一真相源） | [docs/谷段需求队列.md](谷段需求队列.md) 顶部 |
| 状态 | [docs/现状.md](现状.md)；[docs/每日开工卡.md](每日开工卡.md) §1 |
| 版本（唯一来源） | [CHANGELOG.md](../CHANGELOG.md) 第一节 |
| 流程 / 工位 | [docs/工作组与流程.md](工作组与流程.md) |
| 交接 | `docs/交接-YYYYMMDD.md`（模式占位；当前最新：[docs/交接-20261223.md](交接-20261223.md)） |
| 证据 | [reports/](../reports/) |
| 决策 | [docs/决策.md](决策.md) |
| 手机指令 | [mobile/inbox.py](../mobile/inbox.py)（`inbox/commands.jsonl` 为运行时文件，首次有留言才生成，见 [inbox/README.md](../inbox/README.md)） |
| 数据 | [data/drugs.db](../data/drugs.db) + [db/schema.sql](../db/schema.sql) |
| 市场 / 语言注册表 | [data/markets.json](../data/markets.json)、[data/languages.json](../data/languages.json) |

## 4. 接入协议（任何 agent 照此执行）

1. **先判会话两型**（[AGENTS.md](../AGENTS.md) §12）：
   - 首条消息首行带 `【谷段交付会话】` 标签，或人明确说「开工 / 现在做 / 紧急」→ **谷段交付会话**，走交付流水线（[docs/工作组与流程.md](工作组与流程.md) §二）。
   - 其余（尤其是人手动新建）→ **对接会话**：只读查证 + 登记 + 拆解 + 派单 + 回答；**不 build / 不发布 / 不写库 / 不改实现 / 不开长任务**。
2. **读的顺序（省 token）**：[AGENTS.md](../AGENTS.md) → 本页 → [docs/现状.md](现状.md) → [docs/谷段需求队列.md](谷段需求队列.md) 顶部 + [docs/每日开工卡.md](每日开工卡.md)。需要时按 §3 跳转；别通读 CHANGELOG / 历史报告。
3. **人类消息优先**：收到用户消息 → 先回答 + 当天登记队列 → 结束本轮；只有用户明确说「继续 / 开工 / 现在做 / 紧急」才继续交付。
4. **写**：所有新需求当天进队列「待办」，一条一个可勾选项，带优先级 / 任务号 / 验收；只动自己 `write_scopes`；共享资源按 §2；不手工改历史。
5. **红线速览**（详见 [AGENTS.md](../AGENTS.md) §1 / §9）：商品名不是主键，查询永远返回候选集；`collision` 由规则自动推导，不手工标注；只做身份对应 +「不可互换」警示，不给用药建议、不做剂量换算、不判断可互换；不提交 `data/*.db`、`data/raw/`、`data/backups/`、`site/dist/`、`.env`、`tools/` 等。
6. **收尾**：更新队列、交接、开工卡 §1，刷新本页 §1、§2（并在 §6 追加一条）；按「改了什么 / 怎么验的 / 还剩什么」回报。

**其他 agent 开场白（可直接转发，≤60 字）**：

```text
请先读 <仓库根>/AGENTS.md 与 docs/agent-sync.md，按 §4 接入并判断会话类型，再开始。
```

## 5. 更新约定

- **谷段交付会话收尾**：刷新 §1、§2，并在 §6 顶部记一条。
- **对接会话**：只读，不改本页。
- **其他工具 agent**：只读；需改内容先登记 [队列](谷段需求队列.md)「待办」，不直接改本页。
- 数字必须写「截至 YYYY-MM-DD（北京）」。过时写「**已过期，待现查**」；快照不当现查数字引用。与真相源冲突时以真相源为准，并立即修本页。
- §6 历史只追加不改写：新条目置顶；表内最多留 10 条。

## 6. 最近变更

| 最近变更（倒序，最多 10 条） |
|---|
| 2026-12-23 — v1.2.20 上线（ANTI-1 日韩详情 22 分片 + 64 个 xmap 桶按需加载、普通搜索/换国家不拉整份 core；ANTI-6 搜索周报恢复）· 全量 CI 15/0/0 · verify 61/0/0 · 221 PUT / 12 月 485,216（48.52%）· A/B 197≤500 / HTML removed 0 / 长尾 0 · 首次 ui-sort 误报停手修测试后过 · lang-root botocore 异常补 7 PUT → INFRA-R2-1；tag v1.2.20 a66ad5e2f46 / Release 493324786 |
| 2026-12-22 — 上海医保局申请关闭（用户：已回复、不考虑）；取消 12-24 节点，不据此入库/改口径 |
| 2026-12-22 — v1.2.19 上线（NEXT-1B 数据证据卡 + NEXT-2b 首屏恢复 + 静态产品页资源路径修复）· 全量 CI 15/0/0 · verify 61/0/0 · 162,712 PUT / 12 月 48.50% · NEXT-6 审计 + NEXT-9 矩阵 + NL 到期复核 · PLAIN-1 人话公告/路线 · LIC-1 MITNC-1.0 · 到期旧哈希保留 LEGACY-1 |
| 2026-12-20 — v1.2.18 上线（NEXT-2 v1 逐行命中依据；首屏 results items 退化接受 → NEXT-2b）· NEXT-1 审计 + NEXT-1A `data/source_evidence.json` · TOOL-1 `db/q.py` 只读 · 每日 00:30 任务恢复 |
| 2026-12-20 — 每日 00:30 谷段自动开工按用户指示恢复（active，下次 12-21 00:30 北京）；§1 状态行更新 |
| 2026-12-20 — SYNC-1 建立本页 |
