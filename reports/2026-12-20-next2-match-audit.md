# NEXT-2 搜索结果「为什么命中」只读审计与设计（2026-12-20）

> 只读审计：未 build、未写库、未改代码、未发布。范围 = 工作区 `site/build.py` 内联客户端 JS、`lib/search.py`、`site/dist/assets/app.js` 抽查、只读 `data/drugs.db`。
> 口径现查：`product` 736,189；`product_name` 950,207；trade/inn 名称键 366,047；含 >1 成分的名称键 86,427；`alias_all` 1,413 条（有 `substance_id` 1,379）；已启用语言 11。

## 结论（先行）

1. **队列基线与现码不一致**：普通名称查询当前**既不显示解析条，也不显示 `Match` 列**。`matchLabel` 只算了一个整次查询的局部变量，算完没有插入 DOM；`Match` 只在 CSV/TSV 导出的表头里。ATC/大类查询才显示解析条，且写死为 `atc`/`category`，不是逐行档位。
2. 逐行档位其实还在：`hits` 的三元组 `[score, tier, entry]` 每行带 `tier`，但扁平表在 `x[2]` 处丢掉它；R1/F19 目标市场表是另行按成分重扫的。**直接名称命中可零改库做逐行理由；目标市场行必须换一套“成分关联”理由，不能沿用名称档位。** 且 R1 现 same 分组（13591）只判集合等长+有交集、非严格相等，不能直接当理由真值。
3. 当前数据能可靠推出：名称匹配方式（逐行）、俗称/同物异名线索、ATC/大类、目标市场行的成分集合关系、目标市场范围。**不能可靠推出**：「商品名 vs 通用名」角色（索引只有“该条含商品名”的 `t`）、逐行/逐市场/逐产品“规格一致”或“剂型一致”（`s`/`f` 是全名称聚合且截断）。
4. 建议自研一个无依赖的纯函数式 `whyBits(e, trace)`：**扩展现有 `parse.match.*` 词表 + 逐行短句/徽章**，不新增第二套“匹配分”。v1 先发直接名称命中 + 俗称 + 目标市场成分关联；规格只写“名称级聚合有该规格记录”，不写“规格一致”。不需要 npm / 外部组件。

## 1. 现状盘点

### 1.1 客户端检索（主站实际路径，`site/build.py`）

| 环节 | 现行为（行号） |
|---|---|
| 查询切分 | `splitDose(q)` 11477–11495：切数值/单位/浓度（`mg|mcg|µg|ug|g|ml|iu|%|万单位`），返回去剂量后的名称与 `st`；`parseQuery` 12346–12353：`name/dose/form`，`form` 仅按词表子串识别，供展示，**不参与候选筛选或评分**。 |
| 归一化/档位 | `norm` 11465–11475：繁转简、NFKC、小写、去重音/空白；`tier(nq,k)` 11509–11520：`exact` 1.0 → `compact`（去空格）0.95 → `prefix` 0.80 → `contains` 0.70 → `fuzzy` 0.55；`contains` 汉字≥2、其它≥4 字，`fuzzy` 长度≥4。 |
| 候选收集 | `collectHits` 12742–12803：派生候选先取精确/连写/前缀/包含/拼音；**只有首轮 0 命中才做拼写容错**；俗称走回退分支的 `byNick → tier='nickname'`（12785–12790）。`addHit` 12747–12750 的“规格加分”只检查 `e.s` 字符串是否以首个数字+空格开头（忽略单位），不是规格过滤；`form` 连加分都没有。 |
| 整次查询档位 | `render` 13786–13791 的 `matchKey/matchLabel`：有 `nicks` 一律 `nickname`，否则 `fuzzyUsed` 一律 `fuzzy`，否则取 `hits[0][1]`；`countryView` 追加 `country`。**这就是整页一个档位；且之后未被任何 HTML 使用。** `grep 'parseBarHTML('` 仅 4 个调用点：12875、12956、13005、13038，全是 ATC/大类。 |
| 普通结果表 | `flatTableHTML` 12143–12160 列 = 产品/成分/规格与剂型/市场/操作；12148 只传 `x[2]`，**tier 丢失**。`f19TargetTable` 12058–12071 同样无 tier。`r1RecordsHTML` 13572–13618 在目标国全表重扫，按成分集合分组（same / extra / part），行里没有名称档位。**另发现 13591 的 same 只判 `eids.length===aset.length`（此前仅要求至少一个交集）：同为 2 个成分但换了 1 个也可能进 same；理由层必须重算严格集合相等，不能抄该分组结论。** |
| 分组结果表 | `resultsTableHTML` 11950–11954 列 = 成分/剂量/品牌/厂家；供 ATC/大类/旧分组路径，无 Match 列。ATC 解析条显示 `parse.match.atc` + 代码；大类显示 `parse.match.category` + 大类名与类别说明（12870–13100）。 |
| Match 唯一现身处 | `exportRows` 11771–11780：把 `LAST_DISPLAY` 每行的第二项 `tier` 原样写到第 7 列；`exportHeader` 11789–11792 用 `res.col_match`。即 CSV/TSV 才有这个“匹配方式”列；旧目标国视图 13775 会把整组 `display` 的 tier 写成 `country`，也不是名称匹配。 |

