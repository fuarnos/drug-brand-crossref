# -*- coding: utf-8 -*-
"""NEXT-2b（v1.2.19）逐行「命中依据」披露式呈现：静态检查 + 无依赖 JS 夹具（只读源码，不 build/不读库）。

检查：
1. why.short 在 11 语齐全、非伪译；why.* 13 键仍全（不删解释能力）。
2. 静态结构：whyDisclosureHTML 只包装 whyLineHTML（whyBits 未改）；flatRowHTML 的 why 在
   c-brand 内且位于 r1Name 之前（不占整行）；r1RowHTML 同理；toggle → whyopen 的样式存在。
3. node 夹具：默认 <details> 收起、summary 用 why.short、展开内容仍是可读的 why.label + 全句；
   无 trace / 空 bits 不输出；弱档 caveat 仍在；转义仍在。
4. 全量 APP_JS 过 `node --check`（语法回归）。

用法：& $py tests/next2b_why_disclosure_check.py
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "site" / "build.py"
TMP = ROOT / ".tmp"
LANGS = ["en", "es", "zh", "zh-Hant", "fr", "ko", "ja", "cs", "lv", "nb", "ms"]
WHY_KEYS = [
    "why.label", "why.alias", "why.synonym_alias", "why.alias_ambiguous",
    "why.ingredients.same", "why.ingredients.single", "why.ingredients.extra",
    "why.ingredients.part", "why.multi_ingredients", "why.ingredient_unknown",
    "why.market_scope", "why.strength_aggregate", "why.weak_caveat", "why.short",
]


def main() -> int:
    src = BUILD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    dicts: dict[str, object] = {}
    for node in tree.body:
        name = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name, val = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, val = node.targets[0].id, node.value
        if name in ("PRODUCT_I18N", "NB_I18N", "MS_I18N"):
            dicts[name] = ast.literal_eval(val)
    product = dicts["PRODUCT_I18N"]
    tables: dict[str, dict[str, str]] = {lang: {} for lang in LANGS}
    errors: list[str] = []
    for key in WHY_KEYS:
        entry = product.get(key)
        if not isinstance(entry, dict):
            errors.append(f"PRODUCT_I18N 缺键 {key}")
            continue
        for lang in LANGS[:9]:
            val = entry.get(lang)
            if not val:
                errors.append(f"PRODUCT_I18N[{key}] 缺 {lang}")
            else:
                tables[lang][key] = val
        for lang, table in (("nb", dicts["NB_I18N"]), ("ms", dicts["MS_I18N"])):
            val = table.get(key)
            if not val:
                errors.append(f"{lang} 扁平表缺键 {key}")
            else:
                tables[lang][key] = val
    for key in WHY_KEYS:
        for lang in LANGS:
            val = tables[lang].get(key, "")
            if lang != "en" and val == tables["en"].get(key):
                errors.append(f"{lang} {key} 与 en 相同（疑似伪译）")
            if val in (key, key.split(".")[-1]):
                errors.append(f"{lang} {key} 未翻译")
    # 静态结构断言
    checks = [
        ("function whyDisclosureHTML(", "缺 whyDisclosureHTML helper"),
        ("why-d\"><summary class=\"why-sum\">", "whyDisclosureHTML 未输出 details.why-d / summary.why-sum"),
        ("whyHTML}${r1Name}", "flatRowHTML 的 why 未放在 c-brand 的 r1Name 之前"),
        ("'<li class=\"r1row\"><div class=\"r1name\">' + whyHTML + name", "r1RowHTML 的 why 未放在 r1name 内"),
        ("tr.br.whyopen td.c-brand{white-space:normal;overflow:visible;text-overflow:clip}",
         "缺展开态解除 c-brand 裁切的 CSS"),
        ("d.closest('tr.br, li.r1row')", "缺 toggle → whyopen 的行级 class 切换"),
        ("const whyHTML = whyTr ? whyDisclosureHTML(whyTr, T) : '';",
         "flatRowHTML 未切到 whyDisclosureHTML"),
        ("var whyHTML = whyTr ? whyDisclosureHTML(whyTr, T) : '';",
         "r1RowHTML 未切到 whyDisclosureHTML"),
    ]
    for needle, msg in checks:
        if needle not in src:
            errors.append(msg)
    if "<td class=\"c-brand\" data-label=\"${esc(T('res.col_product'))}\">${whyHTML}${r1Name}" not in src:
        errors.append("flatRowHTML c-brand 起点不是 ${whyHTML}${r1Name}")
    if re.search(r"<td class=\"c-brand\"[^\n]*\$\{whyHTML\}</td>", src):
        errors.append("flatRowHTML 仍在 c-brand 末尾追加 whyHTML（会占整行）")
    # whyBits 本体不允许动（只换外壳）
    for needle in ("function whyBits(tr, T){", "function whyLineHTML(tr, T){",
                   "why.weak_caveat", "why.ingredients.same"):
        if needle not in src:
            errors.append(f"why 规则/措辞被删：{needle}")
    if errors:
        print("FAIL:")
        for e in errors:
            print("  -", e)
        return 1
    TMP.mkdir(exist_ok=True)
    out = TMP / "next2b_i18n.json"
    out.write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")
    node = os.environ.get("NODE_EXE") or shutil.which("node") or \
        r"C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    # 全量 APP_JS 语法检查（从 build.py 提取原始串）
    mark = 'APP_JS = r"""'
    a = src.index(mark) + len(mark)
    app = src[a:src.index('\n"""\n', a)]
    app_js = TMP / "next2b_app_extracted.js"
    app_js.write_text(app, encoding="utf-8")
    chk = subprocess.run([node, "--check", str(app_js)], cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8", env=env)
    if chk.returncode != 0:
        sys.stderr.write(chk.stdout + chk.stderr)
        return chk.returncode
    proc = subprocess.run([node, str(ROOT / "tests" / "next2b_why_disclosure_fixture.js"), str(out)],
                          cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", env=env)
    sys.stdout.write(proc.stdout)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        return proc.returncode
    print("NEXT-2b static: why.short × 11 langs OK; whyBits/whyLineHTML intact; disclosure in first line OK")
    print("NEXT-2b fixture: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
