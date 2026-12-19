// NEXT-2（v1.2.18）逐行「命中依据」纯函数夹具（无依赖，Node 运行）。
// 从 site/build.py 的 APP_JS 中提取 why.* helper 与 esc()，用真实 11 语 i18n 表（argv[2]，
// 由 tests/next2_why_check.py 从同一源码 AST 提取）断言三条样例预期 + 严格集合关系 + 措辞门槛。
// 用法：node tests/next2_why_fixture.js .tmp/next2_i18n.json
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
if (!process.argv[2]) { console.error('usage: node tests/next2_why_fixture.js <i18n.json>'); process.exit(2); }
const TABLES = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const src = fs.readFileSync(path.join(root, 'site', 'build.py'), 'utf8');
const mark = 'APP_JS = r"""';
const appStart = src.indexOf(mark);
const app = src.slice(appStart + mark.length, src.indexOf('\n"""\n', appStart));
const hStart = app.indexOf('// ── NEXT-2（v1.2.18）：搜索结果逐行「命中依据」');
const hEnd = app.indexOf('function resultsTableHTML(T){', hStart);
if (hStart < 0 || hEnd < 0) throw new Error('why helper block not found in APP_JS');
const eStart = app.indexOf('function esc(s){');
const eEnd = app.indexOf('// v0.5.5：中文界面优先用索引里的中文成分名', eStart);
const code = app.slice(eStart, eEnd) + '\n' + app.slice(hStart, hEnd);
const ctx = { IDX: [], console };
vm.createContext(ctx);
vm.runInContext(code, ctx);
const { whyBits, whyRel, whyNameTrace, whyNickTrace, whyTargetTrace, whyStrengthHit, whyQueryStrength, whyLineHTML } = ctx;
const T = (lang) => (k) => (TABLES[lang] && TABLES[lang][k]) || k;
const join = (bits) => bits.join(' | ');
let pass = 0;
function ok(cond, msg) { if (!cond) throw new Error('FAIL: ' + msg); pass++; }
function has(bits, s, msg) { ok(join(bits).includes(s), msg + ' — missing: ' + s + ' in: ' + join(bits)); }
function not(bits, s, msg) { ok(!join(bits).includes(s), msg + ' — forbidden: ' + s + ' in: ' + join(bits)); }

// ── 样例 1：Tylenol 500 mg —— 逐行 tier（exact 行与 prefix 行不得互相污染）+ 规格仅名称级字面线索
const Tzh = T('zh'), Ten = T('en'), Tes = T('es');
const eExact = { k: 'tylenol film coated tablets 500mg', d: 'TYLENOL FILM COATED TABLETS 500MG', t: 1, v: 's1', s: ['500 mg'], fs: ['tablet|500 mg'] };
const ePrefix = { k: 'tylenol extra strength', d: 'TYLENOL EXTRA STRENGTH', t: 1, v: 's1', s: ['500 mg'], fs: ['tablet|500 mg'] };
const st = whyQueryStrength('Tylenol 500 mg', ['500', 'mg']);
ok(st && st[0] === '500' && st[1] === 'mg', 'whyQueryStrength keeps single value+unit');
const trExact = whyNameTrace('exact', eExact); trExact.strength = whyStrengthHit(st, eExact);
const trPrefix = whyNameTrace('prefix', ePrefix); trPrefix.strength = whyStrengthHit(st, ePrefix);
const bExactZh = whyBits(trExact, Tzh), bPrefixZh = whyBits(trPrefix, Tzh);
has(bExactZh, '名称 · 精确', 'exact row shows its own tier');
has(bExactZh, '该名称下有 500 mg 记录（名称级汇总）', 'literal same value+unit aggregate clue');
not(bExactZh, '商品名一致', 'never claim same brand name'); not(bExactZh, '规格一致', 'never claim same strength');
not(bExactZh, '成分一致', 'never claim same ingredient');
has(bPrefixZh, '名称 · 前缀', 'prefix row shows its own tier');
not(bPrefixZh, '精确', 'prefix row must not inherit first-row exact tier');
has(whyBits(trExact, Ten), 'Name · exact', 'en exact badge');
has(whyBits(trExact, Tes), 'Nombre · exacta', 'es exact badge');
// 无查询剂量 → 无规格理由；不同单位/不同值 → 不换算、不出现
ok(whyStrengthHit(null, eExact) === '', 'no query dose → no strength clue');
ok(whyStrengthHit(['500', 'mg'], { s: ['0.5 g'] }) === '', 'no unit conversion');
ok(whyStrengthHit(['250', 'mg'], { s: ['500 mg'] }) === '', 'different value → no clue');
ok(whyStrengthHit(['500', 'mg'], { s: ['500 mg/30 mL'] }) === '', 'concentration string is not the same literal entry');
ok(whyStrengthHit(['500', 'mg'], { fs: ['tablet|250 mg;500 mg'] }) === '500 mg', 'fs literal hit works');
// 比值/浓度：whyQueryStrength 返回 null
ok(whyQueryStrength('875/125 mg', ['875', 'mg']) === null, 'ratio query → no strength clue');
ok(whyQueryStrength('960 mg/30 mL', ['960 mg/30 mL']) === null, 'concentration query → no strength clue');

