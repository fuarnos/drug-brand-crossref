# 首页 P0 改版落地方案（RV15 / RV18 / RV20，只读设计）

> 工位：frontend · 任务：task-10 · 日期：2026-12-17（北京）
> 性质：**只读落地方案**。未改 `site/build.py`、未 build、未碰 `site/dist` / R2 / DB、未 commit；只写本文件。
> 依据：当前工作区 `site/build.py`（v1.2.15 文案同步后 25,306 行，行号为该版本现查）+ 只读 `site/dist/index.html` 抽样 + `.tmp/first-screen/after-data3.json`（2026-12-16T12:38 生成，gate 24 扫描 0 FAIL）基线。等 v1.2.15 提交后再按本方案实施。

## 0. 结论与工作量

- **现有结构支持，不需要重写搜索流程**：搜索/目标国家/语言切换都已由 `#q`、`#country`、`#qgo`、`a[data-lang]` 和 `app.js` / `i18n.js` 驱动；RV15/RV18/RV20 主要是 **DOM 顺序 + 首页专属 CSS（`HOME_HERO_CSS`）+ 11 语 i18n 值 + 少量 JS 一行修复**。
- **核心做法**：① 把 `#country` 原生 `<select>` 从 `#ctrydetails`（Advanced filters）**原地搬到 `.searchbar` 内**（不新建第二个 id），`#ctrydetails` 只保留 `#src`（Source market）；② 首页首屏只留 H1 一句话 + 搜索行 `[input#q][select#country][button#qgo]`，示例/三步/任务/类别/更新/覆盖说明依次下移；③ 语言控件继续用现有 `<details class="langdd">` + `a[data-lang]`（保留 `i18n.js` 的 `setLang`→`langTarget` 全部逻辑），只改 CSS 为**右上固定胶囊**，只显示「🌐 + 当前语言自称」（隐藏 `语言 ·` 前缀），移动端固定悬浮。
- **不改**长尾六类 HTML 契约（`LONGTAIL_LANGS` 9 语 / `boot.js` / `assets/style.css` 均不动）；新 CSS 全部写进只在首页注入的 `HOME_HERO_CSS`（`build_index_page()` 的 `head_js`，21108–21110 行），不改全局 `CSS` 字符串 → 长尾六类 **HTML 0 差异**（仅 `assets/i18n*.js` 因 11 语字典值变而变，A/B 另计）。
- 工作量估计：**3–4 小时**（HTML/CSS/JS 1.5–2h；11 语新增/改写键与审校 1h；SITE_OUT 构建 + first_screen 前后对比 + 三语/长尾回归报告 1h）。

---

## 1. 现有实现精确位置（函数 / 行号 / 变量 / 选择器）

### 1.1 首页壳与页头

| 位置 | 行号 | 现状要点 | P0 改什么 |
|---|---:|---|---|
| `page()` | 16038–16207 | 顶层页 `shell_top=nav_coverage`；`sw` 语言链接在此生成（16061–16067，`<a data-lang="{code}" href="?lang={code}">`，当前 `aria-current="true"`，`shell_top` 用 11 语 `LANGS`，长尾用 `LONGTAIL_LANGS` 9 语） | **不动生成逻辑**（RV20 继续复用 `a[data-lang]`）；首页 `home_hero` 分支见下 |
| `page()` home_hero 头 | 16139–16151 | `<body class="home-hero">` + `<header class="hdr-shell hdr-hero">`：`logo`（含硬编码中文副标题 `药品商品名跨国定位`）、`{_hero_nav_html(prefix)}`（3 条链接）、`{_shell_right(prefix, sw, lang, hero=True)}`；`<main id="main"><div class="wrap">` | 从 header 拿掉 `_hero_nav_html(prefix)`（下移到首页底部）；`_shell_right` 保留 |
| `page()` 页脚 | 16183–16186 | `home_hero` 时 `footnav = _shell_nav_html(...)`（分类/市场下拉进页脚）+ 额外 Coverage 链接；`foot_news` 版本号 16059 | 不动（天然在首屏下方） |
| `_hero_nav_html(prefix)` | 15614–15621 | 三条文字链接：`#u1guide` How it works、`coverage.html` Data sources、`about.html` About us，class `sn h2nav` | 不再放 header；可原样输出到首页底部 `.home-bottom` 里（换个外层 class 或覆盖样式，避免 `h2nav` 的 `margin-left:auto`） |
| `_shell_right(prefix, sw, lang, hero)` | 15624–15644 | 返回 `<span class="sn-right"><details class="langdd"><summary class="langsum" aria-haspopup ... aria-label="{语言：自称}"><span class="globe">🌐</span> <span class="llabel">{语言}</span><span class="lsep">·</span><span class="lname">{自称}</span><span class="caret">▾</span></summary><div class="sn-panel sn-panel-right"><div class="lang-menu">{sw}</div></div></details>{more}</span>`；`hero=True` 不带「⋯」菜单 | **HTML 可零改动**：固定定位与只显示「🌐 + 自称」由 `HOME_HERO_CSS` 覆盖 `.home-hero .sn-right` / 隐藏 `.home-hero .sn-right .llabel,.lsep` 完成（`i18n.js` 仍会更新 `.lname`/`.llabel`/aria-label） |
| `_localize_copy()` | 16231–16242 | 把 `/es/`、`/zh/`、`/zh-hant/` 副本里 `.llabel`、`.lname`、`.lang-head`、`summary.langsum[aria-label]` 写成本语言 | 保留这些 class/结构即可继续生效 |
| 语言自称表 | 1603–1605（`LANGS`/`LANG_NATIVE_LABELS`），1590–1600（`data/languages.json`） | 自称：zh=`简体中文`、zh-Hant=`繁體中文`、en=`English`、es=`Español`、fr=`Français`、ko=`한국어`、ja=`日本語`、cs=`Čeština`、lv=`Latviešu`、nb=`Norsk bokmål`、ms=`Bahasa Melayu` | `i18n.js` 用 `LBL=__LANG_LABELS_JSON__` 改 `.langdd .lname`（24383–24385）。若必须严格两字「中文」，见 §4 备选（新增 `LANG_BTN_LABEL` 映射或仅改 zh 的自称显示）；否则 `简体中文` 已清楚且不增新表 |

### 1.2 语言判定 / URL 参数 / 切换逻辑

| 位置 | 行号 | 现状要点 |
|---|---:|---|
| `LANG_PICK_JS` | 1689–1732 | 优先级：`?lang=` → 路径首段语言根 → `localStorage.lang` → `?country=` / `#market-XX` 市场默认语言（`MARKET_LANG`）→ `navigator.language` → `en`。别名 `zh-hant/zh-tw/zh-cn…` 归并 |
| `langTarget(code)`（`i18n.js`） | 24948–24967 | 顶层 7 个页面（`index/about/confused/whats-new/warn/glossary/coverage`）→ `ROOT + LANG_PATH[code] + 页面名`；`/` 落地 → `ROOT + LANG_PATH[code]`；其余子页 → 原路径 + `?lang=code`。`params.delete('lang')`，保留 `q/country/src` 等所有 query 与 hash |
| `window.setLang` | 24968–24971 | `localStorage.setItem('lang', l)` 后 `location.assign(langTarget(l))` |
| 语言链接点击委托 | 24973–24979 | 捕获 `a[data-lang]`，`preventDefault` 后 `setLang`；带修饰键/中键照常新标签打开 `href="?lang=xx"` |
| `i18n.js apply()` 语言控件 | 24360–24410 | 先按 `morder`（语言化市场序）重排 `#country` 非空 option（24360–24373，**RV18「按语言置顶」已存在**）；更新 `.langdd .lname` / `.llabel` / summary aria-label；`<details>` 的 `aria-expanded`/Esc 关闭（24397–24410） |
| `MORDER_JSON` | 17154–17165 | `market_order_for(lang)` = 语言偏好前缀（`_MARKET_ORDER_PREFIX`：zh→CN,TW,HK,SG,US…；zh-Hant→TW,CN,HK…；es→ES,MX,…；en→US,GB,CA,AU…；nb→NO,…；ms→MY,SG,…）+ `COUNTRY_PRIORITY` 其余 |
| 市场选项生成 | 15401–15410 `_market_filter_codes`，15413–15418 `_market_options_html` | 启用市场（`SHELL_MARKETS`）∪ 库里有数的市场；`<option value="CODE" data-i18n="home.xx">EnglishName</option>`；`#country` 与 `#src` 共用同一函数。首项 `<option value="">All countries and regions</option>` 在 HTML 里写死（`home.all`） |

