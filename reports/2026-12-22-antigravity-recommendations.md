# Antigravity 项目优化与演进建议（2026-12-22）

> **性质**：只读分析与建议文档（基于 2026-12-22 北京时点现查仓库文档、`data/drugs.db` 只读库、`site/dist` 产物与构建/部署脚本；**未改代码、未写库、未构建、未发布**）。
> **前提与红线**：严格遵守 [AGENTS.md](../AGENTS.md) §1 三条底线（商品名非主键、碰撞自动推导、不给用药建议/不做替代推荐/不做剂量换算）、§6 R2 1M/月免费预算、§12 **首页 v1.2.14 冻结**，以及「不加 login、不付费买服务、不引入 npm 构建链」约束。
> **与在途队列的关系**：当前谷段（2026-12-22）已认领 `NEXT-1B + NEXT-2b`（v1.2.19）、`NEXT-6` 只读审计与 `NEXT-9` 只读矩阵（见 [docs/agent-sync.md](../docs/agent-sync.md)）。本文不重复 `NEXT-1..NEXT-9` 的既有描述，聚焦**从代码、数据与产物实测中暴露出来的高杠杆架构债、数据误差与增长阻塞项**。

---

## 0. 结论先行（Top 5 行动建议）

1. **立即拆分 `detail-other.json`（实测 32.4 MB）并推动目标国检索脱离 `core.json`（68.6 MB）**：韩文 106,980 键 + 日文假名 8,747 键全部挤在单一 `detail-other.json`，导致日韩药品点开详情即拉取 32.4 MB JSON；同时切换目标国家与空闲预取仍依赖整份 `core.json`（已达 80 MB 护栏的 85.8%）。
2. **修复 `collision` 视图 `I1`（实测 90.1% `warning` 为误报）**：现查 1,112 条 `warning` 碰撞中，**1,002 条（90.1%）**仅因 `release='none'`（未记载，占全库 94.6%）与另一种释放机制混在一起触发，真正多释放机制冲突仅 110 条。
3. **合并全站模板级改动窗口以保 R2 免费额度，并拆分 `site/build.py`（25,624 行）**：避免 `NEXT-1B`、`RV1`、`RV2`、`RV3` 各自触发 14.5 万–36.6 万页 HTML 重写；同时为 1.63 MB/页的 `whats-new.html` 做历史归档分页。
4. **修复 `deploy/analytics_report.py` 并优先解决 Google 收录技术摩擦（`RV2`–`RV5`）**：GoatCounter 统计已断档 40 天且仍残留旧 GitHub Pages 路径前缀；5 个未压缩 sitemap 单片最高 6.26 MB、首页 DOM 混排 11 语与链接不统一正直接阻碍 `site:drugcrossref.com` 收录。
5. **收口到期政务许可与精简需求上下文**：上海市医保局 20 工作日延期上限即将在 **2026-12-24** 到期；[docs/谷段需求队列.md](../docs/谷段需求队列.md) 已膨胀至 1,103 行（103 KB），应做已完成归档以减少每轮新会话 token 消耗。

---

## 1. 客户端性能与索引上限：真正的卡点与解耦方案

### 1.1 实测现象

- **`detail-other.json` 体积失控**：现查 `site/dist/data/idx/detail-other.json` 为 **32,397,317 B（约 32.4 MB）**，是第二大文件 `detail-a.json`（6,884,858 B）的 **4.7 倍**。
  - 按首字符分类统计：共 **116,140 个 key / 121,982 行**，其中 **HANGUL（韩文）106,980 条**、**KATAKANA（日文片假名）8,747 条**，合计占 99.6% 以上。
  - 根因：`site/build.py:24296-24308` 与 `etl/build_detail_buckets.py:103-118` 的 `_shard_bucket()` 只拆分了 `a–z`、`digit` 和 `cjk-<pinyin>`，未给韩文与假名分桶；虽然搜索索引 `shard-other-*.json` 已按 ~1.1 MB 切为 `shard-other-0..44.json`（45 片），但 `detail-other.json` 仍整桶下发。