// ── 样例 2：泰诺 —— 多成分提示 + 弱档核对措辞
const eTy = { k: '泰诺', d: '泰诺', t: 1, v: 'a', vs: ['a', 'b', 'c', 'd'], x: 'A + B + C + D', s: ['500 mg'] };
const bTyZh = whyBits(whyNameTrace('exact', eTy), Tzh);
has(bTyZh, '名称 · 精确', '泰诺 exact');
has(bTyZh, '含 4 种活性成分，请逐项核对', 'multi-ingredient caveat (id count)');
not(bTyZh, '单一成分', 'multi never called single-ingredient');
has(whyBits(whyNameTrace('exact', eTy), Ten), 'Contains 4 active ingredients', 'en multi caveat');
const bFuzzyZh = whyBits(whyNameTrace('fuzzy', eTy), Tzh);
has(bFuzzyZh, '名称 · 模糊', 'fuzzy token'); has(bFuzzyZh, '请核对名称与成分', 'fuzzy caveat');
not(bFuzzyZh, '精确', 'fuzzy never exact'); not(bFuzzyZh, '一致', 'fuzzy never says 一致');
const bFuzzyEn = whyBits(whyNameTrace('fuzzy', eTy), Ten);
has(bFuzzyEn, 'Verify the name and ingredient', 'en fuzzy caveat');
not(bFuzzyEn, 'exact', 'en fuzzy never exact');
const bPinZh = whyBits(whyNameTrace('pinyin', { k: 'buluofen', t: 1, v: 'ibu', x: 'Ibuprofen' }), Tzh);
has(bPinZh, '名称 · 拼音', 'pinyin token'); has(bPinZh, '请核对名称与成分', 'pinyin caveat');
not(bPinZh, '精确', 'pinyin never exact'); not(bPinZh, '一致', 'pinyin never 一致');
const bPinEn = whyBits(whyNameTrace('pinyin', { k: 'x', t: 1, v: 'z' }), Ten);
not(bPinEn, 'exact', 'en pinyin never exact'); has(bPinEn, 'Verify the name and ingredient', 'en pinyin caveat');
const bContainsZh = whyBits(whyNameTrace('contains', eTy), Tzh);
not(bContainsZh, '完全', 'contains never says identical');
has(bContainsZh, '名称 · 包含', 'contains token');
const bNcZh = whyBits(whyNameTrace('exact', { nc: 1, t: 0 }), Tzh);
has(bNcZh, '该名称的成分未收录', 'nc clue'); not(bNcZh, '种活性成分', 'nc no multi count');
// 三语 fz 行均不含裸 key / 英文漏译（非 en）
for (const lang of ['zh', 'es', 'zh-Hant', 'fr', 'ko', 'ja', 'cs', 'lv', 'nb', 'ms']) {
  const out = join(whyBits(whyNameTrace('fuzzy', eTy), T(lang)));
  ok(!/why\.[a-z_]+/.test(out), lang + ' fuzzy has no raw why.* key: ' + out);
  ok(out !== join(bFuzzyEn), lang + ' fuzzy differs from English');
}

