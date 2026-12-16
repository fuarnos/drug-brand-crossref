# DATA-3 增量发布就绪审计（release，只读）

- 任务：`task-4`「DATA-3 增量发布就绪审计（release，只读）」｜工位：**release**
- 审计时刻：北京时间 **2026-12-17 02:54–03:02**（本机 2026-12-16 10:54–11:02 PST）
- 性质：**只读就绪审计**。未运行 `site/build.py`、未运行 `sync_r2.ps1` 的 DryRun/真跑、未写 `site/dist`、未写 R2、未写 `data/drugs.db`、未改实现、未 commit；唯一落盘是本报告（另有 `.tmp/_rel_audit_*` 一次性探针，已删除）。`verify_live.py` 仅发 HTTP GET（只读），`collect_legacy_assets.ps1 -DryRun`、`sync_r2.ps1 -ShowAssetExcludes`、`check_r2_env.py`、`fix_fr_root.py --dry-run --check-remote` 均为只读本地/探测。
- 用户约束：**「r2写入记得用增量，别全部重写」**（队列 DATA-3 追加约束）——本报告所有发布步骤都以 `deploy/sync_r2.ps1` 的增量链路为准。

## 0. 结论先行

1. **发布侧基础设施就绪，可以按本文 playbook 执行；但当前还没到「可开跑」状态：数据刷新窗口正在进行，且 CHANGELOG 第一节仍是 `v1.2.14`，新版版本节尚未建立。** 线上 = 本地 `site/dist` = **v1.2.14**；只读 `verify_live --expect-version v1.2.14`：**60 checks 全部 ok / 0 failed / 0 warnings**（14.26s）。`tools/rclone.exe` 在（rclone **v1.76.0**），`.env` 四个 R2 键齐全且 `check_r2_env.py` exit 0。
2. **预算（2026-12）**：台账 `data/r2_put_ledger.jsonl` 主 sync 合计 **163,581**（16.36% of 1M）；发布报告口径（含两次 assets 回传 19×2）**163,619**（16.36%）。离 **900,000 停线**还差 **736,381**（报告口径）/ 736,419（台账口径）；离 1,000,000 免费额度还差 **836,381** / 836,419。
3. **建议 Lead 对本版预批**：单版主 sync planned **≤ 200,000**（另计 assets 固定 19；若 lang-root 依赖修好再 +≤7）→ 本版含 extras **≤ 200,026 PUT**，当月累计 **≤ 363,645 = 36.4%**，距 900k 停线仍余 **≥ 536,355**，不进计费、无需用户批准。分级：planned ≤50,000 预算护栏自动放行（但 A/B 改动 >500 文件仍需 Lead 逐版批准）；**50,001–200,000 必须 Lead 预批 + `-ApproveLarge`**；**>200,000 未预批，停并回 Lead**；≥900,000 脚本硬停不可覆盖；≥1,000,000 必须先获用户批准并写进报告。预批只批预算，不豁免「差分与 A/B 不符就停」。
4. **增量行为已核实**：`sync_r2.ps1` 主同步是 `rclone sync site\dist r2:<bucket> --checksum`，不是清桶重传；只传新增/内容变化的文件。但 `sync` 语义会删除远端多余对象（只对 keep-alive 旧哈希资源与 7 个语言根键做了精确排除），所以必须用 A/B 差分约束期望、用 `-DryRun` 的 `Transferred: N / N, 100%` 与 `Deleted: D (files)` 核对后，才决定是否 `-ApproveLarge` 真跑。
5. **build 前两件事（漏做会出事）**：① 先把当前 `site/dist`（v1.2.14）的 sha256 清单写到 **dist 之外**（`.tmp\release-data3\manifest-A.tsv`，期望 362,128 行）——build 会 `rmtree`/重写 `site/dist`，旧基线/旧内容不会自动保留；② 必须 **在 build 之前** 真跑 `deploy\collect_legacy_assets.ps1`。当前 `-DryRun` 实测：dist 里现役的 `assets/boot.a50ffb50ae.js`、`assets/style.233f38c584.css` **尚未进** `data/legacy_assets.json`，跑一次会 +2 条（expires **2027-01-16**，16→18 条全 active）。漏跑 = build 后这两个旧哈希失去保活 → sync 当远端多余对象删掉 → 仍缓存 v1.2.14 页面的浏览器 404（REL6b 同类事故）。
6. **已知问题仍在（只报告、未修）**：运行环境**没有 botocore** → `sync_r2.ps1` 找不到可用 python，**lang-root 回退写入仍被跳过**。7 个兜底语言根 `/fr/ /ko/ /ja/ /cs/ /lv/ /nb/ /ms/` 现在虽都返回 200，但**内容停在 v1.2.12（页脚 v1.2.12 · 2026-11-30）**，而同路径 `/<lang>/index.html` 已是 v1.2.14 —— 即 200 但陈旧；`verify_live` 对这 7 个根只查状态码（版本断言只覆盖 `/es/` `/zh/`），所以 0 failures 不会暴露它。`fix_fr_root.py --dry-run --check-remote` 实测 `WARN: 缺 botocore，无法签名（跳过语言根兜底）`、exit 2。本版若仍不修：对 200/验收入口无阻塞，7 根继续保持 v1.2.12 旧页；不影响主同步增量，预算按 lang-root 实际 0 计。修法与验证见 §4.1（本轮不动实现、不装依赖）。
7. **台账/预算口径有一处小偏差（不致险，但报告必须按实际算）**：`sync_r2.ps1` 的 `$BudgetExtra = 17 + 语言数 = 24` 是写死的上界，而当前 dist 的 `assets/` 实为 **19** 个文件（`assets: re-uploading 19 files`）；且脚本月累计只读 ledger 的**主 sync** 行（不含每次 assets 回传）。所以脚本打印的 projected 与报告实际口径差约 **−33 PUT**（见 §1.4）。本报告给出的上限/占额均用**实际口径**：`当月累计 = 163,619 + N主 + 19 + L`（L = lang-root 实际 PUT，现在 0）。

---

## 1. 现查快照（可复核）

### 1.1 线上版本 & CHANGELOG

