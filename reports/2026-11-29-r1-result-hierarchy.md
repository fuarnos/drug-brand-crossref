# v1.2.10 · R1 结果页层级重构（用户 2026-11-26 走查）

- 日期：2026-11-29（北京谷段）｜工位：**frontend**（`task-5`）｜目标版本 **v1.2.10**
- 需求原文：`docs/谷段需求队列.md`「R1 [P0] 结果页层级重构」
- 范围：`site/build.py`（结果页壳 / CSS / `assets/app.js` / 11 语 i18n 注入）、`CHANGELOG.md`、
  `data/release_notes_i18n.json`、`docs/img/`、本报告
- 不碰：长尾六类页 HTML（REL8：`?lang=` 恒 9 条、逐字节 0 差异）、`etl/`、`db/`、`data/drugs.db`；
  不写 `site/dist`、不 commit、不发布

## 0 结论（先行）

1. **三层固定顺序落地**：结果区 = ①「你查的是 `原名 · 市场`」卡（多剂型/规格就在这里选）→
   ②「想查哪里 [中国大陆 ▾]」可搜索下拉（替掉一排国家按钮）→ ③「中国的相关记录」列表。
   走查 `?q=Tylenol+Extra+Strength&src=US&country=CN` 三块顺序、规格选择、换地区原位刷新、复方分组
   与「多了哪些成分」全部符合；**厂商不再出现在商品名列**（新列表 0 处，旧表也改为独立小字行）。
2. **加载态一致**：加载时「你查的是」卡保留不动，结果区原位显示「正在查找中国的记录…」
   （截图 `docs/img/r1-loading-20261129.png`）；`candidate 1 of 180` 这种与地区对不上的计数已移除。
3. **长尾 HTML 0 改动**：六类抽样 136 页 sha256 **0 差异**、`?lang=` 仍恒 9 条（REL8 门禁与单测均 PASS）。
4. **自验全绿**：临时构建 `== done ==`（build `3646139578`，362,129 文件 / 3,451.4 MB）；
   `ci_checks --fast --dist .tmp/frontend-v1210` **PASS 10 / FAIL 0 / SKIP 5**；
   `i18n` **FAIL 0 / WARN 39（存量不变）**、最新版 v1.2.10 译文齐（98 版 / 388 条）；
   首屏守卫改前/改后各一次（见 §5，报告模式）。
5. **1 处已知退化**（报告模式、不阻塞）：390 结果页首屏条目 **5 → 4.5**（阈值 5）——固定的
   身份卡 + 选择器新增 141px；其余视口均 ≥7.5 条（2560 16 条）。详见 §5。

## 1 改了什么（实现位置）

| 位置 | 改动 |
|---|---|
| `site/build.py` · 结果页壳 | `#identity` 后新增 `#targetbar`（三层容器）。首页 hero 里旧的 `.mkchips`（一排国家按钮）与 `mkopen` 链接删除；结果页隐藏旧的「各国叫法」chip 条与「哪条配方」问答块（两处入口已由新卡与下拉替代） |
| `site/build.py` · `assets/app.js`（内联常量） | 新增 R1 渲染层：`r1Anchor`（你查的是哪条）/ `r1CardHTML`（含剂型·规格 chips、多配方候选 chips、可展开的「不可互换」说明）/ `r1WhereHTML` + `r1MkRender/r1MkApply`（可搜索下拉，键盘 ↑↓/Enter/Esc）/ `r1RecordsHTML`（按**成分 id 集合**分组：全部一致 / 含额外成分的复方 / 只共享部分成分）+ `r1RowHTML`（药名 → 成分·规格·剂型 → 厂商）/ `r1NameOnlyHTML`（商品名列只放药名）/ `r1LoadingHTML`（加载态卡）。`render()` 只在选了目标市场时用新列表替换旧表，未选市场仍走原扁平表（不丢原有信息）；`startSearch()` 加载态按是否选市场分流 |
| `site/build.py` · CSS | `.r1card/.r1where/.r1combo/.r1grp/.r1row/.r1spec/.rowmk` 等样式（只用边框/空白分层，不叠第二层底色）；390 上卡内标题单行省略、工具条与间距收紧；已去掉 390 上「结果页隐藏身份卡」的旧规则 |
| `site/build.py` · i18n | 新增 `R1_I18N`（13 键 × **11 语**）并在 `_install_nb_ms()` 之后注入（`_install_r1_i18n`），键集与 en 零差集；构建期 `_assert_i18n_complete` 通过（760 键 × 11 语） |
| `CHANGELOG.md` | 顶部 `## v1.2.10 — 2026-11-29`（4 条用户能感知的变化） |
| `data/release_notes_i18n.json` | v1.2.10 条目 11 语 × 4 条；`_meta` 97→98 版 / 384→388 条（LF 行尾保持，其它版本逐字节不动） |

