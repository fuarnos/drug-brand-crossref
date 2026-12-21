// NEXT-2b（v1.2.19）逐行「命中依据」披露式呈现：纯函数夹具（无依赖，Node 运行）。
// 从 site/build.py 的 APP_JS 提取 why.* helper + esc()，用真实 11 语表（argv[2]，由
// tests/next2b_why_disclosure_check.py 从同一源码 AST 提取）断言：
//   · 默认渲染为收起的 <details class="why-d">（summary = why.short），展开仍是 whyLineHTML 整句；
//   · 无 trace / 空 bits → 不输出（不编理由）；弱档 caveat 仍在；别名转义仍在。
// 用法：node tests/next2b_why_disclosure_fixture.js .tmp/next2b_i18n.json
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
if (!process.argv[2]) { console.error('usage: node tests/next2b_why_disclosure_fixture.js <i18n.json>'); process.exit(2); }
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
const { whyDisclosureHTML, whyLineHTML, whyBits, whyNameTrace, whyTargetTrace, whyNickTrace } = ctx;
const LANGS = ['en', 'es', 'zh', 'zh-Hant', 'fr', 'ko', 'ja', 'cs', 'lv', 'nb', 'ms'];
const T = (lang) => (k) => (TABLES[lang] && TABLES[lang][k]) || k;
let pass = 0;
function ok(cond, msg) { if (!cond) throw new Error('FAIL: ' + msg); pass++; }

const zh = T('zh'), en = T('en'), es = T('es');
// 1) 有 trace → 默认是收起的 <details>，summary 用短标签；整句仍在 details 内（why.label + 规则短语）
const trSame = whyTargetTrace(['s1'], { v: 's1', vs: ['s1'] }, 'US', {});
const dZh = whyDisclosureHTML(trSame, zh);
ok(dZh.startsWith('<details class="why-d"><summary class="why-sum">' + TABLES.zh['why.short'] + '</summary>'),
   'zh summary uses why.short inside details.why-d');
ok(dZh.indexOf(' open') < 0 || dZh.indexOf('<details class="why-d" open') < 0, 'details is collapsed by default');
ok(dZh.includes('<div class="whyline"><span class="why-k">' + TABLES.zh['why.label'] + '</span> '),
   'expanded body still whyLineHTML with why.label');
ok(dZh.includes('同一活性成分'), 'zh reason phrase intact');
ok(dZh.endsWith('</div></details>'), 'closes details after whyline');
ok(dZh.includes(whyLineHTML(trSame, zh)), 'disclosure wraps the exact whyLineHTML output (single source)');
const dEn = whyDisclosureHTML(trSame, en);
ok(dEn.includes('>' + TABLES.en['why.short'] + '</summary>') && dEn.includes('Same single active ingredient'),
   'en disclosure keeps readable reason');
// 2) 弱档 / 多成分 / 缺成分 caveat 一条未删（与 whyBits 一致）
const eMulti = { k: 'x', t: 1, v: 's1', x: 'A + B + C + D', vs: ['s1', 's2', 's3', 's4'] };
const trFuzzy = whyNameTrace('fuzzy', eMulti);
const dFuzzy = whyDisclosureHTML(trFuzzy, es);
ok(dFuzzy.includes(TABLES.es['why.weak_caveat']), 'es weak caveat remains inside disclosure');
ok(dFuzzy.includes('4'), 'multi-ingredient count remains inside disclosure');
ok(dFuzzy.indexOf(TABLES.es['parse.match.exact']) < 0, 'fuzzy never claims exact');
const trPin = whyNameTrace('pinyin', { t: 1, v: 'x' });
ok(whyDisclosureHTML(trPin, zh).includes('请核对名称与成分'), 'pinyin keeps verify caveat');
// 3) 无 trace / 空 bits → 不输出（不编理由）
ok(whyDisclosureHTML(null, zh) === '', 'no trace → no disclosure');
const trEmpty = whyTargetTrace([], { v: '', vs: [] }, '', {});
ok(whyBits(trEmpty, zh).length === 0 && whyDisclosureHTML(trEmpty, zh) === '', 'empty trace → no empty disclosure');
// 4) 转义：别名/目标里的 HTML 不会变成可执行标记（与 whyBits 的 esc 同口径）
const trX = whyNickTrace([{ a: '<b>坏</b>', v: 's1', i: 'S1', x: '<img onerror=x>', k: 'slang', cf: 'documented' }], { k: 'k', v: 's1', x: 'S1' });
const dX = whyDisclosureHTML(trX, zh);
ok(dX.includes('&lt;b&gt;') && dX.indexOf('<b>坏</b>') < 0, 'escaped alias markup');
ok(dX.indexOf('<img') < 0, 'no raw injected tag');
// 5) 11 语：summary / why.label 都必须是本语译文，不得回落英文或裸 key
for (const lang of LANGS) {
  const t = T(lang), d = whyDisclosureHTML(trSame, t);
  const short = TABLES[lang]['why.short'], label = TABLES[lang]['why.label'];
  ok(short && label && short !== 'why.short' && label !== 'why.label', lang + ' why.short/why.label translated');
  ok(d.startsWith('<details class="why-d"><summary class="why-sum">' + short + '</summary>'), lang + ' summary localized');
  ok(d.includes('><span class="why-k">' + label + '</span>') || d.includes('"why-k">' + label + '</span>'),
     lang + ' why.label localized in body');
  ok(d.indexOf('why.short') < 0 && d.indexOf('why.label') < 0, lang + ' no raw keys in markup');
}
// 6) 旧的 whyLineHTML 契约未变（原 NEXT-2 夹具仍应通过）
ok(whyLineHTML(trSame, zh).startsWith('<div class="whyline">'), 'whyLineHTML contract unchanged');
console.log('NEXT-2b fixture: ' + pass + ' assertions PASS (collapsed disclosure, 11-lang short label, weak caveats, escaping, no-trace no-why)');