### 1.3 首页 DOM 与样式

| 位置 | 行号 | 现状要点 |
|---|---:|---|
| `HOME_HERO_CSS` 定义 | 20901–20994 | 仅首页 `head_js` 注入（不写 `assets/style.css`）：`.home-hero` 作用域全局；`<style>` 尾 20994 |
| `HOME_HERO_CSS` 关键规则 | 20904–20911 | `.home-hero main{padding:0 0 56px}`；`.hdr-hero .wrap{height:72px}`；`.hero{display:flex;flex-direction:column;align-items:center;min-height:calc(100vh - 72px);min-height:calc(100svh - 72px);padding:clamp(20px,9vh,104px) 0 32px}` —— **当前 hero 撑满整屏，示例/三步都在第二屏** |
| 标题/标签/CTA/示例 | 20912–20920 | `.hero-title` clamp(30px,4.8vw,54px)、`.hero-label` 可见（18px）、`.hero-sub{display:none}`、`.hero-try` 虚线链 |
| 搜索框 | 20931–20945 | `.hero-search{width:min(880px,100%);margin:clamp(22px,4vw,40px) auto 0}`；`.searchbar{display:flex;gap:12px}`；`.sb-field{position:relative;display:flex;flex:1 1 auto}`；`#q{height:60px;padding:0 18px 0 50px}`；`.sb-go{position:static;height:60px;min-width:132px}`；`.sb-hint{display:none}` |
| 首页旧头导航/语言 | 20924–20930 | `.h2nav{display:flex;gap:18px;margin-left:auto;font-size:15px}`；`.sn-right{margin-left:0}`；≥768 单行 |
| `has-q` 结果态 | 20953–20961 | 查询生效（`html.has-q`）后 `.hero-title/.hero-label/.hero-try` 隐藏、`.hero` min-height:0、`.hero-search` 上收；通用 CSS 里另有 `html.has-q .flow3/.tryrow/#u1guide/#loadhint{display:none}`（9617/10143/10147）与移动端 sticky `.searchwrap`（10377–10380） |
| 移动端首页规则 | 20966–20992 | ≤767：header wrap，`.h2nav{order:3;flex-basis:100%;justify-content:center}` 多占一行，`.hero{min-height:calc(100svh - 112px);padding:18px 0 28px}`；≤560：`.searchbar{flex-wrap:wrap}`、`.sb-field{flex:1 1 100%}`、`#q{height:54px}`、`.sb-go{flex:1 1 100%;height:52px}`、`.t11row`/`.hero-try` 居中 |
| 通用 CSS（`CSS` 字符串） | 9527–9540 tokens；9610–9617 `.flow3`；9663–9671 `.tryrow`；9883 `.catgrid`；9973–9991 `.catquick`/`.homeupd`；9998 `.sr-only`；10016 `.notice`；10175–10193 `.searchwrap`/`.searchbar`/`#ac`；10402–10416 `.u1guide`；11014–11030 `.ctry-panel`（≥1024 两列 `#country`/`#src` 网格）；11104–11153 `.sn-right`/`.lang-menu`；10963–10980 移动端 header/tabbar | 尽量复用；本次 P0 **只改 `HOME_HERO_CSS`**，通用 CSS 仅在必须时做最小兼容 |

### 1.4 `build_index_page()` 现状 DOM 顺序（20997–21113）

1. `20999` `covline = ", ".join(f"{r['country']} {r['n_products']:,}" ...)`（18 市场覆盖纯文本）
2. `21001` `market_options = _market_options_html(coverage)`
3. `<section class="hero" id="hero" aria-labelledby="h1">`（21002–21022）：`h1#h1.hero-title[data-i18n=hero.title]`（21003）→ `p.hero-sub`（21004，隐藏）→ `div.searchwrap.hero-search`（21005）→ `label.hero-label[for=q]`（21006）→ `div.searchbar`（21007–21015）：`span.sb-field`（`sb-mag` SVG + `input#q` 21010）→ `span.sb-hint`（21012）→ `button#qgo.sb-go[type=button]`（21013）→ `div#ac[role=listbox]`（21014）→ `a.hero-try[href="?q=Tylenol&country=CN"]`（21016）→ `div.t11row > p#meta`（21017–21019）→ `div#pickbar.pickbar[hidden]`（21020）
4. `<div class="home-rest">`（21023–21082）：`ol.flow3`（21024–21028）→ `div.tryrow`（21031–21032：`{{examples}}` + `{{pack_examples}}`）→ `#srcnote`(21033) → `#identity`(21034) → `#targetbar`(21036) → `#f2hint`(21037) → `#out`(21038) → `details#ctrydetails.mf-details.advfilter.ctry-details`（21039–21049：`label[for=country]`+`select#country`（21042–21044）、`label[for=src]`+`select#src`（21045–21047））→ `p#report`(21050–21054) → `section#u1guide.u1guide`（21055–21073，3 步引导 + 3 个 try）→ `section.catquick`+`div.catgrid`（21074–21075，`_home_cat_chips` 23421）→ `{{recent}}`（`_home_recent` 20874–20898）→ `p#loadhint`（21079）→ `div.notice` 覆盖声明+`{covline}`（21080–21081）
5. 语言循环（21084–21104）：`{examples}`=`_sample_buttons(ex["quick"], code)`、`{pack_examples}`=`_sample_buttons(ex["pack"])`、`{cat_chips}`、`{recent}`、`{APP_BOOT}`；`@@HERO_TITLE/SUB/LABEL/CTA/TRY/PH@@` 从 `I18N[code]` 取 `hero.title/hero.sub/hero.label/hero.cta/hero.try/home.q_ph` 直出（21100–21104）
6. `page(...)`（21105–21110）：`home_hero=True`，`head_js=U1_HEAD_JS + HOME_HERO_CSS + ld+json`；`target.write_text(_optimize_home_html(html, prefix, code))`（21113）。`_optimize_home_html`（20760–20827）内联当前语言 i18n、去掉阻塞 CSS、`load` 后注入 `assets/app.js?v=BUILD_V` 与 `bilingual.js?v=BUILD_V`。

### 1.5 客户端 JS 关键点（`APP_JS` 字符串内，行号为 build.py 行）

