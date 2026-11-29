# I1 只读复算：`collision` 视图把 `release='none'` 当成一种释放方式

- 工位：**backend**（本任务只读，未写库、未改 `db/schema.sql`、未跑 `init_db.py`、未碰 `site/`）
- 日期：2026-11-30（北京）｜DB：`data/drugs.db`（731,078 产品 / 942,585 商品名，mtime 2026-11-28 08:37）
- 复算时 HEAD：`acb0b8a268a`（`git status` 仅 `.dsh/` 两处他人改动）
- 复算对象：工作区 `site/dist` 现状（构建产物 mtime 2026-11-28 12:41–12:48；`name/` 163,379 页）
- 注意：`site/build.py` 正被 **frontend 的 v1.2.12** 并发修改（审计时 25,628 行，比开工时多 59 行），下文行号是**本次复算时的快照**，引用时以行号旁的锚点文本为准
- 任务：队列 **I1 [P1]**，只出报告与方案；**改公开口径 / 删页面 / 写库均需人拍板，本段一律未执行**

---

## 1. 结论（先看这里）

1. **现行口径（视图）**：`collision` 分级 = `info 249,104 / severe 37,933 / warning 1,110`。
   队列里的 **925** 是 2026-11-15（v0.11.8 / T16）的数；此后 KR/NO/CZ/LV/MY 等市场入库，同一测量今天读 **1,110**。
2. **「已知释放码 ≥2（排除 `none`/空）」口径**：`info 250,104 / severe 37,933 / warning 110`。
   → **warning 1,110 → 110**（1,000 个降级为 info，**ok 侧 +1,000**），**severe 完全不变（37,933）**。
   历史对照：T16 报告当时实测「925 里只有 75 个真有 ≥2 种已知释放方式」，与今天 1,110 → 110 同构。
3. **页面级**（当前 dist 实测）：**928 个名字页带释放提示** = 820 页「释放方式未逐条记录」（1 种已知 + 其余未标注）+ 108 页「多种释放方式」。
   改后只剩 **108 页「多种释放方式」**；820 页的中性提示消失，其中 **585 页保页、235 页不再生成**（235 = 234 个纯 INN 名 + 1 个因构建期盐型合并降级的商品名）；**将删 235 页 / 1,657,214 B**（见 §3.5）。
   另有 45 个 key 的页面在现有构建里早已是 info（无提示；构建期 pure-inn/盐型合并降级），137 个 key 本来无页，这两类不受本改动影响。
4. **公开数字位置的关键纠正**：**README / About / coverage 三处都没有 `collision warning` 数字可改**——
   - About / 首页的 `@@SEVERE@@` = **37,933**（「同名不同药」severe 数），**不受本改动影响**；
   - coverage 页只出产品数 / 变体数 / 数据截止，**不含 collision 计数**；
   - README 只有定性描述（「缓释差异 → 警告」）；`README.md:42` 的「77,059 名字页」是 v0.10.1 旧数（现在 163,379），属另一笔陈旧数字债。
   真正要同步的是：**`db/check_data.py` 基线输出、`db/nightly_metrics.py` 报警阈值、`render_dashboard.py` / 手机看板数字、`site/build.py` 的注释与 `worth_page` 耦合、以及未来的 CHANGELOG / Release notes**；历史 CHANGELOG 与 `data/release_notes_i18n.json` **不改**。
5. **改动本身很小**（视图里两处判据），但**不是零副作用**：会删 235 个长尾名字页（−0.14%）、改写 820 页提示、改变 `data/idx/core.json` 里 1,000 条 `l` 字段与 235 条 `u` 字段、sitemap 少 234 条 URL。**建议单独立版（v1.2.13 或之后），不要并进正在跑的 v1.2.12。**

---

## 2. 复算方法（可复跑）

全部只读连接：

```python
import sqlite3
db = sqlite3.connect("file:data/drugs.db?mode=ro", uri=True)
```

### SQL-A 现行视图计数

```sql
SELECT level, COUNT(*) AS n FROM collision GROUP BY 1 ORDER BY n DESC;
```

实测：`info 249104 / warning 1110 / severe 37933`（`collision` 覆盖 **288,147** 个 key）。

### SQL-B 新口径计数（严格复刻视图其余判据，只换 release 判据）