### 1.2 Python 检索层（`lib/search.py`，CLI/测试用，不是主站当前渲染）

- `SearchResult` 229–244：`query/norm/strengths/cards/note/alias/aliases/confused/match_source/match_detail`；`match_source` 为 `atc` / `category` / 全为异名追加时的 `inn_alias`；`match_detail` 才有 ATC 码、大类匹配元数据、异名组信息。
- `Card` 200–217：`key_id/brand/country/substances/strengths/dosage_form/status/release/n_products/collision/score/tier/product_id/match_source`。`tier` 是名称档位；`inn_alias` 卡另有 `match_source='inn_alias'`。卡是“名称×国家×成分组合×剂型×释放”的聚合，不是单包装。
- `_resolve_keys` 390–444：`exact/compact/prefix/contains`；仅零命中且拉丁查询时试 `pinyin`；长度≥4时若命中数 <5 还会加入 `fuzzy`（429–439）——与客户端“首轮已有命中就不模糊”不同。`TIER` 63–67 另含 `nickname`、`inn_alias`、`atc`、`category`。
- 分路：`_search_alias` 650–706 → `tier='nickname'`；`_alias_expand` 476–544 → 追加卡 `tier/match_source='inn_alias'`；`_search_atc` 1118–1139 与 `_search_category` 1141–1171 写 `match_source/detail`。`_score_card` 796–819 分别算名称/国家/规格/剂型/释放分后只留总分，**没有把逐项命中依据带出**。
- 结论：lib 与 client 的档位词汇相近但候选/回退条件不完全相同；理由必须由各自检索过程产出，不能从另一端或分数反推。

## 2. 每行手里有什么、能推出什么

| 字段（索引 `CORE_FIELDS` 23752–23755；建条目 16816–16860） | 事实/粒度 | 可自动推出 | 缺口/限制 |
|---|---|---|---|
| `k`, `d`, `t` | 归一化键、显示名；`t=1` 只表示该条**含任一** trade 名（16836–16837） | 逐行名称档位；`t=0` 可称登记通用名/无商品名 | 不能由 `t=1` 断定本次命中“商品名一致”；DB 有 2,078 个 key 同时有 trade 与 inn 名，索引无 key 角色 |
| `x`, `xz`, `v`, `vs`, `nc`, `cu` | 成分名（最多显示 6）、中文名数组、单/多成分 id（16820–16839）；`vs` 多成分集合 | 多成分识别（以 `r1SidSet` 的 id 集合为准）、名称未收录成分、R1 的目标行 same/extra/part、别名映射目标 | 直接名称命中时 `x` 是“该行含什么”，不是“为什么命中”；无“查询=成分”的独立证据 |
| `c` | 该名称所有产品的登记市场数组（16819） | 该名称登记于哪些市场；目标市场范围；R1 按 `c.includes(target)` 取行（13584） | 不是“国家字段匹配”。国家是独立筛选/展示范围；没有从查询词解析国家的规则 |
| `s`, `fs`, `f` | 全名称的规格串（最多 6）、剂型×规格（最多 3 组×每组 3 个）、剂型或 `multi`（16826–16833、17384–17396） | 仅能判断“该名称聚合记录里**出现过**该字面规格”；多剂型可见 | 无国家/产品对应（跨市场聚合）；截断；浓度/复方/剂型映射有限，不能证明“本行产品规格/剂型一致”，也不能由缺失断言不存在 |
| `rl`, `l`, `n`, `m`, `ml`, `eo` | 释放码集合、碰撞级别、产品数、厂家、导出标记（16834–16858） | 已有碰撞/警示/厂家展示 | 不用于匹配解释；不能拿 `collision` 充当为什么命中，也不得改它的推导 |
| `db` + `detail-*.json` | 懒加载桶，最多 12 条产品级行：`product_id,country,brand,pack,status,release,strength,mah,source`（`etl/build_detail_buckets.py` 96–98） | 展开后可见产品级证据 | 按市场轮转截断，非全量；不适合默认逐行加载（体积/网络）；只证明存在，不证明不存在 |
| 别名 JSON（`load_aliases` 16908–16926 + 同物异名 17032–17047） | `a/n/v/i/x/k/cf/hint/src/su/c/np`；`k` 有 folk/legacy/misnomer/slang/abbrev/class/synonym 等，`cf` 为 confidence | “俗称/异名 → 目标成分”、类型、出处、是否多候选映射 | 客户端把所有映射命中笼统记作 `nickname`；须按 `k/cf/映射数` 细分，不能都写成确定“商品名一致” |

