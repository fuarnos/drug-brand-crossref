# 首页 P0 改版实施报告（v1.2.16：RV15 / RV18 / RV20）

> 工位：frontend · 任务：task-13 · 日期：2026-12-17（北京）
> 状态：**已完成自验**（06:11 北京前）。未 build 生产 `site/dist`（mtime 仍 2026-12-16 12:05:13，未触碰）；只构建到 `SITE_OUT=.tmp/home-p0`；未碰 R2/DB；未 commit；未改 `LONGTAIL_LANGS`/boot.js/全局 `CSS` 字符串，未改 `data/markets.json`/tests。

## 1. 结论

- 按 task-10 方案完成 **RV15 首屏三件套 + RV18 目标国家放搜索框旁 + RV20 明显固定语言按钮**，连同示例 3 个 `data-q`、三步条前置、常见任务区一起落地。
- 校验全过：`py_compile` exit 0；`deploy/i18n_check.py` **FAIL 0 / WARN 36 / INFO 43**（exit 0；WARN 比上版 +5 为良性，见 §5）；`tests.test_longtail_langs` + `tests.test_markets_registry` **70 tests OK**；`SITE_OUT=.tmp/home-p0` 构建 exit 0（**741s，366,826 文件，3,800.0 MB**，`== done ==`）。
- `deploy/first_screen_check.py --dist .tmp/home-p0 --baseline .tmp/first-screen/after-data3.json`：**24 扫描 0 组不达标 / 0 项未达 / WARN 0 / unstable 0 / suspect 0**（报告模式；baseline 对比另列 20 项「退化」为口径/构成变化，非阈值未达，见 §4）。

## 2. 改动文件

| 文件 | 改动 |
|---|---|
| `site/build.py` | i18n 11 语：改 `hero.title`/`hero.cta`/`home.ph`（含 `V019_I18N` 的 `home.ph` 9 语覆盖值，见 §3）、新增 5 键×11 语；替换 `HOME_HERO_CSS`、`build_index_page()`；`page()` 首页 header 去掉 `_hero_nav_html`；`APP_JS` 清空查询 `setH1('', 'home.h1')` → `setH1('', 'hero.title')`。diff 409 行级变化（含 i18n 值改写） |
| `data/i18n_zh_hant.json` | `home.ph` →「輸入藥品商品名、通用名或包裝文字」（1 行） |
| `CHANGELOG.md` | 顶部新增 `## v1.2.16 — 2026-12-17`（4 条；v1.2.15 节未动） |
| `data/release_notes_i18n.json` | 新增 `v1.2.16` 11 语×4 条（zh/en/es/zh-Hant/fr/ko/ja/cs/lv/nb/ms），`machine_translated: true`；`_meta`：versions 103→**104**、items 403→**407**、generated_at `2026-12-17T05:30:38+08:00` |
| `reports/2026-12-17-homepage-p0-implementation.md` | 本报告 |

未改 `deploy/i18n_check.py`（无需白名单/字典注册改动：新键全部走现有 `UI_I18N` + `FR_I18N` + 6 张全键表，自动被门禁覆盖）。

## 3. 实现明细（对应 task-10 方案）

### RV15 首屏三件套
- H1 一句话（11 语新 `hero.title`）：en `Find the same medicine in another country` / zh `查同一种药在其他国家叫什么` / zh-Hant `查同一種藥在其他國家叫什麼` / es `Encuentra el mismo medicamento en otro país` 等；`hero.cta` 按钮：zh「开始查询」/ en「Start search」/ es「Iniciar búsqueda」等 11 语。
- 搜索框 placeholder 改用 `home.ph`（`data-ph="home.ph"`、`@@HERO_PH@@` 取 `home.ph`）：zh「输入药品商品名、通用名或包装文字」/ en「Enter a brand name, generic name, or text from the pack」/ es「Introduce el nombre comercial, el genérico o texto del envase」等 11 语；zh-Hant JSON 同步。可见 `.hero-label` 删除，保留 `<label class="sr-only" for="q">`。
- `.home-hero .hero` 去掉 `min-height:calc(100vh-72px)`/`100svh-112px` 撑满屏，改 `min-height:0`；header 移除 `_hero_nav_html`（不再占移动端第二行）；`.logo-zh` 在首页隐藏。
- 新 DOM 顺序：`header(Logo + 固定语言胶囊)` → `H1` → `搜索行(#q / #country / #qgo)` → 3 个示例 `button[data-q]`（`Tylenol Extra Strength` / `Paracetamol` / `Tylenol Extra Strength 960 mg/30 mL`，点击由现有 `app.js:14673` 填入并 `startSearch()`）→ `ol.flow3` → 结果槽（`#srcnote/#identity/#targetbar/#f2hint/#out/#report`，无查询时为空）→ `home-tasks`（常见任务 3 个入口）→ `#u1guide` → `.catquick` → `{recent}`（homeupd）→ `.home-bottom`（覆盖声明 `p.sub.home-coverage` + Coverage/How it works/Warnings/About links）→ `#ctrydetails`（仅 `#src`）→ `#loadhint`。
- `html.has-q` 时隐藏 `.tryrow/.flow3/.home-tasks/.catquick/.homeupd/.home-bottom` 与标题；结果紧跟搜索框；修复清空查询标题：`setH1('', 'hero.title')`（原 `home.h1`）。