| 项 | 现查值 | 证据（只读） |
|---|---|---|
| 线上版本 | **v1.2.14**（页脚 `v1.2.14 · 2026-12-03`） | `GET https://drugcrossref.com/` → 200，240,700 B，sha256 前 16 位 `b4113a751cb60eb4`；**与本地 `site/dist/index.html` 逐字节相同** |
| `whats-new.html` | 顶部 `v1.2.14`；线上 1,566,867 B，与本地 `site/dist/whats-new.html` **逐字节相同** | `GET https://drugcrossref.com/whats-new.html` → 200，sha256 前 16 位 `1f96a090ebbb2b63` |
| 只读线上门禁 | **60 ok / 0 failed / 0 warnings**，`live_version=v1.2.14`，`expect_version=v1.2.14`，14.26s | `& $py deploy\verify_live.py --base https://drugcrossref.com --expect-version v1.2.14 --json-out .tmp\_rel_audit_verify.json --quiet` → exit 0（JSON 用完已删） |
| 语言根 | `/ /zh/ /es/ /zh-hant/ /fr/ /ko/ /ja/ /cs/ /lv/ /nb/ /ms/` 11 个入口 HEAD 全 200；`/es/ /zh/` 页脚版本 v1.2.14 | 同一次 verify（lang-root-* 全 ok）＋ 单独 HEAD；**7 个兜底根内容陈旧见 §4.1** |
| CHANGELOG 第一节 | **`## v1.2.14 — 2026-12-03`**（还没有数据刷新版的版本节） | `Select-String CHANGELOG.md -Pattern '^## v' \| Select-Object -First 2` |
| git | `v1.2.14` tag 在 `28c06c0236b`；HEAD=`83f861c`（tag 后 1 个 docs 提交） | `.\tools\git\cmd\git.exe describe --tags --always` → `v1.2.14-1-g83f861cc59a` |
| 工作区（审计时） | 既有改动：`M .dsh/preset-drug/cordis.patch.yml`、`M docs/谷段需求队列.md`、`?? .dsh/dsh-preset-repair.ps1`、`?? reports/2026-12-17-data3-freshness-audit.md`、`?? reports/2026-12-17-data3-reingest-safety.md`（均非本工位） | `git status --short` |

> 版本号唯一来源是 CHANGELOG 第一节（AGENTS §6）。数据刷新版必须在 build 之前由 Lead/frontend 写入新版节（建议 `v1.2.15 — 2026-12-17`，以实际为准；同步 `data/release_notes_i18n.json` 11 语，按 v1.2.14 惯例）。**页脚、whats-new、ledger 的 version 都取这一节**；`sync_r2.ps1` 在上传成功后从 CHANGELOG 第一节取版本写 ledger，节写错则 ledger 版本记错。

### 1.2 当前 `site/dist`（= v1.2.14 生产产物）

| 项 | 现查值 |
|---|---|
| 文件数 | **362,128**（`Get-ChildItem site\dist -Recurse -File`） |
| 总体积 | **3,713,566,954 B = 3,541.53 MiB = 3,713.6 MB（十进制）** |
| 0 字节文件 | **0** |
| mtime / 构建时 | 2026-12-02 14:47:32 PST（v1.2.14 报告：构建 830s，文件 362,128，3,713.6 MB） |
| 页面族文件数 | `name` 163,379 · `drug` 16,350 · `combo` 21,115 · `maker` 15,213 · `atc` 1,166 · `cat` 16 · `product` 144,000 |
| 资源 `site/dist/assets` | **19 个文件**；其中带哈希的仅 2 个现役：`boot.a50ffb50ae.js`（33,429 B）、`style.233f38c584.css`（118,599 B）；稳定名 `boot.js` / `style.css` 同内容 |
| 首搜索引 | `site/dist/data/idx/core.json` **67,963,821 B raw（64.82 MiB）**；线上 gzip 实测 **13,314,811 B（13.31 MB）**，在护栏 2.5–16 MB 内；`site/dist/data/index.json` **不存在**（预期） |
| sitemap | 5 片，线上实测合计 **230,449 URLs**（50,000×4 + 30,449），下限 25,000 |
| 时间戳对照 | `data/drugs.db` mtime 2026-11-28 08:37:48（审计时尚未被本轮刷新改写）；`site/build.py` 12-02 14:34:43；`.tmp/refresh-20261217/` 为 backend 刷新窗口的写前快照，正在活动 |

### 1.3 环境 / 凭据 / 工具

| 项 | 现查值 |
|---|---|
| `tools/rclone.exe` | **存在**，85,647,872 B，mtime 2026-11-09 20:34:35，`rclone v1.76.0`（windows/amd64） |
| `.env` 键名（**只列键/长度，不打印值**） | R2 四键齐全且非空：`R2_ACCOUNT_ID`(32)、`R2_ACCESS_KEY_ID`(32)、`R2_SECRET_ACCESS_KEY`(64)、`R2_BUCKET`(19)。另有 `TRUD_API_KEY`(40)、`GITHUB_TOKEN`(93)、`GOATCOUNTER_CODE`(19)、`GOATCOUNTER_TOKEN`(51) 非空 |
| `check_r2_env.py` | **exit 0**：account 32 hex、access key 32 hex、secret 64 hex、bucket 非空（形状正常） |
| Python | 运行 `AGENTS §2` 指定 python 3.12.14；`$env:PYTHON` 为空；PATH 上 `python` = WindowsApps 商店别名（exit 9009），`py` = Launcher（import botocore 失败）；**指定 runtime python 也 `ModuleNotFoundError: No module named 'botocore'`** |
| `.pylibs` | 只有 pymupdf/pypdf 等，**无 botocore/boto3** |
| 进程 | 审计时未见 `rclone.exe`、`site/build.py`、`sync_r2.ps1` 在跑（`Get-CimInstance Win32_Process` 只见 python 一次性脚本）；构建/发布前仍须再查一次 |

### 1.4 R2 Class A 当月累计与两种口径

`data/r2_put_ledger.jsonl` 共 19 行（全历史合计 692,812）；**2026-12 仅 2 行**：

```json
{"date":"2026-12-02","version":"v1.2.13","files":99,"seconds":133.5,"mode":"real"}
{"date":"2026-12-02","version":"v1.2.14","files":163482,"seconds":1087.2,"mode":"real"}
```

| 口径 | 2026-12 已用 | 占免费 1M | 距 900,000 停线 | 距 1,000,000 |
|---|---:|---:|---:|---:|
| **台账口径**（ledger `files` 求和，主 sync） | **163,581** | 16.36% | **736,419** | 836,419 |
| **发布报告口径**（主 sync + 每版 assets 回传 19；lang-root 0） | **163,619** = 118 + 163,501 | 16.36% | **736,381** | 836,381 |

- 核对：v1.2.13 报告「本次 PUT 118（主 99 + assets 19）／12 月累计 118」；v1.2.14 报告「主 163,482 + assets 19 = 163,501／12 月累计 163,619」。`163,581 + 19×2 = 163,619`，差 **38** 就是两次 assets 回传（ledger 不记 assets pass，也不记 lang-root）。
- 脚本打印的月累计只读 ledger → 应为 `budget: month 2026-12 = 163,581 PUT (16.4% of 1M free, ledger rows 2)`；projected 公式 = `163,581 + planned + 24`。**报告实际口径** = `163,619 + N主 + 19 + L`（L = lang-root 实际 PUT）。以 planned=N 计，脚本 projected 比报告口径低 `38 − 24 + 19 = 33`（L=0 时）。护栏离 900k 尚有 73 万余量，偏差不致险，但固定写明「本次 PUT / 当月累计 / 占免费额度 %」时请用实际口径，并同时贴脚本 projected 行留证。
- ledger `date` 用本机本地日期（PST），CHANGELOG/报告用北京日期；本次两行都是 12-02 PST，与北京同月，不跨月。脚本月累计也按本机本地月份过滤。

---

## 2. 数据刷新版发布 playbook（每步：命令 → 判定值）