```sql
WITH pp AS (SELECT product_id, COUNT(*) AS n_ing FROM product_component GROUP BY product_id),
k AS (
  SELECT pn.key_id,
         COUNT(DISTINCT v.substance_id) AS n_sub,
         COUNT(DISTINCT v.substance_id) FILTER (WHERE pn.name_type='trade') AS n_trade_sub,
         MAX(pp.n_ing) AS max_ing,
         COUNT(DISTINCT p.release) AS n_rel_all,
         COUNT(DISTINCT CASE WHEN p.release NOT IN ('none','') THEN p.release END) AS n_rel_known
  FROM product_name pn
  JOIN product p            ON p.product_id = pn.product_id
  JOIN product_component pc ON pc.product_id = p.product_id
  JOIN variant v            ON v.variant_id = pc.variant_id
  JOIN pp                   ON pp.product_id = p.product_id
  GROUP BY pn.key_id)
SELECT level_new, COUNT(*) AS n FROM (
  SELECT CASE
    WHEN n_sub > 1 AND (n_trade_sub = 0 OR max_ing >= 3)
      THEN CASE WHEN n_rel_known > 1 THEN 'warning' ELSE 'info' END
    WHEN n_sub > 1 THEN 'severe'
    WHEN n_rel_known > 1 THEN 'warning'
    ELSE 'info' END AS level_new
  FROM k) GROUP BY 1 ORDER BY n DESC;
```

实测：`info 250,104 / severe 37,933 / warning 110`。
（老口径用同一 CTE 把 `n_rel_known` 换成 `n_rel_all`，得到的 249,104 / 37,933 / 1,110 与 SQL-A **逐数一致**，说明复刻无偏差。）

### SQL-C 迁移矩阵（old → new）

```sql
WITH pp AS (SELECT product_id, COUNT(*) AS n_ing FROM product_component GROUP BY product_id),
k AS (
  SELECT pn.key_id,
         COUNT(DISTINCT v.substance_id) AS n_sub,
         COUNT(DISTINCT v.substance_id) FILTER (WHERE pn.name_type='trade') AS n_trade_sub,
         MAX(pp.n_ing) AS max_ing,
         COUNT(DISTINCT p.release) AS n_rel_all,
         COUNT(DISTINCT CASE WHEN p.release NOT IN ('none','') THEN p.release END) AS n_rel_known
  FROM product_name pn
  JOIN product p            ON p.product_id = pn.product_id
  JOIN product_component pc ON pc.product_id = p.product_id
  JOIN variant v            ON v.variant_id = pc.variant_id
  JOIN pp                   ON pp.product_id = p.product_id
  GROUP BY pn.key_id),
lv AS (
  SELECT key_id,
    CASE WHEN n_sub > 1 AND (n_trade_sub = 0 OR max_ing >= 3)
           THEN CASE WHEN n_rel_all > 1 THEN 'warning' ELSE 'info' END
         WHEN n_sub > 1 THEN 'severe'
         WHEN n_rel_all > 1 THEN 'warning' ELSE 'info' END AS old_level,
    CASE WHEN n_sub > 1 AND (n_trade_sub = 0 OR max_ing >= 3)
           THEN CASE WHEN n_rel_known > 1 THEN 'warning' ELSE 'info' END
         WHEN n_sub > 1 THEN 'severe'
         WHEN n_rel_known > 1 THEN 'warning' ELSE 'info' END AS new_level
  FROM k)
SELECT old_level, new_level, COUNT(*) AS n FROM lv GROUP BY 1,2 ORDER BY n DESC;
```

### SQL-D 按国家分布（key × 市场 对，可跨市场；只算名字页口径的 trade/inn 行）

```sql
WITH pp AS (SELECT product_id, COUNT(*) AS n_ing FROM product_component GROUP BY product_id),
k AS (
  SELECT pn.key_id,
         COUNT(DISTINCT v.substance_id) AS n_sub,
         COUNT(DISTINCT v.substance_id) FILTER (WHERE pn.name_type='trade') AS n_trade_sub,
         MAX(pp.n_ing) AS max_ing,
         COUNT(DISTINCT p.release) AS n_rel_all,
         COUNT(DISTINCT CASE WHEN p.release NOT IN ('none','') THEN p.release END) AS n_rel_known
  FROM product_name pn
  JOIN product p            ON p.product_id = pn.product_id
  JOIN product_component pc ON pc.product_id = p.product_id
  JOIN variant v            ON v.variant_id = pc.variant_id
  JOIN pp                   ON pp.product_id = p.product_id
  GROUP BY pn.key_id),
lv AS (
  SELECT key_id,
    CASE WHEN n_sub > 1 AND (n_trade_sub = 0 OR max_ing >= 3)
           THEN CASE WHEN n_rel_all > 1 THEN 'warning' ELSE 'info' END
         WHEN n_sub > 1 THEN 'severe'
         WHEN n_rel_all > 1 THEN 'warning' ELSE 'info' END AS old_level,
    CASE WHEN n_sub > 1 AND (n_trade_sub = 0 OR max_ing >= 3)
           THEN CASE WHEN n_rel_known > 1 THEN 'warning' ELSE 'info' END
         WHEN n_sub > 1 THEN 'severe'
         WHEN n_rel_known > 1 THEN 'warning' ELSE 'info' END AS new_level
  FROM k),
mk AS (SELECT DISTINCT pn.key_id, COALESCE(p.country, p.region) AS market
       FROM product_name pn JOIN product p ON p.product_id = pn.product_id
       WHERE pn.name_type IN ('trade','inn'))
SELECT market,
       SUM(CASE WHEN old_level='warning' THEN 1 ELSE 0 END) AS old_warning,
       SUM(CASE WHEN new_level='warning' THEN 1 ELSE 0 END) AS new_warning,
       SUM(CASE WHEN old_level='warning' AND new_level<>'warning' THEN 1 ELSE 0 END) AS demoted
FROM lv JOIN mk USING (key_id)
GROUP BY 1 ORDER BY old_warning DESC;
```