### RV18 目标国家放搜索框旁
- 原 `<select id="country">` 从 `#ctrydetails` **原地搬进 `.searchbar`**（`.sb-field` 与 `#qgo` 之间），保留同一 `id="country"`、option 清单 `_market_options_html(coverage)`；新增 `.target-country` 样式，44px+ 触控高度（桌面 60px / 手机 52px）；`data-i18n-aria="home.target_label"` + `aria-label` 直出。
- `#ctrydetails` 只保留 `label[for=src]` + `select#src`（Source market）与 `id/class`；`app.js` 的 `getElementById('country')`、change 事件、`f19RememberCountry`（`dsh.country`）、`syncURL`/`popstate`、初始 `?country=` 全不变；`i18n.js` 按 `MORDER_JSON` 的语言化市场排序（24360–24373）保留，默认首项 All。
- CSS grid：桌面 `minmax(0,1fr) minmax(150px,200px) auto`；≤560 `minmax(0,1fr) auto` 且输入框占第一行、国家+按钮第二行，390×844 首屏三件全可见。

### RV20 明显固定语言按钮
- 复用 `_shell_right()` 现有 `<details class="langdd">` + `summary.langsum` + `a[data-lang]`（11 条，`i18n.js` 点击委托→`setLang`→`langTarget` 保留 `q/country/src/hash`、顶层落 `/xx/`）——HTML/JS 语言逻辑未改。
- `HOME_HERO_CSS`：`.home-hero .sn-right{position:fixed;top:8px;right:clamp(12px,3vw,40px);z-index:70}`；隐藏 `.llabel/.lsep`，折叠只显示「🌐 + 当前语言自称」（zh 简体中文）；胶囊 44px 高、accent 描边/白底/阴影；下拉面板 `right:0;left:auto;max-height:var(--float-max-h)`。
- `html.has-q` 时胶囊移至底角（桌面 `bottom:16px`；手机 `bottom:calc(64px + env(safe-area-inset-bottom))`）避免滚动时盖住 sticky `.searchwrap/#q`；`html.has-q` 同时隐藏落地区。
- 移动端 header 单行 56px，无 `h2nav` 第二行；固定胶囊 44px 触控。长尾页面不加载 `HOME_HERO_CSS`，`LONGTAIL_LANGS`/boot.js/`assets/style.css` 契约不动。

### 11 语 i18n（704 键×11）
- 改写：`hero.title`、`hero.cta`（`UI_I18N` 4 语 + `FR_I18N` + `KO/JA/CS/LV/NB/MS_I18N`）、`home.ph`（`I18N` en/es/zh + `FR_I18N` + `KO/JA/CS/LV/NB/MS` + `data/i18n_zh_hant.json`）。
- **坑与修复**：`V019_I18N` 也有 `home.ph`（旧值「The name on the pack」等）且在 `_merge_static_i18n` 之后注入会覆盖静态值——第一次构建后抽样发现 placeholder 仍是旧值；已把 `V019_I18N['home.ph']` 的 9 语（en/es/zh/zh-Hant/fr/ko/ja/cs/lv）一并改为新文案（NB/MS 在 `NB_I18N/MS_I18N` 已改），最终 11 个首页静态文件 placeholder 全部正确。
- 新增 5 键（UI_I18N 4 语 + FR_I18N + 6 全键表，共 88 个值）：`home.target_label`（目标国家/Target country/País de destino/…）、`home.tasks_title`（常见任务/Common tasks/…）、`home.task_us_cn`（美国的药在中国叫什么？/…）、`home.task_pack`（我只有包装上的文字/…）、`home.task_browse`（按药品类别浏览/…）。
- 复用键：`home.all`、`home.<cc>`、`u1.try`、`flow.s1–s3`、`cat.quick_title`、`home.recent*`、`home.coverage`、`nav.coverage`、`hero.howto`、`nav.warn`、`hero.about`、`report.*` 等。