- **`core.json` 逼近扩容护栏且未真正退出热路径**：
  - `site/dist/data/idx/core.json` 已达 **68,642,976 B（约 68.6 MB raw / 13.47 MB gzip）**，占 `AGENTS.md` §6 规定护栏（`11–80 MB raw / 2.5–16 MB gzip`）的 **85.8% / 84.2%**。
  - `site/build.py:14578-14610` 显示：虽然首搜先走 `shard-*.json`，但一旦用户切换**目标国家**（按 `substance_id` 查找当地对应商品名）或非 2G/3G/省流网络搜索后静置 9 秒，`ensureCoreInBackground()` 仍会下载并解码整份 `core.json`。

### 1.2 具体建议

1. **拆分 `detail-other`（短平快，独立于首页冻结）**：
   - 方案 A：在 `_shard_bucket()` 中为韩文按初声（19 个声母或 Unicode 区间 `detail-hangul-0..N`）、日文假名（`detail-kana`）单独分桶；
   - 方案 B：复用 `shard-other-*` 的 `first/last` 区间切分机制，把 `detail-other` 切为每片 `≤ 1.5 MB` 的子桶并在 `manifest.json` 登记边界。
   - **收益**：日韩药物点击「展开详情」的加载体积从 **32.4 MB** 降至 **1–2 MB**，不影响 `shard-*` 检索逻辑。
2. **用“按 `substance_id` 分桶的跨国映射切片”替代全量 `core.json` 兜底（升级 `T10`）**：
   - 目标国家视图真正需要的是 `substance_id → 各国关联条目` 的映射，而不是整个 37.4 万 `name_key` 的全表。
   - 建议生成按 `substance_id` 哈希/前缀分桶的轻量索引（例如 32 或 64 个桶，每桶约 50–150 KB），在切换目标国家或查看同成分品牌时按需拉取对应 1 个桶，并停掉后台自动预取 `core.json`。
   - **收益**：① 移动端跨国查询流量从 **13.47 MB gz** 降到 **百 KB 级**；② `core.json` 不再卡死瑞士（CH）、荷兰（NL）等新市场接入；③ 该分片结构可直接兼作 `NEXT-8` 只读 API 的静态后端数据源，做到“零服务器零费用”。

---

## 2. 数据准确性与台账一致性：低成本高信噪比修补

### 2.1 实测现象（只读库 `data/drugs.db` 现查）

| 检查项 | 现查结果 | 影响 | 代码 / 文件位置 |
|---|---|---|---|
| `collision` `warning` 假警报（`I1`） | 总 `warning` **1,112** 条：其中 `≥2` 显式释放方式仅 **110** 条，**1,002 条（90.1%）**为 `none` + 1 种释放方式 | 大量产品被误标“释放机制冲突”黄色警示，稀释真正危险的 IR/ER 差异 | `db/schema.sql:362,364` |
| `inn_en` 仍含中文成分 | **1,759** 条 `substance` 的 `name_lang IN ('zh','zh-Hant')` | 英/西/法/日/韩页面出现中文成分名，且与英文 INN 断开跨国关联 | `substance` 表（`task-5`） |
| 潜在重复 `inn_en` | **56 组** 仅空格/连字符差异的 `inn_en`（另含 `DATA-3a` CZ 3 组复现） | 同成分被拆成两张 `/drug/` 页，分散各国对照产品 | `substance` 表 |
| 无成分孤儿产品 | **76,020** 条（占 736,189 的 **10.3%**）无 `product_component` | 无法参与跨国同成分对应，只在名称层孤立存在 | `product` ⋈ `product_component` |
| 盐基折算字段覆盖 | 18,222 个 `variant` 中仅 **38** 条 `base_fraction != 1.0`（**0.21%**） | `D2` 盐基折算能力尚未实质覆盖，展示层需防误解 | `variant` 表（`G2`/`Q14`） |
| ATC 覆盖率 | **6,878 / 16,606（41.4%）** 有非空 ATC | 影响按 ATC 代码/分类检索的召回完整度 | `substance` 表 |
| 文档与注册表口径漂移 | `docs/许可清单.md` KR 仍写 `97,356`（库为 `97,968`）；`data/markets.json` TW/HK/NO 日期滞后 | 公开证据卡若误读旧元数据会产生口径矛盾 | `reports/2026-12-20-next1-evidence-audit.md` §2.1 |

