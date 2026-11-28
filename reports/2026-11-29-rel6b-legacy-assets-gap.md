# REL6b 排查：旧 hashed 资源保活缺口（`boot.4e1a157387.js` 被删）

- 执行工位：`release`（任务板 `task-9` A 段，**只查 + 报告，未改代码、未 commit**）
- 日期：2026-11-29（北京谷段）
- 结论先行：**不是 `collect_legacy_assets.ps1` 的 pattern/逻辑 bug**——脚本规则正确（`4e1a157387` 符合 `^(style|boot)\.[0-9a-f]{10}\.(css|js)$`、dist 扫描/幂等/去重都没问题）。根因是**发布流程里没有「build 前跑 collect」这一步**（AGENTS §6 发布顺序只写 CHANGELOG → build → sync → tag），叠加 **v1.2.8 发布时 collect 只对「中止版」dist 做了 `-DryRun`、与最终上线 build 不一致**，导致 `boot.4e1a157387.js` 从 v1.2.8 起就没进保活清单；v1.2.9 / v1.2.10 两版又都没跑 collect，最终 v1.2.10 build 换掉 boot 哈希后，sync 把这个未登记名从 R2 删掉（**线上已 404 确认**）。

## 1. 现象与线上证据

| 对象 | 期望 | 实测（HEAD https://drugcrossref.com） |
|---|---|---|
| `assets/boot.4e1a157387.js`（v1.2.8/v1.2.9 的 hashed boot） | 保活清单里 → 200 | **404**（v1.2.10 sync 删除，`Deleted: 1 (files), 32.646 KiB` = 33,429 B） |
| `assets/style.b39711abd5.css`（同两版 hashed style） | 200 | **200**（在清单里，被 sync `--exclude` 保住） |
| `assets/boot.3d081f5454.js`（v1.2.10 新 boot） | 200 | 200（当前线上） |
| `assets/style.1f3ee72879.css`（v1.2.10 新 style） | 200 | 200（当前线上） |
| `assets/style.885ce0a604.css`（REL2-B 手工保活对） | 200 | 200 |

A/B（v1.2.9→v1.2.10）`removed 2` 正好是 `assets/boot.4e1a157387.js` + `assets/style.b39711abd5.css`（全在 `assets/`，页面 removed 0）；清单里的那个被 exclude → 只删了未登记的 boot。

## 2. 机制（脚本规则本身没坏）

`deploy/collect_legacy_assets.ps1`（REL6，2026-11-23 上线）：

- 扫描 **`site/dist/assets`**，把匹配 `^(style|boot)\.[0-9a-f]{10}\.(css|js)$` 的名字追加进 `data/legacy_assets.json`；稳定名 `style.css` / `boot.js` 跳过；通配符一律不写。
- **必须在 `site/build.py` 之前跑**：build 会覆盖 `site/dist`，上一版的 hashed 名只在 build 前那一刻还在磁盘上（脚本 docstring 第 14–16 行明确写了 runbook：`collect → build → sync`）。
- 新条目的 `expires` = 收集日（北京）+ 30 天；已登记的跳过（幂等）；过期后又出现的会重新激活。
- `deploy/sync_r2.ps1` **只读**清单（`Read-LegacyAssetManifest`），把未过期条目变成精确 `--exclude assets/<name>`，从而保住 R2 上的旧文件；过期条目忽略。

也就是说：**脚本一旦在 build 前跑过，`boot.4e1a157387.js` 会被登记、v1.2.10 sync 不会删它。** 问题出在「没跑」而不是「跑错规则」。

## 3. 为什么漏：时间线与证据

### 3.1 清单状态（`data/legacy_assets.json`，10 条）

| # | name | added | expires | source |
|---|---|---|---|---|
| 1 | `style.885ce0a604.css` | 2026-11-24 | 2026-12-20 | rel2-b-hardcoded |
| 2 | `boot.510d5a90dd.js` | 2026-11-24 | 2026-12-20 | rel2-b-hardcoded |
| 3 | `boot.ac6e1a8684.js` | 2026-11-24 | 2026-12-24 | collect |
| 4 | `style.b39711abd5.css` | 2026-11-24 | 2026-12-24 | collect |
| 5 | `boot.487d2bd942.js` | 2026-11-25 | 2026-12-25 | collect |
| 6 | `boot.767ed3bbf9.js` | 2026-11-25 | 2026-12-25 | collect |
| 7 | `boot.971f514202.js` | 2026-11-26 | 2026-12-26 | collect |
| 8 | `boot.34f2134837.js` | 2026-11-26 | 2026-12-26 | collect |
| 9 | `boot.a53ed27e4f.js` | 2026-11-27 | 2026-12-27 | collect |
| 10 | `boot.f3ac44a3f1.js` | 2026-11-28 | 2026-12-28 | collect |