| 位置 | 行号 | 要点 |
|---|---:|---|
| 顶部元素引用 | 11331–11347 | `box=#q`、`out=#out`、`ctry=#country`、`srcEl=#src`、`srcNote=#srcnote`、`meta=#meta`、`h1El=#h1`、`identityEl=#identity`、`H1_DEFAULT=#h1.textContent`、`acEl=#ac`、`ctryLabel=#ctrylabel`（首页无此 id，函数自动 return） |
| `setCatsHidden(hide)` | 11358–11363 | 给 `.catquick` 加/去 `cat-hidden`；有查询时隐藏类别块 |
| `setH1(text,key)` | 12171–12181 | `key` 非空时设 `data-i18n=key` 并取 `T(key)`；`render()` 清空查询时调用 `setH1('', 'home.h1')`（13706）——**改标题时要同步** |
| `f19RememberCountry()` | 12487–12501 | 无 `?country=` 时从 `localStorage['dsh.country']` 回填 `#country`；监听 change 写回。**同一 id 搬到搜索框旁后自动继续工作** |
| `updateCtryLabel()` | 12502–12518 | `ctryLabel` 不存在直接 return；有 `ctry.closest('details')` 时自动展开——移到搜索框外后 `closest` 为 null，无影响。保留 `__DSH_APPLY_HOOKS` 注册 |
| `updateSrcNote()` | 12521–12530 | 来源市场 `#src` 生效时显示 `#srcnote` + 清除按钮（保留） |
| `syncURL(q)` / `popstate` | 12531–12561 | 300ms 防抖 `history.replaceState` 写 `q/country/src`；popstate 回填 `box/ctry/srcEl` 后 `startSearch()`/`render()` |
| `render()` | 13692–13709 | `q=box.value.trim()`；`setCatsHidden(!!q)`；清空时移除 `has-q`、清空 out/meta/identity/targetbar、`setH1('', 'home.h1')`、`document.title=TITLE_DEFAULT`；有查询时 `add('has-q')`（13709），后续按 `ctry.value` 走国家视图 |
| `startSearch()` | 14466–14506 | 首次输入/聚焦/示例触发；无 q 回 `render()`；`add('has-q')`（14497）；快车道/慢车道渲染 |
| 事件绑定 | 14643–14675 | `box input`→`startSearch()+acUpdate()`；`#qgo` click 14646–14655（空值聚焦、否则 `trackSearchSubmit+startSearch+focus`）；`ctry change` 14656–14664（`gcEvent('country-'+(v||'ALL'))`→`updateCtryLabel()`→`acClose()`→有值 `ensureIndexOnDemand()`→`startSearch()`）；`#src change` 14666–14672；`[data-q]` click 14673–14675（填 `box.value`→`acClose`→`trackSearchSubmit`→`startSearch`→`box.focus()`）——**RV17「点示例自动填入并出结果」直接复用 `data-q` 按钮** |
| 键盘/快捷键 | 14677–14712 | `#q` keydown：↓↑ 选自动完成、Enter 选中或 `trackSearchSubmit`、Esc 关；全局 `/` 聚焦 `#q`、Esc 清空并 `render()` |
| 初始 URL 参数 | 14730–14748 | `q`→`box.value=initial`；`country`→`ctry.value=`.toUpperCase()`；`src`→`srcEl.value`；`updateCtryLabel()/updateSrcNote()`；有 `initial` 立即 `trackSearchSubmit+startSearch()`。`?q=&country=&src=` 深链完全不变 |

### 1.6 当前 11 语 i18n 键存放（改文案要逐表同步）

- `hero.title/hero.label/hero.cta/hero.try/hero.sub/hero.howto/hero.sources/hero.about`：`UI_I18N` 的 en/es/zh/zh-Hant（约 1962–1967、2193–2198、2405–2410、2593–2598 等）+ 扁平/全键表 `FR_I18N`（约 1108–1113）、`KO_I18N`（4322–4327）、`JA_I18N`（5030–5035）、`CS_I18N`（5736–5741）、`LV_I18N`（6438–6443）、`NB_I18N`（6823–6830）、`MS_I18N`（7576–7583）。zh-Hant 已在 `UI_I18N["zh-Hant"]`，**不在** `data/i18n_zh_hant.json`。
- `home.ph`：`I18N` en/es/zh（213/460/701）；`FR_I18N` 924；`KO_I18N` 4019；`JA_I18N` 4723；`CS_I18N` 5429；`LV_I18N` 6131；`NB_I18N` 6856；`MS_I18N` 7609；**zh-Hant 在 `data/i18n_zh_hant.json` 覆盖**（现「商品名 / 通用名 / 俗稱 / 包裝上的一行字」）。
- `home.q_ph`：`V019_I18N`（V019 安装 8491）9 语 + `NB_I18N` 6857 / `MS_I18N` 7610；**首页 `input#q` 的 `placeholder` 与 `data-ph` 现在用的是 `home.q_ph`**（21010 与 21103），不是 `home.ph`。当前 zh `home.q_ph`=「例如 Tylenol Extra Strength」。
- 新键若走**现有字典**：`UI_I18N`（base 4 语）+ `FR_I18N`/`FR_I18N.update` + `KO_I18N`/`JA_I18N`/`CS_I18N`/`LV_I18N`/`NB_I18N`/`MS_I18N`（每语都补），`deploy/i18n_check.py` 的 `I18N_DICTS`/合并链自动覆盖；`data/i18n_zh_hant.json` 里若有同名旧值需同步。若新建 `HOME_P0_I18N` 表（key→{lang:text}）+ `_install_home_p0_i18n()`，要同步改 `deploy/i18n_check.py` 的 `I18N_DICTS`/归一化（**不推荐**，多一处维护）。推荐：**改写现有 hero.*/home.ph，新增键只放现有 `UI_I18N` + 各全键表**，与 `hero.*` 现有做法一致。

### 1.7 当前首页首屏守卫基线（只读 `.tmp/first-screen/after-data3.json`，gate 24 扫描 0 FAIL）

| 视口 | AFCR | chrome | items | overlay | band | `#q` 上缘比 | 字号(body/aux) |
|---|---:|---:|---:|---:|---:|---:|---|
| 390×844 | 0.918 | 0.206 | 0 | 0.068 | 1.0 | 0.280 | 30 / 17 |
| 768×1024 | 1.002 | 0.070 | 0 | 0.000 | 1.0 | 0.298 | 36.9 / 17 |
| 1440×900 | 1.000 | 0.080 | 0 | 0.000 | 0.667 | 0.357 | 54 / 17 |
| 2560×1440 | 1.000 | 0.050 | 0 | 0.000 | 0.656 | 0.241 | 54 / 17 |

- 首页类型 `entry` 阈值：AFCR ≥0.30、chrome ≤0.35、`#q` 必须完整可见且上缘 ≤40% 视口；全局 overlay ≤20%、正文 ≥16px、辅助 ≥13px、无 <12px、无横向溢出、band 0.652–0.682（≥1024）。
- 当前 items=0 是因为 `.hero` 撑满整屏；改版缩小 hero 后 `.catgrid a`/`.updlist li` 可能进入首屏 → items 只会升不会回退，AFCR 仍应 ≥0.30（内容带仍被 H1/搜索/示例/步骤填充）。注意 `.notice` 算 chrome（CHROME_SEL 282 行），覆盖声明保持在第二屏/底部。

---

## 2. 目标首页顺序与 HTML 结构（可照抄）

### 2.1 视觉顺序（RV15 推荐）

`Logo + 固定语言按钮（右上）` → `H1 一句话说明` → `搜索行：[输入框 #q] [目标国家 #country ▼] [主按钮 #qgo 开始查询]` → `3 个示例` → `三步条（flow3）` → `常见任务（3 links）` → `热门类别（catquick）` → `更新日志（homeupd，放更低）` → `数据覆盖声明 + 使用说明（u1guide）/警告/关于链接`。
**结果容器**（`#srcnote/#identity/#targetbar/#f2hint/#out/#report`）在 DOM 里紧跟 `.hero-search` 之后、示例之前；无查询时为空不占高（示例紧贴搜索框），有查询时结果立刻出现在搜索框下面（`html.has-q` 隐藏示例/三步/任务/类别/更新/底部块，结果首屏不回退）。

### 2.2 `build_index_page()` 新 body 结构（示意，保持现有 id/class）