### 页面级复算

`site/dist/name/<key_file(key)>.html` 逐 key 读取，检测两种提示的 i18n 键：
`name.rel_multi_title`（已知 ≥2 → 多种释放方式）/ `name.rel_unknown_title`（1 种已知 + 其余未标注）。
`key_file()` 复刻 `site/build.py:key_file`（把空白/路径非法字符换成 `-`，超 80 字符取前 60 + md5 前 8）。
临时脚本（gitignore，未入库）：`.tmp/i1_audit.py`、`.tmp/i1_pages.py`、`.tmp/i1_impact2.py`、`.tmp/i1_final.py`、`.tmp/i1_perf.py`。

---

## 3. 数字

### 3.1 分级计数（key 级，`collision` 视图口径）

| 口径 | info | severe | warning | 合计 |
|---|---:|---:|---:|---:|
| 现行（`COUNT(DISTINCT p.release)>1`） | 249,104 | 37,933 | **1,110** | 288,147 |
| 新（已知释放码 ≥2，排除 `none`/空） | **250,104** | 37,933 | **110** | 288,147 |
| 变化 | **+1,000** | 0 | **−1,000** | 0 |

### 3.2 迁移矩阵

| old → new | 数量 |
|---|---:|
| info → info | 249,104 |
| severe → severe | 37,933 |
| **warning → info** | **1,000** |
| warning → warning | 110 |

按视图分支拆：

| 分支 | warning→info | warning→warning |
|---|---:|---:|
| 单成分（`n_sub=1`） | 925 | 103 |
| 多成分（复方/无商品名分支） | 75 | 7 |

### 3.3 release 取值现状（`product.release`）

| 值 | 行数 | 占比 |
|---|---:|---:|
| `none`（未记录） | 691,325 | 94.56% |
| `ER` | 25,303 | 3.46% |
| `DR` | 13,247 | 1.81% |
| `MR` | 1,203 | 0.16% |
| `IR` / `SR` / `GITS` | 0 | schema 允许但库内未使用 |

> 语义提醒：`IR`（速释）当前一律记为 `none`（未记录）——所以「已知码 ≥2」是**保守口径**：只会少报 warning，不会把「未记录」说成「不同」。这正是 H1/I1 要的方向。

### 3.4 现行 1,110 个 warning 的构成

| (distinct release 全量, 已知码数) | key 数 | 含义 |
|---|---:|---|
| 2, 1 | 1,000 | **1 种已知 + `none`**（本改动降级的主体） |
| 3, 2 | 73 | 2 种已知 + `none` |
| 2, 2 | 30 | 恰好 2 种已知 |
| 4, 3 | 7 | 3 种已知 + `none` |

新口径保留下来的 110 个 key 的释放码组合：
`('ER','MR','none') 37 · ('DR','ER','none') 33 · ('ER','MR') 22 · ('DR','ER','MR','none') 7 · ('DR','MR') 4 · ('DR','ER') 4 · ('DR','MR','none') 3`。
其中 72 个 key 有 trade 名、63 个有 inn 名、25 个两者都有。

### 3.5 页面级（当前 `site/dist` 实测）

**A. 现行 1,110 个 warning key 的页面分类**

| 页面现状 | key 数 |
|---|---:|
| 有「多种释放方式」提示（`name.rel_multi_title`） | 108 |
| 有「释放方式未逐条记录」提示（`name.rel_unknown_title`） | 820 |
| 无提示（页面已是 info；构建期 pure-inn/盐型合并降级） | 45 |
| 无名字页（AU-only 131 / 其它 6：纯 INN、盐型合并、未进索引） | 137 |
| 合计 | 1,110 |

**B. 新口径 110 个 warning key 的页面分类**

| 页面现状 | key 数 |
|---|---:|
| 有「多种释放方式」提示 | 108 |
| 无名字页（`nmn`、`pancreatic extract`，均 AU-only，按现有排除规则不建页） | 2 |
| 合计 | 110 |