### 2.2 具体建议

1. **优先修复 `I1`（`collision` 视图释放机制口径）**：
   - 将 `db/schema.sql:362,364` 的 `COUNT(DISTINCT p.release) > 1` 改为 `COUNT(DISTINCT CASE WHEN p.release != 'none' THEN p.release END) > 1`（并同步 `db/init_db.py` 迁移与 `lib/search.py`/构建视图口径核对）。
   - 这是纯规则修补，不改变「自动推导、不人工标注」红线，可消除 90.1% 的 `warning` 噪音。
2. **用 `search0-*` 真实零结果数据排 `task-5` 与 `76,020` 无成分补全优先级**：
   - 不要均匀铺开补 1,759 条中文 `inn_en` 或 76,020 条无成分产品，先按产品数 / 高频检索词排序，优先对齐前 200 个高频分子与常用复方。
3. **将“DB vs 注册表/文档一致性检查”接入 `deploy/ci_checks.py`**：
   - 在有 `data/drugs.db` 时自动核对 `markets.json`、`source_evidence.json` 与 DB `source`/`coverage` 的 `source_id` 集合、数量及日期一致性，直接报错阻断漂移进入下一版。

---

## 3. R2 发布预算护栏与前端工程可维护性

### 3.1 实测现象

- **R2 Class A PUT 预算敏感度**：2026-12 当月已累计 **322,283 PUT（32.23%）**，全站静态产物已达 **366,826 文件 / 3,624.25 MiB**（其中静态产品页 `145,692` 页、名字页 `165,907` 页）。常规只改顶层与脚本的发版（如 `v1.2.18`）仅需 **135 PUT**，但只要改到产品页或长尾页模板，单次发版即跳升至 **14.5 万–36.6 万 PUT**。
- **`site/build.py` 单体过度膨胀**：单文件已达 **25,624 行 / 1,762,339 B / 227 个顶层函数**，全量构建耗时 **697–801 秒（11–13 分钟）**。
- **静态产物局部臃肿**：
  - `site/dist/whats-new.html` 单文件达 **1,625,579 B（1.63 MB）**，11 种语言副本合计 **17.05 MB**，原因是将 `v0.1.0` 至 `v1.2.18` 共 **106 个版本**的变更记录全量渲染在同一个 HTML 页。
  - `site/dist/index.html` 达 **241,794 B**（内联样式 + 内联脚本 + 11 语 DOM 节点）。
  - `site/dist/assets/i18n.js` 全量包 **759,360 B** 与 11 份单语 `i18n.<lang>.js`（约 106–120 KB/份）并存；`app.js` 为 **223,340 B**、`style.css` 为 **119,079 B**（均为未压缩原始体积）。
  - `data/legacy_assets.json` 中两条 `rel2-b-hardcoded` 旧哈希资源（`style.885ce0a604.css`、`boot.510d5a90dd.js`）已于 **2026-12-20** 到期。

### 3.2 具体建议