## 2 验收对照（①–⑦）

### ① 走查 `?q=Tylenol+Extra+Strength&src=US&country=CN`

本地 `python -m http.server` 起 `.tmp/frontend-v1210`，MCP 浏览器实测（1440×900，zh）：

| 检查 | 结果 |
|---|---|
| 三块顺序 | DOM 顺序 `#identity` → `#targetbar` → `#out`；`你查的是 Tylenol Extra Strength · 美国 · US` → `想查哪里 [中国 · CN ▾]` → `中国的相关记录` |
| 多规格在此选 | 卡内 3 个 chips：`片剂 500 mg` / `胶囊 500 mg` / `液体 960 mg/30 mL`；点「胶囊」后 `aria-pressed` 切换、副行变 `对乙酰氨基酚 · 胶囊 500 mg`，卡片与结果区不跳转 |
| 换地区原位刷新 | 下拉输入 `日本` → 只剩 `日本 · JP` → 点选后 URL `country=JP`、结果区变 `日本的相关记录`（31 / 13 条），**身份卡仍是「美国 · US」**（同一位置始终对同一地区） |
| 复方分组 + 多了哪些成分 | `中国的相关记录` → `全部活性成分一致 156 条记录`；`含额外成分的复方 24 条记录`（例：`对乙酰氨基酚 + 氯苯那敏 + 伪麻黄碱 复方 — 多了 氯苯那敏 / 伪麻黄碱`；日本侧 `多了 曲马多`）；只共享部分成分的另起一组（如需要时出现，文案沿用 `same.related`） |
| 厂商不在药名列 | 每行第一眼是当地药名（`对乙酰氨基酚 无商品名` / `アンヒバ坐剤小児用200mg`），下一行 `成分 · 规格 · 剂型`，最后一行 `厂商 · …`；`#out .r1name` 中含「厂家/Manufacturer」计数 **0** |
| console | **0 errors**（2–3 条 warning 全是 `goatcounter: not counting because of: localhost`，本地预览预期） |

### ② 多语抽查（zh / en / es + 当地 ja / ko）

| 语言 | 卡标题 | 「想查哪里」 | 分组标题 | 行内「多了」 |
|---|---|---|---|---|
| zh | 你查的是 … · 美国 · US | 想查哪里 | 全部活性成分一致 / 含额外成分的复方 | 多了 氯苯那敏 / 伪麻黄碱 |
| en | You searched … · United States · US | Look up where? | Same active ingredients / Combinations with extra ingredients | also contains … |
| es | Has buscado … · Estados Unidos · US | ¿Dónde quieres buscarlo? | Mismos principios activos / Combinaciones con ingredientes adicionales | además contiene … |
| ja | 探した薬 … · アメリカ · US | どこで調べますか？ | 有効成分がすべて一致 / 追加の成分を含む配合剤 | 追加成分 … |
| ko | 검색한 약 PANADOL · 호주 · AU | 어디에서 찾을까요? | 모든 활성 성분이 같음 / 추가 성분이 있는 복합제 | 추가 성분 … |

各语言切换后 console 仍 **0 errors**；11 语键集由构建期 `_assert_i18n_complete` 硬拦（760 键 × 11 语）。

### ③ 首屏守卫（改前 / 改后，报告模式）

命令：

```powershell
& $py deploy/first_screen_check.py --dist site/dist --json .tmp/frontend-v129/first-screen-before-v1210.json
& $py deploy/first_screen_check.py --dist .tmp/frontend-v1210 --json .tmp/frontend-v129/first-screen-after-v1210.json
```

