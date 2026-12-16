# DATA-3 发布报告：v1.2.15（13 源数据刷新 + 11 语文案同步）

- 日期：2026-12-17（北京）/ 2026-12-16（本机 PST）｜工位：**release**（task-9）
- 版本：**v1.2.15**（CHANGELOG 第一节 `## v1.2.15 — 2026-12-17`，4 条）
- 结论：**已上线**。`live = v1.2.15`；`verify_live --expect-version v1.2.15 --compare-dist` → **61 checks 全 ok / 0 failed / 0 warnings**（exit 0，27.6s）。
- 通道：唯一通道 `deploy/sync_r2.ps1 -ApproveLarge`（R2 自定义域 `https://drugcrossref.com/`），**`rclone sync --checksum` 增量**，非清桶、非手工改 R2。
- **本轮未做**（按 Lead 指示）：**未 commit、未 tag `v1.2.15`、未发 GitHub Release**；HEAD 仍 `83f861cc59a`，`git tag --list v1.2.15` 为空。等 Lead 审阅并 commit 后再派 tag/Release。

## 0. 结论与预算（固定口径）

| 项 | 数值 |
|---|---:|
| 增量预演 `planned`（主 sync） | **158,252**（= 本地 A/B 预测 `E = 158,252`，差 **0** 文件 / 0.00%） |
| 正式主 sync PUT `N` | **158,252** 文件 / 2.120 GiB / **27m38.3s（1,658.3s）** |
| 主 sync `Deleted` | **2,124 文件 / 0 目录 / 13.810 MiB**（= Lead 批准的 2,124 页 removed 清单，逐条核对无差额） |
| assets Cache-Control 回传 | **19** 文件（`--ignore-times`，`Cache-Control: public, max-age=300`） |
| lang-root 合成键写入 `L` | **7**（fr/ko/ja/cs/lv/nb/ms 全 PUT 200；botocore 1.45.1 生效，**已知问题已修复**） |
| **本次 PUT** | **158,252 + 19 + 7 = 158,278** |
| **当月累计（报告口径）** | 163,619 + 158,278 = **321,897 / 1,000,000 = 32.19%**（台账口径 321,833，差 64 = 历次 assets/lang-root 不在 ledger） |
| 距 900,000 停线 | 余 **578,103**；距 1,000,000 余 **678,103**；**未进计费** |
| 脚本 projected（仅主 sync 口径） | `163,581 + 158,252 + 24 = 321,857`（32.2%）；实际报告口径比其高 40（见 §6 口径说明） |
| 预批上限核对 | 主 sync 158,252 **≤ 200,000** ✅；总 PUT 158,278 ≤ 200,026 ✅；当月累计 321,897 ≤ 363,645 ✅ |

### 0.1 预批记录

- **预算预批（Lead，task-9 派单原文）**：「预算主 sync ≤200,000、含 assets19+langroot7 当月 ≤363,645」。实际 158,252 / 158,278 / 321,897，全部在上限内。
- **A/B >500 预批（Lead，task-9 派单原文）**：「Lead 预先批准本数据刷新版 A/B **超过 500 文件**（13 源数据刷新 + build.py 11 语文案；需在发布报告写 reasons/族分布/证据）」。
- **removed 例外批准（Lead 2026-12-17 04:45 北京原话，经 send_message 下达）**：

  > 「批准本数据刷新版因数据事实变化导致的 2,124 个页面 removed 例外，继续发布；此例外仅覆盖 manifest-A→B 中非 assets 的 2,124 条 removed 页面（name 1,052 / combo 828 / product 203 / drug 25 / maker 16），不接受任何额外删除；旧 URL 将 404，本轮不做重定向，记入报告已知取舍。」

  依据（Lead 独立复核）：product removed 203/203 已不在现库；drug 25 成分在库但无产品；combo 828 随新快照组合/哈希变化；name/maker 与 release 诊断一致；assets 1 是受保活 exclude 的旧 boot。**范围严格限定**：实际 `Deleted` 清单 = 这 2,124 页，无任何清单外删除（见 §4）。

## 1. 上游前置（审计时现查）

- DB：`product` **736,189**、`product_name` **950,207**、`product_component` 930,824、`name_key` 374,286、`name_variant` 422,725、`substance` 16,606、`source` 48；18 市场（17 国 + EU 2,112）。`data/drugs.db` 831,275,008 B，mtime 2026-12-16 11:27:55 PST（backend task-6/7 刷新后；`check_data` 0）。
- `CHANGELOG.md` 第一节 `## v1.2.15 — 2026-12-17`（4 条：13 源刷新 731,078→736,189 / 942,585→950,207、覆盖页与 About 日期计数、分项口径、三条底线不变）。
- frontend task-8：`site/build.py` 11 语文案、`data/i18n_zh_hant.json`、`data/markets.json`+tests、`data/release_notes_i18n.json` 11 语×4 条已就位；i18n FAIL 0、markets 61 tests OK。
- runtime python 3.12.14 已装 **botocore 1.45.1**；`fix_fr_root.py --dist site/dist --dry-run --check-remote` → exit 0、**7 个语言根需写**（fr/ko/ja/cs/lv/nb/ms）。
- `check_r2_env.py` exit 0（R2 四键形状正常）；审计时无冲突 build/sync 进程。
- 首屏改前基线：`.tmp/first-screen/ci.json`（v1.2.14 的 CI 首屏 JSON，79,966 B，mtime 2026-12-02 14:58:40）复制为 `.tmp/release-data3/before-first-screen.json`。