1. **批量合并全站 HTML 模板改版（保护 1M PUT 免费红线）**：
   - 将未来涉及全量产品页/长尾页公共 `<head>`、导航/页脚壳层、CSS/JS 外链化（`RV1`）、去 11 语冗余 DOM（`RV2`）、站内 `/` 链接统一（`RV3`）以及 JSON-LD 结构化数据，尽量规划在 **1–2 个合并版本窗口**内一次性洗版上线；不要拆成 4 个版本反复重传 15 万–36 万个 HTML。
   - 对容易微调的说明文字（如来源范围说明、数据截止日、免责文案），优先放在 `data/source_evidence.json` / `sources.json` 等轻量共享 JSON 由 `boot.js` 挂载（不损害核心 SEO 字段的前提下），把后续改文案的成本压回几十 PUT。
   - 清理 `data/legacy_assets.json` 与 `deploy/sync_r2.ps1:15-21` 中已过期的两条 `rel2-b-hardcoded` 规则。
2. **模块化拆分 `site/build.py`（不引入 npm）**：
   - 保持 `python site/build.py` 为唯一入口，把静态 CSS/JS 原文移入 `site/static/`、11 语词典移入 `data/i18n/`，页面生成按页型拆分为纯 Python 模块（`site/pages/product.py`、`name.py`、`drug.py`、`top.py` 等）；同时将多核渲染（`ProcessPoolExecutor` 生成 30 万页纯文本 HTML）作为提速备选。
   - **收益**：大幅降低每个会话读取和编辑的 token 消耗，避免跨页面误改。
3. **归档 `/whats-new.html` 历史版本**：
   - `/whats-new.html` 只保留最近 10–15 个版本，历史版本拆至 `/whats-new-archive.html`，立减约 **15 MB** 重复 HTML 产物和同步体积。

---

## 4. 搜索收录与数据驱动闭环：先打通流量与真实反馈

### 4.1 实测现象