| | 改前（v1.2.9 产物） | 改后（v1.2.10） |
|---|---|---|
| 24 次扫描 | 1 组不达标 / 共 1 项（WARN 0） | 2 组不达标 / 共 2 项（WARN 0），不稳定 0、疑似 0 |
| results 390 条目 | 5 | **4.5**（唯一新增未达；阈值 5） |
| results 768 / 1440 / 2560 | 12.5 / 10 / 20 | **9.5 / 7.5 / 16** |
| results 390 chrome 占比 | 0.253 | **0.226**（更好） |
| coverage 390 条目 | 3.5（存量未达） | 3.5（存量，未恶化） |
| home / name / drug / atc 四项 | — | **逐项与改前完全相同**（无退化，读数确定性 OK） |
| 字号 / 主操作 | 全站达标 | 仍全站达标（无 `min_body_font` / `primary` 失败） |

结论：新列表是「药名 + 成分·规格·剂型 + 厂商」三行（旧表一行），条目数必然下降；390 差 0.5 条，
原因是固定的三层（卡 141px + 选择器）占用首屏。属**报告模式**、不阻塞发布，已写进缺口。

### ④ CI 与 i18n

```powershell
& $py deploy/ci_checks.py --fast --dist .tmp/frontend-v1210     # 15 项：PASS 10 / FAIL 0 / SKIP 5（57.6s）
& $py -m unittest tests.test_longtail_langs                    # 9 tests OK（0.74s）
& $py deploy/i18n_check.py --json .tmp/frontend-v129/i18n-v1210-final.json
```

- `ci_checks --fast`：**0 FAIL**；`unittest:longtail-langs` PASS（REL8 回归接进 CI 的既有 job）。
- `i18n`：**FAIL 0 / WARN 39**（与 v1.2.9 基线相同，无新增）；最新版 v1.2.10、`latest_ok=true`、
  98 版 / 98 版、缺 0 版。

### ⑤ 长尾六类 0 差异（REL8）

```powershell
& $py .tmp/frontend-v129/longtail-diff-v1210.py
```

```
  name    24 页 / 差异 0 / ?lang= 项数 [9]
  drug    24 页 / 差异 0 / ?lang= 项数 [9]
  combo   24 页 / 差异 0 / ?lang= 项数 [0, 9]   # stub 页无页头壳（0），展开页 9，与线上同口径
  maker   24 页 / 差异 0 / ?lang= 项数 [9]
  atc     24 页 / 差异 0 / ?lang= 项数 [9]
  cat     16 页 / 差异 0 / ?lang= 项数 [9]
合计 136 页 / 差异 0
```

口径：六类按文件名排序等距抽 24 页（`cat` 全站仅 16 页全取），`.tmp/frontend-v1210` vs 现
`site/dist`（v1.2.9 产物）逐字节 sha256。本版只改顶层页 / CSS / JS，长尾页模板未动。

### ⑥ 临时构建

```
$env:SITE_OUT='.tmp/frontend-v1210'; & $py site/build.py
build version: 3646139578
== done ==  →  362,129 文件 / 3,451.4 MB；drug 16,350 / name 163,379 / combo 9,399（+stub 11,716）/
              maker 15,213 / product 144,000；core.json 68.0 MB；sitemap 230,449 URL（5 片）
i18n 全语一致: 760 keys × 11 语言
```

### ⑦ 截图（before / after）

- `docs/img/r1-before-20261129.png` — v1.2.9 线上同版产物（`site/dist`）走查页：身份卡是
  `candidate 1 of 180 · 对乙酰氨基酚…`，下面一排 `US/GB/CA/…` 按钮，结果表「Product name」列
  显示 `Manufactur…`（厂商混进药名列），右侧 Actions 被挤出屏幕。
- `docs/img/r1-loading-20261129.png` — v1.2.10 加载态：卡（你查的是）+ 想查哪里 + 「正在查找中国的记录…」。
- `docs/img/r1-after-20261129.png` — v1.2.10 结果页：三层顺序、规格 chips、可搜索下拉、
  「中国的相关记录」+ 分组 + 三行记录（药名 / 成分·规格·剂型 / 厂商）。

## 3 与需求逐条对照