// ── 样例 3：阿司匹灵 —— 俗称按实际 nick 行（folk）；同物异名 synonym；多映射 / class / 未证实 → 不确定
const nickAsp = { a: '阿司匹灵', n: '阿司匹灵', v: 'aspirin', i: 'Aspirin', x: 'Aspirin', k: 'folk', cf: 'documented' };
const eAsp = { k: '阿司匹林', d: '阿司匹林', t: 1, v: 'aspirin', x: 'Aspirin' };
const trAsp = whyNickTrace([nickAsp], eAsp);
ok(trAsp.mode === 'nick' && trAsp.ambiguous === false, 'aspirin nick unambiguous');
const bAspZh = whyBits(trAsp, Tzh);
has(bAspZh, '俗称“阿司匹灵”指向 Aspirin', 'zh alias phrase uses actual nick row');
has(bAspZh, '民间叫法', 'zh shows nick.folk kind');
not(bAspZh, '名称 ·', 'nick row must not use name tier'); not(bAspZh, '商品名', 'nick never 商品名一致');
has(whyBits(trAsp, Ten), 'Alias “阿司匹灵” points to Aspirin', 'en alias phrase');
const nickSyn = { a: 'Dextrose', n: 'dextrose', v: 'glucose', i: 'Glucose', x: 'Glucose', k: 'synonym', cf: 'documented' };
const bSynZh = whyBits(whyNickTrace([nickSyn], { k: 'glucose', v: 'glucose', x: 'Glucose' }), Tzh);
has(bSynZh, '同一成分的另一种写法', 'synonym phrase'); has(bSynZh, 'Dextrose → Glucose', 'synonym alias → target');
not(bSynZh, '俗称“', 'synonym not generic folk alias');
const n1 = { a: 'foo', v: 's1', i: 'S1', x: 'S1', k: 'slang', cf: 'documented' };
const n2 = { a: 'foo', v: 's2', i: 'S2', x: 'S2', k: 'slang', cf: 'documented' };
const eMix = { k: 'mix', vs: ['s1', 's2'], v: 's1', x: 'S1 + S2' };
const trAmb = whyNickTrace([n1, n2], eMix);
ok(trAmb.ambiguous === true, 'multi-target nick is ambiguous');
const bAmbZh = whyBits(trAmb, Tzh);
has(bAmbZh, '该叫法可能对应多个成分，请逐条核对', 'ambiguous caveat');
not(bAmbZh, '指向 S', 'ambiguous must not give certain target');
const trClass = whyNickTrace([{ a: 'x', v: 's1', i: 'S1', x: 'S1', k: 'class', cf: 'documented' }], { k: 'k', v: 's1', x: 'S1' });
ok(trClass.ambiguous === true, 'class nick is ambiguous');
for (const cf of ['user', 'community', '']) {
  const trCf = whyNickTrace([{ a: 'x', v: 's1', i: 'S1', x: 'S1', k: 'slang', cf }], { k: 'k', v: 's1', x: 'S1' });
  ok(trCf.ambiguous === true, 'cf=' + cf + ' is unreliable → ambiguous');
}
// 转义：a.a / a.x 含 HTML 不原样进 HTML
const bEsc = whyBits(whyNickTrace([{ a: '<b>坏</b>', v: 's1', i: 'S1', x: '<img onerror=x>', k: 'slang', cf: 'documented' }], { k: 'k', v: 's1', x: 'S1' }), Tzh);
ok(join(bEsc).includes('&lt;b&gt;坏&lt;/b&gt;') && !join(bEsc).includes('<b>坏</b>'), 'alias HTML escaped');
ok(join(bEsc).includes('&lt;img onerror=x&gt;') && !join(bEsc).includes('<img'), 'target HTML escaped');