**三组只读样例（`cli.py` 现跑，lib 结果，不代表浏览器 DOM）**

| 查询（命令 `& $py cli.py "<q>" --limit 5`） | 现查结果 | 对解释的含义 |
|---|---|---|
| `Tylenol 500 mg` | `norm='tylenol'`, `strengths=[('500','mg')]`；第1条 SG `TYLENOL FILM COATED TABLETS 500MG` = `exact`（该键仅 SG 1 个产品、500 mg tablet）；随后 US/CA `TYLENOL EXTRA STRENGTH` = `prefix`。 | 整页 `matchKey` 若取首行 `exact` 会把随后 prefix 行一起说成精确；必须逐行取 `hit[1]`。查询规格仅证明 SG 精确键的那个产品；不能拿聚合 `s` 把别的行也说成“同规格”。 |
| `泰诺` | 3 条 `exact` 均为 4 成分复方（Acetaminophen + Pseudoephedrine + Dextromethorphan + Chlorphenamine），tablet/liquid/unknown 各一组；随后 `泰诺林` 等 `prefix`。 | 不能写成单一“成分一致”；更要显示“含 4 种活性成分，请核对”，且 `泰诺林` 只能说“名称前缀一致”。 |
| `阿司匹灵` | 命中 `alias = 阿司匹靈 -> Aspirin (folk, documented; 中文维基)`；卡 `tier='nickname'`，多行 CN/US，规格是跨产品聚合长表（如 CN 第一行 10–300 mg 8 个值）。 | 理由是“俗称映射到成分 Aspirin”，不是“商品名一致”；要保留 folk/别名性质，多映射时明说可能对应多个成分。 |

> 另一个弱匹配核对例：`Buluofen` 由拼音回退得到 `tier='pinyin'`，3 个结果均为 CN 布洛芬名称；措辞必须是“拼音/首字母对应，请核对”，不得写成“商品名一致”。

## 3. 设计：逐行「为什么命中」

### 3.1 派生顺序（规则自动、无手标、不读总分）

建议检索时留下轻量 `trace`，渲染时只消费它，**不从 `score`、`s` 里倒推原因**：`{scope, hitTier, queryNorm, aliasMatches, anchorSids, rowSids, relation, targetMarket, parsedStrength}`。核心优先级：