```html
<section class="hero" id="hero" aria-labelledby="h1">
  <h1 id="h1" class="hero-title" data-i18n="hero.title">@@HERO_TITLE@@</h1>
  <p class="hero-sub sr-only" data-i18n="hero.sub">@@HERO_SUB@@</p>
  <div class="searchwrap hero-search">
    <label class="sr-only" for="q" data-i18n="home.ph">@@HERO_PH@@</label>
    <div class="searchbar">
      <span class="sb-field">
        <span class="sb-mag" aria-hidden="true"><svg ...（原样）...></svg></span>
        <input id="q" data-ph="home.ph" placeholder="@@HERO_PH@@" autocomplete="off"
               aria-autocomplete="list" aria-controls="ac" enterkeyhint="search">
      </span>
      <!-- RV18：原来的 #country 从 #ctrydetails 搬到这里；id/option 保持不变 -->
      <select id="country" class="target-country" data-i18n-aria="home.target_label"
              aria-label="目标国家"><option value="" data-i18n="home.all">All countries and regions</option>
        {market_options}</select>
      <button type="button" id="qgo" class="sb-go" data-i18n-aria="hero.cta"
              aria-label="@@HERO_CTA@@"><span class="sbg-t" data-i18n="hero.cta">@@HERO_CTA@@</span><span class="sbg-ico" aria-hidden="true">→</span></button>
      <div id="ac" role="listbox" aria-label="Suggestions" data-i18n-aria="home.suggestions"></div>
    </div>
    <!-- RV7/RV17：唯一一组 3 个示例，button[data-q] 点击=填入+立即检索（沿用 app.js:14673） -->
    <div class="tryrow home-examples" id="examples">
      <span class="try-lbl" data-i18n="u1.try">Try:</span>
      <button type="button" data-q="Tylenol Extra Strength">Tylenol Extra Strength</button>
      <button type="button" data-q="Paracetamol">Paracetamol</button>
      <button type="button" data-q="Tylenol Extra Strength 960 mg/30 mL">Tylenol Extra Strength 960 mg/30 mL</button>
    </div>
    <ol class="flow3">
      <li><span class="n" aria-hidden="true">1</span><span data-i18n="flow.s1">Name</span></li>
      <li><span class="n" aria-hidden="true">2</span><span data-i18n="flow.s2">Confirm product</span></li>
      <li><span class="n" aria-hidden="true">3</span><span data-i18n="flow.s3">Target market</span></li>
    </ol>
    <div class="t11row"><p class="sub search-status" id="meta" role="status" aria-live="polite" aria-atomic="true"></p></div>
    <div id="pickbar" class="pickbar" hidden></div>
  </div>
</section>
<div class="home-rest">
  <!-- 结果槽：必须在示例之前，结果态首屏直接看到候选 -->
  <div id="srcnote" class="srcnote" hidden role="status" aria-live="polite"></div>
  <div id="identity"></div>
  <div id="targetbar" class="r1bar" hidden></div>
  <p class="sub f2hint" id="f2hint" hidden></p>
  <div id="out"></div>
  <p class="sub report-line" id="report" style="display:none">…原样…</p>
  <!-- 以下为未查询时的落地区（html.has-q 时隐藏/下方） -->
  <section class="home-tasks" aria-labelledby="tasks-title">
    <h2 id="tasks-title" data-i18n="home.tasks_title">Common tasks</h2>
    <div class="tasklinks">
      <a href="?q=Tylenol+Extra+Strength&amp;src=US&amp;country=CN" data-i18n="home.task_us_cn">US medicine → name in China</a>
      <button type="button" data-q="Tylenol Extra Strength 960 mg/30 mL" data-i18n="home.task_pack">I only have pack text</button>
      <a href="atc.html" data-i18n="home.task_browse">Browse by category</a>
    </div>
  </section>
  <section id="u1guide" class="u1guide" aria-labelledby="u1title" …>…原样…</section>
  <section class="catquick"><h2 data-i18n="cat.quick_title">Browse by category</h2>
    <div class="catgrid">{cat_chips}</div></section>
  {recent}  <!-- homeupd，移到类别之后 -->
  <div class="home-bottom">
    <div class="notice"><span data-i18n="home.coverage">…</span> {covline}.</div>
    <p class="sub"><a href="{prefix}coverage.html" data-i18n="nav.coverage">Coverage</a> ·
      <a href="#u1guide" data-i18n="hero.howto">How it works</a> ·
      <a href="{prefix}warn.html" data-i18n="nav.warn">Warnings</a> ·
      <a href="{prefix}about.html" data-i18n="nav.about">About</a> · 原 `_hero_nav_html` 三链接可放这</p>
  </div>
  <p class="sub" id="loadhint" hidden></p>
</div>
```

> 说明：① 旧 `#ctrydetails` 仍在（`<details id="ctrydetails" class="mf-details advfilter ctry-details">`），**只保留 `label[for=src]` + `select#src`**，不要再留第二个 `#country`；② `#country` 移到 `.searchbar` 后，`app.js` 的 `getElementById('country')`（11333）、`ctry.addEventListener('change')`（14656）、`f19RememberCountry`（12487）、初始 `?country=`（14732）全部自动命中，无需改 JS；③ 目标国家空 option（All）保留第一位；运行时 `i18n.js apply()` 仍按当前语言 `morder` 给非空 option 排序（24360–24373），静态 HTML 可另在 Python 侧按 `MORDER_JSON[code]` 重排同一 `market_options`（可选，防无 JS 闪烁），但 `#src` 保持原序；④ 示例用 `data-q` 按钮而不是 `try-cross` 链接（RV17：点即填入并 `startSearch()`，不整页刷新）；`Tylenol Extra Strength` / `Paracetamol` / `Tylenol Extra Strength 960 mg/30 mL` 都建议上线前用 SITE_OUT 实测有结果（若「Tylenol 500 mg」检出少则保留现有已验证示例）；⑤ `#ctrydetails` 仍被结果页「更多筛选」按钮 `[data-morefilters]` 打开（13682–13687），保留 id/class。

---

## 3. 关键 CSS（全部追加/覆盖在 `HOME_HERO_CSS` 20901–20994，复用现有 token）

只改 `HOME_HERO_CSS`（首页 `head_js` 注入）→ **不写 `assets/style.css`，长尾六类 HTML/CSS 零变化**。颜色只用 `--bg/--fg/--muted/--line/--card/--accent/--accent-weak/--surface-2/--r-*` 等现有 token。