// ── 目标市场派生行：严格集合相等重算（same / single / extra / part / ''）
const r = (a, b) => whyRel(a, b);
ok(r(['a', 'b'], ['a', 'b']).rel === 'same', 'strict equal multi → same');
ok(r(['a'], ['a']).rel === 'single', 'equal single → single');
ok(r(['a', 'b'], ['b', 'a', 'a']).rel === 'same', 'dedup + order-independent');
ok(r(['a', 'b'], ['a', 'b', 'c']).rel === 'extra' && r(['a', 'b'], ['a', 'b', 'c']).extra.join() === 'c', 'proper superset → extra [c]');
ok(r(['a', 'b'], ['a', 'c']).rel === 'part', 'same size, one swapped → part (NOT same)');
ok(r(['a', 'b'], ['a']).rel === 'part', 'subset → part');
ok(r(['a', 'b'], ['c', 'd']).rel === '', 'disjoint → no ingredient relation');
ok(r([], ['a']).rel === '' && r(['a'], []).rel === '', 'empty sids → no ingredient relation');
const trSame = whyTargetTrace(['a'], { vs: ['a'], v: 'a' }, 'US', {});
const bSameZh = whyBits(trSame, Tzh);
has(bSameZh, '同一活性成分', 'single relation text'); has(bSameZh, '目标市场 US：当地登记记录', 'market scope');
not(bSameZh, '名称 ·', 'target row never uses name tier'); not(bSameZh, '商品名', 'target row never claims brand');
has(whyBits(trSame, Ten), 'Same single active ingredient', 'en single relation');
has(whyBits(trSame, Ten), 'Target market US: local records', 'en market scope');
has(whyBits(whyTargetTrace(['a', 'b'], { vs: ['a', 'b'], v: 'a' }, 'US', {}), Tzh), '活性成分组合一致', 'multi same relation text');
const trExtra = whyTargetTrace(['a', 'b'], { vs: ['a', 'b', 'c'], v: 'a' }, 'US', { c: 'FakeC' });
const bExtraZh = whyBits(trExtra, Tzh);
has(bExtraZh, '含查询成分，另加 FakeC', 'extra lists added ingredient name');
has(bExtraZh, '目标市场 US：当地登记记录', 'extra keeps scope');
const trPart = whyTargetTrace(['a', 'b'], { vs: ['a', 'c'], v: 'a' }, 'CN', {});
const bPartZh = whyBits(trPart, Tzh);
has(bPartZh, '仅部分成分相同，非同一复方', 'swapped combo → part text');
has(bPartZh, '目标市场 CN：当地登记记录', 'part keeps scope');
not(bPartZh, '组合一致', 'part never says same combo');
const bEmptyZh = whyBits(whyTargetTrace(['a'], { v: '', vs: [] }, 'US', {}), Tzh);
has(bEmptyZh, '目标市场 US：当地登记记录', 'empty sids → scope-only why is non-empty');
not(bEmptyZh, '成分', 'empty sids → no ingredient claim');
// whyLineHTML：有可读文本 + 标签，不是 title-only
const line = whyLineHTML(trSame, Tzh);
ok(line.startsWith('<div class="whyline">') && line.includes('命中依据') && line.includes('同一活性成分'), 'whyLineHTML readable text');
ok(whyBits(null, Tzh).length === 0, 'no trace → no why (无理由不编)');

// ── 三语（en/zh/es）三样例人工核对锚点
has(whyBits(whyTargetTrace(['a', 'b'], { vs: ['a', 'b', 'c'], v: 'a' }, 'US', { c: 'C' }), Tes), 'Mercado de destino US: registros locales', 'es scope');
has(whyBits(whyNameTrace('pinyin', { t: 1, v: 'x' }), Tes), 'Nombre · pinyin', 'es pinyin token');
has(whyBits(whyNameTrace('pinyin', { t: 1, v: 'x' }), Tes), 'Verifica el nombre y el principio activo', 'es weak caveat');
console.log('NEXT-2 fixture: ' + pass + ' assertions PASS (tylenol 500 mg / 泰诺 / 阿司匹灵 + strict-set targets + 11-lang smoke)');