## 2. build 前动作（均已真跑）

| 步骤 | 命令 | 结果 |
|---|---|---|
| 留 A 基线 | `& $py deploy\dist_diff.py --write-manifest .tmp\release-data3\manifest-A.tsv --root site\dist` | exit 0，**362,128 行 / 40,379,094 B**（sha256，UTF-8 无 BOM，非 ASCII 行 77,942），耗时 133.6s；写在 `site/dist` 之外，mtime 早于 build。 |
| 旧 dist 备份 | `robocopy site\dist .tmp\release-data3\dist-v1214-backup /E /MT:32 ...` | exit 1（= 成功复制），338.9s；备份 **362,128 文件 / 3,713,566,954 B**（= v1.2.14 原样）。回滚素材，详见 §9。 |
| 派生详情桶 | `& $py etl\build_detail_buckets.py`（只读 DB → 写 `data/idx`） | exit 0，140s；**51 桶**；keys 366,047、rows 570,527、**cap=8 degraded=True**、raw **108.61 MB** / gz **20.98 MB**（cap=12/10/8 均 fits=False，自动降档 cap=8）；日志 `.tmp/release-data3/detail-buckets.log`。 |
| 保活清单 `-DryRun` | `deploy\collect_legacy_assets.ps1 -DryRun` | `found 2 hashed asset(s): boot.a50ffb50ae.js, style.233f38c584.css`；将 +2 条 → 18 active；expires 2027-01-16。 |
| 保活清单**真跑（build 前）** | `deploy\collect_legacy_assets.ps1` | exit 0，`wrote ... (18 entr(ies))`；`data/legacy_assets.json` updated_at 2026-12-17，**16→18 条**（+`boot.a50ffb50ae.js`、+`style.233f38c584.css`，expires **2027-01-16**，source=collect）。 |
| 核对排除项 | `deploy\sync_r2.ps1 -ShowAssetExcludes` | **18 exact --exclude(s), 0 expired ignored, 0 invalid ignored, 0 wildcard(s)**。 |

## 3. 构建、A/A′ 确定性、全量 CI、首屏

### 3.1 生产构建（release 唯一写 `site/dist`）

```powershell
& $py site\build.py 2>&1 | Tee-Object -FilePath .tmp\release-data3\build.log
```

- exit 0，出现 `== done ==`，耗时 **800.7s**（v1.2.14 为 830s）。
- build 汇总：drug pages 16,371；name pages 165,907；combo pages 9,564（另有 12,023 个 noindex 旧 URL 兼容 stub）；maker pages 15,197；product pages **145,692**（static；warnings 40 published）；product data **736,189** records → 512 buckets；confused 22 pairs；core.json 68.6 MB；sitemap **5 片 / 232,815 URLs**（50,000×4 + 32,815）。
- 构建后现查 `site/dist`：

| 项 | 现查值 |
|---|---|
| 文件数 / 体积 | **366,826 文件 / 3,799,795,453 B = 3,623.77 MiB（3,799.8 MB 十进制）** |
| 0 字节文件 | **0** |
| 关键文件 | `index.html` `about.html` `404.html` `robots.txt` `sitemap.xml` `.nojekyll` `data/idx/core.json` 全存在；`data/index.json` 不存在 |
| 首页页脚 | `v1.2.15 · 2026-12-17` |
| core.json | **68,642,976 B raw**（64.63 MiB；verify 实测 gzip 13.47 MB，区间 2.5–16 MB 内） |
| 页面族 | name 165,907 · drug 16,371 · combo 21,587 · maker 15,197 · atc 1,166 · cat 16 · product 145,692 |
| assets | **19 个**；新哈希 `boot.fd71cf4d17.js`（33,429 B）、`style.233f38c584.css`（118,599 B，内容未变复用哈希）；稳定名 `boot.js` / `style.css`；i18n 11 语包随文案更新 |

### 3.2 A/A′ 确定性（因 `site/build.py` 有改动，必做）

```powershell
$env:SITE_OUT = 'D:\同种药物商品名剂量对应网站\.tmp\release-data3\det'
& $py site\build.py 2>&1 | Tee-Object -FilePath .tmp\release-data3\build-det.log      # exit 0, == done ==, 632.9s
& $py deploy\check_build_determinism.py site\dist .tmp\release-data3\det --json .tmp\release-data3\determinism.json
```

- 第二次构建到独立目录（未碰 `site/dist`）：exit 0、`== done ==`、632.9s，输出统计同生产 build。
- `check_build_determinism.py`：exit 0，686.6s；A/B 各 **366,826 文件 / 3,799,795,453 B**；`only_a=0`、`only_b=0`、`common=366,826`、**`differ=0`**、`differ_bytes_a=0`；结论「**一致：两次构建逐字节相同**」。JSON：`.tmp/release-data3/determinism.json`。

### 3.3 全量 CI：15 PASS / 0 FAIL / 0 SKIP

```powershell
& $py deploy\ci_checks.py --verbose 2>&1 | Tee-Object -FilePath .tmp\release-data3\ci-full.log
```

