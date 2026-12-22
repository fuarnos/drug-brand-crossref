// ANTI-1B 前端纯函数夹具（Node，无依赖）：从 site/build.py 的 APP_JS 直接抽取真实 helper。
//   用法：node tests/anti1_frontend_fixture.js .tmp/anti1_frontend_fixture.json
// 覆盖：detail-other 分片按 Python 字符串序选择（边界/astral 码点/真实 manifest）、
//       xmap FNV 桶号与 Python 一致、decodeXmapBucket 解码与源条目同构。
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
if (!process.argv[2]) { console.error('usage: node tests/anti1_frontend_fixture.js <fixture.json>'); process.exit(2); }
const FX = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const src = fs.readFileSync(path.join(root, 'site', 'build.py'), 'utf8');
const mark = 'APP_JS = r"""';
const appStart = src.indexOf(mark);
const app = src.slice(appStart + mark.length, src.indexOf('\n"""\n', appStart));
const bStart = app.indexOf('// ── ANTI-1B：detail-other 分片选择 + 跨国映射桶纯函数');
const bEnd = app.indexOf('// ── ANTI-1B 纯函数 end', bStart);
const aStart = app.indexOf('function applyCase(k, pat){');
const aEnd = app.indexOf('function decodeCore(c){', aStart);
const sStart = app.indexOf('function slugFile(key){');
const sEnd = app.indexOf('function decodeCore(c){', sStart);
if (bStart < 0 || bEnd < 0 || aStart < 0 || sStart < 0 || sEnd < 0) {
  throw new Error('ANTI-1B helper block not found in APP_JS');
}
const code = app.slice(bStart, bEnd) + '\n' + app.slice(aStart, aEnd) + '\n' + app.slice(sStart, sEnd);
const ctx = { TextEncoder, console, Math, Array, String, Set, Map };
vm.createContext(ctx);
vm.runInContext(code, ctx);
const { pyStrCmp, pickOtherDetailShard, xmapHash, xmapBucketOf, decodeXmapBucket } = ctx;

let pass = 0;
function ok(cond, msg) { if (!cond) throw new Error('FAIL: ' + msg); pass++; }
function canon(v) {
  if (Array.isArray(v)) return v.map(canon);
  if (v && typeof v === 'object') {
    const o = {};
    Object.keys(v).sort().forEach(k => { o[k] = canon(v[k]); });
    return o;
  }
  return v;
}

// 1) Python 字符串序（按 Unicode 码点，不是 UTF-16 code unit）
ok(pyStrCmp('a', 'b') === -1 && pyStrCmp('b', 'a') === 1 && pyStrCmp('a', 'a') === 0, 'basic order');
ok(pyStrCmp('A', 'AA') === -1, 'prefix shorter first');
ok(pyStrCmp('\uffff', '\u{1f600}') === -1, 'astral sorts after BMP U+FFFF (Python order)');
ok(pyStrCmp('ᄀ', '가') === -1, 'jamo before precomposed hangul (Python order)');

// 2) detail manifest 选择：闭区间边界 / 间隙 / 越界 / 非法 manifest
const dm = { v: 1, buckets: { other: [
  { f: 's0', first: 'A', last: 'M' },
  { f: 's1', first: 'N', last: '\uffff' },
  { f: 's2', first: '\u{1f600}', last: '\u{1f600}z' },
] } };
const pick = k => { const s = pickOtherDetailShard(dm, k); return s ? s.f : null; };
ok(pick('A') === 's0', 'first boundary inclusive');
ok(pick('M') === 's0', 'last boundary inclusive');
ok(pick('M~') === null, 'gap between shards → null');
ok(pick('N') === 's1', 'next shard first');
ok(pick('\uffff') === 's1', 'BMP max stays in s1');
ok(pick('\u{1f600}') === 's2', 'astral first boundary chooses astral shard');
ok(pick('\u{1f600}z') === 's2', 'astral last boundary');
ok(pick('\u{1f601}') === null, 'after last → null');
ok(pick('0') === null && pick('') === null, 'before first / empty → null');
ok(pickOtherDetailShard({ v: 2, buckets: dm.buckets }, 'A') === null, 'bad manifest v → null');
ok(pickOtherDetailShard({ v: 1, buckets: { other: [] } }, 'A') === null, 'empty other → null');
ok(pickOtherDetailShard(null, 'A') === null, 'null manifest → null');

