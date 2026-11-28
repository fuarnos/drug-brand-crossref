# 需求队列审计：`docs/需求.md` §F「疑已完成」逐条核实（2026-11-29）

日期：2026-11-29（北京，UTC+8）｜执行：data-scout（共享任务 `task-7`）｜改动：`docs/需求.md` §F + 本报告
边界：**只读查证**（`db/q.py` 的 `SELECT`、`site/dist/**` 只读、`CHANGELOG.md` / `reports/` / queue 只读）；**未写库、未构建、未发布、未 commit；`docs/谷段需求队列.md` 一字未动**（由 Lead 收尾时按本清单勾）。

## 0. 结论先行

| # | 事项 | 结论 |
|---|---|---|
| 1 | 审计规模 | §F 原有 **8 个 ID 组**，展开为 **63 行（62 个独立条目；L8 在两组里是同一项）**——比任务书估的「约 40 条」多，因为原组把 `L1–L8` / `F1–F4` 这类区间当一行写 |
| 2 | 判定统计 | **✅ 已完成 56 行**（去重 **55 个条目**）｜ **⛔ 仍待办 4**（L10 / L12 / L15 / I1）｜ **⚠️ 部分完成、口径要改 3**（L13 / L14 / K1 韩国入库）｜ **需人 0** |
| 3 | 最关键的发现 | §F 的「组级判断」**偏乐观**：`L9–L15` 组的 7 条里只有 L9（+L11 并入 H3）真做完，**L10 / L12 / L13 / L14 / L15 都还挂着**；`I1`（collision 视图口径）**至今未改**，只是显示层修过 |
| 4 | 可直接勾掉 | **55 个独立条目**（清单见 §4）；其中 `K1（韩国入库）` 建议**改口径后勾**（数据已交付、原「申请 MFDS key」路径未走通） |
| 5 | 不要勾 | `I1`、`L10`、`L12`、`L15` 保持 `[ ]`；`L13` / `L14` 建议**改写为剩余项**而不是勾掉（见 §3） |
| 6 | 证据口径 | 全部现查：现库 SQL、`site/dist` 产物、`CHANGELOG.md` 行号、`reports/` 文件、queue「已完成」区行号；**未照抄旧报告结论**（旧报告只用于定位版本，逐条都回到现库/现站/CHANGELOG 复核） |

## 1. 方法与证据优先级

按任务书：**① 现库现查 ② 现站/现产物 ③ `CHANGELOG.md` 版本节 ④ `reports/` ⑤ `git log`**。本轮实际用到前四项（`git log` 未用：CHANGELOG + 报告已足够定位版本，且避免把 commit 历史当唯一证据）。