exit 0，**总 472.8s**：

| 检查 | 结果 |
|---|---|
| py_compile | PASS，192 文件编译通过（本次编译 2、缓存 190、errors 0） |
| unittest:etl / lib / mobile / markets-registry / lib-atc-category / longtail-langs | PASS ×6：105 tests OK（39.1s）/ 75 OK（22.9s）/ 29 OK（6.1s）/ 61 OK（1.7s）/ 22 OK（84.1s）/ 9 OK（1.3s） |
| trilingual | PASS：82 例通过 79，跨国 82/82；已知缺口 3 例（metformin/combo、beclometasone/dup_inn、chlorphenamine/dup_inn，均在脚本 allowlist），192.7s |
| check_data | PASS（exit 0；末行示例 `('pulsatilla', 8, 25)`） |
| dist-integrity | PASS：366,826 文件 / 0 字节 0（全量抽查 366,826）/ sitemap 232,815 URL（5 分片合计）；node 未安装跳过（不占 SKIP） |
| i18n | PASS：四语键集一致；WARN 31（与改前基线一致）；最新版 v1.2.15 译文齐 |
| ui-surface | PASS：0 组同色 / 同色 0 处 |
| first-screen | PASS（报告模式）：24 次扫描，0 组未达标、0 项 |
| ui-sort | PASS：规则层 7/7、数据层 8 通过、WARN 6 条 |
| workflow | PASS：ci.yml 引用同一入口 |

### 3.4 首屏守卫 `--gate`（对 v1.2.14 基线，改前/改后）

```powershell
& $py deploy\first_screen_check.py --json .tmp\first-screen\after-data3.json --baseline .tmp\release-data3\before-first-screen.json --gate
```

- exit **0**，86.9s；**24 次扫描：0 组不达标、共 0 项未达（WARN 0），不稳定 0 组、疑似 0 组，baseline 退化 0 项**；结论「baseline 对比：无退化」。
- 关键读数（390×844，全部 ok）：home AFCR 0.92 / 条目 0 / chrome 0.21；results AFCR 0.89 / 条目 **7.0** / chrome 0.23 / 正文 16px 辅助 13px；drug AFCR 0.93 / 条目 5.5 / chrome 0.14；name AFCR 0.93 / 条目 2.0 / chrome 0.14；atc AFCR 0.93 / 条目 7.5 / chrome 0.14；coverage AFCR 0.88 / 条目 5.5 / chrome 0.18。768/1440/2560 各页型全部 ok，无横向溢出，悬浮 ≤0.068。
- JSON：`.tmp/first-screen/after-data3.json`；日志 `.tmp/release-data3/first-screen-gate.log`。

## 4. A/B 版本差分（manifest-A → manifest-B）与 removed 例外

```powershell
& $py deploy\dist_diff.py --write-manifest .tmp\release-data3\manifest-B.tsv --root site\dist   # 366,826 行 / 40,943,856 B / 134s
& $py deploy\dist_diff.py --before .tmp\release-data3\manifest-A.tsv --after .tmp\release-data3\manifest-B.tsv --json .tmp\release-data3\ab.json
```

### 4.1 四类数字（sha256）

| 类别 | 文件数 | 族分布 |
|---|---:|---|
| added | **6,823** | name 3,580 / product 1,895 / combo 1,300 / drug 46 / assets 1 / data 1 |
| removed | **2,125** | **页面 2,124**：name 1,052 / combo 828 / product 203 / drug 25 / maker 16；**assets 1**＝`assets/boot.a50ffb50ae.js`（预期旧哈希） |
| changed(size) | **60,613** | product 41,456 / name 11,360 / drug 4,055 / combo 1,564 / maker 946 / data 765 / atc 404 / cat 13 / assets 12 / 顶层 8 / 10 个语言入口各 3 |
| changed(content-only) | **90,816** | product 76,537 / drug 7,579 / name 3,780 / combo 1,197 / maker 1,050 / atc 616 / 顶层 9 / data 5 / 语言入口 40 / assets 3 |
| **合计差异** | **160,377** | `E = added + changed(size) + changed(content-only)` = 6,823 + 60,613 + 90,816 = **158,252** |

- 本版属**数据刷新版**：A/B 160,377 ≫ 常规 ≤500，Lead 已预先批准「A/B **超过 500 文件**（13 源数据刷新 + build.py 11 语文案）」；T14-D「内容扩容例外」三条不适用于本版，本版走 Lead 逐版批准 + removed 例外。
- added 样例：`assets/boot.fd71cf4d17.js`、`product/CA-02223988.html`、`name/14%-azelaic-acid.html`、`combo/5-aminolevulinic-acid+casein-hydrolysate+cn-4253ec76de+ferro-942869ff.html`、`drug/adrabetadex.html`、`data/idx/shard-l-4.json`。
- assets：新增 `boot.fd71cf4d17.js`（BUILD_V/文案改动使 boot 内容变）、移除旧 `boot.a50ffb50ae.js`；`style.233f38c584.css` 哈希未变（CSS 未变）；`app.js` / `atc4.js` / `boot.js` / `i18n.*.js` 为文案与语言包更新——属预期（task-9 说明）。

