# v1.2.17 首页回退到 v1.2.14 版式（报告）

> 工位：frontend · 任务：task-16 · 日期：2026-12-17（北京）
> 用户原话：「首页我需要1.2.14的首页，然后之后别动了，直到我下一次明确要求修改」。本版撤回 v1.2.16 的 RV15/RV18/RV20 首页改版，**首页恢复 v1.2.14 版式并冻结**（AGENTS.md §12 已同步冻结条）。

## 改了什么

1. **恢复首页实现**：
   `& .\tools\git\cmd\git.exe checkout 0a75029bf4d -- site/build.py data/i18n_zh_hant.json`
   - `site/build.py`、`data/i18n_zh_hant.json` 与 v1.2.15 时点（commit `0a75029bf4d`）逐字节一致：
     `git diff --stat 0a75029bf4d -- site/build.py data/i18n_zh_hant.json` **为空**。
   - v1.2.16 的 RV15（新首屏/顺序/示例/常见任务）、RV18（`#country` 进 `.searchbar`）、RV20（固定语言胶囊）、新增 5 个 i18n 键及 `hero.title`/`hero.cta`/`home.ph` 新文案全部撤回；v1.2.15 的 13 市场数据刷新文案与 11 语同步保留。
2. **`CHANGELOG.md`**：顶部新增 `## v1.2.17 — 2026-12-17`（3 条）：首页恢复 v1.2.14 版式；按用户要求冻结首页；v1.2.15 数据刷新（736,189 产品 / 950,207 商品名 / 18 市场）与 11 语文案及规则保持不变。**v1.2.16 节原样保留为历史**。
3. **`data/release_notes_i18n.json`**：新增 `v1.2.17` 11 语（zh/en/es/zh-Hant/fr/ko/ja/cs/lv/nb/ms）各 **3 条**（与 CHANGELOG 该节条数一致），`machine_translated: true`；`_meta`：versions 104→**105**、items 407→**410**、generated_at `2026-12-17T07:45:41+08:00`。`v1.2.16` 条目保留未删。

## 怎么验的

| 检查 | 结果 |
|---|---|
| `py_compile site/build.py` | exit 0 |
| `deploy/i18n_check.py` | exit 0；**FAIL 0 / WARN 31 / INFO 43**（回到 v1.2.15 同基线）；有效字典 11 语各 **699 键**；`release notes: CHANGELOG 105 版 / json 105 版，最新 v1.2.17 译文齐；缺 0 版` |
| `git diff --stat 0a75029bf4d -- site/build.py data/i18n_zh_hant.json` | 空（工作区与 v1.2.15 时点完全一致） |
| 旧首页标记检查（源码） | `hero.title` 旧句「查一个药在其他国家叫什么」在；`hero.cta` 旧值「查药名」在；`#country` 旧位置（`#ctrydetails` 内 `label[for=country]` + `select#country`）在；`home.tasks_title` 等 5 新键不在；固定语言胶囊 CSS 不在；`app.js` 清空查询仍为 `setH1('', 'home.h1')` |

## 未做（按任务边界）

- **未 build**（没有跑 `site/build.py`，未动生产 `site/dist`）；未碰 R2、DB、`data/markets.json`、tests；未 commit。
- 发布（构建 → `collect_legacy_assets.ps1` → `sync_r2.ps1` → `verify_live --expect-version v1.2.17` → tag/Release）由 release 工位执行。
- 首页冻结生效：后续未经用户下一次明确要求，不改 `HOME_HERO_CSS`/`build_index_page`/`page()` home_hero 分支/`hero.*`/`home.ph`/`data/i18n_zh_hant.json` 相关键等首页实现与文案。