> 约定：仓库根执行；`$rel='.tmp\release-data3'`；`$py='C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'`；`$env:PYTHONIOENCODING='utf-8'`。`vX.Y.Z` = 届时 CHANGELOG 第一节版本。**本轮未执行以下任何写步骤**，仅给出 runbook。假定本版是纯数据刷新 + 版本节（`site/build.py` 未改）；如前端也改了模板/CSS/JS，另加 AGENTS §6 的 A/A′ 与完整前端验收。

### 步骤 0｜前置门（不满足就不开工）

| 检查 | 命令 | 判定 |
|---|---|---|
| 版本节已建立 | `Select-String CHANGELOG.md -Pattern '^## v' \| Select-Object -First 1` | 第一行 = 目标 `vX.Y.Z — 2026-12-17`（当前仍 v1.2.14 → **未就绪**）；2–5 条用户可感知变化；`data/release_notes_i18n.json` 已同步 11 语（按 v1.2.14 惯例） |
| 口径同步 | `& $py db\check_data.py`（backend 已跑，release 只读复核） | exit 0；刷新后条数已写进 README / About / coverage / CHANGELOG（AGENTS §4） |
| 凭据形状 | `& $py deploy\check_r2_env.py` | exit 0（现查 exit 0） |
| 无并发构建/发布 | `Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='rclone.exe'" \| Select ProcessId,CommandLine` | 无 `site/build.py` / `sync_r2.ps1` / `rclone` 在跑；sync 与 build 绝不同时 |
| 工作区未混入别的 dist | `git status --short` | `site/dist` 不入库、只由 release build；无其他会话在写 dist |

### 步骤 1｜build 前：冻结并留 A 基线（**最重要，防「上次基线被 build 覆盖」**）

```powershell
$rel = '.tmp\release-data3'; New-Item -ItemType Directory -Force $rel | Out-Null
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
# A1) 旧版 site/dist 的 sha256 清单——必须写到 site/dist 之外
& $py deploy\dist_diff.py --write-manifest "$rel\manifest-A.tsv" --root site\dist
(Get-Content "$rel\manifest-A.tsv" -Encoding UTF8 | Measure-Object).Count      # 期望 362,128
# A2) 首屏改前基线（可复制 v1.2.14 CI 当时生成的 JSON，或 build 前重跑一次 first_screen_check.py 到该路径）
Copy-Item .tmp\first-screen\ci.json .tmp\first-screen\before-data3.json -Force
```

