# -*- coding: utf-8 -*-
"""ANTI-6：GoatCounter 报表的主域路径口径与搜索词周报单测。

运行（仓库根目录）：
    & $py -m unittest tests.test_analytics_report -v

覆盖：主域根路径 / 历史前缀 / 旧域名 / 绝对 URL 归一、search-* 与 search0-* 归集、
?lang&q_len 查询串剥离后按词累加、零结果计数与零结果率、hits 分页、周报元数据。
全部用内存 fixture，不联网、不读写 .env、不写任何报表。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load_analytics():
    """deploy/ 无 __init__.py，按文件路径加载。"""
    path = ROOT / "deploy" / "analytics_report.py"
    spec = importlib.util.spec_from_file_location("deploy_analytics_report_test", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


analytics = _load_analytics()


class PathNormalizationTests(unittest.TestCase):
    def test_site_constants_use_main_domain(self) -> None:
        self.assertEqual(analytics.SITE_URL, "https://drugcrossref.com/")
        self.assertEqual(analytics.SITE_PATH_PREFIX, "")
        self.assertEqual(analytics.LEGACY_SITE_PATH_PREFIX, "/drug-brand-crossref")

    def test_normalize_root_and_legacy_paths(self) -> None:
        cases = {
            "/": "/",
            "/zh/": "/zh/",
            "https://drugcrossref.com/": "/",
            "https://drugcrossref.com/zh/?q=x#frag": "/zh/?q=x#frag",
            "/drug-brand-crossref": "/",
            "/drug-brand-crossref/": "/",
            "/drug-brand-crossref/zh/": "/zh/",
            "drug-brand-crossref/zh/": "/zh/",
            "https://fuarnos.github.io/drug-brand-crossref/zh/": "/zh/",
            "/drug-brand-crossrefish/x": "/drug-brand-crossrefish/x",
            "https://example.com/zh/": "https://example.com/zh/",
            "search-tylenol?lang=en&q_len=7": "search-tylenol?lang=en&q_len=7",
            "/drug-brand-crossref/search-tylenol?lang=zh&q_len=7":
                "/search-tylenol?lang=zh&q_len=7",
            "": "/",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(analytics.normalize_path(raw), expected)

    def test_site_route_filter(self) -> None:
        for path in ("/", "/zh/", "/drug-brand-crossref", "/drug-brand-crossref/zh/",
                     "https://drugcrossref.com/zh/",
                     "https://fuarnos.github.io/drug-brand-crossref/zh/"):
            with self.subTest(path=path):
                self.assertTrue(analytics.is_site_route(path))
        for path in ("", "wp-admin.php", "search-tylenol", "https://example.com/zh/"):
            with self.subTest(path=path):
                self.assertFalse(analytics.is_site_route(path))


class _AggregateFixtureClient:
    """最小 GoatCounter 替身：返回根路径 / 旧前缀 / 事件混合的 hits。"""

    __test__ = False  # 防止 unittest 误收集

    def __init__(self) -> None:
        self.hits_rows = [
            {"path_id": 1, "path": "/", "event": False, "title": "首页", "count": 3,
             "stats": [{"day": "2026-12-22", "daily": 3}]},
            {"path_id": 2, "path": "/drug-brand-crossref/zh/", "event": False,
             "title": "", "count": 4, "stats": [{"day": "2026-12-22", "daily": 4}]},
            {"path_id": 3, "path": "/search-tylenol?lang=zh&q_len=7",
             "event": True, "count": 2, "stats": []},
            {"path_id": 4, "path": "/drug-brand-crossref/search-tylenol?lang=en&q_len=7",
             "event": True, "count": 3, "stats": []},
            {"path_id": 5, "path": "search0-tyenol?lang=en&q_len=7",
             "event": True, "count": 1, "stats": []},
            {"path_id": 6,
             "path": "/drug-brand-crossref/search0-%E6%B3%B0%E8%AF%BA?lang=zh&q_len=2",
             "event": True, "count": 1, "stats": []},
            {"path_id": 7, "path": "click-result", "event": True,
             "count": 2, "stats": []},
        ]

    def get(self, page: str, params: dict | None = None, retries: int = 3) -> dict:
        if page == "/stats/total":
            return {"total": 12, "total_events": 9,
                    "stats": [{"day": "2026-12-22", "daily": 12}]}
        return {}

    def hits(self, start: str, end: str) -> list[dict]:
        return self.hits_rows

    def stats(self, page: str, start: str, end: str, **extra) -> list[dict]:
        return []


class SearchAggregationTests(unittest.TestCase):
    def test_aggregate_normalizes_and_classifies_search_events(self) -> None:
        agg = analytics.aggregate(_AggregateFixtureClient(), "start", "end")
        by_id = {row["path_id"]: row for row in agg["paths"]}
        self.assertEqual(by_id[1]["path"], "/")
        self.assertEqual(by_id[2]["path"], "/zh/")
        self.assertEqual(by_id[3]["path"], "/search-tylenol?lang=zh&q_len=7")
        self.assertEqual(by_id[4]["path"], "/search-tylenol?lang=en&q_len=7")
        self.assertEqual(by_id[5]["path"], "search0-tyenol?lang=en&q_len=7")
        self.assertEqual(
            by_id[6]["path"],
            "/search0-%E6%B3%B0%E8%AF%BA?lang=zh&q_len=2",
        )
        self.assertEqual({p["path_id"] for p in agg["search_events"]}, {3, 4})
        self.assertEqual({p["path_id"] for p in agg["zero_result_events"]}, {5, 6})
        self.assertEqual({p["path_id"] for p in agg["events"]}, {3, 4, 5, 6, 7})
        self.assertEqual({p["path_id"] for p in agg["pages"]}, {1, 2})
        self.assertEqual(agg["totals"]["hits"], 12)

        got = analytics.summarize_search_events(agg["events"], [], [])
        self.assertEqual(got["counts"], {
            "search": 5,
            "zero": 2,
            "zero_rate": 0.4,
            "distinct_queries": 1,
            "distinct_zero": 2,
        })
        self.assertEqual(got["top_queries"], [{"term": "tylenol", "count": 5}])
        self.assertEqual(
            {row["term"]: row["count"] for row in got["top_zero"]},
            {"tyenol": 1, "泰诺": 1},
        )

    def test_summary_merges_variants_and_decodes_terms(self) -> None:
        events = [
            {"path": "search-tylenol?lang=zh&q_len=7", "count": 2},
            {"path": "/drug-brand-crossref/search-tylenol?lang=en&q_len=7", "count": 3},
            {"path": "https://drugcrossref.com/search-tylenol?lang=zh&q_len=7", "count": 1},
            {"path": "/search-%E6%B3%B0%E8%AF%BA?lang=zh&q_len=2", "count": 2},
            {"path": "/drug-brand-crossref/search-%E6%B3%B0%E8%AF%BA?lang=en&q_len=2",
             "count": 1},
            {"path": "/drug-brand-crossref/search0-%E6%B3%B0%E8%AF%BA?lang=zh&q_len=2",
             "count": 1},
            {"path": "search0-tylenol?lang=en&q_len=7", "count": 5},
            {"path": "click-result", "count": 99},
        ]
        got = analytics.summarize_search_events(events, [{"id": "en", "count": 9}],
                                                [{"id": "US", "count": 9}])
        self.assertEqual(got["counts"], {
            "search": 9,
            "zero": 6,
            "zero_rate": 0.6667,
            "distinct_queries": 2,
            "distinct_zero": 2,
        })
        self.assertEqual(got["top_queries"], [
            {"term": "tylenol", "count": 6},
            {"term": "泰诺", "count": 3},
        ])
        self.assertEqual(got["top_zero"], [
            {"term": "tylenol", "count": 5},
            {"term": "泰诺", "count": 1},
        ])
        terms = [r["term"] for r in got["top_queries"] + got["top_zero"]]
        self.assertTrue(all("?" not in t and "%" not in t and "lang=" not in t for t in terms))
        self.assertEqual(got["by_language"], [{"id": "en", "count": 9}])
        self.assertEqual(got["by_country"], [{"id": "US", "count": 9}])

    def test_search_prefix_requires_dash(self) -> None:
        for path in ("searching-term", "search0foo", "click-result", ""):
            with self.subTest(path=path):
                self.assertIsNone(analytics._classify_search_event(path))


class _PagedClient(analytics.GoatCounter):
    """模拟 /stats/hits：每页最多 limit，exclude_paths 为 CSV，返回 more。"""

    def __init__(self, total: int) -> None:
        super().__init__("unit-test", "unit-test-token")
        self.calls: list[dict] = []
        self.rows = [
            {"path_id": i, "path": f"/p/{i}", "event": False, "count": 1, "stats": []}
            for i in range(1, total + 1)
        ]

    def get(self, path: str, params: dict | None = None, retries: int = 3) -> dict:
        self.assert_path(path)
        call = dict(params or {})
        self.calls.append(call)
        excluded = {
            int(value) for value in str(call.get("exclude_paths", "")).split(",") if value
        }
        remaining = [row for row in self.rows if row["path_id"] not in excluded]
        limit = int(call["limit"])
        page = remaining[:limit]
        return {"hits": page, "more": len(remaining) > len(page)}

    @staticmethod
    def assert_path(path: str) -> None:
        if path != "/stats/hits":
            raise AssertionError(f"unexpected path: {path}")


class HitsPaginationTests(unittest.TestCase):
    def test_hits_fetches_all_pages_with_csv_exclude_paths(self) -> None:
        client = _PagedClient(205)
        rows = client.hits("start", "end")
        self.assertEqual(len(rows), 205)
        self.assertEqual({row["path_id"] for row in rows}, set(range(1, 206)))
        self.assertEqual(len(client.calls), 3)
        for index, call in enumerate(client.calls):
            with self.subTest(index=index):
                self.assertEqual(call["limit"], 100)
                self.assertEqual(call["group"], "day")
                if index == 0:
                    self.assertNotIn("exclude_paths", call)
                else:
                    self.assertIsInstance(call["exclude_paths"], str)
        self.assertEqual(len(client.calls[1]["exclude_paths"].split(",")), 100)
        self.assertEqual(len(client.calls[2]["exclude_paths"].split(",")), 200)

    def test_hits_more_without_new_ids_raises(self) -> None:
        class _StuckClient(analytics.GoatCounter):
            def get(self, path: str, params: dict | None = None, retries: int = 3) -> dict:
                return {"hits": [{"path_id": 1, "path": "/", "event": False, "count": 1}],
                        "more": True}

        with self.assertRaisesRegex(RuntimeError, "分页异常"):
            _StuckClient("unit-test", "unit-test-token").hits("start", "end")


class WeeklyReportTests(unittest.TestCase):
    def test_search_weekly_metadata_and_rendered_caveats(self) -> None:
        doc = analytics.search_weekly(
            _AggregateFixtureClient(), "2026-12-23",
            "2026-12-17T00:00:00Z", "2026-12-24T00:00:00Z",
        )
        meta = doc["_meta"]
        self.assertEqual(meta["site_url"], "https://drugcrossref.com/")
        self.assertEqual(meta["site_path_prefix"], "")
        self.assertEqual(meta["legacy_site_path_prefix"], "/drug-brand-crossref")
        self.assertIn("历史 /drug-brand-crossref 前缀", doc["notes"][0])
        self.assertIn("?lang=…&q_len=…", doc["notes"][0])
        self.assertEqual(doc["search"]["counts"]["search"], 5)
        self.assertEqual(doc["search"]["counts"]["zero"], 2)

        md = analytics.render_search_md(doc)
        self.assertIn("https://drugcrossref.com/", md)
        self.assertIn("历史 `/drug-brand-crossref` 前缀已归一", md)
        self.assertIn("搜索词已去掉 `?lang` / `q_len` 参数并按词合并计数", md)
        self.assertIn("区间 `2026-12-17T00:00:00Z` → `2026-12-24T00:00:00Z`", md)

    def test_token_mask_never_contains_plaintext(self) -> None:
        token = "unit-test-token-0123456789"
        masked = analytics.mask(token)
        self.assertEqual(masked, "unit…6789")
        self.assertNotIn(token, masked)

    def test_encoded_normal_path_not_marked_as_scanner(self) -> None:
        agg = {"totals": {"hits": 1},
               "paths": [{"path": "/name/%E7%AB%8B%E5%8D%B3.html"}, {"path": "/zh/"}]}
        cross = [{"path": "/zh/", "path_id": 1, "count": 1, "event": False,
                  "systems": {"Linux": 1}, "browsers": {"Chrome": 1},
                  "sizes": {"tablet": 1}, "refs": []}]
        dims = {"locations": [{"id": "RU", "count": 1}]}
        ru = analytics.analyze_russia(agg, cross, dims)
        self.assertEqual(ru["evidence"]["suspicious_paths"], [])
        self.assertNotIn("存在扫描器特征路径", ru["conclusion"])

        agg["paths"].append({"path": "/name/%2eenv"})
        ru2 = analytics.analyze_russia(agg, cross, dims)
        self.assertEqual(ru2["evidence"]["suspicious_paths"], ["/name/%2eenv"])
        self.assertIn("存在扫描器特征路径", ru2["conclusion"])

    def test_self_test_passes(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = analytics.self_test()
        self.assertEqual(code, 0, out.getvalue())
        self.assertNotIn("FAIL", out.getvalue())
        self.assertIn("passed ==", out.getvalue())


if __name__ == "__main__":
    unittest.main()
