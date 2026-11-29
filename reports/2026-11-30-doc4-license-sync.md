# DOC-4 第一段：`docs/许可清单.md` 4 处口径漂移修正（data-scout，2026-11-30）

> **结论：4 处全部按 2026-11-30 现查数字改完，每处附可复跑 SQL；只改台账口径，未写库、未改任何许可结论、未新增/扩大再发布授权表述。** 另按现库顺带对齐 4 处同源错（NO 来源行名、§3 HIRA 行、§4 标题与脚注），逐条列在 §4，可单独回退。
> 改动文件：`docs/许可清单.md`（+22 / −13 行，`git diff` 可核）。DB 全程 `mode=ro`；未跑 `db/check_data.py`（不写库，无必要）。

## 1. 现查基线（2026-11-30，只读）

| 项 | 现查值 | SQL |
|---|---|---|
| `source` 表行数 | **48**（`COUNT(*)` = `COUNT(DISTINCT source_id)`） | `SELECT COUNT(*) FROM source;` |
| `product` 总数 | **731,078**（17 国 + EU 区域层 2,095） | `SELECT COUNT(*) FROM product;` |
| FR | **15,799**（`source_id='bdpm_fr'`） | 见 §2.2 |
| CZ | **68,581**（`sukl_dlp`） | 见 §2.2 |
| LV | **18,766**（`zva_lv_register`） | 见 §2.2 |
| NO | **8,985**（`dmp_fest`） | 见 §2.3 |
| KR | **97,356**（`hira_kr_medprice`） | 见 §2.4 |

命令（PowerShell，仓库根）：

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONIOENCODING = 'utf-8'   # q.py 输出含 © 等字符，GBK 控制台会 UnicodeEncodeError
& $py db/q.py "SELECT COUNT(*) FROM source"
& $py db/q.py "SELECT COUNT(*) FROM product"
```

## 2. 四处前后对照

### 2.1 §2 标题：`source` 表 38 行 → 48 行

- **前**：`## 2. 已接入 `source` 表的来源（27 行，2026-10-27 口径；现 `source` 表 **38 行**，TW/SG/HK 等新增行见 §2.9 与待补清单）`
- **后**：`## 2. 已接入 `source` 表的来源（**现查 `source` 表 48 行**，2026-11-30 现查；本清单首版登记 27 行 = 2026-10-27 口径，此后新增行分散在 §2.9–§2.16，尚未逐行回填到本节 27 行结构）`
- **SQL**：`SELECT COUNT(*) FROM source;` → **48**（开工卡记「48 行」与现查一致；旧文档的 38 已过期）
- 说明：只改计数与「新增行位置」描述，未改任何一条来源的许可结论。

### 2.2 §2.11 欧盟成员国：标题「均未接入」+ FR / CZ / LV 三行

- **前（标题）**：`### 2.11 欧盟成员国（2026-11-12 评估；均未接入）`
- **后（标题）**：`### 2.11 欧盟成员国（2026-11-12 评估；**FR / CZ / LV 已入库**：FR v0.11.4（2026-11-12）、CZ + LV v0.13.0（2026-11-16）；DK / EL 未接入）`

| 行 | 前（About 列） | 后（About 列） |
|---|---|---|
| `bdpm_fr` | `❌ 未接入（v0.11.3 计划，fr 语言随行）` | `✅ 已接入（v0.11.4，2026-11-12）：FR **15,799** 产品；fr 界面语言随行` |
| `sukl_dlp` | `❌ 未接入（v0.11.4 计划，cs 语言随行）` | `✅ 已接入（v0.13.0，2026-11-16）：CZ **68,581** 产品；cs 界面语言随行` |
| `zva_lv_register` | `❌ 未接入（v0.11.5 计划，lv 语言随行）` | `✅ 已接入（v0.13.0，2026-11-16）：LV **18,766** 注册号；lv 界面语言随行` |

- **SQL（条数）**：

  ```sql
  SELECT country, COUNT(*) FROM product WHERE country IN ('FR','CZ','LV') GROUP BY country;
  -- CZ 68581 / FR 15799 / LV 18766
  SELECT source_id, run_id, rows_kept, status FROM ingest_run
   WHERE source_id IN ('bdpm_fr','sukl_dlp','zva_lv_register') ORDER BY started_at;
  -- bdpm_fr-2026-11-11 / bdpm_fr-2026-11-12 15799 ok；sukl_dlp-2026-11-11 68581 ok；zva_lv_register-2026-11-11 18766 ok
  ```

