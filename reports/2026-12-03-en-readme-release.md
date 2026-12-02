# v1.2.13 发布报告（英文版 README · Lead 接管）

- 日期：2026-12-03（北京）/ 2026-12-02（本地 PST）
- 版本：**v1.2.13**（第 81 版）
- 结论：**已上线**。`live=v1.2.13`，`verify_live` **61 checks / 0 failed / 0 warnings**；本次 PUT **118**（主 sync 99 + assets 19），12 月累计 **118 / 1,000,000 = 0.0%**。
- 交付物：GitHub 英文版 README（`README.en.md`）+ 中文 README 数字按现库校正；站点侧只有版本号 / 更新日志随之变化。

## 0. 接管背景（定时会话中断）

用户 2026-12-02 预约的一次性谷段会话 `schedule-6db885fa-587f-4f62-b077-092216f0bb2b`（原定北京 12-03 00:30）因机器休眠，**04:57 才交付**，且构建连续两次中断：

| 时间（PST） | 事件 |
|---|---|
| 13:08 | 构建第 1 次被终止：`$ErrorActionPreference='Stop'` 把 `build.py` 写到 stderr 的 i18n 提示当成 `NativeCommandError`（[.tmp/build-v1213.log](../.tmp/build-v1213.log)） |
| 13:17–13:18 | 构建第 2 次停在 `building combo pages ...` 后进程消失，无 `== done ==`、无异常日志；`site/dist` 只剩 343,064 文件半成品（[.tmp/build-v1213b.log](../.tmp/build-v1213b.log)） |

用户当日说「英文版你来负责」并选择「现在接手，构建+发布跑完」，Lead 接管剩余发布链路（构建 / 发布各归一个人的例外，已在此记录）。

## 1. 交付内容

| 文件 | 变化 |
|---|---|
| `README.en.md` | 新增 **31,237 B / 282 行**；13 个标题与 `README.md` 一一对应；顶部 `[中文](README.md) | English` |
| `README.md` | 只改数字：产品 633,722 → **731,078**、商品名 833,089 → **942,585**、市场 17 → **18**；补 KR 97,356 行 |
| `CHANGELOG.md` | 新增 `## v1.2.13 — 2026-12-03`（3 条） |
| `data/release_notes_i18n.json` | 新增 v1.2.13 的 **11 语** 文案（`_meta` versions 100→101、items 393→396） |
| `data/legacy_assets.json` | `collect_legacy_assets.ps1` 追加 2 条（`boot.423f21b3d9.js` / `style.03d796b4f4.css`，expires 2027-01-02），build 前执行 |

英译自验：本地相对链接 **5/5 可解析**（与中文版链接集合一一对应）；中文残留 57 行，全部落在命令块中文注释、数据示例（两只青蛙 / 必理痛）与语言切换，符合「命令块原样保留」的口径。数字与 `db/q.py` 现查逐项一致（各市场见附录）。

## 2. 执行记录

| 步骤 | 结果 |
|---|---|
| 生产构建 | 13:24:59 → 13:37:31（**752s**，`== done ==`）；**362,128 文件 / 3,451,922,985 B / 0 字节文件 0** |
| core.json | raw **64.82 MB** / gzip **12.70 MB**（护栏 11–80 MB / 2.5–16 MB，在线 gzip 13.35 MB 亦在护栏内） |
| 全量 CI | **15 PASS / 0 FAIL / 0 SKIP**（384.9s；first-screen 24 扫描 0 项未达） |
| 增量预演 | planned **99** + assets/fallback 24 = **123 PUT**（12 月累计 0，0.0%） |
| 正式发布 | 13:50:40 → 13:57:16；主 sync **99 文件 / 51.604 MiB / 133.5s**；assets **19** 个带 `max-age=300` 重传；`rclone check` **362,126 matching / 0 differences** |
| 线上验收 | 13:57:54，`verify_live --base https://drugcrossref.com --expect-version v1.2.13 --compare-dist` → **61 passed / 0 failed / 0 warnings**（30.68s） |
| tag / Release | `v1.2.13` → `96aae59c332`；GitHub Release 已建 |