1. **直接名称命中**（无目标国扁平表）：用该行的 `hit[1]`。`exact`→“名称一致”；`compact`→“名称一致（忽略空格）”；`prefix`→“名称以查询词开头”；`contains`→“名称包含查询词”；`fuzzy`→“拼写近似，请核对名称”；`pinyin`→“拼音/首字母对应，请核对名称”。`t=1` 时不要写“商品名一致”，写中性的“名称一致”；`t=0` 才可写“通用名/登记名称一致”。`nc=1` 追加“成分未收录”；多成分追加“含 N 种活性成分，请逐项核对”。
2. **俗称/同物异名**：用实际命中的 `nick` 行，不用笼统的 `tier='nickname'`。普通俗称输出“俗称「X」→ 成分 Y”；`k='synonym'` 输出“同成分异名 X → Y”（只说明同一成分的写法，不代表可互换）。有多个命中目标、`k='class'` 或映射不可靠时输出“可能对应多个成分，请逐条核对”，不给确定单成分结论。lib 的 `inn_alias` 同样映射为“同成分异名追加”。
3. **目标市场派生行**（R1 列表、F19 直列、旧 `countryView`）：**禁止使用原名称档位**。从 `r1Anchor(shown)` 取锚点成分 id 集合，与该行 `r1SidSet(e)` 比较，**必须用严格集合相等，不复用 `r1RecordsHTML` 现有的 same 分组标志**：完全相等 →“活性成分组合一致”（单成分才写“同一活性成分”）；锚点为其真子集 →“含查询成分，另加 {names}”；仅部分相交（含同基数但换成分）→“仅部分成分相同，非同一复方”。空成分不写成分理由。统一追加范围徽章“目标市场 US：当地登记记录”，样式/语义上标为 scope，不冒充因果。
4. **ATC / 大类**：沿用顶部解析条当前规则与文案（ATC 前缀、ATC 大类+前缀），不在每行重复一套同义标签；若做可访问性摘要，逐行输出同一规则结构。
5. **规格/剂型（仅能降级表达）**：仅当查询 `st` 是单一明确数值+单位、且 `e.s/e.fs` 中存在**同值同单位**字面条目时，追加灰色“该名称下有 {strength} 记录（名称级汇总，非本条/本市场结论）”；复方、比值、浓度、单位不同或无法确定一律省略，不做换算。剂型不进入理由（客户端检索根本不按 form 过滤/加分）；只保留输入识别或列中显示。
6. **国家**：没有“国家字段匹配”。来源市场 `src` 是实际筛选（13750–13753），目标市场 `c` 是展示范围。若需短语，用“登记市场含 US”（来自 `e.c` 的事实）或上述“目标市场 US（范围）”，不要写“因国家匹配所以列出”。

**不确定措辞硬门槛**：`fuzzy`/`pinyin` 永不搭配“一致/相同/精确”；多成分不写“单一成分一致”；`prefix/contains` 不写“名称完全相同”；R1/F19 目标行不写名称一致；空/截断数据写省略或“未收录/未知”，不编造否定或肯定。只做身份解释，不写用药建议、不换算剂量、不判断可互换。

### 3.2 呈现与复用（扩展而非重复）

- **逐行**：在现有商品名/成分副行后加一行轻量 `.whyline`（或并入副行），由徽章/短语组成，例：`名称一致（精确） · 目标市场 US（范围）`；`名称前缀一致 · 含 4 种活性成分，请核对`；`俗称「阿司匹灵」→ Aspirin`；目标行 `活性成分组合一致 · 目标市场 CN`。必须有可读文本，不能只塞 `title`；新增标签用文本节点 + `esc()`，不把查询串拼未转义 HTML。
- **不新增表格列**：移动端列宽已紧，理由放在行内副行；不改现有字段和 RV19 警示。ATC/大类保留现有解析条位置，不重复加列。
- **与现有 Match 列**：`parse.match.*` 继续作为匹配方式 token 词表；页面不新增另一列“Match”。CSV/TSV 的 Match 列保留作兼容（逐行 `tier`；目标国派生路径的 `country` 不是名称理由，NEXT-7 做导出时应改用证据码/Why 文本）。**不要恢复整页一个 `matchLabel`**：建议删除该未使用变量，避免以后误接。
- **与解析条**：普通查询不恢复“整次查询匹配方式”条；它既没渲染又天然把混合档位抹平。若产品要回显输入，只回显已解析的名称/剂量/剂型，明确不加总档位。ATC/大类现状不动。
- **与 RV19**：RV19 解决“候选字段齐全 + 需核对警示 + 不可互换”；本项只解释“为何出现”。理由行紧邻 RV19 要展示的商品名/成分/规格字段，不新造“可能匹配/需要核对”的另一套语义和阈值；弱匹配直接复用 RV19 的核对措辞；不改 `collision`、`dose_warning` 或警示规则。

### 3.3 11 语 key 草案（全部经 `T()`；en/zh 给全，其余同键必译）

新增 `why.*`（不动任何 `home.*`）；**直接名称模式徽章复用现有 `parse.match.*`（exact/compact/prefix/contains/fuzzy/pinyin，不另造同义键）**，弱档统一补 `why.weak_caveat`；俗称类型复用现有 `nick.*`。其余 9 语：`es/zh-Hant/fr/ko/ja/cs/lv/nb/ms` 必须同键补齐，缺译由 `deploy/i18n_check.py` 拦（现注册表 11 语，`deploy/i18n_check.py` 88–105）。