- **版本依据**：`CHANGELOG.md` v0.11.4（2026-11-12）「法国市场上线」、v0.13.0（2026-11-16）「捷克、拉脱维亚上线」；`data/markets.json` 三行 `enabled=true`（FR 52 / CZ 130 / LV 140，语言含 fr / cs / lv）。
- **边界**：许可结论列（Licence Ouverte / SÚKL 条款 / CC0 1.0）、义务列、风险列**一字未改**。

### 2.3 §2.13 挪威：标题「未接入」→ 已入库 8,985

- **前（标题）**：`### 2.13 挪威（NO，2026-11-21 深化评估；未接入）`
- **后（标题）**：`### 2.13 挪威（NO，2026-11-21 深化评估；**已接入 v1.1.0（2026-11-22），NO 8,985**）`
- **前（About 列）**：`❌ 未接入（等排期）`
- **后（About 列）**：`✅ 已接（v1.1.0，2026-11-22：覆盖页 + About 署名 + NLOD 2.0 链接 + 数据截止 2026-11-10）`
- **同处顺带**：小节结论句「无阻塞项，等写库窗口」→「无阻塞项，已随 v1.1.0（2026-11-22）写库上线」；来源 ID `fest_no` → `dmp_fest`（旧记 `fest_no`）——`source` 表现查为 `dmp_fest`。
- **SQL**：

  ```sql
  SELECT COUNT(*) FROM product WHERE country='NO' AND source_id='dmp_fest';   -- 8985
  SELECT source_id, run_id, rows_kept, status FROM ingest_run WHERE source_id='dmp_fest';
  -- dmp_fest-2026-11-21 | 8985 | ok
  ```

- **版本依据**：`CHANGELOG.md` v1.1.0（2026-11-22）「挪威成为第 16 个国家市场…8,985 条产品」；状态分布 active 8,778 / discontinued 175 / withdrawn 32（现查）。
- **边界**：许可结论（NLOD 2.0 ✅ 可再发布）、义务、风险三列未改。

### 2.4 §3「韩国 MFDS」行：Route B 由「可立即入库」→「已入库」、Route A 表述不扩大

- **前（现状列）**：`**不入库**；**K2 链接层已随 v0.15.0 上线**（只做官方查询入口 + 署名）；**2026-11-22 起另有 §2.16 Route B（零账号、可立即入库）**`
- **后（现状列）**：`**MFDS `15095677`（Route A）仍不入库**（卡韩国实名账号；书面咨询信 `docs/许可请求-韩国KR-韩英双语.md` **仍未发送**，等 SMC 邮箱）；**K2 链接层已随 v0.15.0 上线**（只做官方查询入口 + 署名）；**Route B（HIRA 약가마스터，`data.go.kr` 副本，零账号）已于 2026-11-22 入库 97,356 产品、随 v1.2.0（2026-11-22）上线**（本清单 §2.16 `hira_kr_medprice`）`
- **前（接入前必须做列）**：`① … 单写库窗口；或 ② 取得 MFDS 书面再发布许可`
- **后**：`① … → 单写库窗口（Route A）；② 取得 MFDS 书面再发布许可（Route A 增强；**不阻塞、也不改变已上线的 Route B 口径**）`
- **SQL**：

  ```sql
  SELECT COUNT(*) FROM product WHERE country='KR' AND source_id='hira_kr_medprice';   -- 97356
  SELECT source_id, run_id, rows_kept, status FROM ingest_run WHERE source_id='hira_kr_medprice';
  -- hira_kr_medprice-2026-11-22 | 97356 | ok
  SELECT COUNT(*) FROM source WHERE source_id='kr_mfds_15095677';                     -- 0（Route A 仍无 source 行）
  ```

- **边界（重点）**：Route A 的许可文本「이용허락범위 제한 없음」仍是**评估结论、未落地**——本轮只把「已发生的事（Route B 入库）」写实，**没有**把 Route A 写成已获授权、也没有新增任何 MFDS 再发布授权表述；咨询信状态按 `docs/跟进提醒.md` 现口径（**仍未发送**）。
- 同处顺带：§3 HIRA 行「`data.go.kr` 副本为 Route B **候选**」→「`data.go.kr` 副本 = Route B，**已入库 97,356（v1.2.0）**」。

## 3. 今日跟进核对（2026-11-30，只读，**无到期节点**）

