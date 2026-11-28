"""REL8（v1.2.9）：长尾六类页的语言清单必须与界面语言注册表解耦。

运行（仓库根目录）：

    & $py -m unittest tests.test_longtail_langs -v

背景：长尾六类页（`name` / `drug` / `combo` / `maker` / `atc` / `cat`，约 35 万页）的 HTML
语言切换器**固定 9 语**（v1.2.7 清单）；第 10 / 11 语（nb / ms）只由 `assets/boot.js` 在
运行期重建页头壳时出现。这不是历史包袱，是 AGENTS §6 增量契约：长尾 HTML 一旦跟着
`data/languages.json` 涨，每加一种语言就要重传 35 万页。

覆盖（两份口径，都不依赖 data/drugs.db / site/dist，约 0.3 s）：
    ① **构建期常量 + 源码结构**：`_STABLE_SHELL_LANG_CODES` 是字面量 9 语；`LONGTAIL_LANGS`
       的表达式只读这个冻结常量，不引用 `LANGS` / `_enabled_ui_langs` / `_registry_language_rows`；
       模拟「注册表新增语言」时 `LANGS` 增长、`LONGTAIL_*` 不变。
    ② **构建期函数**：`site/build.py` 的 `page()` 渲染长尾壳（`nav_coverage=False`）时
       `?lang=` 链接恒为 9 条（顺序固定、不含 nb/ms，且用稳定名 `assets/boot.js`）；
       顶层壳（`nav_coverage=True`）跟随注册表（当前 11 条）——两侧清单刻意不同。
    ③ **发布门禁同源**：`deploy/verify_live.py` 的 `LONGTAIL_SWITCHER_LANGS` 必须与
       `site/build.py` 的清单一致（两处漂了，线上门禁要么误报、要么放跑）。

只读：不写 DB、不写 site/dist、不跑 `site/build.py` 的 `main()`。
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BUILD_PY = ROOT / "site" / "build.py"
VERIFY_PY = ROOT / "deploy" / "verify_live.py"

# v1.2.7 的 9 语固定清单（REL8 冻结值）：这是长尾 HTML 的契约，不是「当前注册表」。
EXPECTED_LONGTAIL_LANGS = ("en", "es", "zh", "zh-Hant", "fr", "ko", "ja", "cs", "lv")
# 页面里语言切换器的链接形态：`<a data-lang="xx" href="?lang=xx">`（只认本站相对 query，
# 外站带 `?lang=` 的链接如加拿大 DPD 的 `?lang=eng` 不算）。
SWITCHER_RE = re.compile(r'href="\?lang=([A-Za-z-]+)"')

_MODULE_CACHE: dict[Path, object] = {}


def _load(path: Path, name: str):
    """按文件路径加载模块（build.py 不是包；同一文件只加载一次）。"""
    if path in _MODULE_CACHE:
        return _MODULE_CACHE[path]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"无法加载 {path}")
    mod = importlib.util.module_from_spec(spec)
    # build.py 在 import 时会 print 一行 ATC 统计；测试输出保持干净。
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    _MODULE_CACHE[path] = mod
    return mod


def _assigned_value(tree: ast.Module, name: str) -> ast.expr | None:
    """取模块级 `name = <expr>` / `name: T = <expr>` 的右值节点。"""
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            return node.value
    return None


class LongtailLangsDecoupledTest(unittest.TestCase):
    """① 长尾固定清单与注册表解耦（常量是字面量、表达式不读 LANGS）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.build = _load(BUILD_PY, "_site_build_longtail")
        cls.tree = ast.parse(BUILD_PY.read_text(encoding="utf-8"))

    def test_frozen_list_is_literal_nine(self) -> None:
        """_STABLE_SHELL_LANG_CODES 必须是字面量 9 语，不能从注册表算出来。"""
        value = _assigned_value(self.tree, "_STABLE_SHELL_LANG_CODES")
        self.assertIsNotNone(value, "site/build.py 里找不到 _STABLE_SHELL_LANG_CODES 赋值")
        assert value is not None
        self.assertIsInstance(value, ast.Tuple,
                              "长尾语言清单必须是字面量元组（字面量才能保证不随注册表漂）")
        self.assertEqual(tuple(ast.literal_eval(value)), EXPECTED_LONGTAIL_LANGS)

    def test_longtail_assignment_does_not_follow_registry(self) -> None:
        """LONGTAIL_LANGS 的表达式只能读冻结常量，不能读 LANGS / 注册表函数。"""
        value = _assigned_value(self.tree, "LONGTAIL_LANGS")
        self.assertIsNotNone(value, "site/build.py 里找不到 LONGTAIL_LANGS 赋值")
        assert value is not None
        names = {n.id for n in ast.walk(value) if isinstance(n, ast.Name)}
        calls = {n.func.id for n in ast.walk(value)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertNotIn("LANGS", names,
                         "LONGTAIL_LANGS 不能直接用 LANGS：长尾页会随注册表增长 → 35 万页重传")
        self.assertFalse(calls & {"_enabled_ui_langs", "_registry_language_rows"},
                         "LONGTAIL_LANGS 不能读注册表：长尾清单必须钉死在 v1.2.7 的 9 语")
        self.assertIn("_STABLE_SHELL_LANG_CODES", names,
                      "LONGTAIL_LANGS 必须由 _STABLE_SHELL_LANG_CODES 过滤得到")

    def test_runtime_constants_are_the_frozen_nine(self) -> None:
        """运行时 LONGTAIL_* = 冻结清单；且仍在注册表语言集合里（9 语都还启用）。"""
        build = self.build
        self.assertEqual(tuple(build.LONGTAIL_LANG_CODES), EXPECTED_LONGTAIL_LANGS)
        self.assertEqual(tuple(code for code, _l, _p in build.LONGTAIL_LANGS),
                         EXPECTED_LONGTAIL_LANGS)
        site_codes = tuple(code for code, _l, _p in build.LANGS)
        self.assertTrue(set(EXPECTED_LONGTAIL_LANGS) <= set(site_codes),
                        f"冻结的 9 语不全在注册表里（注册表 {site_codes}）")

    def test_registry_growth_does_not_move_longtail(self) -> None:
        """模拟「以后加语言只改注册表」：LANGS 增长，LONGTAIL_* 与构建常量都不动。"""
        build = self.build
        real_rows = build._registry_language_rows()
        fake_rows = [dict(row) for row in real_rows] + [
            {"code": "de", "native_name": "Deutsch", "path": "de/", "order": 90, "enabled": True},
            {"code": "it", "native_name": "Italiano", "path": "it/", "order": 91, "enabled": True},
        ]
        build._registry_language_rows = lambda: fake_rows      # type: ignore[method-assign]
        try:
            grew = tuple(code for code, _l, _p in build._enabled_ui_langs())
        finally:
            build._registry_language_rows = real_rows          # type: ignore[method-assign]
        self.assertEqual(len(grew), len(real_rows) + 2, "注册表加了 2 语，LANGS 应跟着变")
        self.assertEqual(tuple(build.LONGTAIL_LANG_CODES), EXPECTED_LONGTAIL_LANGS,
                         "注册表新增语言后长尾清单不能变（否则每加语言重传 35 万页）")


class LongtailSwitcherHtmlTest(unittest.TestCase):
    """② 长尾壳 HTML 的语言链接恒为 9 条；顶层壳跟随注册表。"""

    @classmethod
    def setUpClass(cls) -> None:
        build = _load(BUILD_PY, "_site_build_longtail")
        cls.build = build
        cls.longtail_html = build.page("T", "<p>x</p>", lang="en",
                                       canonical_rel="name/x.html", alt_rel="name/x.html")
        cls.top_html = build.page("T", "<p>x</p>", lang="en",
                                  canonical_rel="index.html", nav_coverage=True)

    def test_longtail_shell_has_nine_fixed_links(self) -> None:
        links = tuple(SWITCHER_RE.findall(self.longtail_html))
        self.assertEqual(links, EXPECTED_LONGTAIL_LANGS,
                         "长尾壳的 ?lang= 链接必须正好是 v1.2.7 的 9 语、原顺序")
        self.assertNotIn("?lang=nb", self.longtail_html, "nb 不应落进长尾 HTML")
        self.assertNotIn("?lang=ms", self.longtail_html, "ms 不应落进长尾 HTML")
        # 运行期 11 语壳的来源：稳定名 boot.js（不是 hashed 资源名）
        self.assertIn("assets/boot.js", self.longtail_html)
        self.assertNotRegex(self.longtail_html, r"assets/boot\.[0-9a-f]{8,}\.js")

    def test_longtail_shell_stays_nine_for_every_registry_language(self) -> None:
        """对每种界面语言（含 nb/ms）渲染长尾壳，链接数都不变（只换 aria-current）。"""
        for code, _label, _path in self.build.LANGS:
            html = self.build.page("T", "<p>x</p>", lang=code,
                                   canonical_rel="name/x.html", alt_rel="name/x.html")
            self.assertEqual(tuple(SWITCHER_RE.findall(html)), EXPECTED_LONGTAIL_LANGS,
                             f"lang={code} 时长尾壳的 ?lang= 链接数变了")

    def test_top_shell_follows_registry(self) -> None:
        """顶层页是另一条路：语言链接 = 注册表全集（当前 11 语，含 nb/ms）。"""
        expected = tuple(code for code, _l, _p in self.build.LANGS)
        self.assertEqual(tuple(SWITCHER_RE.findall(self.top_html)), expected)
        self.assertIn("?lang=nb", self.top_html)
        self.assertIn("?lang=ms", self.top_html)


class VerifyLiveGateConsistencyTest(unittest.TestCase):
    """③ 线上门禁的固定清单必须与构建期清单同源，抽样覆盖六类。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.verify = _load(VERIFY_PY, "_verify_live_longtail")
        cls.build = _load(BUILD_PY, "_site_build_longtail")

    def test_gate_constant_matches_build_constant(self) -> None:
        self.assertEqual(tuple(self.verify.LONGTAIL_SWITCHER_LANGS), EXPECTED_LONGTAIL_LANGS)
        self.assertEqual(tuple(self.verify.LONGTAIL_SWITCHER_LANGS),
                         tuple(self.build.LONGTAIL_LANG_CODES),
                         "verify_live 的门禁清单与 build.py 漂了：线上门禁会误报或放跑")

    def test_gate_samples_cover_six_longtail_classes(self) -> None:
        classes = {cls for cls, _rel in self.verify.LONGTAIL_SWITCHER_SAMPLES}
        self.assertEqual(classes, {"name", "drug", "combo", "maker", "atc", "cat"})
        self.assertGreaterEqual(len(self.verify.LONGTAIL_SWITCHER_SAMPLES), 12,
                                "六类各抽 2 页（≥12 页）")


if __name__ == "__main__":
    unittest.main()