### 4.2 removed 页面：族分布、样例、根因证据（全部为数据事实变化；均非 v1.2.14 新增残留）

- removed 2,124 页 **全部在 v1.2.13 清单 `manifest-v1213.tsv` 中已存在**；build.py 的 `git diff` 未触及 slug/hash/`worth_page` 逻辑（前端本次只改 11 语文案等）；A/A′ 逐字节 0 差异，排除构建不确定性。
- 完整批准清单已落 `.tmp/release-data3/removed-approved.txt`（2,124 行 = manifest-A − manifest-B 排除 `assets/`）。各族样例与核实：

| 族 | removed | 样例 | 根因证据 |
|---|---:|---|---|
| name | 1,052 | `name/2c-chlorella-plus.html`、`name/aciclovir-cristers-comprime.html`、`name/actrapid-ml.html` | 数据刷新后不再满足 `site/build.py` 的 `worth_page`（第 16792 行：`single_ok = n>=2 or not sids or 市场∈SINGLE_NAME_PAGE_MARKETS` 等）。抽查：ACICLOVIR CRISTERS 现仅 FR 1 条（`FR-69175190`，active）、ACTRAPID ml 仅 SG 1 条（`SG-SIN02395P`，active）、2C CHLORELLA 现 0 条产品 → 单市场/无产品不建页。旧 H1 raw 在前 200 个 removed 样本中 200/200 仍见于 `name_variant`，但 key 的有效产品/市场集合已变。 |
| combo | 828 | `combo/acetaminophen+aescin+chlorpheniramine+dextromethorphan+guaifenesin.html` → 新 `...+kr-466e86be03.html`；`combo/acetaminophen+ascorbic-acid+caffeine+calcium-pantothenate+ca-2cc43955.html` → 新 `...ca-bc8a6480.html` | 成分组合集随 13 源刷新变化；70 个 removed 与 added 组合页在末段 8 位哈希前前缀完全相同（同组合哈希后缀变化），另有组合降级/拆分/消失。 |
| product | 203 | `product/CZ-0026808.html`（TRIZIVIR）、`product/CZ-0026809.html`、`product/TW-TFDA-058975-c592fb62.html` | product_id **已不在现库 `product` 表**（抽查 CZ-0026808/0026809/0027194、TW-TFDA-058975-c592fb62/059401-43e45a79 均 0 行）；分布 CZ 76 / TW 50 / MY 49 / FR 20 / NO 7 / KR 1。Lead 独立复核 203/203 已不在现库。 |
| drug | 25 | `drug/abrotanum-dilutio-homeopathica.html`、`drug/acidum-oxalicum-dilutio-homeopathica.html`、`drug/tebipenem-pivoxil-hydrobromide.html` | `substance` 仍在库（抽查 3/3 命中），但对应产品在刷新后已无关联产品；Lead 复核「成分在库但无产品」。 |
| maker | 16 | `maker/adr-suncare.html`、`maker/carol-way-pharma-llc.html`、`maker/dukal-corporation.html`、`maker/encube-ethicals-pvt-ltd.html` | 厂商名在现库 `product.mah` **0 行**（抽查 4/4 全 0）；Lead 复核一致。 |
| assets | 1 | `assets/boot.a50ffb50ae.js` | **不是删除**：属 v1.2.14 旧哈希，已被 collect 写入 `data/legacy_assets.json`（18 条 keep 之一，expires 2027-01-16），被 rclone `--exclude` 保活；不入 removed 例外计数。 |

- **批准范围与实际删除严格一致**：`removed-approved.txt` = 2,124 行；实际 rclone 删除集合 = 2,124 页（见 §5.2 逐条核对：missing 0 / extra 0）。

## 5. DryRun 与正式增量同步