| 新 key | en | zh |
|---|---|---|
| `why.label` | Why it appears | 命中依据 |
| `why.alias` | Alias “{alias}” points to {target} | 俗称“{alias}”指向 {target} |
| `why.synonym_alias` | Different name for the same ingredient | 同一成分的另一种写法 |
| `why.alias_ambiguous` | This alias may refer to several ingredients — check each | 该叫法可能对应多个成分，请逐条核对 |
| `why.ingredients.same` | Same set of active ingredients | 活性成分组合一致 |
| `why.ingredients.single` | Same single active ingredient | 同一活性成分 |
| `why.ingredients.extra` | Contains the query ingredient(s), plus {names} | 含查询成分，另加 {names} |
| `why.ingredients.part` | Only some ingredients overlap — not the same combination | 仅部分成分相同，非同一复方 |
| `why.multi_ingredients` | Contains {n} active ingredients — check each | 含 {n} 种活性成分，请逐项核对 |
| `why.ingredient_unknown` | Ingredient not recorded for this name | 该名称的成分未收录 |
| `why.market_scope` | Target market {market}: local records | 目标市场 {market}：当地登记记录 |
| `why.strength_aggregate` | {strength} appears among this name’s records (name-level aggregate) | 该名称下有 {strength} 记录（名称级汇总） |
| `why.weak_caveat` | Verify the name and ingredient | 请核对名称与成分 |

组合示例：现有 `parse.name` + `parse.match.exact` =「名称 · 精确」；弱档再拼 `why.weak_caveat`，不新增同义的 `why.name.*`；若未来想换整句式文案，再单列新 key，避免两套词表。

## 4. 验收、回归与唯一前端实现任务

### 4.1 验收指标（建议作为 NEXT-2 v1 门禁）

- 覆盖率：标准名称查询的扁平表、F19 直列、R1 目标市场列表**每个可见结果行**有非空可读 `why` 文本；3 语（en/zh/es）× 3 条样例逐条人工核对规则一致；无结果不生成理由。ATC/大类沿用现有解析条，不计重复理由。
- 真值不变量：任一行不能同时出现“直接名称档位”和“目标市场成分关联”；`fuzzy/pinyin` 行不出现 `parse.match.exact`、`商品名一致/成分一致/规格一致`；R1 extra 行必须列出额外成分名；空 `vs/v` 行不出现 “same ingredient”；无查询剂量不出现规格理由；`why.strength_aggregate` 仅在字面同值同单位命中时出现。自动断言可用无依赖 Node 夹具跑 helper，再加静态 Python 检查。
- i18n：11 语新增键全，`& $py deploy/i18n_check.py` 0 FAIL；缺译/伪译有报错。DOM 抽查三语（至少 en/zh/es）文本无 `why.*` 裸 key 或英文漏译（en 例外）。
- 回归：`& $py -m unittest discover -s lib -t lib`、`& $py tests/trilingual/run_tests.py` 仍通过（即使只改前端）；release 全量建站到 `== done ==`、`node --check`、前后 `deploy/first_screen_check.py` 数字、页数/索引/首屏体积、A/A′ 0 差异；首页冻结区 `HOME_HERO_CSS` / `build_index_page` / `page()` home 分支 / `hero.*` / `home.*` **0 改动**；`core.json` 字节数不变（v1 无新索引字段）。
- 性能建议门槛（先测后卡）：无新增网络请求；内联 JS 原始增量 ≤12 KB / gzip ≤4 KB；渲染不新增 O(IDX) 扫描（R1 已有扫描除外，理由只比较已取到的 sid 集合）。

### 4.2 可交 frontend 的 ≤1 个实现任务

**任务**：`[NEXT-2 v1] 搜索结果逐行命中依据（client only）`。写作用域：`site/build.py`（仅检索 trace / `flatRowHTML`、`f19TargetTable`、`r1RecordsHTML` 等结果渲染 / `why.*` 11 语词典 / 最小 CSS；可加无依赖夹具测试文件，若团队惯例允许）；不碰 DB、`etl/`、`lib/search.py`、首页模板/文案/`home.*`、`site/dist`，不 build/发布/commit。

