# -*- coding: utf-8 -*-
"""ANTI-1B：日韩 detail-other 分片选择 + substance_id 跨国映射桶 + core 自动预取移除。

只读源码 / 只写 .tmp；不 build / 不读库 / 不碰 data/idx 生成物（仅只读校验其 manifest）。
覆盖：
1. build.py 的 detail-other 分片选择（Python 字符串序边界，含 astral 码点）JS 夹具；
2. xmap 桶生成（64 桶、FNV-1a、确定性、每成分所在桶、字段/u 例外/家族）与 JS 解码一致；
3. 静态断言：普通搜索 / 换国家 / 空闲不再预取 core.json；detail 走 manifest；
4. APP_JS 整段 node --check。
用法：& $py tests/test_anti1_perf.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "site" / "build.py"
TMP = ROOT / ".tmp"
NODE = os.environ.get("NODE_EXE") or (
    r"C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe")


def _load_build():
    spec = importlib.util.spec_from_file_location("anti1_build_mod", BUILD)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


def _apply_case(k: str, pat: str) -> str:
    out = list(k)
    for run in pat.split(","):
        p = run.split("-")
        lo = int(p[0])
        hi = int(p[1]) if len(p) > 1 else lo
        for i in range(lo, hi + 1):
            out[i] = out[i].upper()
    return "".join(out)


def _decode_bucket(build, obj: dict) -> list[dict]:
    """与客户端 decodeXmapBucket 同规则的 Python 镜像（用于校验生成物）。"""
    n = obj["n"]
    kcol, dcol, dpcol = obj["k"], obj.get("d", []), obj.get("dp", [])
    rows = []
    for i in range(n):
        k = kcol[i]
        d = dcol[i] or (_apply_case(k, dpcol[i]) if dpcol[i] else k)
        rows.append({"k": k, "d": d})
    for f, col in obj.get("cols", {}).items():
        if isinstance(col, list):
            for i in range(n):
                rows[i][f] = col[i]
        else:
            for i in range(n):
                rows[i][f] = col["d"][col["i"][i]]
    for i in range(n):
        rows[i]["u"] = build._client_slug(rows[i]["k"])
    for i in obj.get("ux", []):
        rows[i]["u"] = ""
    uxv = obj.get("uxv")
    if uxv:
        for j, i in enumerate(uxv["i"]):
            rows[i]["u"] = uxv["d"][j]
    return rows


def _norm_expected(build, e: dict) -> dict:
    out = {"k": e.get("k") or "", "d": e.get("d") or "", "u": e.get("u") or ""}
    for f in build.XMAP_FIELDS:
        v = e.get(f)
        if v is None or v == "" or v == []:
            continue
        out[f] = v
    return out


def _sort_key(d: dict):
    return json.dumps(d, ensure_ascii=False, sort_keys=True)


def _entries_fixture() -> list[dict]:
    return [
        {"k": "Aspirin", "d": "ASPIRIN", "x": "Acetylsalicylic acid", "xz": ["阿司匹林"],
         "s": ["100 mg", "500 mg"], "f": "tablet", "fs": ["tablet|100 mg;500 mg"],
         "c": ["US", "GB"], "v": "s-aspirin", "vs": ["s-aspirin"], "t": 1, "n": 12,
         "eo": 0, "nc": 0, "m": "Bayer", "u": "Aspirin.html", "db": "a",
         "rl": "ir", "sl": "sodium", "wi": "w1", "l": "warning", "cu": "",
         "g": "famA", "gn": "family A note"},
        {"k": "泰诺", "d": "泰诺", "x": "Paracetamol", "xz": ["对乙酰氨基酚"],
         "s": ["500 mg"], "f": "tablet", "fs": ["tablet|500 mg"], "c": ["CN"],
         "v": "s-paracetamol", "vs": [], "t": 1, "n": 3, "eo": 1, "u": "", "db": "other"},
        {"k": "Combo X", "d": "Combo X", "x": "A + B", "s": ["5 mg"],
         "c": ["KR"], "v": "s-a", "vs": ["s-a", "s-b"], "t": 1, "n": 1,
         "u": "Combo-X.html", "db": "other"},
        {"k": "Name only", "d": "Name only", "x": "Unknown", "c": [], "v": "",
         "vs": [], "t": 1, "n": 0, "u": "Name-only.html"},
        # u 例外：被推导出的 slug 与真实 u 不同
        {"k": "U-exc", "d": "U-exc", "x": "U", "v": "s-u", "vs": ["s-u"],
         "c": ["JP"], "u": "special-file.html", "t": 1, "n": 2},
        # 无 u 但 slug 本可推导 → ux 例外（u 必须保持空）
        {"k": "No page", "d": "No page", "x": "N", "v": "s-u", "vs": ["s-u"],
         "c": ["JP"], "u": "", "t": 1, "n": 4},
        # astral key：JS 推导长度与 Python 不同，必须作为例外存 u
        {"k": "Z\U0001F600", "d": "Z\U0001F600", "x": "Emoji", "v": "s-emoji",
         "vs": ["s-emoji"], "c": ["JP"], "u": "Z-emoji.html", "t": 1, "n": 1},
        {"k": "A long name " * 9, "d": "A long name " * 9, "x": "Long",
         "v": "s-long", "vs": ["s-long"], "c": ["JP"], "u": "long-hash.html", "t": 1, "n": 1},
    ]


class Anti1PerfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = _load_build()
        cls.tmpdir = Path(tempfile.mkdtemp(prefix="anti1-"))
        cls.old_out = cls.build.OUT
        cls.entries = _entries_fixture()

    @classmethod
    def tearDownClass(cls):
        cls.build.OUT = cls.old_out

    def test_xmap_encode_buckets_roundtrip_and_determinism(self):
        b = self.build
        out1, out2 = self.tmpdir / "o1", self.tmpdir / "o2"
        b.OUT = out1
        manifest1 = b.encode_xmap(self.entries)
        snap1 = {p.name: p.read_bytes() for p in (out1 / "data" / "idx").glob("xmap*.json")}
        b.OUT = out2
        manifest2 = b.encode_xmap(self.entries)
        snap2 = {p.name: p.read_bytes() for p in (out2 / "data" / "idx").glob("xmap*.json")}
        self.assertEqual(json.dumps(manifest1, sort_keys=True), json.dumps(manifest2, sort_keys=True))
        self.assertEqual(snap1, snap2, "xmap 生成必须逐字节确定")
        self.assertEqual(manifest1["v"], 1)
        self.assertEqual(manifest1["nb"], b.XMAP_BUCKETS)
        self.assertEqual(len(manifest1["buckets"]), b.XMAP_BUCKETS)
        idx_dir = out1 / "data" / "idx"
        total = 0
        for meta in manifest1["buckets"]:
            p = out1 / meta["f"].replace("data/idx/", "data/idx/")
            self.assertTrue(p.exists(), meta["f"])
            self.assertEqual(p.stat().st_size, meta["bytes"])
            total += meta["bytes"]
        self.assertEqual(manifest1["family"]["f"], "data/idx/xmap-family.json")
        fam_meta = manifest1["family"]
        self.assertEqual((idx_dir / "xmap-family.json").stat().st_size, fam_meta["bytes"])
        self.assertEqual(manifest1["bytes"], total + fam_meta["bytes"])
        # 每个有成分的条目，按其每个 vs/v 落到对应桶且只出现一次；字段解码后与源一致
        decoded = {}
        for meta in manifest1["buckets"]:
            obj = json.loads((idx_dir / Path(meta["f"]).name).read_text(encoding="utf-8"))
            decoded[meta["b"]] = _decode_bucket(b, obj)
            self.assertEqual(len(decoded[meta["b"]]), meta["n"])
        for e in self.entries:
            sids = e.get("vs") or ([e["v"]] if e.get("v") else [])
            for sid in set(sids):
                bid = b.xmap_bucket_of(sid)
                rows = [r for r in decoded[bid] if r["k"] == e["k"]]
                self.assertEqual(len(rows), 1, f"{e['k']} in bucket {bid}")
                self.assertEqual(_sort_key(rows[0]), _sort_key(_norm_expected(b, e)))
        # 无成分条目不应进任何桶
        all_keys = {r["k"] for rows in decoded.values() for r in rows}
        self.assertNotIn("Name only", all_keys)
        # 多成分条目进入两个桶且每桶各一次
        combo_buckets = {b.xmap_bucket_of(s) for s in ("s-a", "s-b")}
        for bid in combo_buckets:
            self.assertEqual(sum(1 for r in decoded[bid] if r["k"] == "Combo X"), 1)
        # 品牌家族
        fam = json.loads((idx_dir / "xmap-family.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(fam["families"].keys()), ["famA"])
        frows = _decode_bucket(b, fam["families"]["famA"])
        self.assertEqual([r["k"] for r in frows], ["Aspirin"])
        # 特殊 u
        all_rows = {r["k"]: r for rows in decoded.values() for r in rows}
        self.assertEqual(all_rows["No page"]["u"], "")
        self.assertEqual(all_rows["U-exc"]["u"], "special-file.html")
        self.assertEqual(all_rows["Z\U0001F600"]["u"], "Z-emoji.html")
        self.assertEqual(all_rows["A long name " * 9]["u"], "long-hash.html")
        # hash / bucket 边界与确定性
        self.assertEqual(b.xmap_bucket_of(""), 0)
        for sid in ("s-aspirin", "s-paracetamol", "s-a", "s-b", "s-emoji", "非ASCII成分"):
            h = b._xmap_hash(sid)
            self.assertEqual(b.xmap_bucket_of(sid), h % b.XMAP_BUCKETS)
            self.assertTrue(0 <= h <= 0xFFFFFFFF)

    def test_js_fixture_detail_boundary_and_xmap_decode(self):
        b = self.build
        out = self.tmpdir / "jsfix"
        b.OUT = out
        manifest = b.encode_xmap(self.entries)
        idx_dir = out / "data" / "idx"
        # 造一个足够小的桶对象给 JS 解码（含 d 的大小写模式 / 数组 / 异常 u）
        sample_entries = [e for e in self.entries
                          if e.get("v") in ("s-aspirin", "s-paracetamol", "s-u", "s-emoji")]
        sample_bucket = b._encode_xmap_bucket(sample_entries)
        expected = [_norm_expected(b, e) for e in sample_entries]
        sids = ["s-aspirin", "s-paracetamol", "s-a", "s-b", "s-emoji", "非ASCII成分", ""]
        hash_cases = [[s, b.xmap_bucket_of(s) if s else 0] for s in sids]
        real_manifest = ROOT / "data" / "idx" / "detail-manifest.json"
        dm = json.loads(real_manifest.read_text(encoding="utf-8")) if real_manifest.exists() else None
        fixture = {
            "bucket": sample_bucket,
            "expected": expected,
            "hash_cases": hash_cases,
            "detail_manifest": dm,
        }
        TMP.mkdir(exist_ok=True)
        fpath = TMP / "anti1_frontend_fixture.json"
        fpath.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
        # APP_JS 语法检查
        src = BUILD.read_text(encoding="utf-8")
        mark = 'APP_JS = r"""'
        a = src.index(mark) + len(mark)
        app = src[a:src.index('\n"""\n', a)]
        app_js = TMP / "anti1_app_extracted.js"
        app_js.write_text(app, encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        chk = subprocess.run([NODE, "--check", str(app_js)], cwd=str(ROOT),
                             capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)
        proc = subprocess.run([NODE, str(ROOT / "tests" / "anti1_frontend_fixture.js"), str(fpath)],
                              cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", env=env)
        sys.stdout.write(proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_static_no_core_auto_prefetch(self):
        src = BUILD.read_text(encoding="utf-8")
        for needle in ("ensureCoreInBackground", "ensureIndexOnDemand", "requestIdleCallback",
                       "CORE_BG_DELAY"):
            self.assertNotIn(needle, src, f"普通搜索 core 自动预取残留：{needle}")
        # 换国家：只 startSearch，不 loadIndex / core
        m = re.search(r"ctry\.addEventListener\('change',\s*\(\)\s*=>\s*\{(.*?)\n\}\);", src, re.S)
        self.assertIsNotNone(m, "找不到 ctry change 处理块")
        block = m.group(1)
        self.assertIn("startSearch()", block)
        self.assertNotIn("loadIndex", block)
        self.assertNotIn("ensureIndex", block)
        self.assertNotIn("core.json", block)
        self.assertNotIn("data/idx/core", block)
        # 普通分片路径的 catch 不再回退整份 core
        m2 = re.search(r"SHARD_P = loadShardedIndex\(q\)(.*?)\n\}", src, re.S)
        self.assertIsNotNone(m2)
        self.assertNotIn("loadIndex", m2.group(1))
        # detail manifest 接线
        self.assertIn('data/idx/detail-manifest.json', src)
        self.assertIn("pickOtherDetailShard", src)
        self.assertIn("loadDetailBucket(detBucketOf(e), k)", src)
        # xmap 产物名
        self.assertIn('"xmap.json"', src)
        self.assertIn("xmap-family.json", src)
        # `?legacy=1` 明确回退仍在
        self.assertIn("const LEGACY = new URLSearchParams(location.search).get('legacy') === '1';", src)

    def test_real_detail_manifest_contract_if_present(self):
        p = ROOT / "data" / "idx" / "detail-manifest.json"
        if not p.exists():
            self.skipTest("data/idx/detail-manifest.json 尚未生成（backend 负责）")
        dm = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(dm.get("v"), 1)
        other = dm["buckets"]["other"]
        self.assertGreater(len(other), 0)
        prev = None
        for s in other:
            for k in ("f", "first", "last", "n", "bytes"):
                self.assertIn(k, s)
            self.assertLessEqual(s["first"], s["last"])
            if prev is not None:
                self.assertLess(prev["last"], s["first"], "other 分片区间必须连续不重叠且按 Python 序")
            prev = s
            fp = ROOT / s["f"]
            self.assertTrue(fp.exists(), s["f"])
            if fp.exists():
                self.assertEqual(fp.stat().st_size, s["bytes"], s["f"])


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    unittest.main(verbosity=2)