### 5.1 `sync_r2.ps1 -DryRun -ApproveLarge`（0 写入、不写 ledger）

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -DryRun -ApproveLarge 2>&1 | Tee-Object -FilePath .tmp\release-data3\dryrun.log
```

- exit **0**，124.1s。关键行：
  - `assets-keep: 18 exact --exclude(s), 0 expired ignored, 0 invalid ignored, 0 wildcard(s)`（含 `assets/boot.a50ffb50ae.js`、`assets/style.233f38c584.css` expires 2027-01-16）。
  - `lang-root-keep: 7 exact --exclude(s): fr/ ko/ ja/ cs/ lv/ nb/ ms/`。
  - `budget: month 2026-12 = 163,581 PUT (16.4% of 1M free, ledger rows 2)`。
  - `plan: Transferred: 158252 / 158252, 100%`（1.997 GiB，Elapsed 2m2.2s）。
  - `plan: Deleted: 2124 (files), 0 (dirs), 13.810 MiB (freed)`。
  - `budget: planned=158,252 + assets/fallback 24 -> projected month total 321,857 PUT (32.2% of 1M)`。
  - `dry-run: skipped assets Cache-Control pass (would re-upload 19 files ...)`；末行 `OK`。

**闸门核对**：

| 闸门 | 要求 | 实测 | 判定 |
|---|---|---|---|
| planned P | ≤200,000（Lead 预批）；P≈E（≤1% 或 ≤10 文件） | P=158,252；E=158,252；差 **0 文件 / 0.00%** | ✅ |
| Deleted D | **恰好 = 批准 2,124 页，无清单外路径** | 2,124 文件 / 0 目录 / 13.810 MiB；逐条核对见 §5.2 | ✅ |
| assets-keep | 18 exact | 18 exact，0 expired / invalid / wildcard | ✅ |
| lang-root-keep | 7 | 7 exact | ✅ |
| 其他 | 无 rclone 错误、exit 0 | exit 0 | ✅ |

### 5.2 Deleted 清单逐条核对（只读 `rclone lsf` 对照，不写 R2）

- 用与 `sync_r2.ps1` 相同凭据（临时配置写 `.tmp/release-data3/rclone-audit.conf`，用后即删，未打印值）执行只读 `rclone lsf -R --files-only --fast-list r2:<bucket>`：远端共 **362,151** 个对象（清单 `.tmp/release-data3/remote-files.txt`）。
- 远端有而本地 `manifest-B` 没有的对象：**2,148** = ① 批准 removed 页 **2,124** + ② 受 18 条 legacy exclude 保护、远端独有的旧哈希 **17**（18 条里 `assets/style.233f38c584.css` 本版仍在本地 dist，故非 remote-only）+ ③ 受 7 条正则 exclude 保护的语言根键 `cs/ fr/ ja/ ko/ lv/ ms/ nb/` **7**。2,124+17+7=2,148 ✓。
- 减去排除项后的「rclone 应删除集合」= **2,124**；与 `.tmp/release-data3/removed-approved.txt` 比对：**missing 0、extra 0**；族分布 = name 1,052 / combo 828 / product 203 / drug 25 / maker 16。核对日志 `.tmp/release-data3/deleted-compare.log`。
- 说明：读取 `rclone lsf` 输出时首行曾带 UTF-8 BOM（PowerShell 重定向伪影，产生假 `.nojekyll` 差 1 条）；以 `utf-8-sig` 读取后消除，远端对象路径本身无误。

### 5.3 正式同步（唯一通道；增量）

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -ApproveLarge 2>&1 | Tee-Object -FilePath .tmp\release-data3\sync.log
```

- exit **0**，末行 `OK`，脚本总耗时 1,922.3s（含内部 planning pass 2m4.2s、主 sync、assets、lang-root、check）。关键日志原文：

| 项 | 实测 |
|---|---|
| 内部 planning pass | `plan: Transferred: 158252 / 158252, 100%`、`plan: Deleted: 2124 (files), 0 (dirs), 13.810 MiB (freed)`（与 DryRun 完全一致） |
| 主 sync | `sync: Transferred: 158252 / 158252, 100%`；2.120 GiB；**`Elapsed time: 27m38.3s`**；`Deleted: 2124 (files), 0 (dirs), 13.810 MiB (freed)` |
| 台账 | `ledger: +158,252 files / 1,658.3s / v1.2.15` → `data/r2_put_ledger.jsonl` 追加 `{"date":"2026-12-16","version":"v1.2.15","files":158252,"seconds":1658.3,"mode":"real"}`（date 为本机 PST；报告用北京日期）；文件 19→20 行 |
| assets 回传 | `assets: re-uploading 19 files with Cache-Control: public, max-age=300`（`rclone copy --ignore-times`，不入 ledger） |
| lang-root | `lang-root/: skip python=...WindowsApps\python.exe (Microsoft Store app alias, exit 9009)`、`skip py=...py.exe (import botocore failed)`、**`python = ...runtime\python.exe (via runtime; botocore ok)`**；7 条 `PUT 200`：fr 236,563 B、ko 245,796 B、ja 249,613 B、cs 247,030 B、lv 247,125 B、nb 241,279 B、ms 241,748 B；**`lang-root: 7 个 → 写 7，跳过 0，失败 0`** |
| rclone check | `0 differences found`、`366825 matching files`（366,826 本地 − 1 个在 exclude 清单内且本版仍在本地的 `assets/style.233f38c584.css`；它由 assets pass 重传并带缓存头）；exit 0 |
| 失败/重试 | 无；未用 `-Transfers 32` 回退；未手工操作 R2 |

## 6. 发布后验收

### 6.1 `verify_live.py`（发布门槛）

```powershell
& $py deploy\verify_live.py --base https://drugcrossref.com --expect-version v1.2.15 --compare-dist --json-out .tmp\release-data3\verify.json
```

- exit **0**，27.7s（JSON `elapsed_s` 27.57）；**61 checks 全 ok / `failures: []` / `warnings: []`**；`live_version = expect_version = v1.2.15`；`ok=true`。
- 关键检查：`footer-version` = `v1.2.15 · 2026-12-17`；`expect-version` 通过；`core-json-size` gzip **13,469,492 B（13.47 MB）** 在 2.5–16 MB 内；`assets-cache-control` = `public, max-age=300`；`longtail-footer` 稳定名 3/3 + 无 hashed 资源 + 无版本号；`longtail-lang-switcher` 12/12 页 `?lang=` 恒 9 项、`assets/boot.js` 200 33,429 B；sitemap **5 shards / 232,815 urls**；未知路径 404。
- 已知门禁说明：verify 对 7 个兜底语言根只断言 200；本轮另做手核见 §6.2。

### 6.2 手核 7 个语言根（botocore 修复验证）：全部 = v1.2.15 且与 index.html 字节相同