```css
/* 1) 页头：去掉首页 h2nav 占行；固定右上语言胶囊 */
.home-hero .hdr-hero .wrap{height:64px;min-height:56px}
.home-hero .logo-zh{display:none}                 /* 顺手避开 RV9：首页不显示硬编码中文副标题 */
.home-hero .sn-right{position:fixed;top:8px;right:clamp(12px,3vw,40px);z-index:70;margin-left:0}
.home-hero .sn-right .langdd>summary.langsum{min-height:44px;padding:0 14px;gap:6px;
  border:1px solid var(--line);background:var(--card);border-radius:999px;
  box-shadow:0 2px 8px rgba(31,35,40,.08);font-size:15px;font-weight:700}
.home-hero .sn-right .langsum .llabel,.home-hero .sn-right .langsum .lsep{display:none}
.home-hero .sn-right .langsum .globe{font-size:18px}
.home-hero .sn-right .langsum .lname{color:var(--fg);font-weight:700}
.home-hero .sn-right .sn-panel{right:0;left:auto;top:calc(100% + 6px);
  max-height:var(--float-max-h);max-width:calc(100vw - 2 * var(--float-gutter));overflow:auto}
/* 2) hero 不再撑满一屏：说明 + 搜索行 + 按钮在首屏，示例/步骤紧邻其下 */
.home-hero .hero{min-height:0;padding:clamp(20px,6vh,56px) 0 14px}
.home-hero .hero-title{font-size:clamp(28px,4.4vw,48px);margin:0 0 clamp(14px,2.6vh,24px);max-width:24em}
.home-hero .hero-label{display:none}               /* 标签改 sr-only（HTML label[for=q]） */
.home-hero .hero-search{width:min(980px,100%);margin:clamp(12px,2.6vw,26px) auto 0}
/* 3) RV18：搜索行三列 grid：input 自适应 + 目标国家 + 主按钮 */
.home-hero .searchbar{display:grid;grid-template-columns:minmax(0,1fr) minmax(150px,200px) auto;
  gap:10px;align-items:stretch}
.home-hero .sb-field{grid-column:1;min-width:0}
.home-hero .searchbar #q{height:60px;width:100%;padding:0 16px 0 50px;font-size:17px}
.home-hero .target-country{height:60px;width:100%;min-width:0;padding:0 12px;font-size:16px;
  border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--fg);
  font-family:inherit;text-overflow:ellipsis}
.home-hero .target-country:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-color:var(--accent)}
.home-hero .sb-go{position:static;transform:none;height:60px;min-width:0;padding:0 24px;
  border-radius:12px;font-size:17px;font-weight:700;white-space:nowrap}
/* 4) 示例/步骤行：左对齐，不把首页做成居中海报 */
.home-hero .tryrow{justify-content:flex-start;align-items:center;margin:14px 0 0;gap:8px}
.home-hero .tryrow button,.home-hero .tryrow a{min-height:40px;font-size:14px}
.home-hero .flow3{margin:12px 0 0;color:var(--fg)}
.home-hero .home-tasks{margin:22px 0 0;padding:14px 16px;border:1px solid var(--line);
  border-radius:12px;background:var(--card)}
.home-hero .home-tasks h2{font-size:16px;margin:0 0 8px}
.home-hero .tasklinks{display:flex;flex-wrap:wrap;gap:8px 10px}
.home-hero .tasklinks a,.home-hero .tasklinks button{display:inline-flex;align-items:center;
  min-height:44px;padding:4px 12px;border:1px solid var(--line);border-radius:999px;
  background:var(--surface-2);color:var(--fg);font-size:14px;text-decoration:none;cursor:pointer}
.home-hero .home-bottom{margin-top:22px}
/* 5) 结果态（html.has-q）：固定语言按钮挪到底角，避免压住 sticky 搜索条/#q；
      落地区隐藏，结果紧跟搜索框。 */
html.has-q .home-hero .sn-right{top:auto;bottom:16px;right:12px}
html.has-q .home-hero .tryrow,html.has-q .home-hero .flow3,
html.has-q .home-hero .home-tasks,html.has-q .home-hero .catquick,
html.has-q .home-hero .homeupd,html.has-q .home-hero .home-bottom{display:none!important}
/* 6) 移动端 390：header 单行 56px；搜索行第一行输入框、第二行国家+按钮（同屏全可见） */
@media (max-width:767px){
 .home-hero .hdr-hero .wrap{height:56px;min-height:56px;flex-wrap:nowrap;padding:0 12px}
 .home-hero .hero{padding:16px 0 12px}
 .home-hero .sn-right{top:6px;right:10px}
 .home-hero .sn-right .langdd>summary.langsum{min-height:44px;padding:0 10px;font-size:14px}
 html.has-q .home-hero .sn-right{top:auto;bottom:calc(64px + env(safe-area-inset-bottom));right:10px}
}
@media (max-width:560px){
 .home-hero .searchbar{grid-template-columns:minmax(0,1fr) auto;gap:8px}
 .home-hero .sb-field{grid-column:1 / -1}
 .home-hero .searchbar #q,.home-hero .target-country,.home-hero .sb-go{height:52px}
 .home-hero .searchbar #q{font-size:16px;padding-left:44px}
 .home-hero .sb-mag{left:14px}
 .home-hero .target-country{font-size:16px}
 .home-hero .sb-go{min-width:0;padding:0 18px;font-size:16px;justify-content:center}
 .home-hero .tryrow{margin-top:12px;font-size:14px}
 .home-hero .tryrow .try-lbl{flex-basis:100%}       /* 标签占一行，3 个示例一排；或 inline 都可 */
 .home-hero .flow3{font-size:14px;gap:4px 6px}
}
@media (prefers-reduced-motion:reduce){.home-hero *{transition:none!important;animation:none!important}}
```

**旧规则需同步删/改（同一 `HOME_HERO_CSS` 块内）**：旧 `.hero{min-height:calc(100vh - 72px)…}`（20909–20911）、旧 `.hero-label` 可见规则（20914–20915）、旧 `.h2nav` / `.sn-right{margin-left:0}`（20924–20927）、旧 `.searchbar{display:flex}`/`.sb-go` 静态定位等（20932–20944 保留数值可合并）、旧 `.hero-try`（20917–20920，若去链接）、移动端 `.hero{min-height:calc(100svh - 112px)}`（20978–20979）与 `.searchbar{flex-wrap:wrap}`/`.sb-go{flex:1 1 100%}`（20984–20988）必须改成上面的 grid 版本，否则新 select 会换行/溢出。通用 CSS 的 `.ctry-panel` 两列网格（11019–11030）中 `#country` 规则变死代码，建议顺手删掉 `grid-template-areas` 里的 `lc/ls` 列，改成单列（只留 `#src`）；否则 `#src` 会被放在第二列。若暂不改通用 CSS，给 `#ctrydetails .ctry-panel{display:block}` 一条首页覆盖即可（`#ctrydetails .sel-label[for="country"]`/`#ctrydetails #country` 不再命中，无害）。

**首屏/指标预算（1440×900 与 390×844，推算）**
- 1440×900：header 64 + hero 上内边距 ~54 + H1（48px×1.15，一句约 1 行，最多 2 行）~55–110 + 下间距 24 + 搜索行 60 → `#q` 上缘 ≈ 64+54+55+24=197px（**0.22**，远低于 0.40 门限；当前基线 0.357）；按钮/国家同排完整可见；示例/三步起点约 y≈330；AFCR 预计 ≥0.90；chrome ≈ header 64/900=0.071（≤0.35）；无 overlay。
- 390×844：header 56 + hero 上 16 + H1 30px×1.15×2 行~69 + 间距 14 + 输入框 54 + gap 8 + 国家/按钮行 52 → 按钮底 ≈ 56+16+69+14+54+8+52=269px（**0.32** 视口高，远在 844 内）；说明+输入框+按钮首屏全可见；示例/三步在 y≈285 起也可见；chrome ≈ header 56/844=0.066 + tabbar/固定按钮不计入 chrome 或极小 → 明显优于基线 0.206；overlay = 底部 tabbar 0.068 + 固定语言胶囊 44×~90≈1.5% ≈0.08（≤0.20）；无横向溢出（select `min-width:0;max-width:100%`、`text-overflow:ellipsis`；`.wrap` 14px padding 保留）。页面字体：H1 ≥30px、input/select/button 16px、示例/步骤 14px、辅助 ≥13px，无 <13px。
- 指标口径提醒：`.notice` 属 `CHROME_SEL`（first_screen_check.py 282 行），覆盖声明必须留在底部/第二屏，别提升到 hero 上方；`first_screen_check.py` PAGES home（189–196 行）只要求 `#q` 且 `items_min=0`，`must_not_cover=['main h1','#q','main table thead']`，我们保留 `main h1`（`#h1`）。

---

## 4. 11 语 i18n 键清单（先不改字典；给出 zh/en/es 草案 + 现成可复用键）

### 4.1 改写现有键（11 语同步，键名不变，最省事）