## 4. 验证结果

### 4.1 静态/单测/门禁
| 检查 | 结果 |
|---|---|
| `py_compile site/build.py` | exit 0 |
| `deploy/i18n_check.py` | exit 0；**FAIL 0** / WARN 36 / INFO 43；有效字典 11 语各 **704 键**；`release notes: CHANGELOG 104 版 / json 104 版，最新 v1.2.16 译文齐；缺 0 版` |
| `unittest tests.test_longtail_langs tests.test_markets_registry` | **Ran 70 tests … OK**（exit 0） |
| `SITE_OUT=.tmp/home-p0` 构建 | **exit 0 / 741s / `== done ==`**；最终文件数 **366,826**、总大小 **3,800.0 MB**、0 空文件由构建自带校验；page 自报：drug 16,371 / name 165,907 / combo 9,564 / maker 15,197 / product static 145,692 / product data 736,189→512 桶 / core 68.6 MB / sitemap 232,815 URL（5 片）；生产 `site/dist` 未动（mtime 2026-12-16 12:05:13） |

> 构建迭代（诚实记录）：共 3 次临时构建——① 首次 643s 发现 `V019_I18N['home.ph']` 覆盖旧 placeholder → 修 9 语；② 重建后跑 first_screen 出现 1 项未达：home 390 `min_body_font 14px < 16`（来源 `.flow3 li` 的 mobile 14px）→ 微调 `.flow3` 移动端字号 16px，并把覆盖声明从 `.notice`（算 chrome）改为 `p.sub.home-coverage`；③ 最终构建 741s + 最终 first_screen 通过。最终源码与最终 `.tmp/home-p0` 一致。

### 4.2 首屏守卫 before → after（`after-data3.json` → `home-p0-after.json`）

**最终：24 扫描，fail_scans 0，fail_items 0，warn_items 0，unstable 0，suspect 0。** 首页 4 视口：

| 视口 | AFCR before→after | chrome before→after | items before→after | overlay before→after | `#q` top before→after | 判定 |
|---|---:|---:|---:|---:|---:|---|
| 390×844 | 0.918 → **0.929** | 0.206 → **0.135** | 0 → 0 | 0.068 → 0.085 | 0.280 → **0.154** | 0 fails（body_min 16 / aux 14 / hard 13 均 ≥ 门限） |
| 768×1024 | 1.002 → **1.000** | 0.070 → **0.064** | 0 → **6** | 0 → 0.008 | 0.298 → **0.198** | 0 fails |
| 1440×900 | 1.000 → **0.998** | 0.080 → **0.073** | 0 → 0 | 0 → 0.005 | 0.357 → **0.247** | 0 fails |
| 2560×1440 | 1.000 → **0.999** | 0.050 → **0.046** | 0 → **12** | 0 → 0.002 | 0.241 → **0.156** | 0 fails |

- 首页 entry 门限：AFCR ≥0.30、chrome ≤0.35、`#q` 完整可见且 top ≤0.40 —— 全部通过；无横向溢出；正文最小 16px、辅助 14px、硬底线 13px；overlay ≤0.20。
- 其余页型（results/drug/name/atc/coverage）全部 0 fails；results@390 首屏条目 7.5、AFCR 0.900、chrome 0.162、`#q` top 0.078。
- **baseline 对比的 20 项「退化」均为报告模式差异（非阈值未达）**：首页 `body_min` 从旧基线 54/36.9px→16px、`aux_min` 17→14px、`hard_min` 15/16→13px —— 旧首页首屏只有巨型 H1/搜索框，新首页首屏纳入正文/示例/步骤等合规字号（16/14/13，均高于全局底线）；overlay 0→0.002–0.009 来自固定语言胶囊；results@390 overlay 0.0675→0.0852（固定胶囊在底角，仍 <0.20）。`summary.ok=false` 仅因 report-mode 的 baseline 对比，`fail_items=0`。