| 语言根 | `/<lang>/` | `/<lang>/index.html` | 页脚 | sha256 相同 |
|---|---|---|---|---:|
| fr | 200 · 236,563 B | 200 · 236,563 B | v1.2.15 · 2026-12-17 | ✅ |
| ko | 200 · 245,796 B | 200 · 245,796 B | v1.2.15 · 2026-12-17 | ✅ |
| ja | 200 · 249,613 B | 200 · 249,613 B | v1.2.15 · 2026-12-17 | ✅ |
| cs | 200 · 247,030 B | 200 · 247,030 B | v1.2.15 · 2026-12-17 | ✅ |
| lv | 200 · 247,125 B | 200 · 247,125 B | v1.2.15 · 2026-12-17 | ✅ |
| nb | 200 · 241,279 B | 200 · 241,279 B | v1.2.15 · 2026-12-17 | ✅ |
| ms | 200 · 241,748 B | 200 · 241,748 B | v1.2.15 · 2026-12-17 | ✅ |

- 对比 v1.2.15 发布前（本次审计基线）：7 根曾停在 **v1.2.12**（页脚 v1.2.12 · 2026-11-30）；本版已全部刷新为 v1.2.15。已知问题「lang-root 缺 botocore 被跳过」**本轮已修复**（runtime python botocore 1.45.1，7 PUT 全 200，失败 0）。
- `fix_fr_root.py --dry-run --check-remote` 发布前 exit 0、7 需写；发布后此 7 键与 `index.html` 一致。

### 6.3 数据变化页抽查（线上 vs 现库）

| 抽查 | 结果 |
|---|---|
| `https://drugcrossref.com/about.html` | 200，66,126 B；正文含 `Stats: 736,189 products · 16,606 substances · 374,286 …`（新库 product=736,189、substance=16,606、name_key=374,286 一致）；市场表含 `KR 97,968 2026-11-30 (HIRA)`、`MY 30,006 2026-12-15 (my_npra_products)`、`JP 12,590 2026-12-15 (jp_yakka)`、`CA 44,029 2026-12-15 (Health Canada DPD)`、`CN 145,051` 等新计数/日期。 |
| `https://drugcrossref.com/coverage.html` | 200，78,891 B；正文含 `South Korea KR 97,968`、`Malaysia MY 30,006`、`2026-12-15`、`2026-12-16`（openFDA 等）等刷新后口径。 |
| `https://drugcrossref.com/product/CA-02223988.html`（新增静态产品页） | 200，6,504 B；H1/标题 `ALLERGENIC EXTRACT MIXTURE OF STANDARDIZED MITES`；现库 `product` 有 `CA-02223988`（country CA，mah JUBILANT HOLLISTERSTIER LLC，approval_id 02223988，status active，source hc_dpd）。 |
| 旧哈希资产保活 | `GET https://drugcrossref.com/assets/boot.a50ffb50ae.js` → **200**，33,429 B（keep-alive exclude 生效）；新 `assets/boot.fd71cf4d17.js` → 200，33,429 B；`assets/style.css` → 200，118,599 B。 |
| 已批准 removed 的旧 URL（取舍） | `GET https://drugcrossref.com/name/actrapid-ml.html` → **404**（27,150 B 404 页）；`GET https://drugcrossref.com/product/CZ-0026808.html` → **404**；符合 Lead 批准「旧 URL 将 404，本轮不做重定向」。 |

### 6.4 「发布后 6 项」本版状态

| # | 项 | 状态 |
|---:|---|---|
| 1 | 线上 smoke | ✅ `verify_live` 61/0/0（§6.1） |
| 2 | 线上抽查 | ✅ 7 语言根、about/coverage、新增产品页、旧哈希资产、404 取舍（§6.2–6.3） |
| 3 | 404 / 根文件 / SEO | ✅ verify：sitemap 5 片 232,815、robots、404 回站内；随机旧页 404 符合批准取舍 |
| 4 | 回填发布记录 | ⏳ release 已落本报告、ledger 已记；队列「已完成」/交接/源码 commit 由 Lead 收尾（本轮按要求不 commit/tag/Release） |
| 5 | 监控 24h | ⏳ 待发布后观察 GoatCounter / `search0-*`（不在本轮） |
| 6 | 回滚预案 | ✅ 已留：`.tmp/release-data3/dist-v1214-backup`（v1.2.14 完整 362,128 文件/3,713,566,954 B）、`manifest-A.tsv`、tag `v1.2.14`=`28c06c0236b`。回滚需人拍板，先 `-DryRun`，仅走 `sync_r2.ps1`；不手工改 R2、不用 gh-pages |

## 7. 本次 PUT / 当月累计 / 占免费额度（固定句）

> **本次 PUT** = 主 sync **158,252** + assets **19** + lang-root **7** = **158,278**。**当月累计**（2026-12，报告口径）= 163,619 + 158,278 = **321,897 / 1,000,000 = 32.19%**（32.2%）。台账仅记主 sync：12 月 321,833（32.18%），全历史 20 行，2026-12 三行 = 99 + 163,482 + 158,252。**未进入计费**；距 900k 停线余 578,103，距 1M 免费额余 678,103。