| 键 | 现 zh / en / es | 建议新文案（zh / en / es 草案） | 要改的存储位置（11 语） |
|---|---|---|---|
| `hero.title` | 查一个药在其他国家叫什么 / What is this medicine called in other countries? / ¿Cómo se llama este medicamento en otros países? | **查同一种药在其他国家叫什么** / **Find the same medicine in another country** / **Encuentra el mismo medicamento en otro país** | `UI_I18N` en/es/zh/zh-Hant + `FR_I18N` + `KO_I18N` + `JA_I18N` + `CS_I18N` + `LV_I18N` + `NB_I18N` + `MS_I18N`（其余 8 语按语义重写为同义短句；别只改英文） |
| `hero.cta` | 查药名 / Look up / Buscar | **开始查询** / **Start search** / **Iniciar búsqueda** | 同上 11 语（按钮文字；同时 `aria-label` 与 `.sbg-t` 同步） |
| `home.ph` | 输入商品名、通用名或包装文字 / Brand, generic or a line from the pack / Marca, genérico o una línea del envase | **输入药品商品名、通用名或包装文字** / **Enter a brand name, generic name, or pack text** / **Introduce el nombre comercial, el genérico o texto del envase** | `I18N` en/es/zh + `FR_I18N` 924 + `KO_I18N` 4019 + `JA_I18N` 4723 + `CS_I18N` 5429 + `LV_I18N` 6131 + `NB_I18N` 6856 + `MS_I18N` 7609 + **`data/i18n_zh_hant.json` 的 `home.ph`**（zh-Hant 独立覆盖：改为「輸入藥品商品名、通用名或包裝文字」）；并把 `build_index_page` 21010 `data-ph="home.q_ph"`→`data-ph="home.ph"`、21103 `("@@HERO_PH@@", "home.q_ph")`→`("@@HERO_PH@@", "home.ph")`（`home.q_ph` 保留不删，其它地方不用它） |
| `hero.howto/hero.sources/hero.about` | 现有 11 语 | 可复用为底部链接（`#u1guide` / `coverage.html` / `about.html`）；不必改 | 现有 `UI_I18N` + 全键表已有 |
| `hero.try` | 试试看：美国 Tylenol → 查中国的相关药名 / Try: US Tylenol → see related names in China | 首页不再用旧 `hero-try` 单链；可留给底部/任务或保留不删（不影响键集） | 若不再渲染可不动，避免无谓 11 语改动 |
| `hero.label` / `hero.sub` | 现有 | `hero.label` 隐藏（仍可保留 `<label class="sr-only">` 但改用 `home.ph`）；`hero.sub` 保留 `sr-only`/隐藏 | — |
| `home.h1` | 现「查一个药名，看它在各国是什么」等 | 若 `app.js` 13706 `setH1('', 'home.h1')` 改为 `setH1('', 'hero.title')` 则不用改 `home.h1`；否则同步改 11 语为新标题 | 推荐改 13706 一处（少动 11 语） |

### 4.2 建议新增键（5 个；放现有 `UI_I18N` + 各全键表，11 语；草案 zh/en/es）

| 新键 | zh | en | es | 用途 / 位置 |
|---|---|---|---|---|
| `home.target_label` | 目标国家 | Target country | País de destino | `<select id="country" data-i18n-aria="home.target_label" aria-label="目标国家">`（也可复用现有 `home.country_summary` 省 1 键，但「目标国家」更贴合 RV18） |
| `home.tasks_title` | 常见任务 | Common tasks | Tareas frecuentes | 常见任务区标题 |
| `home.task_us_cn` | 美国的药在中国叫什么？ | US medicine → name in China | Medicamento de EE. UU. → nombre en China | 链接 `?q=Tylenol+Extra+Strength&src=US&country=CN`（可复用 `home.try_cross` 的既有语义，但不带「第一次用」问句） |
| `home.task_pack` | 我只有包装上的文字 | I only have the text on the pack | Solo tengo el texto del envase | `button[data-q="Tylenol Extra Strength 960 mg/30 mL"]`；点即填入+检索 |
| `home.task_browse` | 按药品类别浏览 | Browse by medicine category | Explorar por categoría de medicamento | 链接 `atc.html` |

- 其余 8 语（zh-Hant/fr/ko/ja/cs/lv/nb/ms）按各自术语表译出，加入：`UI_I18N` 的 `zh-Hant`（base 4 语），`FR_I18N`（或 `FR_I18N.update`），`KO_I18N`/`JA_I18N`/`CS_I18N`/`LV_I18N`/`NB_I18N`/`MS_I18N`；`deploy/i18n_check.py` 的 `PSEUDO_OK_KEYS` 已覆盖 `home.cn/au/hk` 等既有键，新键若 en/es 同形注意补白名单或换词（`Target country` vs `País de destino` 不同形，安全）。
- **可直接复用的现有 11 语键**：`home.all`（All countries and regions / 全部国家和地区）、`home.<cc>`（18 市场名）、`home.country_summary`/`home.country_label`、`u1.try`（Try:/试试：）、`home.try_pack`（按包装文字搜索：/By pack text:）、`home.try_cross`、`flow.s1/s2/s3`、`cat.quick_title`、`home.recent`、`home.recent_all`、`home.coverage`、`nav.coverage`、`hero.howto`、`nav.warn`、`hero.about`、`nav.about`、`home.submit`。无需重复造词。
- 注：`home.try_pack` 文案是「按包装文字搜索：」，作为常见任务按钮「我只有包装上的文字」更贴切，故新增 `home.task_pack`；若想零新键也可复用 `home.try_pack`。
- 备选（不推荐）：新建 `HOME_P0_I18N` + `_install_home_p0_i18n()`（仿 `R1_I18N`/`COV1_I18N`）最小改 `UI_I18N`，但需同步改 `deploy/i18n_check.py` 的 `I18N_DICTS`/`I18N_MERGED` 与归一化，多一处门禁面；P0 用现有表最稳。

---

## 5. 兼容性 / 重叠项处理

### 5.1 URL 参数与结果流程（必须零回归）

- `?q=` 深链：`app.js` 14730–14748 从 URL 取 `q` 填 `#q`、`country` 填 `#country`、`src` 填 `#src`，`startSearch()` → 结果；`#q`/`#country`/`#src` id 不变，搬 DOM 位置不影响。
- 目标国家 `?country=`：初始 `ctry.value = ctry0.toUpperCase()`（14732–14733）；`ctry change` 仍触发 `startSearch()`＋`ensureIndexOnDemand()`（14656–14664）；`syncURL` 写入/删除 `country`（12539–12544）；`popstate` 回填（12549–12560）；`f19RememberCountry` 的 `dsh.country` 本地记忆保留（默认首次 All；老用户回访恢复上次选择——按现有 F1' 行为保留）。`?country=` 深链首载的 `LANG_PICK_JS` 市场默认语言规则（1720–1728）不变。
- Source market：`#src` 留在 `#ctrydetails` Advanced filters（`_market_options_html` 同一 `market_options` 复用；label/清除 `#srcnote` 不变）。`#ctrydetails` 被结果页「更多筛选」`[data-morefilters]` 打开（13682–13687）仍有效。
- 结果态 `has-q`：`render()`（13692–13709）/`startSearch()`（14466–14506）只依赖元素 id；新增 CSS 隐藏落地区不隐藏 `#srcnote/#identity/#targetbar/#f2hint/#out/#report`；`.searchwrap` 仍含 `#q/#country/#qgo/#ac/#meta/#pickbar`，移动端 sticky `.has-q .searchwrap`（10377–10380）继续生效；`#ac` 仍绝对定位于 `.searchbar` 内（10189）且 `z-index:30`；目标国家 select 与 `#ac` 不抢焦点。
- 页面清空查询：`render()` 13706 当前 `setH1('', 'home.h1')` 会把 H1 变回旧 `home.h1` 文案 → **必须改为 `setH1('', 'hero.title')`**（或同步改 `home.h1` 11 语），否则清空后标题回退旧句。
- 无 JS：搜索框/国家 select/按钮仍是静态 HTML；`<details>` 语言菜单原生可展开（`href="?lang=xx"` 可带参切换）；降级不依赖新 JS。

### 5.2 语言切换（RV20 与 RV4 / REL8）

