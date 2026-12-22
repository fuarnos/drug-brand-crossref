# -*- coding: utf-8 -*-
"""ui_sort_smoke 就绪判定单测：普通分片稳定态 + ?legacy=1 core 兼容（只读源码 / 不跑浏览器）。

覆盖：
1. READY_JS 在 Node VM 中的真值表：分片稳定态（POOL_READY && !IDX_P && 所需分片已在
   POOL_FILES）、缺分片、IDX_P 未结束、legacy 等 core、legacy 已就绪、POOL_READY 尚假；
2. PROBE_JS / 错误提示包含新的就绪字段与准确原因（不再一律报 IDX_READY 假）；
3. 导入模块不启动浏览器、不写 site/dist。
用法：& $py tests/test_ui_sort_readiness.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("NODE_EXE") or (
    r"C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe")


def _load_ui_sort():
    sys.path.insert(0, str(ROOT / "deploy"))
    spec = importlib.util.spec_from_file_location("ui_sort_smoke_mod", ROOT / "deploy" / "ui_sort_smoke.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class UiSortReadinessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_ui_sort()

    def _eval_ready(self, state: dict) -> dict:
        """在 Node VM 里以给定全局状态求 READY_STATE_JS 的对象结果。"""
        code = r"""
const vm = require('vm');
const code = process.env.READY_STATE_JS;
let ctx = {
  IDX_READY: __IDX_READY__, POOL_READY: __POOL_READY__, IDX_P: __IDX_P__,
  LEGACY: __LEGACY__, MANIFEST: __MANIFEST__,
  POOL_FILES: new Set(__POOL_FILES__),
  document: {getElementById: function(id){ return id === 'q' ? {value: __QUERY__} : null; }},
  norm: function(s){ return String(s || '').toLowerCase(); },
  splitDose: function(q){ return [q, null]; },
  shardsForQuery: function(nq){
    if(nq === 'plavix') return [{f: 'data/idx/shard-p-0.json'}];
    if(nq === 'tylenol') return [{f: 'data/idx/shard-t-4.json'}];
    return null;
  },
  console: console
};
ctx.globalThis = ctx;
const out = vm.runInNewContext(code, ctx, {timeout: 1000});
process.stdout.write(JSON.stringify(out));
"""
        repl = {
            "__IDX_READY__": json.dumps(state.get("idx_ready", False)),
            "__POOL_READY__": json.dumps(state.get("pool_ready", False)),
            "__IDX_P__": "Promise.resolve(true)" if state.get("idx_pending") else "null",
            "__LEGACY__": json.dumps(state.get("legacy", False)),
            "__MANIFEST__": json.dumps({"v": "test"}) if state.get("manifest", True) else "null",
            "__POOL_FILES__": json.dumps(state.get("pool_files", [])),
            "__QUERY__": json.dumps(state.get("query", "plavix")),
        }
        for k, v in repl.items():
            code = code.replace(k, v)
        env = dict(os.environ, READY_STATE_JS=self.mod.READY_STATE_JS, PYTHONIOENCODING="utf-8")
        proc = subprocess.run([NODE, "-e", code], capture_output=True, text=True,
                              encoding="utf-8", env=env, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_shard_stable_state_ready(self):
        r = self._eval_ready({"pool_ready": True, "query": "plavix",
                              "pool_files": ["data/idx/shard-p-0.json"]})
        self.assertTrue(r["ready"])
        self.assertEqual(r["mode"], "shard")
        self.assertTrue(r["pool_ready"])
        self.assertFalse(r["idx_ready"])
        self.assertFalse(r["idx_pending"])

    def test_missing_shard_not_ready(self):
        r = self._eval_ready({"pool_ready": True, "query": "plavix", "pool_files": []})
        self.assertFalse(r["ready"])
        self.assertEqual(r["mode"], "wait-shards")
        self.assertEqual(r["missing_shards"], ["data/idx/shard-p-0.json"])

    def test_idx_pending_blocks_shard_ready(self):
        r = self._eval_ready({"pool_ready": True, "idx_pending": True, "query": "plavix",
                              "pool_files": ["data/idx/shard-p-0.json"]})
        self.assertFalse(r["ready"])
        self.assertEqual(r["mode"], "wait-core-pending")

    def test_pool_not_ready_or_manifest_missing(self):
        r = self._eval_ready({"pool_ready": False, "query": "plavix"})
        self.assertFalse(r["ready"])
        self.assertEqual(r["mode"], "wait-pool")
        r = self._eval_ready({"pool_ready": True, "manifest": False, "query": "plavix",
                              "pool_files": ["data/idx/shard-p-0.json"]})
        self.assertFalse(r["ready"])
        self.assertEqual(r["mode"], "wait-manifest")

    def test_legacy_requires_idx_ready(self):
        r = self._eval_ready({"legacy": True, "idx_ready": False, "pool_ready": False,
                              "query": "plavix"})
        self.assertFalse(r["ready"])
        self.assertEqual(r["mode"], "legacy-wait-core")
        r = self._eval_ready({"legacy": True, "idx_ready": True, "pool_ready": False,
                              "query": "plavix"})
        self.assertTrue(r["ready"])
        self.assertEqual(r["mode"], "core")

    def test_query_without_shard_is_still_ready(self):
        # 某首字符没有分片 = 真零结果（ANTI-1B）；POOL_READY 已由 loadShardedIndex 置真。
        r = self._eval_ready({"pool_ready": True, "query": "zzz", "pool_files": []})
        self.assertTrue(r["ready"])
        self.assertEqual(r["mode"], "shard")

    def test_probe_and_error_messages_have_shard_context(self):
        mod = self.mod
        for needle in ("pool_ready", "idx_ready", "idx_pending", "ready_mode",
                       "missing_shards", "manifest_ready"):
            self.assertIn(needle, mod.PROBE_JS)
        for needle in ("POOL_READY", "IDX_P", "POOL_FILES", "shardsForQuery", "LEGACY", "IDX_READY"):
            self.assertIn(needle, mod.READY_JS)
        d = mod.readiness_error_detail({"pool_ready": False, "idx_ready": False,
                                        "manifest_ready": True}, 30)
        self.assertIn("普通分片路径", d)
        self.assertIn("POOL_READY", d)
        self.assertNotIn("core 索引", d)
        d = mod.readiness_error_detail({"pool_ready": True, "idx_ready": False,
                                        "missing_shards": ["data/idx/shard-p-0.json"]}, 30)
        self.assertIn("POOL_FILES", d)
        self.assertIn("shard-p-0.json", d)
        d = mod.readiness_error_detail({"legacy": True, "pool_ready": False,
                                        "idx_ready": False}, 30)
        self.assertIn("legacy 模式 core 索引", d)
        d = mod.readiness_error_detail({"idx_pending": True, "pool_ready": True,
                                        "idx_ready": False}, 30)
        self.assertIn("显式完整索引仍在加载", d)


if __name__ == "__main__":
    unittest.main(verbosity=2)