// 3) 真实 detail-manifest（若 backend 已产出）：每个分片的 first/last 都选回自己 + 严格递增
if (FX.detail_manifest) {
  const real = FX.detail_manifest;
  ok(real.v === 1, 'real manifest v=1');
  const arr = real.buckets.other;
  for (let i = 0; i < arr.length; i++) {
    const s = arr[i];
    const a = pickOtherDetailShard(real, s.first);
    const b = pickOtherDetailShard(real, s.last);
    ok(a && a.f === s.f, 'real first picks itself: ' + s.f);
    ok(b && b.f === s.f, 'real last picks itself: ' + s.f);
    if (i) ok(pyStrCmp(arr[i - 1].last, s.first) < 0, 'real intervals strictly sorted: ' + i);
  }
}

// 4) FNV-1a 32-bit 桶号（与 build.py::xmap_bucket_of 一致，含非 ASCII）
for (const [sid, want] of FX.hash_cases) {
  ok(xmapBucketOf(sid, 64) === want, 'bucket for ' + JSON.stringify(sid) + ': ' + xmapBucketOf(sid, 64) + ' != ' + want);
  if (sid) ok(xmapHash(sid) % 64 === want, 'hash mod 64 matches bucket for ' + JSON.stringify(sid));
}

// 5) decodeXmapBucket 解码与 Python 期望逐字段一致
// 桶里某列有值时，其它行的该字段会解成 null（与 core 同构）；比较时把空值当作缺省。
function normRow(o) {
  const out = {};
  for (const k of Object.keys(o)) {
    const v = o[k];
    if (v === null || v === undefined || v === '' || (Array.isArray(v) && !v.length)) continue;
    out[k] = v;
  }
  return canon(out);
}
const rows = decodeXmapBucket(FX.bucket);
ok(rows.length === FX.expected.length, 'decoded row count');
for (let i = 0; i < rows.length; i++) {
  const got = normRow(rows[i]), want = normRow(FX.expected[i]);
  ok(JSON.stringify(got) === JSON.stringify(want),
     'decoded row ' + (got.k || i) + ' mismatch:\n' + JSON.stringify(got) + '\n' + JSON.stringify(want));
}
const byK = {}; rows.forEach(r => { byK[r.k] = r; });
ok(byK['Aspirin'] && byK['Aspirin'].d === 'ASPIRIN', 'case pattern d restored');
ok(byK['Aspirin'] && byK['Aspirin'].u === 'Aspirin.html', 'u derived');
ok(byK['No page'] && byK['No page'].u === '', 'ux clears derived u');
ok(byK['U-exc'] && byK['U-exc'].u === 'special-file.html', 'uxv restores exception u');
ok(byK['Z\u{1f600}'] && byK['Z\u{1f600}'].u === 'Z-emoji.html', 'astral u exception');
ok(byK['Aspirin'] && byK['Aspirin'].vs[0] === 's-aspirin', 'array column decoded');
ok(byK['Aspirin'] && byK['Aspirin'].fs[0] === 'tablet|100 mg;500 mg', 'fs array decoded');
ok(byK['泰诺'] && byK['泰诺'].xz[0] === '对乙酰氨基酚', 'xz array decoded');
let threw = false;
try { decodeXmapBucket({ k: [] }); } catch (e) { threw = true; }
ok(threw, 'bad bucket throws');