- git 记录：清单最后一次改动是 `c56c7cc186d`（2026-11-27，v1.2.7 的 boot 进清单）；**v1.2.8 / v1.2.9 / v1.2.10 三版发布都没有再改过清单**。
- `boot.f3ac44a3f1.js`（v1.2.7 的 boot）在 v1.2.8 / v1.2.9 / v1.2.10 的任何 dist 里都不存在 → 属过期后自动失效的历史条目，无影响。

### 3.2 各版 dist 的 hashed 资源 vs 清单（用每版 A/B 清单复核）

| 版本 | dist 里的 hashed 资源 | 清单缺口 |
|---|---|---|
| v1.2.8 | `boot.4e1a157387.js`、`style.b39711abd5.css` | **1 个：`boot.4e1a157387.js`**（style 已登记） |
| v1.2.9 | 同上（本版未换 hashed 名） | **1 个：`boot.4e1a157387.js`** |
| v1.2.10 | `boot.3d081f5454.js`、`style.1f3ee72879.css` | **2 个：两者都未登记** |

复核命令：从 `.tmp/v129-dist-before.tsv`（v1.2.8 dist）、`.tmp/v129-dist-after.tsv`（v1.2.9）、`.tmp/v1210-dist-after.tsv`（v1.2.10）里筛 `^assets/(style|boot)\.[0-9a-f]{10}\.(css|js)$`，与 `data/legacy_assets.json` 的 name 求差集（见 §7）。三个版本每版都只有 **2 个** hashed 资源（`style` + `boot`），无其它形如 hash 的资源（`app.js` / `i18n*.js` / `atc4.js` 等都是稳定名）。

### 3.3 首次漏收的触发点（v1.2.8 发布）

`reports/2026-11-28-v128-release.md` §REL6 原文：

> REL6 collect | **本版未写入**：`-DryRun` 唯一新增 `boot.4b056daa02.js` 属**中止版、从未上线**（无缓存页引用），不登记；v1.2.7 的 `boot.f3ac44a3f1.js` 已由 Lead `c56c7cc186d` 进清单（10 条）

即：v1.2.8 发布时 collect 是对**中止版 dist** 跑的 `-DryRun`（看到的是 `boot.4b056daa02.js`），判断「不上线就不登记」——但最终上线的是另一个 build，boot 哈希是 **`boot.4e1a157387.js`**（`.tmp/frontend-v128b/assets/` 可证）；这个真正上线的 hash 从此没进清单。随后 v1.2.9 / v1.2.10 我这边发布时都没有再跑 collect（发布顺序里没这一步），于是 v1.2.10 换哈希后它被 sync 删除。

## 4. 最小修复方案（2–3 行级）

### ① 立即保护（数据，1–3 行；建议做进 v1.2.11）

在 `data/legacy_assets.json` 的 `entries` 追加 v1.2.10 的两个 hashed 资源（`expires` = 北京今日 + 30 天 = **2026-12-29**）：

```json
{ "name": "style.1f3ee72879.css", "added": "2026-11-29", "expires": "2026-12-29", "source": "collect" },
{ "name": "boot.3d081f5454.js",   "added": "2026-11-29", "expires": "2026-12-29", "source": "collect" }
```

效果：v1.2.11 build 会把这两个名字从 dist 移除，但 sync 会精确 `--exclude` → R2 上保留；`-DryRun` 的 `assets-keep` 列表从 10 → 12 条可直接验收。
**不恢复**已经 404 的 `boot.4e1a157387.js`（按 Lead 口径只防未来）。

### ② 根因修复（流程，1–2 行；文档由 Lead 拍板）

把 collect 写进发布顺序（现在 AGENTS §6 没有这一步）：

```
① CHANGELOG → ①.5 deploy\collect_legacy_assets.ps1（build 前！） → ② site\build.py → ③ sync_r2.ps1 → ④ tag/Release
```

同步更新 release skill / 派单模板里的一句话，避免下一个发布工位再漏。

### ③ 可选兜底（代码，约 3 行，允许文件 `deploy/collect_legacy_assets.ps1`）