> 历史上 T16 报告的数：**925 key / 770 页（697 未逐条 + 73 多种）/ 真多种 75 key**。今天同构放大到 **1,110 / 928（820+108）/ 110**，增量来自新市场（NO/CZ/LV/MY/SG 等）带来 ER/DR 产品。

**C. 降级对页面的实际影响**（只看当前 820 个「未逐条记录」提示页；另 45 个 info 页与 137 个无页 key 不受影响）

| 结果 | 页数 | 说明 |
|---|---:|---|
| 保页、提示消失 | **585** | trade 名且 `single_ok`，页面仍在，只是不再挂 release 提示 |
| **失去页面** | **235** | 234 个纯 INN 名（如 `acamprosate`、`acido risedronico`）+ 1 个商品名（`tramadol lannacher`，盐型合并降级后不再够格）；合计 **1,657,214 B**（均 7,052 B）；其中 **234 页在 sitemap**，1 页 single-product noindex |

> 235 页的根因是 `site/build.py:17271-17272`（`worth_page = ... and ((a["trade"] and single_ok) or level == "warning")`）——纯 INN 名字页**只因为 level=warning 才存在**。视图降级后它们自然消失；这不是 bug，但属于可见的页面集合变化（sitemap −234 URL，name 目录 163,379 → 163,144，−0.14%）。

### 3.6 按国家分布（key × 市场对，可跨市场）

| 市场 | 现行 warning | 新口径 warning | 降级 |
|---|---:|---:|---:|
| AU | 373 | 38 | 335 |
| ES | 370 | 62 | 308 |
| NO | 314 | 50 | 264 |
| US | 301 | 26 | 275 |
| CA | 267 | 35 | 232 |
| GB | 179 | 29 | 150 |
| MX | 151 | 21 | 130 |
| HK | 102 | 8 | 94 |
| CZ | 91 | 10 | 81 |
| SG | 63 | 7 | 56 |
| MY | 61 | 6 | 55 |
| LV | 59 | 5 | 54 |
| TW | 52 | 6 | 46 |
| EU | 44 | 0 | 44 |
| CN | 39 | 2 | 37 |
| KR | 6 | 0 | 6 |
| JP / FR | 0 | 0 | 0 |

（1,110 个 key 摊成 2,472 个 key×市场对；新口径 110 个 key 摊成 305 个 key×市场对。）

### 3.7 性能

| 项 | 现行 | 新口径 |
|---|---:|---:|
| 视图全量扫描（`SELECT key_id, level FROM collision`） | 4.22 s | 4.35 s（+0.13 s，+3%） |
| 单 key 查询（`WHERE key_id=?`，3 次均值） | ≈0.31 s/次 | ≈0.31 s/次（无变化） |

`site/build.py` 每构建只读一次视图（`site/build.py:17100`），+0.13 s 可忽略；单 key 查询走 GROUP BY 键下推，无退化。

---

## 4. 公开数字 / 口径出现位置（文件 + 行号或键名）

### 4.1 视图与数据层（要改的源头）

| 位置 | 内容 | 处置 |
|---|---|---|
| `db/schema.sql:362` | `THEN CASE WHEN COUNT(DISTINCT p.release) > 1 THEN 'warning'` | **要改** |
| `db/schema.sql:364` | `WHEN COUNT(DISTINCT p.release) > 1 THEN 'warning'` | **要改** |
| `db/schema.sql:341-343` | 视图头注释：`warning = 成分相同但释放机制不同（IR vs ER…）` | 改注释，写明「≥2 个明确记录的释放码；`none` 是未记录，不算」 |
| `db/schema.sql:350-351` | `DROP VIEW IF EXISTS collision; CREATE VIEW IF NOT EXISTS collision` | 不变（幂等升级靠它） |
| `db/check_data.py:33-34` | 基线打印 `collisions(severe)` / `collisions(warning)` | 代码不改；**输出基线 1,110 → 110** |
| `db/init_db.py:311` | `db.executescript(schema_text)`（每次跑都会重建视图） | 不改；这就是升级路径 |
| `db/nightly_metrics.py:59-60` | `collisions.warning` `change_pct 5.0` 报警阈值 | **必须同批处理**：−90% 会触发误报（改阈值或加一次性 baseline 说明） |
| `db/nightly_metrics.py:149-152` | 每日读 `collision` 三档计数 | 不改，数字随视图变 |

### 4.2 站点源码（`site/build.py`，属 frontend 写作用域，backend 不改）

