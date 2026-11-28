"""KR / JP 本地文字（Hangul / Kana）检索回归 —— v1.2.9 L1/L3。

背景：`name_key.script` 曾把韩文/纯假名标成 `latin`；浏览器韩文检索不命中
（2026-11-28 LANG1-B 评估 §1.3 / §1.4）。本测试**从 `data/drugs.db` 现查真实主名**，
名字与期望成分都来自库，不手写：

1. 这些主名 key 的 `script` 标签必须是 `hangul` / `kana`（回填回归）；
2. 查询原文经 `normalize()` 后必须等于库内 `key_id / norm`——这是服务端检索
   exact 分支（`SearchIndex._resolve_keys`）命中的前提，也是浏览器 P0 的根因口径；
3. `SearchIndex.name_page(key_id)` 必须带出该产品登记的成分与国家。

端到端 `SearchIndex.search()` 的 KR/JP 用例在 `tests/trilingual/run_tests.py`
（cat=ko/ja，需要全量 CI / 本地发布前跑；本模块保持快，进 fast CI）。

无 `data/drugs.db` 时整类 skip（CI 无库；本地发布前必跑）。
运行：python -m unittest discover -s lib -t lib -v
"""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "drugs.db"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "etl"))

from lib.search import SearchIndex  # noqa: E402
from normalize_name import normalize  # noqa: E402

# 固定用例（评估报告点名的用户可见 / 对照用例），名字与成分仍从 DB 取。
FIXED = [("KR", "KR-200805356"), ("JP", "JP-1124001B1039")]
# 每个文字系统再补 2 条自动抽样（按 product_id 排序，跳过无主名的产品）。
SAMPLE_N = 2

_JOIN = """
    FROM product p
    JOIN product_name pn ON pn.product_id = p.product_id
         AND pn.name_type = 'trade' AND pn.is_primary = 1
    JOIN name_key nk ON nk.key_id = pn.key_id
    JOIN name_variant nv ON nv.key_id = nk.key_id
     AND nv.v_id = (SELECT MIN(v_id) FROM name_variant WHERE key_id = nk.key_id)
    JOIN product_component pc ON pc.product_id = p.product_id
    JOIN variant v ON v.variant_id = pc.variant_id
    JOIN substance s ON s.substance_id = v.substance_id
"""


def _rows(db: sqlite3.Connection, country: str, script: str, *, limit: int | None,
          product_id: str | None = None) -> list[dict]:
    sql = (
        "SELECT p.product_id, pn.key_id, nv.raw, s.inn_en " + _JOIN
        + " WHERE p.country = ? AND nk.script = ? AND p.status = 'active'"
    )
    params: list = [country, script]
    if product_id:
        sql += " AND p.product_id = ?"
        params.append(product_id)
    sql += " ORDER BY p.product_id, pc.ord"
    if limit:
        sql += f" LIMIT {int(limit)}"
    cases: dict[str, dict] = {}
    for pid, kid, raw, inn in db.execute(sql, params):
        row = cases.setdefault(
            pid, {"product_id": pid, "country": country, "script": script,
                  "key_id": kid, "raw": raw or "", "inns": set()},
        )
        if inn:
            row["inns"].add(inn)
    return list(cases.values())


def load_cases(db: sqlite3.Connection) -> list[dict]:
    cases: list[dict] = []
    for country, pid in FIXED:
        script = "hangul" if country == "KR" else "kana"
        cases.extend(_rows(db, country, script, limit=None, product_id=pid))
    for country, script in (("KR", "hangul"), ("JP", "kana")):
        picked = {c["product_id"] for c in cases}
        rows = [
            r for r in _rows(db, country, script, limit=50)
            if r["product_id"] not in picked and r["raw"]
        ]
        cases.extend(rows[:SAMPLE_N])
    return [c for c in cases if c["raw"] and c["inns"]]


class LocalScriptSearchTest(unittest.TestCase):
    """KR/JP 本地文字主名：标签 + 服务端 exact 命中前提（名字/期望全部取自 DB）。"""

    @classmethod
    def setUpClass(cls) -> None:
        if not DB.exists():
            raise unittest.SkipTest(f"缺 {DB}（CI 无库；本地发布前跑）")
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        cls.cases = load_cases(cls.db)
        cls.idx = SearchIndex(DB)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.idx.close()
        cls.db.close()

    def test_cases_loaded(self) -> None:
        # 至少 3 条、KR/JP 两边都有（防止 SQL 退化成空集后静默通过）
        self.assertGreaterEqual(len(self.cases), 3)
        self.assertEqual({"KR", "JP"}, {c["country"] for c in self.cases})

    def test_script_tag(self) -> None:
        for case in self.cases:
            with self.subTest(product=case["product_id"]):
                got = self.db.execute(
                    "SELECT script FROM name_key WHERE key_id = ?", (case["key_id"],)
                ).fetchone()
                self.assertIsNotNone(got)
                self.assertEqual(case["script"], got[0])

    def test_normalized_query_is_stored_key(self) -> None:
        """查询侧归一化结果必须与库内 key 一字不差（服务端 exact 分支的前提）。"""
        for case in self.cases:
            with self.subTest(product=case["product_id"]):
                n = normalize(case["raw"])
                self.assertEqual(n.script, case["script"], case["raw"])
                stored = self.db.execute(
                    "SELECT norm FROM name_key WHERE key_id = ?", (case["key_id"],)
                ).fetchone()
                self.assertIsNotNone(stored)
                self.assertEqual(n.norm, stored[0])
                self.assertIn(n.norm, self.idx._norm_set)

    def test_name_page_maps_substance(self) -> None:
        for case in self.cases:
            with self.subTest(product=case["product_id"]):
                page = self.idx.name_page(case["key_id"])
                self.assertIsNotNone(page)
                self.assertEqual(page["script"], case["script"])
                inns = {s["inn_en"] for s in page["substances"]}
                self.assertTrue(
                    case["inns"] & inns,
                    f"名字页没带出成分：期望 {case['inns']} / 实际 {inns}",
                )
                self.assertIn(case["country"], page["countries"])


if __name__ == "__main__":
    unittest.main()