口径说明：脚本打印 projected = `163,581 + 158,252 + 24 = 321,857`（32.2%），它只读 ledger 主 sync 行、且 `$BudgetExtra=17+7=24` 写死；本报告实际口径为 `163,619 + 158,252 + 19 + 7 = 321,897`，差 **+40** = 前两版 assets 回传 38（未入 ledger）+ 本版实际 extras 26（19+7）− 脚本预算 extras 24。本报告按实际口径计。另：浏览器/边缘访问量（Class B）本报告未计，按惯例仅核 Class A。

## 8. 已知取舍、缺口与遗留

1. **2,124 个旧 URL 将 404（已获 Lead 批准例外，本轮不做重定向）**：`name/` 1,052、`combo/` 828、`product/` 203、`drug/` 25、`maker/` 16，完整清单 `.tmp/release-data3/removed-approved.txt`。原因均为 13 源数据刷新后数据事实变化（产品 ID 消失、市场/产品数低于建页阈值、成分组合/哈希变化、厂商/成分关联消失），不是构建不确定性或模板 bug（A/A′=0、build.py slug/worth_page 未改）。影响：这些旧 URL（如 `name/actrapid-ml.html`、`product/CZ-0026808.html`）上线后返回 404；站内新链接指向新页面（新增 6,823 文件含新 name/combo/product/drug 页）；旧页面若被外部收藏/搜索索引会 404。后续是否补 301/兼容 stub 由 Lead/后续版本决定。**例外仅限这 2,124 条，不接受任何额外删除**——实际 Deleted 逐条核对一致。
2. **lang-root 已知问题已修复**：runtime python 3.12.14 装 botocore 1.45.1；本版 sync 自动探测：`$env:PYTHON` 空 / PATH `python`=WindowsApps 别名（skip exit 9009）/ `py` Launcher 缺 botocore（skip）→ runtime python `botocore ok`；7 个合成键全部 PUT 200（+7 PUT，已计入预算），7 根内容从 v1.2.12 更新到 v1.2.15，且与各自 `/<lang>/index.html` sha256 相同。此后每版若 7 个落地页有变化会最多 +7 PUT（需继续计入报告口径）；彻底根治仍是 Cloudflare 加 Transform Rules（需人操作）。
3. **旧哈希保活与到期**：本版 `collect_legacy_assets.ps1` 已在 build 前把 `boot.a50ffb50ae.js`、`style.233f38c584.css` 加入 manifest（18 条 active）；实际 sync 仅删除 2,124 页，未删除任何旧哈希（17 个远端独有旧哈希保留，`boot.a50ffb50ae.js` 线上 200 验证）。硬编码两条 `style.885ce0a604.css` / `boot.510d5a90dd.js` expires 2026-12-20，到期后 sync 会忽略它们并在下一次发布删除——届时由人拍板；下一版 build 前仍须先跑 `collect_legacy_assets.ps1`（当前 dist 的两个现役哈希 `boot.fd71cf4d17.js`、`style.233f38c584.css` 下次需再 collect）。
4. **`data/idx/detail-*.json` 已重新生成（51 桶，cap=8 degraded）**：`build_detail_buckets.py` 输出 cap=8 degraded=True（raw 108.61 MB / gz 20.98 MB）；属派生数据，已纳入待提交变更（release 只生成，不改实现）。
5. **尚未做（按 Lead 指示留给后续）**：源码/报告/ledger/legacy_assets/data/idx 的 git **commit**（当前工作区改动由 Lead 审阅收尾）；`git tag v1.2.15` + push；`deploy/github_release.py --tag v1.2.15`；队列「已完成」/交接/早报；24h 监控。
6. **未改动**：`site/build.py`、`data/markets.json`、`CHANGELOG.md`、`deploy/*` 等实现/文案（均由上游完成，本工位未改）；R2 未手工操作；未使用 gh-pages / `publish.ps1`；未改 history。

## 9. 复现命令与证据文件

- 证据目录 `.tmp/release-data3/`：`manifest-A.tsv`（362,128）、`manifest-B.tsv`（366,826）、`ab.json` / `ab.log`、`removed-approved.txt`（2,124）、`determinism.json` / `determinism.log`、`build.log`、`build-det.log`、`ci-full.log`、`first-screen-gate.log`、`dryrun.log`、`sync.log`、`deleted-compare.log`、`remote-files.txt`（远端 362,151 对象清单）、`verify.json`、`post_checks.py`、`dist-v1214-backup/`（旧 dist 备份）。
- `.tmp/first-screen/after-data3.json`、`.tmp/first-screen/ci.json`；`data/legacy_assets.json`（18 条）；`data/r2_put_ledger.jsonl`（20 行，末行 v1.2.15）。
- 关键命令：`& $py deploy\dist_diff.py --write-manifest ...`；`& $py deploy\check_build_determinism.py site\dist .tmp\release-data3\det --json ...`；`& $py deploy\ci_checks.py --verbose`；`& $py deploy\first_screen_check.py --json .tmp\first-screen\after-data3.json --baseline .tmp\release-data3\before-first-screen.json --gate`；`powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -DryRun -ApproveLarge`；`powershell -NoProfile -ExecutionPolicy Bypass -File deploy\sync_r2.ps1 -ApproveLarge`；`& $py deploy\verify_live.py --base https://drugcrossref.com --expect-version v1.2.15 --compare-dist --json-out .tmp\release-data3\verify.json`。
- 一句话：**改了什么** = 13 源数据刷新后的 v1.2.15 全量重建并增量上线；**怎么验的** = A/A′ 0 差异 + 全量 CI 15/0/0 + 首屏 0 项未达 + A/B（2,124 页 removed 获 Lead 特批）+ DryRun 158,252=158,252 + 实际 PUT 158,278（当月 321,897=32.19%）+ verify 61/0/0 + 7 语言根手核 v1.2.15；**还剩什么** = Lead commit / tag v1.2.15 / GitHub Release、队列与交接回填、24h 监控、2,124 旧 URL 的 404 取舍与后续重定向决策。