| 位置（审计时快照） | 内容 | 影响 |
|---|---|---|
| `site/build.py:17100`（`coll = {r[0]: r[1] for r in db.execute("SELECT key_id, level FROM collision")}`） | 反查结果行 / 名字页级别的唯一入口 | 值会变 |
| `site/build.py:17271-17272`（`worth_page = ... and ((a["trade"] and single_ok) or level == "warning")`） | **页面集合耦合点** | 235 个纯 INN 名字页因它消失（§3.5） |
| `site/build.py:18831-18848`（`_release_variant_notice` docstring：「level='warning' 只说明 release 出现过 >1 个不同值」） | 改后语义变化，注释要改 |
| `site/build.py:18988-18996`（`banner = {...}.get(level)`；`:18994` 注释「现查 925 个 warning 页里 850 个…」） | 提示只在 level=warning 时渲染；820 页提示消失的直接原因；注释里的 925/850 是 T16 旧数 |
| `site/build.py:25391-25392`（`"severe": db.execute("SELECT COUNT(*) FROM collision WHERE level='severe'")`）、`:3829`（`"SEVERE"` 占位符） | About 的「同名不同药」数字 | **不受影响**（37,933 不变） |
| `site/build.py:3302/3486/3621/3885/4583/5282/5977/6680/7426` | 11 语 `about.stats` 文案，只有 `@@SEVERE@@` / `@@CONFUSABLE@@` 等 | **无 warning 数字，无需改** |
| `site/build.py:3807-3840`（`_i18n_placeholders()`） | 全部占位符 | 确认无 collision-warning 占位符 |
| coverage 页 | 只用 `coverage` 视图 + `source_cover`，**无 collision 计数** | 无需改 |

### 4.3 检索层 / CLI / 看板（读 level，无写死数字）

| 位置 | 用法 | 影响 |
|---|---|---|
| `lib/search.py:990`、`:1025` | 批量取 `level`，塞进结果行 `collision` 字段 | 值变；前端徽标另有 `nRel>1` 门槛（`site/build.py:12313` / `:12566`），不会出现假徽标 |
| `lib/search.py:1250-1251` | 名字页 `SELECT level FROM collision WHERE key_id=?` | 值变 |
| `lib/search.py:1360-1367` | `stats()` 只统计 severe | 不受影响 |
| `cli.py:57` | level → 徽标文案映射（info/severe/warning） | 无数字 |
| `render_dashboard.py:80-81` | 进度看板 `collision.<level>` 计数（喂手机看板） | 数字变（warning → 110） |
| `mobile/page.py:301-305` | 手机看板「严重/警告/提示」三格 | 数字变（警告 → 110） |

### 4.4 测试

| 位置 | 现状 | 需要做什么 |
|---|---|---|
| `lib/test_search.py:262-269` | 只测 `severe` 与 `info`（夹具 `release` 全是 `none`） | **新增 2 条回归**：同成分 `ER+DR → warning`；`ER+none → info` |
| `lib/test_search.py:35-88` | 夹具产品 / `build_fixture()` 从 `db/schema.sql` 建库 | 视图改后夹具自动跟随，无需改构建方式 |
| `etl/` 的 unittest 套件 | 不涉 collision | 无需改 |
| `tests/trilingual/run_tests.py` | 只读真库做三语一致性，不读 collision | 无需改 |
| `deploy/ci_checks.py` | `check_data` 只看 exit code；sitemap 下限 25,000 URL | 无需改（−234 URL 远高于下限） |

### 4.5 文档 / 历史（**不改**，只登记）

| 位置 | 内容 | 处置 |
|---|---|---|
| `README.md:38` | 「同名碰撞自动推导（不同成分 → 严重，缓释差异 → 警告）」 | 定性描述仍成立；若改口径可补一句「≥2 个明确记录的释放码」 |
| `README.md:42` | 「77,059 名字页（v0.10.1）」 | **陈旧数字**（现 163,379；改后 163,144），不属 I1 但改公开口径时建议一并按现查重写 |
| `README.md:6`、`:201` | 633,722 产品 / 833,089 商品名 | 整体已滞后（现 731,078 / 942,585），同上 |
| `CHANGELOG.md:316`（v0.11.0） | `collision` 905 → 925 | **历史，不改** |
| `CHANGELOG.md:253-255`（v0.11.8） | 925 页 / 850 页 / 75 页 / `severe 25,088、warning 925` | **历史，不改** |
| `CHANGELOG.md:248`、`:323`、`:834` | 925/837→905 等历史数字 | **历史，不改** |
| `data/release_notes_i18n.json:951-974` | v0.11.8 release notes（925/850/75，11 语） | **历史，不改** |
| `data/release_notes_i18n.json:1218-1239` | v0.11.0 release notes（905→925） | **历史，不改** |
| `data/release_notes_i18n.json:1248-1267` | 剂型归一（837→905） | **历史，不改** |
| `docs/谷段需求队列.md:378` | I1 原文（925/850，验收写「README/About/coverage 三处数字逐字一致」） | 验收表述需改写（三处无此数字）；改口径后更新状态 |
| `docs/需求.md:172` | I1 索引行（`db/schema.sql:362/:364`） | docs 作用域，非本工位 |
| `docs/方案与数据模型.md:331` | 「warning=释放机制不同」 | docs 作用域，改口径后补「≥2 个明确记录」 |
| `docs/现状.md:15`、`AGENTS.md:12`、`CONTRIBUTING.md:10` | 「按成分数 / 释放机制分级」定性描述 | 仍成立，可不改 |
| `reports/2026-11-29-queue-audit.md:58`、`reports/2026-11-15-*.md` | 历史审计与 T16 报告 | **历史，不改** |