给 collect 加 `-FromDistManifest <tsv>`：从我们每版 A/B 都会写的 dist 清单 TSV 里补收集 `assets/(style|boot).<hash>.(css|js)` 名字。这样即使漏在 build 前跑，也能用 `.tmp/vXXXX-dist-before.tsv` 事后补登记（顺序不再致命）。改动约 3 行，幂等、不影响默认行为。

## 5. 对 A/B / PUT / 线上门禁的影响（评估）

| 项 | 影响 |
|---|---|
| 生产构建 / A/B | **0 影响**：`data/legacy_assets.json` 与 `deploy/collect_legacy_assets.ps1` 都不进 `site/dist`，页面/资源哈希不变；v1.2.11 的 A/B 预期仍是「assets 新旧哈希 + 顶层页版本号/CSS 引用」这类 |
| sync PUT | **0 额外上传**；只是 `assets-keep` 的精确 `--exclude` 从 10 条变 12 条（命令行参数 +2，rclone 请求数不变） |
| R2 存储 | 多保留 2 个旧键：`style.1f3ee72879.css` 115,565 B + `boot.3d081f5454.js` 33,429 B = **148,994 B ≈ 145.5 KiB**，到 2026-12-29 后不再 exclude，会被下一次 sync 自动删除 |
| 累积量 | 每版 2 个键、30 天窗口（1–2 版/天）≈ 最多几十个键、几 MB 级，可忽略 |
| `verify_live` | 无变化（门禁只查稳定名 `assets/style.css` / `assets/boot.js`） |
| 发布时长 | 无变化（collect 扫描 19 个 assets 文件，<1 s） |

## 6. 不修的影响

- **下一次换 hashed 名（大概率 v1.2.11 或 v1.2.12）会再删 2 个**：`assets/style.1f3ee72879.css`、`assets/boot.3d081f5454.js`（当前都不在清单）。缓存了 v1.2.10 顶层页的浏览器在短缓存窗口内请求旧 hashed 资源会 404（长尾页用稳定名不受影响）。
- REL6 的初衷（「每版不再手工补、缓存旧页不缺资源」）失效，回到每版漏一个、靠人回忆补的状态。

## 7. 复核命令

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
# 1) 线上旧/新 hashed 资源状态（HEAD）
foreach ($u in @('boot.4e1a157387.js','style.b39711abd5.css','boot.3d081f5454.js','style.1f3ee72879.css')) {
  try { (Invoke-WebRequest "https://drugcrossref.com/assets/$u" -Method Head -UseBasicParsing).StatusCode }
  catch { $_.Exception.Response.StatusCode.value__ }
}
# 2) 各版 dist hashed 资源 vs 清单（脚本逻辑同 §3.2）
& $py <按 §3.2 描述的差集脚本>
# 3) collect 清单现状
Get-Content data\legacy_assets.json -Raw -Encoding UTF8
# 4) sync 的保活列表（含 -DryRun 输出里的 assets-keep 行）
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -DryRun
```

## 8. 给 v1.2.11 的建议

- **做 ①（数据 2 行）**：零风险、立即堵住下一版再删；报告单列，不阻塞发布。
- **做 ②（流程 1–2 行）**：真正根因，建议 Lead 在 AGENTS §6 / 派单模板里补上；不是我能单独拍板的文档改动。
- **③ 顺延**：可选加固，等 v1.2.12+ 或与 REL6c 一起做。
- 本段**未改任何文件、未 commit**（`task-9` A 段只查 + 报告）。

## 9. Lead 处置（2026-11-29，已确认）

1. **修复 ① 批准，但采用「跑脚本」而不是手改**：v1.2.11 **build 前**执行 `& .\deploy\collect_legacy_assets.ps1`（幂等），由脚本把当前 `site/dist` 的 `boot.3d081f5454.js` / `style.1f3ee72879.css` 自动并入 `data/legacy_assets.json`（expires 按现有条目规则，零 PUT）；发布报告须给出 `git diff data/legacy_assets.json` 实际变化（预计 2 条）。
2. **修复 ② 已落地**：`AGENTS.md` §6 发布顺序已改为「① CHANGELOG → ② `collect_legacy_assets.ps1`（**必须在 build 之前**，附 REL6b 事故说明）→ ③ build → ④ sync → ⑤ tag/Release」；**v1.2.11 起按此执行**，报告写一句「collect 已在 build 前跑」。
3. **修复 ③ 顺延**：`-FromDistManifest` 兜底登记进需求队列（P3），不阻塞发布。