// 6) 真实 loadDetailBucket 接线：manifest 存在时只拉 1 个子片并缓存；间隙/无命中返回 {};
//    manifest 不可用时才回退旧 detail-other.json（不再先拉 32 MB 整份）。
const lStart = app.indexOf('function detBucketOf(e){');
const lEnd = app.indexOf('function findEntryByKey(k){', lStart);
if (lStart < 0 || lEnd < 0) throw new Error('detail loader block not found');
const detCode = app.slice(lStart, lEnd);
const smallDm = { v: 1, buckets: { other: [
  { f: 'data/idx/detail-other-00.json', first: 'A', last: 'M', n: 2, bytes: 10 },
] } };
function loadCtx(responseFn, fetched) {
  const c = {
    BASE: '', DET_CACHE: new Map(), DET_MANIFEST: null, DET_MANIFEST_P: null,
    fetchManifest: () => Promise.resolve({ v: 'TESTV' }),
    fetchJSON: url => { fetched.push(url); return responseFn(url); },
    window: { console: { warn: () => {} }, console }, console, Promise, Map, String, Array, JSON,
    pickOtherDetailShard: ctx.pickOtherDetailShard,
  };
  vm.createContext(c);
  vm.runInContext(detCode, c);
  return c;
}
(async () => {
  const fetched = [];
  const c1 = loadCtx(url => {
    if (url.indexOf('detail-manifest.json') >= 0) return Promise.resolve(smallDm);
    if (url.indexOf('detail-other-00.json') >= 0) return Promise.resolve({ k: { A: [['rA']], M: [['rM']] } });
    if (url.indexOf('detail-a.json') >= 0) return Promise.resolve({ k: { x: [['rx']] } });
    return Promise.reject(new Error('unexpected ' + url));
  }, fetched);
  const v1 = await c1.loadDetailBucket('other', 'A');
  ok(v1.k && v1.k.A[0][0] === 'rA', 'detail other first shard loads payload');
  ok(fetched.length === 2 && fetched[0].indexOf('detail-manifest.json?v=TESTV') >= 0 &&
     fetched[1] === 'data/idx/detail-other-00.json?v=TESTV', 'other loads manifest + exactly one shard');
  const v2 = await c1.loadDetailBucket('other', 'M');
  ok(v2.k && v2.k.M[0][0] === 'rM' && fetched.length === 2, 'same shard cached; no second fetch');
  const v3 = await c1.loadDetailBucket('other', 'Z');
  ok(v3 && Object.keys(v3).length === 0 && fetched.length === 2, 'gap/out-of-range key → safe {} no fetch');
  const v4 = await c1.loadDetailBucket('a', 'x');
  ok(v4.k && v4.k.x[0][0] === 'rx' && fetched.length === 3 &&
     fetched[2] === 'data/idx/detail-a.json?v=TESTV', 'non-other bucket keeps old path');
  ok(!fetched.some(u => /detail-other\.json/.test(u)), 'never requests old 32 MB detail-other.json when manifest works');
  // manifest 不可用 → 旧回退（仅此时才请求 detail-other.json）
  const fetched2 = [];
  const c2 = loadCtx(url => {
    if (url.indexOf('detail-manifest.json') >= 0) return Promise.reject(new Error('404'));
    if (url.indexOf('detail-other.json') >= 0) return Promise.resolve({ k: { A: [['legacy']] } });
    return Promise.reject(new Error('unexpected ' + url));
  }, fetched2);
  const v5 = await c2.loadDetailBucket('other', 'A');
  ok(v5.k && v5.k.A[0][0] === 'legacy', 'manifest failure falls back to legacy payload');
  ok(fetched2.some(u => /data\/idx\/detail-other\.json\?v=TESTV/.test(u)), 'legacy fallback URL used only on failure');
  console.log('ANTI-1B fixture: ' + pass + ' assertions PASS ' +
    '(detail boundary/Python order, real manifest, safe no-match, FNV buckets, xmap decode)');
})().catch(err => { console.error(err); process.exit(1); });