---

## 5. 改动清单（建议方案，本段未执行）

### 5.1 视图 SQL 改法（`db/schema.sql`，2 处 + 注释）

```sql
-- 碰撞视图：由数据自动推导
-- severe  = 同一个名字下出现不同活性成分（泰诺这类）
-- warning = 成分相同，且**至少 2 个明确记录的释放码**（IR vs ER，真的不能互换）
--           release='none'/'' 是「来源未记录」，不是一种释放方式（I1 / T16 根因）；
--           只有 1 种已知码 + 其余未记录 → info（未记录 ≠ 不同）
-- info    = 只是剂型/规格/包装不同（正常情况，卡片上已显示剂型）
...
        WHEN COUNT(DISTINCT v.substance_id) > 1
             AND (COUNT(DISTINCT v.substance_id) FILTER (
                      WHERE pn.name_type = 'trade'
                  ) = 0
                  OR MAX(per_product.n_ing) >= 3)
            THEN CASE WHEN COUNT(DISTINCT CASE WHEN p.release NOT IN ('none', '')
                                              THEN p.release END) > 1
                      THEN 'warning' ELSE 'info' END
        WHEN COUNT(DISTINCT v.substance_id) > 1 THEN 'severe'
        WHEN COUNT(DISTINCT CASE WHEN p.release NOT IN ('none', '')
                                 THEN p.release END) > 1 THEN 'warning'
        ELSE 'info'
    END                             AS level
```

**可选（推荐一并做）**：在视图里多暴露两列，给前端解耦页面集合与提示用，也便于以后审计：

```sql
    COUNT(DISTINCT p.release) AS n_releases_all,
    COUNT(DISTINCT CASE WHEN p.release NOT IN ('none', '') THEN p.release END)
        AS n_releases_known,
```

- 兼容性：现有消费方（`site/build.py:17100`、`lib/search.py:990/1251`、`render_dashboard.py:81`、`db/check_data.py:33-34`、`db/nightly_metrics.py:150`）**全部显式选列**（`key_id, level` / `COUNT(*)`），加列不破坏任何一处；仓库里没有 `SELECT * FROM collision`。
- `NOT IN ('none','')` 与 `site/build.py:19688` 的 `RELEASE_UNKNOWN = {'none',''}` 保持同一语义；`product.release` 是 `NOT NULL` + CHECK 枚举（`db/schema.sql:116-117`），无 NULL 风险；未来若新增 sentinel 值，需同步这两处。

### 5.2 老库幂等升级路径

- **视图不落数据**：`db/init_db.py:311` 每次都 `executescript(db/schema.sql)`，而 schema 里是 `DROP VIEW IF EXISTS collision; CREATE VIEW IF NOT EXISTS collision ...` → 改完 schema.sql 后**跑一次 `init_db.py` 即完成升级**；再跑一次无变化（幂等）。
- 不需要 `ALTER TABLE`、不需要重建 `product`、不触碰任何行；`init_db` 自带的 `verify_migration` 只在 product 重建时跑，但 `snapshot()` 会枚举 view 并做 `SELECT 1 FROM <view>` 可查校验。
- 建议步骤（**写库窗口，需 Lead 放行；本段未做**）：
  1. 复制 `data/drugs.db` → `data/backups/drugs-20261130-pre-i1.db`（`init_db.py` 单独跑**不会**自动备份，只有 `run_all.py` 会；本次不动 ingest）；
  2. 改 `db/schema.sql`；
  3. 先在副本演练：把库复制成 `.tmp/drugs-i1.db`，再 `& $py db/init_db.py --db .tmp/drugs-i1.db` → 跑 SQL-A/B 对拍（250,104 / 37,933 / 110）；
  4. 正式库：`& $py db/init_db.py`；
  5. 校验：`SELECT level, COUNT(*) FROM collision GROUP BY 1`（250,104 / 110 / 37,933）、`PRAGMA quick_check`（ok）、`PRAGMA foreign_key_check`（0）、`& $py db/check_data.py`（exit 0、`collisions(warning) 110`）；
  6. 回滚：恢复 1 的备份即可（无数据变更，风险极低）。