### 4.3 静态抽样（11 个首页 HTML）
对 `.tmp/home-p0` 的 `index.html`、`es/zh/zh-hant/fr/ko/ja/cs/lv/nb/ms` 共 11 文件逐一核对，**11/11 ok**：
- H1 文本 == 新 `hero.title`（各语言）；`placeholder` == 新 `home.ph`（含 zh-Hant JSON 与 V019 修正）；`#qgo` 文字 == 新 `hero.cta`；无裸 `hero.*`/`home.*` 键名、无未替换 `@@…@@` 渲染文本。
- DOM 顺序 `#q` < `#country` < `#qgo`；`#ctrуdetails` 内不再含 `#country`、仍含 `#src`；每页 11 个 `data-lang` 语言链接。
- 深链/流程：`app.js` 仅 1 行改动（`setH1('', 'hero.title')`），`?q=&country=&src=` 解析/回填、`ctry change`、`syncURL`、`popstate`、`f19RememberCountry` 全保留；`i18n.js` 的 `langTarget/setLang/a[data-lang]` 未改（切语言保留 q/country/src/hash、顶层落 `/xx/`）；`?country=` 初始语言默认规则不变。first_screen 实测加载 `index.html?q=tylenol&lang=zh` 结果页正常出首屏 5 条以上（results@390 7.5 条）。

### 4.4 A/B 预期 / 长尾回归核对
- 仅改 `HOME_HERO_CSS`（首页 `head_js` 内联）与首页模板/i18n 字典值/1 行 APP_JS；**未改全局 `CSS` 字符串、`LONGTAIL_LANGS`、boot.js**。
- 只读取样对比 `site/dist`（v1.2.15 生产，未动）与 `.tmp/home-p0`：长尾六类目录文件数完全一致：`name 165,907` / `drug 16,371` / `combo 21,587` / `maker 15,197` / `atc 1,166` / `cat 16`；每类随机 15 个文件（共 90）sha256 **0 差异**。→ 预期长尾六类 HTML **0 差异**；变化集为顶层首页 4 份（root/zh/es/zh-hant）+ 其它顶层页（i18n 资源/`?v=BUILD_V` 变化）+ `assets/i18n*.js`/`app.js`/`boot` 等少量文件（正式 A/B 由 release 用全量 dist 跑）。

## 5. 风险 / 未做 / 备注

- `deploy/i18n_check.py` WARN 36（基线 31，+5）：新增 3 条为示例药名 `Tylenol Extra Strength`/`Paracetamol`/`Tylenol Extra Strength 960 mg/30 mL`（专有药名，保留原文），2 条为 `@@CAT_CHIPS@@`/`@@RECENT@@` 内部占位符（渲染前已替换，工具静态扫描误报）；FAIL 0，无功能影响。未为消除 WARN 改动 `deploy/i18n_check.py`。
- 首屏 baseline 对比的 20 项「退化」为旧基线构成差异（旧首页首屏只量到大号 H1，现纳入正文/辅助/固定胶囊小面积 overlay）；所有阈值门限达标（0 未达）。如发布前 require `summary.ok=true` 需重设基线而非改门限。
- 未跑浏览器交互自动化（点击语言切换/键盘 Tab 顺序/深链 URL 保留）——由静态代码契约 + first_screen 结果页实测覆盖；建议 release 发布前本地/线上抽一次 `?q=Tylenol&country=CN&src=US` 深链与语言切换保留 query。
- 未跑 `verify_live`（线上仍是 v1.2.15；R2 同步/tag/Release 由 release 负责）；未 commit；未动 `site/dist`、DB、`data/markets.json`、tests。
- `home.q_ph`、`home.h1`、`hero.try`/`hero.label` 旧键仍保留未删（避免改 11 语表与外部引用）；首页不再渲染旧 `hero-try`，清空查询标题改用 `hero.title`。
- 工作区里 `.tmp/data3_home_*.py`、`.tmp/home-p0/`、`.tmp/first-screen/home-p0-after.json`、`.tmp/home-p0-*.log` 为临时产物（`.tmp/` 已 gitignore）。