- **保留结构**：`<details class="langdd"><summary class="langsum" aria-haspopup="true" aria-expanded="false" aria-label="…">🌐 <span class="llabel">…</span><span class="lsep">·</span><span class="lname">…</span><span class="caret">▾</span></summary><div class="sn-panel sn-panel-right"><div class="lang-menu">{sw}</div></div></details>`，`sw` 仍是 11 个 `<a data-lang="{code}" href="?lang={code}" aria-current="true">`（顶层页 `LANGS`）。固定胶囊只靠 CSS（隐藏 `.llabel/.lsep`，显示 `.globe`+`.lname`），`i18n.js` 24378–24410 的 `.lname/.llabel/.langsum` 更新与 `<details>` Esc/展开态逻辑全部继续生效；`_localize_copy`（16231–16242）对 `/es/`/`/zh/`/`/zh-hant/` 副本写死 `.lname` 的正则也不破坏。
- **切换行为**：点击 `a[data-lang]` → `i18n.js` 24973–24979 `preventDefault→setLang(code)` → `localStorage.lang` + `langTarget(code)`：顶层页/首页落 `/xx/`（或 `/xx/index.html`）子目录并保留 `?q=&country=&src=` 与 `#hash`（`params.delete('lang')`）→ **RV4 已满足**；子页仍 `?lang=code`；`?lang=` 深链与 `LANG_PICK_JS` 优先级不变。移动端固定按钮 44px 触控高、`z-index:70`，菜单 `max-height:var(--float-max-h)` 可滚动。
- **中文界面不堆多语名**：折叠时只显示「🌐 简体中文 ▾」（隐藏「语言 ·」）；下拉列表仅点开时可见；页头不再放 `_hero_nav_html` 多链接。
- **REL8 长尾冻结**：不改 `page()` 的 `sw_langs`/`LONGTAIL_LANGS` 9 语常量（1615–1620）、不改 `boot.js` 输出、不改长尾用 `assets/style.css`/`boot.js`；新 CSS 只进 `HOME_HERO_CSS`（仅首页 head_js）。`tests/test_longtail_langs.py`（长尾 `?lang=` 恒 9 条、顶层 11 条）、`verify_live.py` `longtail-lang-switcher` 均不动。若后续要把固定按钮扩到其它顶层页，用新 body class（如 `hdr-top`）只作用于顶层页，**不要**用会命中长尾 boot.js 运行期壳的全局选择器而不评估 overlay。
- `verify_live` H1 门禁：`HERO_H1_RE` 仍匹配 `<h1 id="h1" …>`，`HERO_KEY_RE` 仍匹配 `hero.title/label/try/sub/cta/howto/sources/about` 键名；保留 `data-i18n="hero.title"` 与直出文本（21100–21104 的 `@@HERO_TITLE@@` 替换逻辑不变），不要裸输出键名；`homepage-appjs` 要求 `assets/app.js?v=BUILD_V`，`_optimize_home_html` 20760–20827 保持。

### 5.3 首屏守卫与其他重叠项

- 7 指标门限（`deploy/first_screen_check.py` 144–165）：首页 `entry` AFCR ≥0.30 / chrome ≤0.35 / `#q` 完整可见且 top_ratio ≤0.40；全局 overlay ≤20% / 正文 ≥16px / 辅助 ≥13px / 无 <12px / overflow=0 / band 0.652–0.682（≥1024）。P0 改动不影响其它 5 个页型（`drug/name/atc/coverage/results` 的 DOM/id 不变；通用 `CSS` 字符串不变，若动 `#ctrydetails` 通用网格只影响首页，因为其它页无 `#country`？须全局 grep 确认 `ctry-panel` 只在首页；否则放 `HOME_HERO_CSS` 内用 `.home-hero #ctrydetails .ctry-panel` 作用域）。
- **RV7 / RV17**：旧示例 3 处（`hero-try` 21016、`.tryrow` 的 quick 21031 + pack 21032、`u1guide` 内 3 个 try 21062–21070）收敛为**搜索框正下方唯一一组 3 个 `data-q` 按钮**（`Tylenol Extra Strength` / `Paracetamol` / `Tylenol Extra Strength 960 mg/30 mL`；若需「Tylenol 500 mg」先验证有结果）；`u1guide` 内旧 Try 可保留在下方说明（第二屏，不算重复首屏）或一并去掉；`HOME_EXAMPLES["*"]["quick"]` 的 dict 链接若改作任务区 US→CN 链接可继续复用 `home.try_cross`。
- **RV8 → RV18**：Advanced 里只删 `#country` 块，保留 `#src` 与整个 `<details id="ctrydetails">`；目标国家始终在搜索行可见，无需展开；默认 All + `MORDER_JSON` 语言序（i18n.js 24360–24373）已满足「按语言置顶」，可选在 Python 侧按 `MORDER_JSON[code]` 静态排序去闪动。
- **RV4**：见 5.2，已由现有 `langTarget` 覆盖；本次不改 URL 契约。
- **RV15 / RV16 / RV21 / RV23**：RV16（P1）三步条细化：P0 把现有 `.flow3` 从 `.home-rest` 首个移到示例后（视觉更近搜索框），不新造步骤文案；RV21（P1）折叠类别/市场：P0 先把 `.catquick`/`.homeupd` 移到下半部，不折叠；RV23（P1）常见任务真实流程：P0 先给 3 个可用链接/按钮（US→CN 深链、包装文字示例 `data-q`、类别页），后续替换为专用任务页。
- **RV9**：`logo-zh` 硬编码中文副标题在非 zh 页面已由 `html:not([lang="zh"]) .logo-zh{display:none}`（9571）隐藏；首页再在 `HOME_HERO_CSS` 强制 `.logo-zh{display:none}`，彻底避免非中文首页出现中文副标题（无需新 i18n 键）。
- **RV2**：本次不重写 `data-lang-block` 多语 DOM；只把首页首屏范围收窄，多语块问题另单处理。

---

## 6. 实施步骤（改哪些函数/顺序，等 v1.2.15 commit 后）

1. **i18n（先做，便于构建自检）**
   - 改写 11 语 `hero.title`、`hero.cta`（`UI_I18N` en/es/zh/zh-Hant + `FR_I18N` + `KO_I18N`/`JA_I18N`/`CS_I18N`/`LV_I18N`/`NB_I18N`/`MS_I18N`）；
   - 改写 `home.ph`（`I18N` en/es/zh + 6 全键表 + `FR_I18N` + `data/i18n_zh_hant.json`）；
   - 新增 5 键（`home.target_label`、`home.tasks_title`、`home.task_us_cn`、`home.task_pack`、`home.task_browse`）到 `UI_I18N` 四语 + 6 全键表 + `FR_I18N`（若走现有字典）；不新建顶层 `*_I18N` 表；不动 `deploy/i18n_check.py` 白名单（除非 en/es 同形）。
2. **`HOME_HERO_CSS`（20901–20994）**：按 §3 替换旧 hero/搜索/移动端规则；追加固定语言胶囊与 `has-q` 底角规则、grid 搜索行、`.target-country`、`.home-tasks`；保留 `prefers-reduced-motion`；不动全局 `CSS` 字符串。
3. **`page()` home_hero 分支（16139–16151）**：header 去掉 `_hero_nav_html(prefix)`；保留 logo + `_shell_right(prefix, sw, lang, hero=True)`（结构不变）；可选给首页 `home-hero` 类已有。
4. **`build_index_page()`（20997–21113）**：
   - 21003–21021：移除 `.hero-label` 可见 label（换 `label.sr-only for=q`），`input#q` 的 `data-ph`/placeholder 改 `home.ph`；在 `.sb-field` 后插入 `select#country.target-country`（含 `market_options`，`aria-label`/`data-i18n-aria="home.target_label"`）；保留 `#qgo`/`#ac`/`#meta`/`#pickbar`；去掉或改写 `hero-try`；把 `ol.flow3` 移到 `.hero-search` 内示例之后；`.tryrow` 用 3 个 `data-q` 按钮（新 helper `_home_p0_examples(lang)` 或直接写死药名原文；药名不需翻译，label 复用 `u1.try`）。
   - `.home-rest`：结果槽（`#srcnote/#identity/#targetbar/#f2hint/#out/#report`）放最上；再加 `home-tasks`；`#u1guide` 保持原块；`.catquick`；`{{recent}}`；新增 `.home-bottom`（覆盖声明 `.notice` + 底部链接 + 原 `_hero_nav_html(prefix)`）；`#loadhint`。
   - 21039–21049 `#ctrydetails`：删掉 `label[for=country]`+`select#country`，只留 `#src` 及 label；保留 `id="ctrydetails" class="mf-details advfilter ctry-details"`。
   - 21084–21104 循环：`{examples}`/`{pack_examples}` 替换为新示例 helper 输出；`@@HERO_PH@@` 取 `home.ph`；`@@HERO_TITLE/CTA@@` 继续由 `hero.title/hero.cta` 直出。