## 10. 发布前 13 项本版核对（简表）

| # | 项 | 状态 |
|---:|---|---|
| 1 | 版本号唯一且正确 | ✅ CHANGELOG 第一节 v1.2.15 — 2026-12-17；页脚/about/whats-new 经 verify 同版 |
| 2 | 四套测试 | ✅ 全量 CI 15 PASS / 0 FAIL / 0 SKIP（含 etl/lib/mobile/trilingual 等） |
| 3 | 构建完成 | ✅ `== done ==`、exit 0、800.7s（旧 5 分钟口径过时，已记录） |
| 4 | dist 完整性 | ✅ 366,826 文件 / 0 字节 0 / 关键 7 文件全在 / `data/index.json` 不存在 |
| 5 | 索引 | ✅ core.json raw 68,642,976 B（11–80 MB）；线上 gzip 13.47 MB（2.5–16 MB） |
| 6 | 体积预算 | ✅ 旧 dist ≤900 MiB 口径作废（现 3,623.77 MiB，R2 免费 10 GiB）；首屏/核心索引在护栏内；较 v1.2.14 +86,228,499 B（+2.32%）属内容增长 |
| 7 | Lighthouse 移动 | N/A（纯数据刷新 + 文案，模板/CSS 未改；沿用上版基线，未重测——如实记） |
| 8 | CWV lab | N/A（同上） |
| 9 | WCAG 2.2 AA | N/A（同上；ui-surface 0 组同色、first-screen 字号/溢出全过） |
| 10 | 多语一致性 | ✅ i18n PASS（FAIL 0 / WARN 31 基线）；最新版 v1.2.15 译文齐；11 语 release notes 由 frontend 完成；verification 页含 11 语入口/语言根 |
| 11 | SEO / 链接 | ✅ sitemap 5 片 232,815 URL；robots/404/canonical/hreflang 经 verify；长尾稳定名/无版本号/9 语切换器门禁通过 |
| 12 | 隐私 / 署名 / 合规 | ✅ GoatCounter/隐私说明经 verify；三条底线未变（CHANGELOG 明示）；About 含 736,189 产品与来源日期 |
| 13 | 首屏可见性 | ✅ `first_screen_check.py --gate`：24 扫描 0 项未达、baseline 退化 0；CI first-screen 24 扫描 0 项未达 |

## 11. 收尾：tag + GitHub Release（task-12，2026-12-17 北京 05:2x）

- 前置：Lead 已审阅并 commit + push main `2a2a3133b92bd421b1c003b3214a9c0183ed04c4`（`v1.2.15: 13 源数据刷新（736,189 产品）+ 11 语文案同步 + 发布台账`）；`HEAD = origin/main = 2a2a3133b92`，`CHANGELOG` 第一节 `## v1.2.15 — 2026-12-17`，tag `v1.2.15` 此前不存在；工作区仅既有 `.dsh` 未提交项。
- **annotated tag**：`& .\tools\git\cmd\git.exe tag -a v1.2.15 -m "v1.2.15 — 13 源数据刷新（736,189 产品）+ 11 语文案同步"` → exit 0；tag 对象 `0b008305a6d50a35fab0948eb9cda028db0c0a7c`，指向 commit **`2a2a3133b92bd421b1c003b3214a9c0183ed04c4`**。
- **push tag**：`& .\tools\git\cmd\git.exe push origin v1.2.15` → exit 0，`[new tag] v1.2.15 -> v1.2.15`；`git ls-remote --tags origin v1.2.15` 返回 `0b008305a6d5… refs/tags/v1.2.15`，远端一致。
- **GitHub Release**：`& $py deploy\github_release.py --tag v1.2.15 --dry-run` exit 0（tag v1.2.15 / name v1.2.15 / site https://drugcrossref.com/ / body_len 633 / link_hosts {"drugcrossref.com": 1}）→ 真发 `& $py deploy\github_release.py --tag v1.2.15` exit 0：`created: https://github.com/fuarnos/drug-brand-crossref/releases/tag/v1.2.15`。API 回查：**Release ID `485483550`**，`tag_name=v1.2.15`、`name=v1.2.15`、`draft=false`、`prerelease=false`、`target_commitish=main`、`published_at=2026-12-16T21:27:31Z`（北京 2026-12-17 05:27:31），正文 633 字符 = CHANGELOG v1.2.15 该节。
- 本轮未 build / 未 sync / 未动 dist、R2 / 未改代码 / 未 commit。仅在本报告追加本节（此节尚未随 Lead 的 `2a2a3133b92` 提交，留待 Lead 下次 docs 提交或按需处理）。