## 3. A/B 差分（替代口径，必须看）

v1.2.12 的 `site/dist` 已被中断的两次构建覆盖，**byte 级 A/B 无法再做**。改用「与线上 v1.2.12 做 `--checksum` 差分」（`rclone sync --checksum --dry-run`，只读、未写 R2），等价于本次发布实际会写的文件集：

- 变化 **99 文件**：17 个顶层页（`index/whats-new/about/coverage/...` + 5 个 sitemap 分片）+ 12 个 `assets/*` + `es|zh|zh-hant` 各 7 页 + 7 个回退语言（fr/ko/ja/cs/lv/nb/ms）各 7 页；
- 长尾六类（`name` / `drug` / `combo` / `maker` / `atc` / `cat`）**0 变化**；
- 删除 **0**（页面 removed = 0）；
- 口径与 `sync_r2.ps1 -DryRun` 的 planned=99 完全一致。

结论：变化只由「版本号 / 更新日志 / 资源哈希」引起，符合预期；但**下次必须在中断构建前先保留上一版 dist 快照**，否则 A/B 永远丢失。

## 4. 问题与偏差

1. **构建两次中断**（见 §0）。第二次无异常日志，原因是进程被外部终止或静默退出，无法进一步定位；建议后续构建用后台 job + 日志落盘而不依赖前台 shell。
2. **A/B 基线丢失**：见 §3，已用线上 checksum 差分替代并记录。
3. **`data/release_notes_i18n.json` 行尾被写成 CRLF**：git 上表现为整文件 3,644 行全改；已改回 LF，真实 diff **62 增 / 3 删**（内容未变）。
4. **lang-root 回退写入被跳过**：`sync_r2.ps1` 提示 `lang-root/: skip ... (import botocore failed)`（`$env:PYTHON` / `python` / `py` / 运行时 python 都不带 botocore）。线上 `fr/ ko/ ja/ cs/ lv/ nb/ ms/` 7 个语言根实测 **HTTP 200**（verify 已覆盖），说明 v1.2.12 写入的对象仍在；但下次换语言或对象丢失时会写不进去，**待补**：给运行时 python 装 botocore 或改用 `tools/` 下的独立解释器。

## 5. PUT 台账（Class A）

- 本次：主 sync **99** + assets Cache-Control **19** = **118 PUT**（lang-root 0）
- 2026-12 累计：**118 / 1,000,000 = 0.0%**（免费额度内，无计费）
- 台账行：`data/r2_put_ledger.jsonl` `{"date":"2026-12-02","version":"v1.2.13","files":99,"seconds":133.5,"mode":"real"}`（日期为本地 PST；CHANGELOG 用北京日期）

## 附录：README 数字与现库对照（`db/q.py`）

| 市场 | README.en | 现库 |
|---|---|---|
| CN | 145,051 | 145,051 |
| US | 110,179 | 110,179 |
| KR | 97,356 | 97,356 |
| CZ | 68,581 | 68,581 |
| GB | 61,051 | 61,051 |
| AU | 44,794 | 44,794 |
| CA | 43,847 | 43,847 |
| MY | 29,956 | 29,956 |
| ES | 25,395 | 25,395 |
| LV | 18,766 | 18,766 |
| TW | 16,457 | 16,457 |
| FR | 15,799 | 15,799 |
| HK | 13,935 | 13,935 |
| JP | 12,442 | 12,442 |
| MX | 10,878 | 10,878 |
| NO | 8,985 | 8,985 |
| SG | 5,511 | 5,511 |
| EU 层 | 2,095 | 2,095 |
| **合计** | **731,078** | **731,078**（`product_name` 942,585） |

## 后续（不阻塞发布）

- [ ] 给运行环境补 botocore（或固定 `$env:PYTHON` 指向带 boto3 的解释器），恢复 lang-root 回退写入；
- [ ] 发布流程加一条「build 前保留上一版 dist 清单（sha256 manifest）」，避免中断后 A/B 失据；
- [ ] 定时任务在机器休眠后延迟交付的问题（04:57 才跑）留给出任务的人决定是否调整。
