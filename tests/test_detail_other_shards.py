"""ANTI-1：detail-other 分片 + detail-manifest.json 契约测试。

覆盖：
1. `split_other_bucket` 纯函数：严格字节上限、Python 字符串序、连续闭区间、
   无漏无重、v/t/r/s/p 共享表保持、逐 key 明细等价、单 key 超限抛错、空桶；
2. 生成物 `data/idx/detail-other-NN.json` + `data/idx/detail-manifest.json`：
   manifest 字段/路径/首尾/n/bytes 自洽、每片 ≤1,500,000 B、旧 `detail-other.json` 已清理；
3. 若存在生成前备份 `.tmp/anti1-detail/backup/detail-other.json`，逐 key / 共享表
   对比原产物完全等价（本地验收用；CI 无 .tmp 时跳过）；
4. `write_outputs` 只清理本脚本命名空间（过期分片/旧 other 桶），不碰 `core.json`
   或无关 `detail-*.json`。

单独跑：`python -m unittest tests.test_detail_other_shards -v`
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ETL = ROOT / "etl" / "build_detail_buckets.py"
IDX = ROOT / "data" / "idx"
MANIFEST = IDX / "detail-manifest.json"
BACKUP = ROOT / ".tmp" / "anti1-detail" / "backup" / "detail-other.json"
BASELINE = ROOT / ".tmp" / "anti1-detail" / "baseline.json"
SHARD_LIMIT = 1_500_000


def load_etl():
    """只加载 etl/build_detail_buckets.py 的常量/函数（不跑 main()）。"""
    spec = importlib.util.spec_from_file_location("etl_build_detail_buckets_anti1", ETL)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 etl/build_detail_buckets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sample_kmap() -> dict[str, list[list]]:
    """混合韩文/假名/中文/拉丁/符号 key，行结构模拟 12 字段紧凑数组。"""
    keys = [f"k{i:03d}" for i in range(90)] + [
        "가나다", "나비", "다람쥐", "かな", "カナ", "ワーファリン", "中文键",
        "Z", "a", "#hash", "~tilde", "éclair", "가", "각",
    ]
    return {
        k: [[f"P-{i}", "KR", "브랜드", "1 bottle", f"A{i}", 0, "2026-01-01",
             0, "10 mg", "MAH", "suffix", 0]]
        for i, k in enumerate(keys)
    }


class ShardHelpersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.etl = load_etl()
        cls._orig_bucket_fn = cls.etl._BUCKET_FN

    @classmethod
    def tearDownClass(cls) -> None:
        cls.etl._BUCKET_FN = cls._orig_bucket_fn

    def test_split_respects_limit_order_and_equivalence(self) -> None:
        etl = self.etl
        kmap = _sample_kmap()
        src_names = ["SRC-0", "SRC-1"]
        pref_list = ["https://example.com/drugs/", ""]
        max_bytes = 900
        shards = etl.split_other_bucket(kmap, pref_list, src_names, max_bytes)
        self.assertGreater(len(shards), 2, "样例应被切成多片")
        merged: dict[str, list[list]] = {}
        actual_order: list[str] = []
        prev_last = None
        for sh in shards:
            data = sh["data"]
            self.assertLessEqual(len(data), max_bytes)
            self.assertEqual(len(data), sh["bytes"])
            payload = json.loads(data.decode("utf-8"))
            self.assertEqual(list(payload), ["v", "t", "r", "s", "p", "k"])
            self.assertEqual(payload["v"], 1)
            self.assertEqual(payload["t"], etl.STATUSES)
            self.assertEqual(payload["r"], etl.RELEASES)
            self.assertEqual(payload["s"], src_names)
            self.assertEqual(payload["p"], pref_list)
            keys = list(payload["k"])
            self.assertEqual(keys, sorted(keys), "分片内 key 必须按 Python 字符串序")
            self.assertEqual(len(keys), sh["n"])
            self.assertEqual(keys[0], sh["first"])
            self.assertEqual(keys[-1], sh["last"])
            if prev_last is not None:
                self.assertLess(prev_last, keys[0], "分片区间必须连续无重叠")
            prev_last = keys[-1]
            for k in keys:
                self.assertEqual(payload["k"][k], kmap[k], f"明细不等价：{k!r}")
                self.assertNotIn(k, merged, f"key 重复：{k!r}")
                merged[k] = payload["k"][k]
            actual_order.extend(keys)
        self.assertEqual(actual_order, sorted(kmap), "全量 key 覆盖或顺序不符")

        files = {f"detail-other-{i:02d}.json": sh["data"] for i, sh in enumerate(shards)}
        metas = [{"file": f"detail-other-{i:02d}.json", "first": sh["first"],
                  "last": sh["last"], "n": sh["n"], "rows": sh["rows"],
                  "bytes": sh["bytes"]} for i, sh in enumerate(shards)]
        etl._BUCKET_FN = lambda _key: "other"
        check = etl.verify_other_shards(
            kmap, {"other": {0: pref_list[0]}}, src_names, files, metas, max_bytes)
        self.assertTrue(check["all_ok"], check["errors"])
        self.assertEqual(check["keys"], len(kmap))
        self.assertEqual(check["rows"], len(kmap))

        # 自检必须能发现明细被改/缺片，避免「假通过」
        broken = dict(files)
        bad_payload = json.loads(broken["detail-other-00.json"].decode("utf-8"))
        first_key = next(iter(bad_payload["k"]))
        bad_payload["k"][first_key] = [[999]]
        broken["detail-other-00.json"] = json.dumps(
            bad_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        bad_meta = [dict(m) for m in metas]
        bad_meta[0]["bytes"] = len(broken["detail-other-00.json"])
        check_bad = etl.verify_other_shards(
            kmap, {"other": {0: pref_list[0]}}, src_names, broken, bad_meta, max_bytes)
        self.assertFalse(check_bad["all_ok"])

    def test_single_shard_matches_canonical_encode(self) -> None:
        kmap = _sample_kmap()
        pref_list = ["https://example.com/drugs/", ""]
        src_names = ["SRC-0", "SRC-1"]
        shards = self.etl.split_other_bucket(kmap, pref_list, src_names, 10 ** 9)
        self.assertEqual(len(shards), 1)
        self.assertEqual(shards[0]["data"],
                         self.etl._encode_bucket(kmap, pref_list, src_names),
                         "单片输出必须与 json.dumps 的既有编码逐字节一致")
        self.assertEqual(shards[0]["rows"], len(kmap))

    def test_single_key_over_limit_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.etl.split_other_bucket({"k": [[1, 2, 3]]}, [], [], max_bytes=20)

    def test_empty_bucket_and_invalid_limit(self) -> None:
        self.assertEqual(self.etl.split_other_bucket({}, [], [], 100), [])
        with self.assertRaises(ValueError):
            self.etl.split_other_bucket({"k": []}, [], [], 0)

    def test_manifest_ref_default_path(self) -> None:
        self.assertEqual(self.etl.manifest_ref(IDX, "detail-other-00.json"),
                         "data/idx/detail-other-00.json")
        self.assertEqual(
            self.etl.manifest_ref(ROOT / ".tmp" / "anti1-test", "detail-other-00.json"),
            ".tmp/anti1-test/detail-other-00.json")
        m = self.etl.build_manifest(IDX, [
            {"file": "detail-other-00.json", "first": "#1", "last": "가", "n": 2,
             "rows": 3, "bytes": 123}])
        self.assertEqual(m, {"v": 1, "buckets": {"other": [
            {"f": "data/idx/detail-other-00.json", "first": "#1", "last": "가",
             "n": 2, "bytes": 123}]}})
        self.assertEqual(set(m["buckets"]["other"][0]), {"f", "first", "last", "n", "bytes"})

    def test_write_outputs_cleans_only_script_namespace(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            old_names = ["core.json", "notes.txt", "detail-custom.json",
                         "detail-other.json", "detail-other-99.json",
                         "detail-cjk-x.json", "detail-a.json", "detail-manifest.json"]
            for name in old_names:
                (out / name).write_text("old-" + name, encoding="utf-8")
            files = {"detail-a.json": b'{"new":1}',
                     "detail-other-00.json": b'{"new":2}'}
            manifest = {"v": 1, "buckets": {"other": [
                {"f": "data/idx/detail-other-00.json", "first": "a", "last": "b",
                 "n": 2, "bytes": 10}]}}
            removed = self.etl.write_outputs(out, files, manifest)
            self.assertEqual(set(removed),
                             {"detail-other.json", "detail-other-99.json", "detail-cjk-x.json"})
            for untouched in ("core.json", "notes.txt", "detail-custom.json"):
                self.assertEqual((out / untouched).read_text(encoding="utf-8"),
                                 "old-" + untouched)
            self.assertEqual((out / "detail-a.json").read_bytes(), files["detail-a.json"])
            self.assertEqual((out / "detail-other-00.json").read_bytes(),
                             files["detail-other-00.json"])
            self.assertEqual(json.loads((out / "detail-manifest.json").read_text("utf-8")),
                             manifest)


class GeneratedArtifactsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not MANIFEST.exists():
            raise unittest.SkipTest("detail-manifest.json 尚未生成")
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.entries = cls.manifest.get("buckets", {}).get("other", [])
        cls.payloads: list[dict] = []

    def _load_payloads(self) -> list[dict]:
        if not self.payloads:
            for entry in self.entries:
                path = ROOT / entry["f"]
                self.payloads.append(json.loads(path.read_bytes().decode("utf-8")))
        return self.payloads

    def test_manifest_shape_and_shards(self) -> None:
        self.assertEqual(self.manifest.get("v"), 1)
        self.assertEqual(set(self.manifest), {"v", "buckets"})
        self.assertIn("other", self.manifest["buckets"])
        self.assertTrue(self.entries, "other 分片列表不能为空")
        self.assertFalse((IDX / "detail-other.json").exists(),
                         "旧的未拆分 detail-other.json 必须由生成脚本清理")
        self.assertTrue((IDX / "detail-manifest.json").exists())
        total_n = 0
        prev_last = None
        for entry in self.entries:
            self.assertEqual(set(entry), {"f", "first", "last", "n", "bytes"})
            f = entry["f"]
            self.assertTrue(f.startswith("data/idx/detail-other-"), f)
            self.assertTrue(f.endswith(".json"), f)
            self.assertNotEqual(Path(f).name, "detail-manifest.json")
            path = ROOT / f
            self.assertTrue(path.exists(), f"缺分片 {f}")
            self.assertEqual(path.stat().st_size, entry["bytes"])
            self.assertLessEqual(entry["bytes"], SHARD_LIMIT, f"{f} 超过 1.5 MB")
            payload = json.loads(path.read_bytes().decode("utf-8"))
            self.assertEqual(list(payload), ["v", "t", "r", "s", "p", "k"])
            self.assertEqual(payload["v"], 1)
            k = payload["k"]
            keys = list(k)
            self.assertEqual(len(keys), entry["n"])
            self.assertEqual(keys, sorted(keys), f"{f} 的 key 未升序")
            self.assertEqual(keys[0], entry["first"])
            self.assertEqual(keys[-1], entry["last"])
            if prev_last is not None:
                self.assertLess(prev_last, keys[0], "manifest 区间必须连续且不重叠")
            prev_last = keys[-1]
            total_n += entry["n"]
        self.assertEqual(total_n, sum(e["n"] for e in self.entries))

    def test_keys_sorted_unique_and_shared_tables_consistent(self) -> None:
        payloads = self._load_payloads()
        self.assertTrue(payloads)
        ref = payloads[0]
        all_keys: list[str] = []
        for payload in payloads:
            for table in ("t", "r", "s", "p"):
                self.assertEqual(payload[table], ref[table], f"共享表 {table} 不一致")
            all_keys.extend(payload["k"])
        self.assertEqual(all_keys, sorted(all_keys), "跨分片合并后 key 应按字符串序全局升序")
        self.assertEqual(len(all_keys), len(set(all_keys)), "跨分片 key 不能重复")
        self.assertTrue(all_keys)

    @unittest.skipUnless(BACKUP.exists(), "无生成前备份（.tmp 被清理或非本地环境）")
    def test_generated_equals_pre_split_backup(self) -> None:
        orig = json.loads(BACKUP.read_text(encoding="utf-8"))
        payloads = self._load_payloads()
        merged: dict[str, list[list]] = {}
        for payload in payloads:
            for table in ("v", "t", "r", "s", "p"):
                self.assertEqual(payload[table], orig[table], f"共享表 {table} 与原产物不一致")
            for key, rows in payload["k"].items():
                self.assertNotIn(key, merged, f"key 重复：{key!r}")
                merged[key] = rows
        self.assertEqual(list(merged), sorted(orig["k"]), "key 覆盖与原产物不一致")
        self.assertEqual(merged, orig["k"], "key 明细与原产物不一致")

    @unittest.skipUnless(BASELINE.exists(), "无基线记录（.tmp 被清理或非本地环境）")
    def test_non_other_buckets_unchanged(self) -> None:
        import hashlib
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        for name, meta in baseline.get("files", {}).items():
            if name == "detail-other.json":
                continue
            path = IDX / name
            self.assertTrue(path.exists(), f"非 other 桶缺失：{name}")
            self.assertEqual(path.stat().st_size, meta["bytes"], f"{name} 字节数变化")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), meta["sha256"],
                             f"{name} 内容变化")


if __name__ == "__main__":
    unittest.main()