统一命令前缀：

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
```

| 证据类型 | 本轮用的具体命令 / 文件 |
|---|---|
| 现库 | `& $py db/q.py "SELECT COUNT(*) FROM product_name"`（M6）；`... WHERE country IN ('TW','SG','HK','KR','JP','MY') GROUP BY country`；`db/schema.sql:350-374`（collision 视图） |
| 现站 | `site/dist/product/*.html` 计数（144,000）；`site/dist/name/tylenol-extra-strength.html`（L10）；`site/dist/maker/kenvue-brands-llc.html`（L12：61 个 `<tr>`、无 `page=`）；`site/dist/about.html` / `warn.html`（L15：无 `id="toc"`）；`site/dist/assets/style.css:20`（E6 `--band-w`）；`deploy/first_screen_check.py`（Q11：unstable 31 / suspect 27 / median 4 处） |
| CHANGELOG | 逐版本节（v0.7.0 / v0.8.0 / v0.8.3 / v0.9.0 / v0.11.9 / v0.11.10 / v0.12.1–v0.12.4 / v0.13.1–v0.13.8 / v0.14.0 / v0.16.0 / v0.17.0 / v0.18.0–v0.19.0 / v1.1.1 / v1.2.0 / v1.2.2 / v1.2.5 / v1.2.8） |
| reports | `reports/2026-11-18-q11-first-screen-stability.md`、`reports/2026-11-20-v0170-release.md`、`reports/2026-11-20-lg8-switcher-splitdose.md`、`reports/2026-11-20-f1f2-first-run-flow.md`、`reports/2026-11-19-kr-english-portal-check.md`、`reports/2026-11-16-g3-salt-split.md`、`reports/pseudo-combo-audit.md`、`reports/db-window-20261030.md` |
| queue 已完成区 | `queue:585–731`（K4/J1/J1a/L7/L8/L9/I8/P1/Q11/E/L 等）、`queue:910`（CN DB 窗口）、`queue:929–934`（TW/SG） |

## 2. 八组原判断 vs 本次结果

| 原组 | 原说法（§F） | 展开 | 本次结果 |
|---|---|---|---|
| E1–E6、L1–L8、K1、I1、H3、H6 | v0.11.9–v0.11.10（已完成区 620–658） | 18 | **17 ✅ + 1 ⛔（I1）** |
| L9–L15、N1–N4、P1 叠字、I8 | v0.12.1–v0.12.4（593–609、586） | 13 | **8 ✅ + 1 ⚠️（L13）+ 1 ⚠️（L14）+ 3 ⛔（L10 / L12 / L15）** |
| Q11、L8 徽章、G3 排序层 | v0.11.8 / v0.13.1–v0.13.2 | 3 | **3 ✅**（L8 与上行重复计） |
| J1 / J1a、K1 韩国入库、K4 | v0.12.0 / v1.2.0 / 11-19 调研结论 | 4 | **3 ✅ + 1 ⚠️（K1 韩国入库）** |
| LG2 / LG7 / LG8 / M7 / F1–F4 / F5 | v0.13.8–v0.19.0、v1.1.1 | 9 | **9 ✅** |
| P1 每产品一主页、T16、REL6 | v1.1.x 静态产品页 / v1.2.2 保活清单 | 3 | **3 ✅** |
| TW、task-82、task-88、SG、task-132、task-137、task-138、task-149 | v0.7.0–v0.8.4、v1.2.x | 8 | **8 ✅** |
| task-133/127/128/129、M6 | 各次写库窗口；`product_name` 942,585 | 5 | **5 ✅** |
| **合计** | — | **63 行** | **56 ✅ / 4 ⛔ / 3 ⚠️** |

## 3. 仍待办 4 条 + 部分完成 3 条（逐条说清缺什么）

| ID | queue | 判定 | 缺什么 / 怎么改 |
|---|---|---|---|
| L10 | 382 | ⛔ 仍待办 | 商品名页「首屏产品概览 → 具体制剂 → 市场差异 → 登记详情」四段未做。现站 `site/dist/name/tylenol-extra-strength.html` 仅 2 个 `<h2>`（成分名 / 相关品牌名称与配方差异），8,238 B；CHANGELOG 无「产品概览」 |
| L12 | 384 | ⛔ 仍待办 | 厂商页分页+页内搜索未做：`site/dist/maker/kenvue-brands-llc.html` 页面自述「Showing the first 60 of 558 products」、61 个 `<tr>`，HTML 无 `page=`、无分页控件；与 H4（queue:349）同一项，H4 在 §C 仍 `[ ]` |
| L13 | 385 | ⚠️ 部分 | 已有：页内搜索 + ATC 子类筛选（v0.11.7 `CHANGELOG.md:257`）、状态改文字摘要（v0.13.1 `:191`）。缺：卡片突出成分名 / 状态与市场数第二行 / 展开显示完整状态明细 |
| L14 | 386 | ⚠️ 部分 | 已有：<768px 卡片化（v0.12.2 `CHANGELOG.md:215`）、0.0% 原因可点开（v0.14.0 `:144`）。缺：固定表头 / 数字右对齐 / 完整度细进度条 |
| L15 | 387 | ⛔ 仍待办 | 关于页 / 警示页页内目录未做：`site/dist/about.html`、`site/dist/warn.html` 均无 `id="toc"` / 目录标记；CHANGELOG 无「页内目录」 |
| I1 | 360 | ⛔ 仍待办 | `collision` 视图仍 `COUNT(DISTINCT p.release) > 1`（`db/schema.sql:362`、`:364`），把 `release='none'`（来源未记录）当一个释放方式 → warning 分级与 README/About/coverage 公开计数仍虚高；v0.11.8 只修了**显示层**（`CHANGELOG.md:248`），视图口径没动 |
| K1（韩国入库） | 417 | ⚠️ 口径要改后勾 | 市场数据**已交付**：v1.2.0 上线 KR 97,356（现库现查），走 HIRA 약가마스터 **Route B**；但原条目写的「申请 MFDS `15095677` key」（Route A）**没走通**，`source` 表无 `kr_mfds_15095677`、无 `ingest_run`。建议勾 data 项 + 把「申请 key」单独留在 `docs/许可清单.md` §2.16 跟踪 |

## 4. 可从 queue「待办」勾掉（55 个独立条目 / 56 行）

`E1 E2 E3 E4 E5 E6(首页带宽比) L1 L2 L3 L4 L5 L6 L7 L8 L9 L11 N1 N2 N3 N4 P1(操作列叠字) I8 Q11 G3(排序层) J1 J1a K1(成分页可收起) K4 LG2 LG7 LG8 M7 F1 F2 F3 F4 F5 T16 REL6 P1(每产品一主页) TW task-82 task-88 SG task-132 task-137 task-138 task-149 task-133 task-127 task-128 task-129 M6 H3 H6`

> 说明：`L8` 在 §F 的两组里各出现一次（本表 63 行含重复行），queue 只有一行（queue:380），**只勾一次**。`K1` 是两件事：成分页可收起（queue:369）勾掉；韩国入库（queue:417）按 §3 改口径后勾。

## 5. 不建议勾 / 要改写（queue 保持原状，等 Lead 决定）

| queue | ID | 建议 |
|---|---|---|
| 360 | I1 | 保持 `[ ]`，待数据层单独立项（视图口径 + 公开数字同步） |
| 382 | L10 | 保持 `[ ]`；若近期不做，可改写成「商品名页四段结构（待排）」 |
| 384 | L12 | 保持 `[ ]`；与 H4（queue:349）合并成一条，避免两处挂同一件事 |
| 385 | L13 | 不勾；改写成剩余项「分类页卡片层级 + 状态明细展开」 |
| 386 | L14 | 不勾；改写成剩余项「固定表头 / 右对齐 / 细进度条」 |
| 387 | L15 | 保持 `[ ]` |
| 417 | K1 韩国入库 | 数据项可勾；建议同时补一句「MFDS `15095677` Route A 仍未接入（卡韩国实名账号）」 |

## 6. 口径问题（建议 Lead 收尾时顺带处理）

1. **§F 原判断偏乐观**：`L9–L15` 组被整体标成「v0.12.1–v0.12.4 已完成」，实际 L10/L12/L13/L14/L15 未交付。以后 §F 的「组级证据」宜按 ID 写，不按区间写。
2. **同一 ID 两名**：`E6`（首页带宽比 vs 非 GitHub 纠错入口）、`L8`（徽章收敛在两组重复）、`K1`（成分页收起 vs 韩国入库）、`P1`（操作列叠字 vs 每产品一主页）——建议 queue 侧给其中一个改名（如 `E6b` / `K1b`），否则勾选时容易勾错。
3. **`E6` 非 GitHub 纠错入口**（queue:331）是用户 2026-11-13 明确「先放着」的**暂缓/不做**决策，不应出现在「待办」等勾——建议移到 §E 或标注「不做」。
4. **行号漂移**：§F 原引用的 queue 行号（244–299、279、267 等）与 2026-11-29 现状已不符（queue 顶部每日新增计划块）。本报告与 `docs/需求.md` §F 统一改用**现读行号 + ID**，勾选时以 ID 搜为准。

## 7. 复现命令

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

# 现库：M6 / 市场条数
& $py db/q.py "SELECT COUNT(*) AS n_product_name FROM product_name"
& $py db/q.py "SELECT country, COUNT(*) n FROM product WHERE country IN ('TW','SG','HK','KR','JP','MY') GROUP BY country"

# collision 视图口径（I1 仍待办）
& $py db/q.py "SELECT sql FROM sqlite_master WHERE name='collision'"
# 或直接看 db/schema.sql:350-374

# 现站：静态产品页 / name 页结构 / maker 页行数
(Get-ChildItem site/dist/product -Filter '*.html' | Measure-Object).Count       # 144,000
[regex]::Matches((Get-Content site/dist/name/tylenol-extra-strength.html -Raw -Encoding utf8), '<h2').Count   # 2
[regex]::Matches((Get-Content site/dist/maker/kenvue-brands-llc.html -Raw -Encoding utf8), '<tr').Count        # 61（≈60/558）

# 现站：E6 带宽比 / Q11 稳定性门禁
Select-String -Path site/dist/assets/style.css -Pattern '--band-w' -Encoding utf8
foreach ($kw in 'unstable','suspect','median') { (Select-String -Path deploy/first_screen_check.py -Pattern $kw -Encoding utf8 | Measure-Object).Count }

# CHANGELOG / queue 证据（例）
Select-String -Path CHANGELOG.md -Pattern '^## v0\.11\.10' -Encoding utf8
Select-String -Path docs/谷段需求队列.md -Pattern '\*\*L10\b' -Encoding utf8
```

## 8. 缺口 / 未做

- **未跑 `git log`**：版本证据用 CHANGELOG + queue 已完成区 + 报告足够；若 Lead 要求 commit 级证据，可补 `git log --oneline --grep=<ID>`（本轮未做，避免把「有 commit」当交付证据）。
- **未改 queue**（按任务书）；本报告 §4/§5 就是给 Lead 的勾选清单。
- **L13 / L14 的「部分完成」边界**：按可见产物与 CHANGELOG 判定；若 Lead 认为现有实现已够验收，可改判 ✅（但原验收条文里的「卡片突出成分名 / 固定表头 / 细进度条」在现站未找到对应实现）。
- **`docs/需求.md` §A–§E 未动**（按任务书）；§F 已整体替换为逐条审计表，原来 8 组汇总行不再保留（信息已在本报告 §2 复现）。

_本报告为只读审计 + §F 台账更新，不含任何写库、构建或发布动作。_