**v1 最小可发布切片**：直接用现有 hits 的逐行 `tier`（名称模块与 `flatTable`）；俗称/同物异名按 `nicks` 的 `k/cf/映射数`；R1/F19/旧目标国派生行的成分集合关系 + “目标市场”范围；多成分/弱匹配/空成分的核对措辞。规格只做上述聚合级灰色线索（或首版先不显示规格理由亦可），**不做**“商品名一致/成分一致/规格一致”的确定性承诺；ATC/大类维持现有解析条，不做每行重复。

**风险与处置**：① 渲染路径多（flat/F19/R1/旧 countryView）易漏——用单一 helper + 同一 fixture 覆盖；② `fuzzyUsed`、`hits[0]` 不能代表逐行——强制传 `hit[1]`，目标行重算严格集合关系，不抄 R1 现 same 分组；③ `e.x` 截断 6 项而 `vs` 可更多——集合比较只用 id；④ 字符串模板多语言语序——整句 key + 占位符，所有动态值 `esc()`；⑤ 工作量膨胀成索引改造——v1 禁止新增 core 字段，需求方若坚持“商品名/规格逐项确定一致”转 v1.1 数据增强评估。

## 5. 外部方案检索（仅参考，不引依赖）

检索线索：`search results "why this result" explain matched fields UI query term highlighting github`、`Elasticsearch highlight matched fields explain search result GitHub`。线索指向 [OpenCodeIntel #71「Why this result?」](https://github.com/OpenCodeIntel/opencodeintel/issues/71)（提取查询词、标注命中字段、给短理由的 UX 参考）与 [Elasticsearch Highlighting 文档](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/highlighting)（逐 hit 的字段/fragment `highlight`；文档还明确提醒 highlighter 词不一定反映复杂布尔查询的实际命中，正好支持“不要从高亮/总分反推”）。

| 候选 | 许可/形态 | 能解决什么 | 不采用/采用理由 |
|---|---|---|---|
| [mark.js](https://github.com/julkue/mark.js) | MIT（[LICENSE](https://raw.githubusercontent.com/julkue/mark.js/master/LICENSE)），原生 JS 文本高亮 | 把查询词出现处包 `<mark>` | 只做词面高亮，不能解释 fuzzy、拼音、俗称映射、目标市场成分关联；还要新增脚本体积。手写短句/徽章已足够；不引。 |
| [Lunr.js](https://github.com/olivernn/lunr.js) | MIT（[LICENSE](https://raw.githubusercontent.com/olivernn/lunr.js/master/LICENSE)），客户端全文检索 | 提供索引、scoring/match metadata | 引入第二套索引/分词与归一化，无法直接表达本仓 366k 名称键、成分 id、别名与 NFD/繁简口径；替换风险大于收益。不引。 |
| Elasticsearch highlighting | 服务端搜索栈，非静态站运行时可选项 | 成熟的逐字段命中片段输出 | 架构不兼容（本仓静态、单域、零服务端检索）；只借鉴“每 hit 带字段级证据 + 明示局限”的 API 形态，不部署。 |

**推荐**：不新增依赖，在 `site/build.py` 内联实现轻量、可测试的 `whyBits`；参考上述方案的“逐条短理由 + 字段级高亮”UX，不复制其匹配器。

## 6. 未解决 / 需 Lead 决策（≤5）

1. **是否接受 v1 先用中性措辞**（“名称一致/名称前缀一致”“名称级聚合规格线索”），不承诺“商品名一致/规格一致”？如必须一次到位到商品名/通用名/规格逐行确定，在 v1 内加不进去，需要另批数据增强。
2. **队列基线修正**：NEXT-2 文本说“结果表 Match 列 / 解析条已有”，现码实际普通查询没有（见 §1）；请 Lead 确认按现码验收并更新需求描述/报告引用，不追认旧 UI 为现存能力。
3. **R1/F19 目标市场派生行是否同版纳入**逐行解释？本审计建议纳入（否则最常见的“结果看起来不对”仍没有理由）；若切出，必须避免误用直接名称档位。
4. **是否排 v1.1 后端/索引增强**：给名称键加 trade/inn 角色位、给命中结果带产品级规格/剂型证据（或后续 API 共用 evidence schema）；这会改构建产物/体积预算与 `lib/search.py` 对齐，本单不派给 frontend。
5. **导出 Match 列的处理时点**：本项保留兼容；是否在 NEXT-7（导出/API）一并改为证据码/Why 文本，尤其旧 `country` tier 不应被外部消费者误读为名称匹配。