- **坑**：`site/build.py` 会重建/清空 `site/dist`；若把基线放进 dist、或 build 后才想起写清单，拿到的是新版自己（A≡B，差分恒 0 的假通过）。`.tmp\manifest-v1214.tsv` 是上次发布留下的 362,128 行 v1.2.14 清单（可作交叉核对），但最稳妥是 build 前现写一份 `manifest-A.tsv` 并记下文件数/大小。
- **判定**：`manifest-A.tsv` 362,128 行、大小约 40 MB；`manifest-A` 的 mtime 早于 build 启动时刻。写入后 **dist 冻结**：直到 DryRun 结束不再 build、不改 dist、不改 CHANGELOG/版本。
- **回滚素材（建议，不强制）**：单通道 R2 没有 gh-pages 兜底，旧 dist 一旦被 build 覆盖就不在磁盘。若要保留「直接回推上一版产物」的回滚能力，可在 build 前把 `site/dist` 整目录复制到 `.tmp\dist-v1214-backup\`（3.7 GiB，D: 余量充足）；否则回滚只能由人拍板后从 tag `v1.2.14` 源码重建到临时目录再 sync。至少保留 `manifest-A.tsv` + tag。**回滚一律人拍板。**
- 若预判本版可能引用「内容增长非回归」例外要做逐字节抽样（见步骤 5），manifest 只存哈希/大小、不含正文；需在 build 前另存少量旧长尾页样本或整份旧 dist 备份。

### 步骤 2｜build 前：`collect_legacy_assets.ps1`（**必须在 build 之前真跑**）

```powershell
# 预演（只读）：先看会加什么
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\collect_legacy_assets.ps1 -DryRun
# 真跑（写 data/legacy_assets.json）
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\collect_legacy_assets.ps1
```

- **本次在审计时（v1.2.14 dist）的 `-DryRun` 实测**：`today (Beijing)=2026-12-17`，`existing manifest = 16`，`found 2 hashed asset(s): boot.a50ffb50ae.js, style.233f38c584.css` → `+ assets/boot.a50ffb50ae.js expires 2027-01-16`、`+ assets/style.233f38c584.css expires 2027-01-16`，`added 2`，`manifest would hold 18 entr(ies) = 18 active`。
- **判定**：真跑 exit 0，末行 `collect: wrote ... (18 entr(ies))`、`added 2`；`git diff --stat data/legacy_assets.json` 只该文件变化（由 release 产出，Lead 收尾 commit）。随后 `powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -ShowAssetExcludes` 应为 `18 exact --exclude(s), 0 expired ignored, 0 invalid ignored, 0 wildcard(s)`（审计时是 16；新增 2 条后应 18）。
- **漏跑后果**（REL6b 同类事故）：build 后旧哈希从 dist 消失，manifest 仍只有 16 条 → 旧哈希失去精确 `--exclude` 保活 → sync 把远端 `assets/boot.a50ffb50ae.js`、`assets/style.233f38c584.css` 当多余对象删除 → 仍持有 v1.2.14 缓存页（引用 `?v=...` / 哈希名）的浏览器 404。
- **若 `-DryRun` 显示 `found 0` 或 `added 0` 且 `existing=16`**：说明 dist 已是 build 后的新产物（旧哈希已被覆盖）——**停**，核实是否有人提前 build，不要盲目继续。
- 幂等：重复跑同 dist 无变化不写文件；若因重跑需再次 collect，先看是否已 `added 0` 即可。`-PruneExpired` 默认关闭，不要主动加（到期项由 sync 自动忽略，删不删由人拍板）。

### 步骤 3｜生产构建（release 唯一写 `site/dist`）

```powershell
& $py site\build.py 2>&1 | Tee-Object -FilePath .tmp\release-data3\build.log
```

- **判定**：日志出现 `== done ==`、进程 exit 0；记录耗时（v1.2.14 实测 830s，旧清单「≤5 分钟」已过时，不设 5 分钟硬门槛，但若明显慢于 830s 记入报告并查因）。
- 产物完整性（同一条命令现算，不照抄）：

```powershell
$f = Get-ChildItem site\dist -Recurse -File
"files=$($f.Count) bytes=$(($f|Measure-Object Length -Sum).Sum) zero=$(($f|Where-Object Length -eq 0).Count)"
foreach ($p in 'index.html','about.html','404.html','robots.txt','sitemap.xml','.nojekyll','data\idx\core.json') { "$p $(Test-Path (Join-Path 'site\dist' $p))" }
```

- **判定值**：关键 7 文件全存在；文件数 **≥24,000**（当前 362,128，只应持平或随新数据增长）；0 字节 = **0**；`site/dist/data/index.json` 不存在；`core.json` raw 在 **11–80 MB**（当前 67,963,821 B），gzip 由 verify_live 按 2.5–16 MB 卡。构建后 `site/dist/assets` 中现役哈希名会随新 dist 变化（若 CSS/JS 未改则仍为 `boot.a50ffb50ae.js` / `style.233f38c584.css`）。记录 dist 文件数/字节数 vs v1.2.14（3,541.53 MiB）用于报告回归对比。旧清单「dist ≤900 MiB / Pages 1GB」已不适用（R2 免费 10 GiB 是硬配额；页面性能另看首屏与 core gzip）。
- 若 build 报错：修/回退属 frontend/Lead，release 不即时改实现；连续失败先停并写报告。

### 步骤 4｜全量 CI + 首屏守卫（build 后、sync 前）

```powershell
& $py deploy\ci_checks.py --verbose 2>&1 | Tee-Object -FilePath .tmp\release-data3\ci-full.log
# 首屏改前/改后对比（显式落盘；ci_checks 自己也会跑 24 扫描并写 .tmp/first-screen/ci.json）
& $py deploy\first_screen_check.py --json .tmp\first-screen\after-data3.json --baseline .tmp\first-screen\before-data3.json --gate
```

- **全量 CI 判定**：exit 0，**15 PASS / 0 FAIL / 0 SKIP**（v1.2.14 实测 471.8s；本地有 `data/drugs.db` 时任何 SKIP 都不算通过）；含 check_data、trilingual、dist-integrity、ui-surface、first-screen、ui-sort、i18n 等。`--fast` 只是开工基线（backend 已落 `.tmp/data3-baseline-ci-fast.txt`），不能替代全量。AGENTS §3 四套 unittest（etl / lib / mobile / trilingual）已由全量 CI 覆盖；要单独留证也可按 AGENTS 原命令再跑。
- **首屏判定**：4 视口 × 6 页型 × 7 指标 **0 项未达**；v0.10.3 起阻塞四项：内容页 AFCR、首屏条目、chrome 占比、字号；任一指标相对 baseline 退化 >5% 也 FAIL。纯数据刷新（模板/CSS/JS 未动）期望与 v1.2.14 一致 0 项未达；有未达 → **停，不 sync**，回 frontend/Lead。首屏测量独占机器，不要与其并发跑其他重任务。

### 步骤 5｜A/B 版本差分（先看差分，再谈 DryRun）

```powershell
& $py deploy\dist_diff.py --write-manifest .tmp\release-data3\manifest-B.tsv --root site\dist
& $py deploy\dist_diff.py --before .tmp\release-data3\manifest-A.tsv --after .tmp\release-data3\manifest-B.tsv --json .tmp\release-data3\ab.json
```

读四类数字：`added` / `removed` / `changed(size)` / `changed(content-only)`，以及长尾六类（`name` `drug` `combo` `maker` `atc` `cat`）分布与 §6 三条判定提示。记 `E = added + changed(size) + changed(content-only)`（本地预测会被 rclone 上传的文件数）。

- **期望阈值**：
  - 常规非内容扩容版本：A/B **≤500 文件**、长尾六类 **0 差异**。数据刷新如果触发某几族大量页面（如成分/商品名/产品页）变化，>500 属非常规——**必须 Lead 逐版明确批准并在发布报告写明理由、变化族分布、页面 removed=0、抽样核验**（v1.2.14 的 163,484 文件 / 163,379 个 `name/*` 就是按逐版批准处理的先例）。
  - 「内容扩容例外 T14-D」只适用于 T14/F7 分批新增静态产品页（每批 ≤30,000、pins 只增不减），且三条同时成立（added 全在 `product/`（assets 少量除外）；**页面 removed = 0**；长尾变化仅因新增链接且逐字节抽样核实）——**不能自动套用到数据刷新版**。
  - 任何数据刷新版：**页面 removed 必须 = 0**（除非 Lead 明确批准某源下线并解释删了哪些页）；`added` 只应落在数据新增会产生的族（如新 `product/<pid>.html`、新名字/成分页）并能由 DB before/after 条数解释；`assets/` 无改动时差分应为 0（纯数据刷新不该改 CSS/JS，若意外出现新哈希 → 查是否有人动了 `site/build.py`/语言包）。
  - `product/` 固定全量 144,000 个文件即使数据未变也不会重传（sha256 相同则 rclone 不传）；若 A/B 显示大量无关族变化，先查 `site/build.py` 是否把版本号/哈希写进了长尾页，或是否混入了两次不同构建。
- 若本版 `site/build.py` 有改动：按 AGENTS §6 还须 **A/A′ 确定性 0 差异**（用 `SITE_OUT` 两次构建到 `.tmp\` 两个独立目录，`& $py deploy\check_build_determinism.py <A> <B> --json ...` 全 0 差异）＋ A/B 规则照旧。纯数据刷新且 `build.py` 未改：A/A′ 非强制（可选加验，别动生产 dist）。

### 步骤 6｜`-DryRun` 增量预演 + 预算门槛（0 写入，不写 ledger）

```powershell
# 先看：若 planned >50,000 且未带 -ApproveLarge，脚本打印 budget 行后 exit 3（这是预算闸门，不是上传失败）
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -DryRun 2>&1 | Tee-Object -FilePath .tmp\release-data3\dryrun.log
# Lead 预批后（若 planned 落在 50,001–200,000）才允许带 -ApproveLarge 复跑预演/真跑
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -DryRun -ApproveLarge 2>&1 | Tee-Object -FilePath .tmp\release-data3\dryrun-approve.log
```

**怎么读输出**（两段都写在控制台，Tee 留证）：

| 输出行 | 含义 / 怎么用 |
|---|---|
| `assets-keep: today (Beijing) = ...` → `keep assets/... expires ...` → `assets-keep: 18 exact --exclude(s), 0 expired ignored, 0 invalid ignored, 0 wildcard(s)` | keep 清单生效；应从审计时 16 变 **18**（collect 后）。出现 WARN manifest missing/invalid、wildcard、数量少了 → **停** |
| `lang-root-keep: 7 exact --exclude(s): fr/ ko/ ja/ cs/ lv/ nb/ ms/` | 7 个合成键被保活，主 sync 不删它们（T19） |
| `budget: month 2026-12 = 163,581 PUT (16.4% of 1M free, ledger rows 2)` | 脚本按 ledger 主 sync 行算的月累计（报告口径见 §1.4） |
| `plan: Transferred: N / N, 100%` | **planned ≈ 主 sync 将 PUT 的文件数**（最后一条）；0 上传时只打印 `Transferred: 0 B / 0 B`，按 0 计 |
| `plan: Deleted: D (files), X MiB` | **将删除的远端对象数**（sync 语义；受 excludes 保护的旧哈希与 7 个语言根键不计） |
| `budget: planned=N + assets/fallback 24 -> projected month total M PUT (P%)` | 脚本 projected（含写死上界 24）；同时用实际公式复核：`163,619 + N + 19 + L` |
| `dry-run: skipped assets Cache-Control pass (would re-upload 19 files ...)` | assets 回传在 DryRun 不执行，只本地计数；现查 19 个 |
| 退出码 | `0` = 预演完成且计划在已批准范围内；`3` = 预算/审批闸门拒绝（**未传任何文件**）；`1` = rclone/网络/校验失败；`2` = 缺凭据/缺 rclone/dist 或 keep 清单非法 |

- `-DryRun` **不上传、不写 ledger、不跑 assets 回传**；计划日志在 `.tmp/rclone/` 临时生成并在 finally 删除，所以务必 Tee 控制台。
- **DryRun 与真跑之间 dist 必须冻结**：真跑会先自己做一次内部 planning pass 再按同一预算闸门判定；任何 rebuild / 改 CHANGELOG 都会让刚才的 planned 失效。
- `-ApproveLarge` 语义（脚本源码注释/逻辑）：planned >50,000 **需要它**（Lead 批准）；projected ≥900,000 也需要它，但 **month-to-date ≥900,000 硬停 exit 3，任何参数都不可覆盖**；projected ≥1,000,000 仅警告，但规则要求**必须先有用户批准并写进报告**，未批不得继续。

**「planned 异常大 / 不对」先停判据（任一命中就停，不传 `-ApproveLarge`，回 Lead）**：

1. **P 与 A/B 不符**：正常主 sync planned P 应 ≈ `E = added + changed(size) + changed(content-only)`（rclone `--checksum` 按内容校验，mtime 变化不传）。建议：`|P − E| ≤ 10 个文件`（或 ≤1%）且 `P ≤ E`；若 **P > E + 50** 或 **P > 1.05×E** → 停，查远端漂移、是否有人手工动 R2、是否 dist 混版。
2. **超预批上限**：`P > 200,000` → 超出本报告建议的 Lead 预批上限，停并回 Lead（即使 200,000 内也要按分级拿批准）。
3. **超单次闸门未批**：`P > 50,000` 且没有 Lead 书面预批 / 不带 `-ApproveLarge`（脚本会 exit 3，别绕过）。
4. **近全量重传**：`P > 300,000`（>83% 的 362,128）或 P 显著大于 E（规则 1）→ 视为「全站被重写」事故前兆，**停**；检查长尾页是否混入版本号/新哈希资源名（违反增量契约）、是否把 i18n/样式内联改成了每页不同、或 `--exclude` 失效。
5. **删除异常**：`Deleted: D` —— 正常应 **D = 0**（被移除的旧哈希都受 18 条精确 exclude 保护；没有页面被删）。若 D > 0：逐条看删除路径；任何 `name/ drug/ combo/ maker/ atc/ cat/ product/` 或顶层 `.html` 被删 → **停**（页面 removed=0 红线）；若只是未受保护的预期旧资源，记录并请 Lead 确认。若 D 远大于 A/B 的 `removed` → 停（远端有多余对象/其他写入者）。
6. **keep 清单异常**：`assets-keep` 不是 18 条 active / 出现 WARN/expired/wildcard / `Checks:` 明显低于「dist 文件数 − 排除项」→ 停。
7. **计划期间网络失败 / 429 / 503**：DryRun 阶段 rclone exit 1 → 只读排障后重试一次；真跑阶段遇 429/503 或内存吃紧 → 回退 `-Transfers 32`（历史实测 32=55m13s / 64=21m15s），连续 2 次发布失败即停写报告。
8. 其它：CHANGELOG 第一节不是目标版本；`plan:` 日志里 `Checks:` 数量异常少；`--exclude`/`--filter` 被改成目录级通配（脚本已拒绝 wildcard 并 exit 2）。

### 步骤 7｜正式同步（唯一通道，增量）

```powershell
# Lead 已预批 planned ≤200,000（且实际 planned >50,000）时带 -ApproveLarge；≤50,000 不需要带
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -ApproveLarge 2>&1 | Tee-Object -FilePath .tmp\release-data3\sync.log
```

- **判定**：exit 0、末行 `OK`；记录日志里的 `sync: Transferred: N / N, 100%`（= 主 sync PUT = ledger 的 files）、`sync: Deleted: D (files)`、`sync: Elapsed time:`、`assets: re-uploading 19 files with Cache-Control: public, max-age=300`、`rclone check ... matching / 0 differences`、`ledger: +N files / S s / vX.Y.Z -> data\r2_put_ledger.jsonl`。
- 已知会出现的 WARN：`lang-root: skip ... (import botocore failed)` / `WARN: language-root fallback NOT written ...`（§4.1，已知、非本版引入）；其它 WARN 都要停看。
- 失败处理：rclone 失败先看日志尾部；**不要手改 R2 对象、不要手改 dist、不要重跑到一半的 sync 加并发**。上传成功后脚本会先写 ledger 再跑 `rclone check`；若后续 check/assets/fallback 失败，PUT 已花、ledger 已记，如实写报告，失败是否回滚由人拍板。
- 成功后 `assets/` 会被第二遍 `rclone copy --ignore-times` 重传全部 19 个（带 5 分钟缓存头，`≈19 PUT`，不入 ledger）；主 `rclone check --size-only` 两向校验排除项；7 个语言根键受 exclude 保活不会被删。

### 步骤 8｜线上验收（必须 0 failures）

```powershell
& $py deploy\verify_live.py --base https://drugcrossref.com --expect-version vX.Y.Z --compare-dist --json-out .tmp\release-data3\verify.json
```

- **判定**：exit 0；JSON `ok=true`、`live_version == expect_version == vX.Y.Z`、**`failures: []`**、`warnings: []`（期望）；覆盖首页/widgets、页脚与 whats-new 版本、es/zh 落地页版本、GoatCounter、core.json gzip 2.5–16 MB、关键页、assets-cache-control（`public, max-age=300`）、longtail-footer（稳定名、无哈希、无版本号）、longtail-lang-switcher（9 语 + boot.js 200）、sitemap 分片 URL 数、robots、404 等。审计时基线：60 checks all ok、14.26s。
- **额外手工核（verify 不覆盖的 7 根陈旧，见 §4.1）**：逐个比对 `https://drugcrossref.com/<lang>/` 与 `/<lang>/index.html` 的 sha256/页脚版本；以及抽 1–2 个本轮数据变化的页面确认新数据已上线（与 DB 现查一致）。
- `--json-out` 写 UTF-8 文件；不要用 PowerShell `>` 重定向 JSON 再给 python 读（Windows PowerShell 5.1 会写 UTF-16 BOM）。失败先看 JSON 判断是本机网络还是线上产物；连续 2 次发布失败停并写报告。

### 步骤 9｜tag + GitHub Release（verify 通过之后）

```powershell
& .\tools\git\cmd\git.exe tag -a vX.Y.Z -m "vX.Y.Z - 一句话"
& .\tools\git\cmd\git.exe push origin vX.Y.Z
& $py deploy\github_release.py --tag vX.Y.Z --dry-run   # 可选：先预览
& $py deploy\github_release.py --tag vX.Y.Z
```

- **判定**：tag 打在已成版的 main 提交上（按惯例 release 不 commit，源码/报告/legacy_assets/ledger 的 commit 由 Lead 收尾；tag 前确认 HEAD 含 CHANGELOG 版本节与全部交付）；push 成功；GitHub Release 正文 = CHANGELOG 该节（脚本读取），记录 Release URL/ID。`.env` 已有非空 `GITHUB_TOKEN`（不打印值）。**git commit/push 只是源码备份，不代表上线**；上线已完成于步骤 7–8。

### 步骤 10｜台账、报告与收尾

```powershell
Get-Content data\r2_put_ledger.jsonl -Tail 1
# {"date":"2026-12-16","version":"vX.Y.Z","files":N,"seconds":S,"mode":"real"}   ← date 为本机 PST；files=主 sync N
```

- 发布报告（release 落 `reports/2026-12-17-data3-release.md` 或同主题文件名）必须固定写：**本次 PUT = 主 sync N + assets 19 + lang-root 实际 L（现 0）= N + 19 + L**；**当月累计 = 163,619 + N + 19 + L**；**占免费额度 % = 当月累计 / 1,000,000**；另贴脚本 projected 行、`planned`、`Deleted`、`Elapsed time`、`rclone check`、CI 计数、A/B 四类、首屏 0 项未达、verify 结果、Lead 预批记录（原话/时间/上限）。示例：若 N=163,482 且 L=0 → 本次 163,501；当月累计 327,120 = 32.71%；低于 900k。
- 回填 `docs/谷段需求队列.md` 已完成、交接 `docs/交接-YYYYMMDD.md`（Lead 职责）；报告里记录 `data/legacy_assets.json` 18 条、ledger 行、tag/Release。
- 监控 24h（GoatCounter / `search0-*` / 无异常爆发）见 §6。

---

## 3. 预算审批建议（给 Lead）

| 项 | 建议值 |
|---|---|
| 2026-12 已用（报告口径 / 台账口径） | **163,619**（16.36%）／163,581（16.36%） |
| 本版预批：主 sync planned 上限 | **≤ 200,000**（脚本 `-DryRun` 打印的 `budget: planned`） |
| 本版实际 PUT 上限（含 extras） | 主 ≤200,000 + assets **19** + lang-root **≤7**（仅当依赖被修；现预期 0）= **≤200,026** |
| 本版后当月累计上限（实际口径） | 163,619 + 200,026 = **363,645 = 36.36% of 1M** |
| 距 900,000 停线仍余 | **≥ 536,355**（36.36% 远低于 90% 停线、不到 1M 免费额 37%） |
| 距 1,000,000 | ≥ 636,355，**不进计费、无需用户申请** |
| 脚本 projected 对应值（仅主 sync 口径） | ≤ 163,605 + 200,000 = 363,605（36.4%） |

**分级授权（建议 Lead 在派单/消息里原话确认，release 写进发布报告）**：

| planned（DryRun 主 sync） | 预算闸门 | 谁批 | 当月累计（实际口径，L=0） |
|---:|---|---|---:|
| 0–50,000 | 脚本自动放行，不需 `-ApproveLarge` | 预算自动；若 A/B >500 文件仍须 Lead 逐版批准差分 | ≤ 213,638（21.4%） |
| 50,001–200,000 | **Lead 预批 + 显式 `-ApproveLarge`** | Lead（就是本条预批） | ≤ 363,638（36.4%） |
| >200,000 | **未预批：停，回 Lead**（补 A/B 族分布、DryRun 日志、根因）；不得自行 `-ApproveLarge` | Lead 重新批 | — |
| projected ≥900,000 | 脚本需 `-ApproveLarge`；但 **month-to-date ≥900,000 硬停不可覆盖** | 报 Lead/人 | — |
| projected ≥1,000,000 | **先向用户申请**：写清超出多少 PUT / 约多少美元（$4.50/百万，按百万向上取整），批准记录写进报告；未批不得超支 | 用户 | — |

- 本预批**只管预算**，不替代 A/B 差分批准、不豁免步骤 6 的 8 条「异常先停」判据：即使 planned ≤200,000，只要 P 与 E 不符 / Deleted 异常 / keep 清单异常，照样停。
- 如果 release 执行前 botocore 被补上（使 7 个语言根恢复写入）：首版会有 7 个对象需要更新（内容从 v1.2.12 → 新版），+7 PUT 已含在上表上限；之后常态每版 ≤7。

---

## 4. 已知问题与核查（只报告，本轮不改）

### 4.1 `lang-root` 回退写入被跳过 —— **仍在，且已从「状态跳过」恶化为「7 个根内容停在 v1.2.12」**

**机制（源码核实）**：`deploy/sync_r2.ps1` 的 `Resolve-FallbackPython` 依次试 `$env:PYTHON` → PATH `python` → `py` → `AGENTS §2` runtime python，且要求 `import botocore` 成功；全失败则打印 `WARN: language-root fallback NOT written ...`，主 sync 仍 exit 0。`deploy/fix_fr_root.py` 用 botocore 的 SigV4 对 R2 对象键 `<lang>/` 直接 PUT（因为 Cloudflare Transform Rules 只覆盖 `/ /zh/ /es/ /zh-hant/`，其余 7 个语言根要靠合成键 `<lang>/` 兜底）。

**本次实测证据（2026-12-17 北京 ~03:00）**：

- `$env:PYTHON` = 空；`python` → `C:\Users\asus\AppData\Local\Microsoft\WindowsApps\python.exe`（商店别名，exit 9009，被脚本按 `\WindowsApps\` 跳过）；`py` → Launcher，`import botocore` 失败；runtime python 3.12.14：`ModuleNotFoundError: No module named 'botocore'`；`.pylibs` 无 botocore/boto3。
- `& $py deploy\fix_fr_root.py --dist site/dist --dry-run --check-remote` → `WARN: 缺 botocore，无法签名（跳过语言根兜底）`，**exit 2**。
- 线上只读比对（GET 全文）：

| 语言根 | `/<lang>/`（合成键） | `/<lang>/index.html`（主 sync 文件） | 同否 |
|---|---|---|---|
| fr | 235,911 B · 页脚 **v1.2.12 · 2026-11-30** | 236,496 B · 页脚 v1.2.14 · 2026-12-03 | 不同 |
| ko | 245,326 B · v1.2.12 · 2026-11-30 | 245,816 B · v1.2.14 · 2026-12-03 | 不同 |
| ja | 249,145 B · v1.2.12 · 2026-11-30 | 249,654 B · v1.2.14 · 2026-12-03 | 不同 |
| cs | 246,428 B · v1.2.12 · 2026-11-30 | 247,003 B · v1.2.14 · 2026-12-03 | 不同 |
| lv | 246,528 B · v1.2.12 · 2026-11-30 | 247,092 B · v1.2.14 · 2026-12-03 | 不同 |
| nb | 240,667 B · v1.2.12 · 2026-11-30 | 241,225 B · v1.2.14 · 2026-12-03 | 不同 |
| ms | 241,156 B · v1.2.12 · 2026-11-30 | 241,704 B · v1.2.14 · 2026-12-03 | 不同 |

- 说明：v1.2.12 报告记「实际 PUT = 109 + 19 + 7 = 135」，那 7 次 lang-root 写入成功（内容为 v1.2.12）；v1.2.13、v1.2.14 因无 botocore 跳过 → 对象键内容再没更新。当前 7 个根 **HTTP 200**（verify 的 `lang-root-/fr/` 等全部 ok 且只断言 200），但正文页脚/版本仍是 v1.2.12。T19 的 7 条精确 regex `--exclude '{{^lang/$}}'` 让主 sync 不删这些键（所以不会 404），但也意味着**不修依赖就永远不会刷新**。

**本版影响**：

- 不阻塞主同步（增量逻辑不受影响），不改变预算（lang-root 实际 0 PUT，已按 0 计入上限）；`verify_live` 仍会 0 failures（它只查 7 根状态码，不查版本）。
- 内容后果：本版上线后 `/fr/ /ko/ /ja/ /cs/ /lv/ /nb/ /ms/` 仍展示 v1.2.12 的旧落地页（页脚/最近更新/文案旧），与各自 `/index.html`（会升到新版本）不一致；这是**既存问题，v1.2.13/v1.2.14 已存在**，本版不会让它更坏，但也不会自愈。
- 本轮只报告，**不改 `sync_r2.ps1`/`fix_fr_root.py`、不装包、不手工 PUT R2**。

**验证方法（发布后执行，只读）**：

1. 看真跑日志：若依赖已修，应无 `lang-root/: skip ...` WARN，且有 `lang-root/: python = ... (botocore ok)` 与 `lang-root: 7 个 → 写 N，跳过 ...，失败 0`（本次需写 7）；若未修，日志会出现 `WARN: language-root fallback NOT written ...`（预期已知）。
2. `& $py deploy\fix_fr_root.py --dist site/dist --dry-run --check-remote`（只读 HEAD）应不再是 exit 2；应输出 7 行 `[dry-run] 已一致 → 跳过` 或 `需要写` 汇总。
3. 线上逐语言比对：GET `https://drugcrossref.com/<lang>/` 与 `/<lang>/index.html`，sha256 应相同或页脚版本均 = 新版本（7 语全部）。
4. `verify_live --expect-version` 的 lang-root 10 项 200 仅作辅助（它不检测这 7 根的版本陈旧，别把它当充分验证）。

**供 Lead/人决定的修复方向（未执行）**：① 给 runtime python 补装 `botocore`（`fix_fr_root.py` 只需 botocore 的 SigV4）；或把 `$env:PYTHON` 指向一个已有 botocore 的 python 再跑 sync（脚本优先用它，需自备该环境；`.pylibs` 里没有）；② 修好后首版会 +7 PUT（已含在本报告上限内），或单独跑一次 `fix_fr_root.py --dist site/dist`（会更新 7 个对象，同样 7 PUT，写不写需 Lead 决定并记入台账）；③ 根治：Cloudflare 给 7 个语言加 Transform Rule，然后下线兜底脚本与 excludes（需 infra 权限，属人的动作）。本轮不动实现，故**发布若在依赖未修前执行，报告里如实记「lang-root 跳过、0 PUT；7 根 200 但内容 v1.2.12 陈旧（既知）」**。

### 4.2 `tools/rclone.exe`

**存在**：85,647,872 B，mtime 2026-11-09 20:34:35，`rclone v1.76.0 / os=windows / arch=amd64`（`& .\tools\rclone.exe version`）。`sync_r2.ps1` 固定读 `tools\rclone.exe`，OK。

### 4.3 `data/legacy_assets.json` 现状

- `schema=1`，`generated_at=2026-11-24`，`updated_at=2026-12-03`，`retention_days=30`，共 **16 条**：2 条 `rel2-b-hardcoded`（`style.885ce0a604.css`、`boot.510d5a90dd.js`，expires **2026-12-20**）＋ 14 条 `collect`（expires 2026-12-24 ~ 2027-01-02）。
- `sync_r2.ps1 -ShowAssetExcludes`（北京 2026-12-17）：**16 exact --exclude(s), 0 expired ignored, 0 invalid ignored, 0 wildcard(s)**；全部 active。硬编码两条至 2026-12-20 仍在保活；**2026-12-20 之后**（若之后还有发布）它们不再被 exclude，远端这两个旧对象会被 sync 删除——到期去留由人拍板，本轮不动。
- **未入册的现役哈希**：当前 dist 的 `assets/boot.a50ffb50ae.js`、`assets/style.233f38c584.css` 不在 16 条里（它们随 v1.2.14 构建产生，最近一次 collect 在 12-03 build 之前只能收集到上一版哈希）。`collect_legacy_assets.ps1 -DryRun` 实测：`found 2 hashed asset(s)`，会 +2 条、expires **2027-01-16**、16→**18 active**。**这就是步骤 2 必须 build 前真跑的原因**。

### 4.4 `.env` 键名齐全性（不打印值）

R2 四键 `R2_ACCOUNT_ID` / `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY` / `R2_BUCKET` 均存在且非空，形状检查 `check_r2_env.py` exit 0（32 hex / 32 hex / 64 hex / 非空）。其它键 `TRUD_API_KEY`、`GITHUB_TOKEN`、`GOATCOUNTER_CODE`、`GOATCOUNTER_TOKEN` 也非空。无缺失键。（只读取键名与长度，未输出任何值。）

### 4.5 口径漂移备忘（不改文档，发布时以 AGENTS §6 + 本报告为准）

- `docs/网站优化流程.md` §4/§5 仍写「gh-pages / Pages 构建状态 / dist ≤900 MiB / 构建 ≤5 分钟 / 四语 / 回滚看 gh-pages sha / publish.ps1 -DryRun」。现状：单通道 R2（gh-pages 停用）、dist 3,541.53 MiB、v1.2.14 构建 830s、界面 11 语、core gzip 上限 16 MB、回滚无 gh-pages 可用。下表按现行口径标注「本版适用项」。
- `sync_r2.ps1` 里 `$BudgetExtra = 17 + $FallbackLangs.Count` 的 17 已落后于实际 19 个 assets 文件；且 ledger 不含 assets/lang-root PUT。按 §1.4/§3 的实际口径核算即可（本轮不改脚本）。

---

## 5. 发布前 13 项清单 × 本版适用项

> 来源：`docs/网站优化流程.md` §4（已按 AGENTS §6 现行口径加注）。假定本版 = 纯数据刷新 + 新版本节，`site/build.py` 模板未改；若前端改了模板/CSS/JS，第 7–9 项与 A/A′ 转为适用。

| # | 检查项 | 本版适用 | 命令 / 证据 | 判定值（现行口径） |
|---:|---|---|---|---|
| 1 | 版本号唯一且正确 | **适用（当前未就绪）** | `Select-String CHANGELOG.md -Pattern '^## v' \| Select-Object -First 1` | 第一节 = 目标 `## vX.Y.Z — 2026-12-17`（当前仍 v1.2.14）；2–5 条；release notes 11 语；页脚/whats-new 同版（verify_live） |
| 2 | 四套测试 | **适用** | `& $py deploy\ci_checks.py`（全量，含四套）；或 AGENTS §3 四条 unittest | **15 PASS / 0 FAIL / 0 SKIP**、exit 0（v1.2.14：471.8s）；trilingual 与单测无新增失败（旧「≥68/72」基线已旧，以全量 CI 为准） |
| 3 | 构建完成 | **适用** | `& $py site\build.py`，日志 `== done ==` | exit 0、出现 `== done ==`；记录耗时（旧「≤5 分钟」过时；v1.2.14 为 830s，明显变慢要查因） |
| 4 | dist 完整性 | **适用** | 步骤 3 的统计命令 | 7 关键文件全在；文件数 **≥24,000**（现 362,128，不应无故减少）；**0 字节 = 0**；`data/index.json` 不存在 |
| 5 | 索引 | **适用（路径修正）** | `Get-Item site\dist\data\idx\core.json`；`Test-Path site\dist\data\index.json` | core.json raw **11–80 MB**（现 67,963,821 B）；gzip **2.5–16 MB**（线上现 13.31 MB）；`data/index.json` 不存在（仓库根 `data/idx/core.json` 本就不存在，构建产物在 `site/dist/data/idx/`） |
| 6 | 体积预算 | **适用（口径更新）** | 步骤 3 统计 + `first_screen_check`、verify 的 core gzip | 旧「dist ≤900 MiB / Pages 1 GB」作废（现 3,541.53 MiB；R2 免费 10 GiB 是硬配额，记录增长）；页面性能看：首屏 ≤110 KB gz（三档）、core gzip ≤16 MB；超首屏预算写差距 |
| 7 | Lighthouse（移动） | **不适用（纯数据刷新，未重测）**；前端/模板改动则适用 | —（沿用 v1.2.14 基线，报告注明未重测） | 若适用：首页+成分页+名字页+atc 四项各 ≥90 |
| 8 | CWV（lab） | **不适用（同上）**；前端改动则适用 | — | 若适用：LCP <2.5s、CLS <0.1、INP <200ms、TBT <200ms |
| 9 | WCAG 2.2 AA 基础 | **不适用（同上）**；前端改动则适用 | — | 若适用：a11y ≥90、无键盘陷阱、对比度/触控/label/H1/lang 通过 |
| 10 | 多语一致性 | **适用（现 11 语）** | `ci_checks` 的 i18n 检查；`deploy/i18n_check.py`；抽 3 条检索（至少 zh/en/es，改语言包则 11 语） | i18n FAIL 0（v1.2.14：FAIL 0 / WARN 31 为基线）；新版本节 11 语齐全；README/About/coverage/CHANGELOG 计数一致；抽检无英文残留/裸露键名/品牌误译 |
| 11 | SEO / 链接 | **适用** | 步骤 3 统计 sitemap；verify_live 的 sitemap/robots/404/关键页；抽 20 链接 | sitemap 分片可解析、URL 数与构建一致（现 230,449，5 片；新数据新增页应相应增长、不得无故减少）；404 回站内；canonical/hreflang/robots 正常；verify_live 0 fail |
| 12 | 隐私 / 署名 / 合规 | **适用** | `Select-String site\dist\index.html -Pattern 'gc.zgo.at'`；About；数据源署名/许可 | GoatCounter 已注入、无 cookie；About 署名/数据截止/许可不变；许可清单不出现「已授权」；无用药建议/剂量换算（本版只刷新身份数据） |
| 13 | 首屏可见性 | **适用** | 步骤 4：`first_screen_check.py --json .tmp\first-screen\after-data3.json --baseline .tmp\first-screen\before-data3.json --gate` | 4 视口 × 6 页型 × 7 指标 **0 项未达**；阻塞四项（内容页 AFCR、首屏条目、chrome 占比、字号）；退化 >5% 也 FAIL；v1.2.14 基线 0 项未达 |

> 额外确认（不占编号）：无其他会话在 build/sync；`site/dist` 无手改（只由 release build）；发布由 release 工位执行；本轮审计本身未改任何 dist/R2/实现。

---

## 6. 发布后 6 项清单 × 本版适用项

> 来源：`docs/网站优化流程.md` §5（按 R2 单通道现行口径改注）。

| # | 检查项 | 本版适用 | 命令 / 方法 | 判定值 |
|---:|---|---|---|---|
| 1 | 线上 smoke | **适用** | `& $py deploy\verify_live.py --base https://drugcrossref.com --expect-version vX.Y.Z --compare-dist --json-out .tmp\release-data3\verify.json` | exit 0、`failures: []`、`warnings: []`、`live_version` = 目标版本；**另手工核对 7 个兜底根与各自 index.html 的 sha/版本（§4.1）** |
| 2 | 线上抽查 | **适用** | 浏览器/HTTP：首页、10 个语言入口、`drug/tirzepatide.html`、`drug/atorvastatin.html`、`name/lipitor.html`、`confused.html`、About；本轮有数据变化的 1–2 个页面（与 DB 现查对照） | 全部 200；语言根 7 个兜底根内容状态如实记录（未修则仍 v1.2.12）；刷新后的数字/记录可见且与 `data/drugs.db` 一致；无零结果回归/文案错误 |
| 3 | 404 / 根文件 / SEO | **适用** | 随机 URL；`https://drugcrossref.com/e2fea3dfe91d65e7c4dc23106afa53e2.txt`；`/sitemap.xml` 与 5 片 | 404 回站内；根验证文件内容正确（41 B）；sitemap 可达、分片 URL 数与构建一致（现 230,449） |
| 4 | 回填发布记录 | **适用** | release 报告 + `docs/谷段需求队列.md` 已完成 + `docs/交接-YYYYMMDD.md`（Lead）；ledger `-Tail 1` | 版本、tag/Release（URL/ID）、main sha、dist 文件数/体积、A/B 四类、planned、主 sync N / 秒 / MiB、assets 19、lang-root 实际、本次 PUT / 当月累计 / 占免费 %、CI 与 verify 结果、已知缺口（lang-root）齐全 |
| 5 | 监控 24h | **适用** | GoatCounter 后台；`search0-*` 日志；零结果/错误采样 | PV/事件无异常（单小时爆发先排除自测流量）；零结果比例不恶化；刷新后新数据可检索；R2 无异常（无 Pages 构建状态可看，单通道已无此项） |
| 6 | 回滚预案 | **适用（口径更新）** | 记录发布前状态：tag `v1.2.14`、`manifest-A.tsv`、（建议的）`.tmp\dist-v1214-backup\`；确认恢复路径 | 不再用 gh-pages / `publish.ps1 -DryRun`（gh-pages 已停用）。异常时由**人拍板**回滚：先 `-DryRun` 检查，再用上一版 dist（备份或从 tag v1.2.14 重建到临时目录）走 `sync_r2.ps1` 唯一通道；绝不手改 R2 对象；旧 dist 若未备份则如实记录「需重建」 |

---

## 7. 一句话交接

**就绪（有 1 个已知既存缺口）**：线上/本地 v1.2.14、rclone 1.76.0、R2 凭据形状 OK、12 月已用 163,619（16.36%）；增量链路 `rclone sync --checksum` 已核实，按 §2 的 10 步执行（build 前先留 A 基线 + 真跑 collect，DryRun 核对 planned/Deleted 后才 `-ApproveLarge`）；建议 Lead 预批单版主 sync ≤200,000（当月累计 ≤363,645 = 36.4%）；lang-root 因无 botocore 仍跳过，7 个根 200 但内容停 v1.2.12（只报告未改）。**当前未到开跑条件：CHANGELOG 第一节仍 v1.2.14、数据刷新尚在进行。**