读 `docs/跟进提醒.md` 现查：

| 申请 | 下一节点 | 今日（2026-11-30）判定 |
|---|---|---|
| 上海市医保局 `SQMB2F30661120261029001` | **2026-12-24**（延期 20 工作日推算上限；11-26 已记「到期未确认」，需人开申请邮箱） | 未到期 → 不动作 |
| 荷兰 CBG-MEB 再发布许可 | **2026-12-09**（复审 `dct:license` 是否变化） | 未到期 → 不动作 |
| 韩国 MFDS 书面咨询信 | **无日期**（草稿就绪、等 SMC 邮箱登录态，仍未发送） | 不构成到期节点 → 不动作 |

**结论：今天没有到期/逾期节点；本轮不改台账状态、不催办、不发信、不设提醒。** 下一页到期是 **12-09（NL）**。

## 4. 顺带对齐的同源口径（均按现库，非用户/Lead 点名范围，可单独回退）

| # | 位置 | 前 | 后 | 依据 |
|---|---|---|---|---|
| A | §2.13 来源 ID | `fest_no` | `dmp_fest`（旧记 `fest_no`） | `SELECT source_id FROM source WHERE source_id LIKE '%fest%';` → `dmp_fest` |
| B | §3 HIRA 行 | `data.go.kr 副本为 Route B 候选` | `= Route B，已入库 97,356（v1.2.0）` | 同 §2.4 SQL |
| C | §4 标题 | `About 覆盖情况（与 source 表 27 行逐条对照）` | `（**2026-10-27 快照**：与当时 `source` 表 27 行逐条对照；现 `source` 表 **48 行**，新增行未逐条重审）` | `SELECT COUNT(*) FROM source;` → 48 |
| D | §4 脚注 | 「2026-11-20 新增的 MY / NO / CH 尚未接入 `source` 表…」 | 「MY（`my_npra_products`，2026-11-20）与 NO（`dmp_fest`，2026-11-21）**已写入 `source` 表**并已有 About 署名；仅 **CH（`swissmedic_ogd`）仍未接入**」 | `SELECT source_id FROM source WHERE source_id IN ('my_npra_products','dmp_fest','swissmedic_ogd');` → 前两条在、CH 不在；`SELECT COUNT(*) FROM product WHERE country='CH';` → 0 |

## 5. 本轮**未**改（说明与理由）

1. **§6「本月待办」历史勾销**：按队列 DOC-4 原文「§6 历史勾销由 Lead 收尾时决定」，本轮不动。其中「MY 写库窗口」「NO/CH 写库窗口」「KR Route B 写库窗口」三行事实上已完成（MY/NO/KR 已入库），但属历史勾销范畴，未擅自删改。
2. **§2.12 MY 标题「v0.18.0 已接入」**：`CHANGELOG.md` v0.18.0 标注「未单独上线，合并 v0.19.0」，标题版本号与实际发布版本不一致——**本轮发现但未改**（不在 DOC-4 四句内，版本号口径建议 Lead 收尾时一并处理）。
3. **§4 覆盖表逐条重审**：只加了「2026-10-27 快照 / 现 48 行未重审」的范围说明，没有重新逐条核对 About（那需要读 `site/build.py`，且该文件正由 frontend 工位在改，避免冲突）。

## 6. 怎么验（可复跑）

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
# 1) 现查数字
& $py db/q.py "SELECT COUNT(*) FROM source"
& $py db/q.py "SELECT country, COUNT(*) FROM product WHERE country IN ('FR','CZ','LV','NO','KR') GROUP BY country"
# 2) 旧串应全部消失（期望全 0）
& $py -c "import io;t=io.open('docs/许可清单.md',encoding='utf-8').read();print({k:t.count(k) for k in ['38 行','均未接入）','❌ 未接入（v0.11.3','❌ 未接入（v0.11.4','❌ 未接入（v0.11.5','未接入（等排期） |']})"
# 3) 改动面
& .\tools\git\cmd\git.exe diff --stat -- docs/许可清单.md
```

实测结果：旧串计数全 0（`未接入（等排期）` 仅剩 §2.14 CH 行，属正确表述）；`git diff --stat` = `1 file changed, 22 insertions(+), 13 deletions(-)`。

## 7. 一句话交接

4 处口径已与现库一致、许可结论未动；今日无到期节点；DB 只读、未写库、未发布。§6 历史勾销与 MY 版本号两处留给 Lead 收尾。