### 5.3 需要同步的数字 / 测试 / 文案

| 项 | 谁改 | 内容 |
|---|---|---|
| `db/check_data.py` | 无代码改动 | 输出基线 `collisions(warning) 1,110 → 110`；交接/报告里写新基线 |
| `db/nightly_metrics.py` | backend | `collisions.warning` 阈值 `change_pct 5.0` 会被 −90% 触发；同批把该条改成一次性「口径变更」处理（改阈值 / 加 baseline 重置说明），否则次日误报 |
| `lib/test_search.py` | backend | 新增 2 条回归：同 key `ER+DR` → warning；同 key `ER+none` → info（夹具现有产品全是 `none`，需加 2–3 个带 release 的产品） |
| `site/build.py` 注释 + `worth_page` | **frontend**（backend 不写 site/） | `:18831-18848` / `:18988-18996` 语义注释；若选「保页方案」改 `:17271-17272` |
| CHANGELOG 新节 | 版本负责人 | 用户可感知变化：warning 口径收敛、235 页名字页下线（或保留）、820 页提示取消 |
| `data/release_notes_i18n.json` 11 语 | frontend | 新版本 notes 需与 CHANGELOG 同义（历史版本不改） |
| README `:42` 名字页数 | frontend | 若同版更新公开数字，用现查 163,144（改后）/163,379（改前），不要照抄 77,059 |
| About / coverage | **无需改** | 两处均无 collision-warning 数字；`@@SEVERE@@` 不变 |

### 5.4 是否重建视图

**是**，但走 `db/init_db.py`（schema executescript）即可，**不需要**任何独立迁移脚本。`site/build.py` 只读开库，下次 build 自动生效；`site/dist` 不必手工处理。

---

## 6. 风险与两个可选方案

### 方案 A（最小改动，推荐先评估）：只改视图判据

- 结果：warning 1,110 → **110**；页面 928 → **108** 带提示；**235 页下线**；820 页提示消失。
- 风险：
  - **R1 长尾页面集合变化**：235 页不再生成 → 旧 URL 直接 404（站内无重定向机制），sitemap −234 URL；被搜索引擎收录过的地址会先报 404 再自然消失。AGENTS §6 增量契约里「长尾六类 0 差异 / 页面 removed = 0」会被打破，需要 Lead 明确放行（按「内容口径修正」而不是「内容扩容」记录）。
  - **R2 信息减少**：820 页的「释放方式未逐条记录」中性提示消失。若认为该提示仍有价值，需 frontend 把提示触发条件从 `level=='warning'` 解耦（数据侧可提供 `n_releases_known` / `n_releases_all` 列）。
  - **R3 监控误报**：`db/nightly_metrics.py:60` 必改。
  - **R4 下游旧脚本**：`reports/2026-11-15-t16-count.py` 等历史脚本仍按“warning = 有提示”统计，不改历史，但新报告/交接必须写清新基线。
  - **R5 保守性**：`IR` 未记录 → 新口径只会少报；不会新增假 warning（数学上 `known≥2 ⊂ all>1`，实测也没有 info→warning 的迁移）。
- 发布影响：`data/idx/core.json` 会变（1,000 条 `l`、235 条 `u`），长尾 `name/` 页 235 删 + 820 改 → A/B 差分 >500 文件不适用本版常规门槛，建议**单独立版**并在发布报告里写清「口径修正非回归」。

### 方案 B（零删页，需 frontend 配合）：视图加列 + 构建侧解耦

- 视图按 §5.1 改 `level`，同时输出 `n_releases_all` / `n_releases_known`；
- `site/build.py`：
  - `worth_page` 的 `level == "warning"` 改为「`n_releases_all > 1`」（与旧口径等价）→ **235 页全部保留**，sitemap 不变；
  - 名字页释放提示改为「`known ≥ 1 且（known ≥ 2 或存在未记录）` 就渲染」→ **820 页提示保持原样**（文案本来就是中性的，不构成「不同」结论）。
- 结果：**名字页 HTML 逐字节不变**（提示不依赖 level），只有 `core.json` 的 `l` 字段、About/看板/check_data 数字变化；release 差分最小。
- 代价：需要 frontend 改 `site/build.py`（2 处 + 注释），且视图加列；工期多半天到一天，但**不破坏长尾页面契约**。
- 若 Lead 认为「1 种已知 + 未记录」的提示本来就该保留（信息价值），方案 B 更合适；若认为这类名字页本就不该存在，方案 A 更彻底。

> 两条路都**不手工标注**、不改 `severe` 判据、不涉及成分/剂量/可替代判断，符合三条底线。

---

## 7. 对本段 v1.2.12 是否冲突