5. **`app.js` 字符串**：13706 `setH1('', 'home.h1')` → `setH1('', 'hero.title')`（或同步改 `home.h1`）；其余 JS 不改。若要 has-q 时进一步压 chrome，可在 `render()`/`startSearch()` 已有 `has-q` 类上由 §3 CSS 完成，无需新 JS。`HOME_EXAMPLES` 可保留旧数据或精简，`_sample_buttons` 继续给任务区/说明区使用。
6. **清理死 CSS（可选但建议）**：`#ctrydetails .ctry-panel` 两列 `#country` 网格（11019–11030）改为只留 `#src` 单列；`#country` 相关的 `updateCtryLabel` 逻辑保留（ctryLabel 不存在即 no-op，不动 JS 风险最小）。

---

## 7. 验证清单（实施后由 frontend 自验；生产构建/发布仍归 release）

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $py -m py_compile site/build.py                                  # 语法
& $py deploy/i18n_check.py                                         # FAIL 0；新键 11 语齐全、release notes 不变
& $py -m unittest tests.test_longtail_langs -v                     # 长尾 9 条 ?lang= 契约不变
& $py -m unittest tests.test_markets_registry -v                   # 不回归
$env:SITE_OUT='.tmp\home-p0'; & $py site/build.py                  # 只允许显式 SITE_OUT 临时目录；等 == done ==
& $py deploy/first_screen_check.py --dist .tmp\home-p0 --json .tmp\first-screen\home-p0-after.json --baseline .tmp\first-screen\after-data3.json
# 逐项看 home 390x844 / 768x1024 / 1440x900 / 2560x1440：AFCR ≥0.30、chrome ≤0.35、#q top≤0.40、overlay ≤0.20、无 overflow、字号不回退；同时确认其余 5 页型 24 扫描无回归
```

- **首屏前后数字**（写入报告 before/after）：before 见 §1.7（390：AFCR .918/chrome .206/top .280；1440：AFCR 1.000/chrome .080/top .357）；after 目标：390 AFCR ≥0.30（预计 >0.8）、chrome ≤0.20、`#q` top ≤0.32、按钮完整可见；1440 AFCR ≥0.8、chrome ≤0.08、`#q` top ≤0.30。`--baseline` 比较无退化。
- **三语抽查 + 11 语**：`/`、`/zh/`、`/es/`、`/zh-hant/` 等 11 个首页 `#h1` 文本 = 新短句、placeholder = `home.ph`、按钮 = `hero.cta`；无 `hero.*`/新键裸露；`/es/index.html`、`/fr/index.html` 等静态副本 head 的 `.lname` 正确。
- **交互冒烟**（本地 `serve.py` 或临时 dist）：`?q=Tylenol&country=CN&src=US` 深链直达结果且 `#country` 选中 CN；在首页键入/点示例/回车/点按钮都出候选；用键盘 Tab：`#q`→`#country`→`#qgo` 顺序、select 可用、按钮可 Enter/Space；选国家立即重新出「当地记录」并更新 URL `?country=`；清空查询后 H1 回新标题；`html.has-q` 时固定语言按钮不遮 `#q`/标题且可点。
- **语言按钮**：1440/390 首屏右上（固定）可见可点；点开列出 11 语；`?q=Tylenol&country=CN` 下切到中文/英文：落 `/zh/index.html?q=…&country=CN` / `/en…` 保留 query 与 hash、`localStorage.lang` 生效、页面语言与标题一致；中文折叠态只显示「🌐 简体中文 ▾」；`/zh/` 直接加载仍正常；`?lang=zh` 深链仍按 `LANG_PICK_JS` 生效。
- **回归**：全量 build 后 `A/A'`（同输入 0 差异）；A/B 预期：首页 4 份（root+`/zh/`+`/es/`+`/zh-hant/` 等）+ 各顶层页（i18n 字典值变化/`BUILD_V` 变化带来的 `?v=` 变化）+ `assets/i18n*.js` + `assets/app.js`/`boot.js`/`style.*` 之类少量 assets；**长尾六类（name/drug/combo/maker/atc/cat）HTML 0 差异**（因只改 `HOME_HERO_CSS` 与首页模板/字典值，未改全局 `CSS`、未改 `LONGTAIL_LANGS`/boot.js；若改通用 `#ctrydetails` 规则务必确认只命中首页）；`deploy/verify_live.py --base https://drugcrossref.com --expect-version <新版本>` 发布门槛由 release 执行（含 `hero-direct-text`、`homepage-appjs`、`longtail-lang-switcher`）。

---

## 8. 风险 / 未支持点 / 备注

1. **固定语言按钮 vs sticky 搜索条**：`html.has-q` 时 `.searchwrap` 在移动端 sticky top:0（10377–10380）；固定右上胶囊若不动会在滚动后盖住搜索行/`#q`（`must_not_cover=['#q']` 可能判遮挡）。§3 用 `html.has-q` 时把固定按钮挪到底角（移动端 `bottom:calc(64px + safe-area)` 避开 56px tabbar）规避；需实测 overlay ≤20% 且不压 `#q`/结果首屏关键内容，必要时 has-q 时把按钮改为 `position:absolute` 回页头（仍可点但不固定）。
2. **`#country` 搬出 `#ctrydetails` 的连带**：`updateCtryLabel()` 无 `ctryLabel` 时 no-op，`ctry.closest('details')` 为 null 不会自动展开 Advanced（正好）；`f19RememberCountry` 沿用 `dsh.country` 本地记忆——若希望每次纯默认 All 需另行产品决策（建议保留）。`#ctrydetails` 网格 CSS（11019–11030）需同步清理，否则 `#src` 会挤到第二列。
3. **`home.q_ph` vs `home.ph`**：首页 placeholder 现在取 `home.q_ph`（V019_I18N 9 语 + NB/MS）；本方案切到已有 11 语 `home.ph` 并改文案，需同步 `data/i18n_zh_hant.json` 的 `home.ph`（否则 zh-Hant 仍是旧「商品名 / 通用名 / 俗稱 / 包裝上的一行字」）；`home.q_ph` 保留（旧文案/示例不再显示但不破坏键）。
4. **清空查询回旧标题**：不改 `app.js:13706` 或不改 `home.h1` 就会在清空后看到旧 `home.h1` 文案（与 H1 新短句不一致）；已在实施步骤列明改 `setH1('', 'hero.title')`。
5. **`verify_live` H1 门禁**：`hero-direct-text` 要求 H1 直出非空且可见文本不含 `hero.*` 键名；保留 `id="h1"`、`data-i18n="hero.title"`、构建期 `@@HERO_TITLE@@` 替换即可；新增 `home.target_label` 等若用 `data-i18n-aria`，需确保 11 语存在（`_assert_i18n_complete` 与 i18n_check 会拦）。
6. **首屏 `items` 与 AFCR**：当前 baseline 首页 items=0（hero 撑满屏）；缩小 hero 后 `.catgrid a` / `.updlist li` 可能进首屏（items>0 是改善）；但 `.notice` 属 chrome，务必保持在底部；`flow3`/示例是 content 不是 chrome。若 390 测得 chrome >0.35 或 AFCR <0.30，优先减少 hero 上 padding/字号（不动正文 16px 底线）或把 `u1guide` 折进 `<details>`（其目前默认可见，占第二屏，不进首屏不计 chrome，但会推后热门类别）。
7. **未验证/未做**：未 build、未改任何代码、未跑首屏脚本；上述首屏 after 数字为按 CSS 高度推算，实施后必须以 `SITE_OUT` 真实构建 + `first_screen_check.py` 实测为准；`Tylenol 500 mg` 是否命中需实测（方案用已验证的 `Tylenol Extra Strength` / `Paracetamol` / 包装行）。本方案只覆盖首页 P0；RV16/RV21/RV23 的后续增强、RV19/RV24 结果页不在本次范围。