- **统计分析断档 40 天且脚本路径过期**：仓库内最新分析报告为 [reports/analytics-20261111.md](../reports/analytics-20261111.md)（2026-11-11，当时仅有 149 条记录），跨过了 R2 独立域名迁移及 KR/NO/MY/CZ/LV/JP 等重大版本；[deploy/analytics_report.py](../deploy/analytics_report.py#L42) 仍硬编码 `SITE_PATH_PREFIX = "/drug-brand-crossref"`。
- **Google 收录存在明确技术阻因（`RV14`）**：
  1. 5 个未压缩 `sitemap-*.xml` 单片高达 **3.60–6.26 MB**（`sitemap-2.xml` 为 6,260,705 B），已有抓取中断风险（`RV5`）；
  2. 页面 DOM 内混入 11 种语言的 `<span class="lang-block">` 隐藏文本（`RV2`），容易混淆搜索引擎对单页语言与摘要的判定；
  3. 站内导航首页链接写 `index.html` 而 `canonical` 指 `/`（`RV3`），语言切换使用 `?lang=` 参数而 `hreflang` 指向 `/zh/` 等子目录（`RV4`），制造了大量重复 URL 信号。

### 4.2 具体建议

1. **修正 `analytics_report.py` 并每周跑 `--search-weekly`**：
   - 适配 `https://drugcrossref.com/` 路径口径，重新启用零结果事件 `search0-*` 与高频词 `search-*` 周报。
   - **用真实 `search0-*` 词表驱动 `NEXT-3`（包装整行解析 & 拼写/OCR 容错）和 `nickname`/`drug_term` 扩充**，远比人工臆造测试集更能直接降低真实用户的查无结果率。
2. **在继续新增国家之前，把 `RV2` / `RV3` / `RV4` / `RV5` 列为高优**：
   - 将 sitemap 单片上限从 50,000 条（~6 MB）拆小至 **10,000 条以内并启用 `.xml.gz`**（~300 KB/片）；同步清理 11 语混合 DOM、对齐子目录切换与 `/` canonical，并在 Cloudflare 配置边缘缓存（解决全站 `cf-cache-status: DYNAMIC`）与 `/index.html` → `/` 301。
   - **判断**：现有 36.6 万页面如果能稳定被搜索引擎索引，带来的真实使用价值将远超继续堆第 19、第 20 个小市场。

---

## 5. 运营节点与仓库上下文瘦身

1. **政务许可窗口止损与链接层兜底**：
   - [docs/跟进提醒.md](../docs/跟进提醒.md#L20) 显示上海市医保局政府信息公开的 **20 个工作日延期上限即将在 `2026-12-24` 到期**，需由人打开申请邮箱/官网核实是否答复。
   - 对已经明确无批量再发布计划（如澳门 ISAF）或长期无回复的源（如 NL CBG-MEB、KR MFDS API），建议设定明确的“转入链接层（仅提供官方检索向导，不复制数据）”截止线，避免反复挂在跟进表里消耗后续会话检查成本。
2. **精简 `docs/谷段需求队列.md` 与历史脚本目录**：
   - `docs/谷段需求队列.md` 已达 **1,103 行 / 103,571 B**，`docs/需求.md` 停留在 2026-11-27 未同步；`etl/` 与 `db/` 下也积累了大量历史一次性修复脚本（如 `q2_`、`q3_`、`q6_`、`migrate_country_*` 等）。
   - 建议将已完成的历史条目迁入 `docs/archive/`（仅保留近期活跃池与待办），并在 `etl/`/`db/` 中归类历史迁移脚本，既不丢失可审计历史，又能显著降低每日自动谷段会话的阅读开销与误操作概率。

---

## 6. 复核命令与口径说明（本文数字来源）

本文全部现状数字均在 **2026-12-22（北京时间）** 通过只读方式核查自本地仓库与 `data/drugs.db`（`mode=ro`）：

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

# 1. I1 碰撞 warning 误报核查（1,112 = 110 真冲突 + 1,002 由 release='none' 引发）
& $py db/q.py "SELECT COUNT(*) AS warn_total, SUM(CASE WHEN explicit_rels >= 2 THEN 1 ELSE 0 END) AS true_multi_rel, SUM(CASE WHEN explicit_rels = 1 AND has_none = 1 THEN 1 ELSE 0 END) AS none_plus_one_rel FROM (SELECT pn.key_id, COUNT(DISTINCT CASE WHEN p.release != 'none' THEN p.release END) AS explicit_rels, MAX(CASE WHEN p.release = 'none' THEN 1 ELSE 0 END) AS has_none FROM product_name pn JOIN product p ON p.product_id = pn.product_id GROUP BY pn.key_id HAVING key_id IN (SELECT key_id FROM collision WHERE level='warning'))"

# 2. 成分、孤儿产品与盐基折算现状
& $py -c "import sqlite3; con = sqlite3.connect('file:data/drugs.db?mode=ro', uri=True); print('inn_en CJK:', con.execute(\"SELECT COUNT(*) FROM substance WHERE name_lang IN ('zh','zh-Hant')\").fetchone()[0]); print('no component:', con.execute('SELECT COUNT(*) FROM product p WHERE NOT EXISTS (SELECT 1 FROM product_component pc WHERE pc.product_id=p.product_id)').fetchone()[0]); print('base_fraction!=1:', con.execute('SELECT COUNT(*), SUM(CASE WHEN ABS(base_fraction-1.0)>1e-6 THEN 1 ELSE 0 END) FROM variant').fetchone())"

# 3. detail-other.json 字符分布抽样
& $py -c "import json, collections, unicodedata; d = json.load(open('site/dist/data/idx/detail-other.json', encoding='utf-8')); ks = list(d.get('k',{}).keys()); cats = collections.Counter(unicodedata.name(k[0], '?').split()[0] if k else 'EMPTY' for k in ks); print('keys:', len(ks), 'rows:', sum(len(v) for v in d.get('k',{}).values()), 'scripts:', cats.most_common(8))"
```

**未覆盖项（声明边界）**：本次只读建议未执行在线请求（未实测 `drugcrossref.com` 线上响应头或实时 GoatCounter API 数据）及全量 `deploy/ci_checks.py`；涉及 `R2` 账单与 Google Search Console 后台权限的核实需由人工配合完成。