- **文件级无冲突**：v1.2.12（task-1 frontend）改 `site/build.py` 的 coverage 页文案 + `data/release_notes_i18n.json` + `CHANGELOG.md`；I1 改 `db/schema.sql` + `lib/test_search.py`（+ 交接/报告）。两者不重叠。`site/build.py` 的任何 I1 相关改动（注释 / `worth_page`）属 frontend 写作用域，**backend 不碰**，需单独派单。
- **时序冲突（重要）**：v1.2.12 正在走 build/发布窗口，**此时不要改 DB / 跑 init_db**——视图口径一变，`site/build.py` 产物、A/B 差分、`verify_live` 的 dist 对比会同时漂移，发布报告说不清。建议 **v1.2.12 上线后**再开 I1 写库窗口，版本号 v1.2.13（或随下一个小版）。
- **不建议并入 v1.2.12**：会把 235 删页 / 820 页改动混进「首屏 + KR 文案」版，A/B 与回滚都变复杂；task-1 的 planned ≤5,000 预算虽不冲突，但发布纪律要求「一次提交一个主题」。

---

## 8. 今日 `db/check_data.py` 只读基线

- 命令：`& $py db/check_data.py`（只读，无写库）
- **exit code：0**；耗时 15.3 s
- 关键计数：

| 指标 | 值 |
|---|---:|
| products | 731,078 |
| components | 922,345 |
| substances | 16,550 |
| variants | 18,163 |
| name_keys | 369,829 |
| names | 942,585 |
| collisions(severe) | 37,933 |
| **collisions(warning)** | **1,110** |
| nickname | 396 |
| drug_term | 1,017 |
| aliases(total / documented / community / user) | 1,413 / 474 / 938 / 1 |
| confusable_pairs | 22 |
| coverage 行数 | 18（17 国 + EU 区域层） |

---

## 9. 本段未做 / 待拍板

1. **未改任何公开口径**、未改 `db/schema.sql`、未跑 `db/init_db.py`、未写库（DB mtime 未变）；`site/`、`docs/` 未碰（本报告除外）。
2. 未跑 `lib` 测试（改动未实施；现有测试与本改动不冲突，§4.4 已列出要补的 2 条）。
3. 待 Lead 拍板：
   - 方案 **A（只改视图，接受 235 删页 / 820 提示消失）** 还是 **B（加列 + frontend 解耦，零删页）**；
   - 目标版本与时序（建议 v1.2.12 上线后再开写库窗口，单独立版）；
   - 是否同版顺带修正 README 的陈旧名字页数（77,059 → 现查）；
   - `db/nightly_metrics.py` 阈值调整方式。
4. 队列 I1 的验收表述建议改写为：「`collision` 按『已知释放码 ≥2』分级，`db/check_data.py` 基线 = 110，站点名字页提示数与视图口径一致（108 页多种释放方式），README/About/coverage 三处**确认无 warning 数字**（About 仅有 severe 37,933，不受影响）」。

---

## 附录：验证记录

| 检查 | 结果 |
|---|---|
| 只读连接 | 全程 `file:data/drugs.db?mode=ro`；DB mtime 复算前后未变 |
| 复刻视图老口径 | info 249,104 / severe 37,933 / warning 1,110 —— 与 `SELECT level, COUNT(*) FROM collision` 逐数一致 |
| 新口径 | info 250,104 / severe 37,933 / warning 110 |
| 迁移矩阵 | 无 info→warning、无 severe 迁移；仅 1,000 条 warning→info |
| 页面级 | 1,110 key → 108 multi / 820 unknown / 45 已 info / 137 无页；新口径 110 key → 108 multi / 2 无页 |
| 45 页已 info 抽检 | `12 hr relief cough dm`、`concerta extended release` 均命中构建期盐型合并降级（`merged_keys`，`load_index` 实测 `l=info`） |
| 2 个新口径 warning 仍无页 | `nmn`（AU-only trade）、`pancreatic extract`（AU-only 非 trade）——与现有 AU-only 排除规则一致，不新增页面 |
| 235 删页 | 234 纯 INN + 1 商品名；1,657,214 B；234 页在 sitemap（`sitemap-1.xml` 抽查 `name/acamprosate.html` 在列；另 1 页 single-product noindex） |
| 保页/删页精确复算 | 用 `site/build.py:load_index` 的真实条目字段（`n` / `t` / `c`）按新 level 重算 `worth_page`：**保页 585 / 删页 235**，与 SQL 近似复算一致 |
| 性能 | 视图全量 4.22 → 4.35 s；单 key 0.31 s 不变 |
| `db/check_data.py` | exit 0；`collisions(warning) 1110` |
| 站点公开页抽查 | `site/dist/about.html`、`index.html` 只有 `37,933`（severe）；`coverage.html` 无 collision 计数 |