| 需求 | 落地 |
|---|---|
| ①「你查的是 `原名 · 市场`」卡，多规格在此选剂型/规格 | `r1CardHTML`：标题 + 成分副行 + 剂型·规格 chips；多配方（同一名称对应不同成分集合）时同卡再问「哪条是你的？」（候选 chips），不另起一屏 |
| ②「想查哪里 [中国大陆 ▾]」全名 + 可搜索下拉 | `r1WhereHTML`：`<label>想查哪里</label>` + combobox（输入即筛，国家名/代码/英文名都能搜；键盘 ↑↓/Enter/Esc）；「更多筛选」展开原有高级筛选（来源市场等） |
| ③「中国的相关记录」：药名第一眼、成分/规格/剂型次行、厂商次要；同成分排前、复方另组标额外成分 | `r1RecordsHTML`：按成分 id 集合分三组（一致 / 额外成分 / 部分相同），行 = 药名 → 成分 · 规格 · 剂型 → 厂商；额外成分行内标「多了 X / Y」（11 语） |
| ④ 加载期保留原药卡 + 结果区原位「正在查找…」 | `startSearch()`：选市场时渲染 `r1LoadingHTML` + `.r1loading`，不出骨架；`render()` 在「分片已到、core 未到」时也用原位加载提示，避免先铺一张各市场的表 |
| ⑤ `candidate 1 of 180` 与地区不一致 | 旧标题与计数整体移除（新卡不再有「第 N 条 / 共 M 条」）；候选集/记录数只在各分组标题里按当前地区给出 |
| ⑥ 厂商名混进 Product name 列 | 新列表用 `r1RowHTML`（厂商独立行）；旧扁平表 `flatRowHTML` 改用 `r1NameOnlyHTML` + `.rowmk` 小字行（无商品名 → 成分名 +「无商品名」） |
| 不碰长尾页 HTML（REL8） | §2⑤：136 页 0 差异、`?lang=` 恒 9；只动顶层页 / CSS / `app.js` |
| 三语 + 11 语键集 | `R1_I18N` 13 键 × 11 语，构建期 760 键 × 11 语全等；抽查 zh/en/es/ja/ko |

## 4 如何复跑

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:SITE_OUT = '.tmp/frontend-v1210'; & $py site/build.py                    # 到 == done ==
& $py deploy/ci_checks.py --fast --dist .tmp/frontend-v1210                    # 0 FAIL
& $py deploy/first_screen_check.py --dist .tmp/frontend-v1210 --json .tmp/frontend-v129/first-screen-after-v1210.json
& $py .tmp/frontend-v129/longtail-diff-v1210.py                                # 136 页 0 差异
& $py -m http.server 8001 --directory .tmp/frontend-v1210                      # 浏览器走查
#   http://127.0.0.1:8001/?q=Tylenol+Extra+Strength&src=US&country=CN
```

（`.tmp/frontend-v129/first-screen-before-v1210.json`、`.../after-v1210.json`、
`.../longtail-diff-v1210.json` 为本报告数字的原始 JSON；`.tmp` 不入库。）

## 5 缺口 / 风险 / 需要 release 注意

1. **390 结果页首屏 4.5 条 < 5（阈值）**：三层是用户要求的固定结构（卡 + 选择器 + 三行记录），
   390 首屏天然放不下 5 条；已把卡标题压成单行、工具条与间距收紧（chrome 0.253 → 0.226）。
   判定为**报告模式**（v0.10.3 起才阻塞），不拦发布；若以后要硬达标，需要去掉卡副行或把「更多筛选」
   移入卡内（会牺牲一部分可读性），留待 Lead/用户拍板。
2. **未跑全量 `ci_checks`**（含 ui-surface / first-screen / trilingual / check_data 三套 Chrome）——
   按分工归 `release` 发布前执行；本工位只跑 `--fast`（`--dist` 指向新产物）。
3. **`ui-surface`（嵌套同色）未在本工位跑**：新组件只用边框分层（chip 底色用 `--bg`，卡是 `#fff`），
   按现有规则不应触发；release 全量 CI 会复核。
4. **额外成分名**取「该成分第一次出现的本语言写法」；个别来源只有英文名时（如某些韩国成分）会显示
   英文 INN——与现有产品名不做机器翻译的口径一致，不是新缺口。
5. **无商品名行**第一眼显示成分名 +「无商品名」：这是「本地药名」在 CN 等市场的实际形态
   （数据里确实没有商品名），不是把成分当商品名。
6. 未改 `site/build.py` 的页面生成逻辑之外的东西：长尾模板、索引字段、排序规则、碰撞视图均未动。
7. 未 commit / 未写 `site/dist` / 未发布；`CHANGELOG` 与 11 语 notes 已就绪，release 可直接构建。
