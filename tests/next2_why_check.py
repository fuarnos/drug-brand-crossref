# -*- coding: utf-8 -*-
"""NEXT-2（v1.2.18）逐行「命中依据」静态检查 + 纯函数夹具入口（只读源码，不 build、不读库）。

做三件事：
1. AST 提取 site/build.py 的 PRODUCT_I18N（9 语）+ NB_I18N + MS_I18N，断言 13 个 why.* 键
   在 11 种语言齐全、占位符一致、非 en 不等于 en（防伪译）；合成 11 语表写到 .tmp/next2_i18n.json。
2. 静态断言：整页 matchLabel 已删除；why.* 单一 helper 存在；R1 same 分组不再用「集合等长」。
3. 调 node 跑 tests/next2_why_fixture.js（纯函数：whyBits / whyRel / whyNickTrace / whyStrengthHit），
   覆盖 tylenol 500 mg / 泰诺 / 阿司匹灵 三条预期 + 目标市场严格集合关系 + 弱档核对措辞。

用法：& $py tests/next2_why_check.py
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
    "why.market_scope", "why.strength_aggregate", "why.weak_caveat",
]
PLACEHOLDERS = {
    "why.alias": {"{alias}", "{target}"},
    "why.ingredients.extra": {"{names}"},
    "why.multi_ingredients": {"{n}"},
    "why.market_scope": {"{market}"},
    "why.strength_aggregate": {"{strength}"},
}


def main() -> int:
    src = BUILD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    dicts: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            if node.target.id in ("PRODUCT_I18N", "NB_I18N", "MS_I18N"):
                dicts[node.target.id] = ast.literal_eval(node.value)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("PRODUCT_I18N", "NB_I18N", "MS_I18N"):
                dicts[node.targets[0].id] = ast.literal_eval(node.value)
    product = dicts["PRODUCT_I18N"]
    nb = dicts["NB_I18N"]
    ms = dicts["MS_I18N"]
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
        for lang, table in (("nb", nb), ("ms", ms)):
            val = table.get(key)
            if not val:
                errors.append(f"{'NB' if lang == 'nb' else 'MS'}_I18N 缺键 {key}")
            else:
                tables[lang][key] = val
    for key in WHY_KEYS:
        need = PLACEHOLDERS.get(key, set())
        for lang in LANGS:
            val = tables[lang].get(key, "")
            if not val:
                continue
            got = set(re.findall(r"\{[a-z]+\}", val))
            if got != need:
                errors.append(f"{lang} {key} 占位符不一致: got {sorted(got)} need {sorted(need)}")
            if lang != "en" and val == tables["en"].get(key):
                errors.append(f"{lang} {key} 与 en 完全相同（疑似伪译）")
            if val in (key, "why." + key.split(".")[-1]):
                errors.append(f"{lang} {key} 未翻译")
    # 复用现有键（不另造同义词表）：helper 必须经 T('parse.name') / T('parse.match.' + tier) 取词
    if "T('parse.name')" not in src or "'parse.match.' + (tr.hitTier || '')" not in src:
        errors.append("whyBits 未复用 parse.name / parse.match.* 现有词表")
    # 夹具还要用到主 I18N 的 parse.name / parse.match.* / nick.* → 从同一源码 AST 取真实译文并入测试表。
    reuse_keys = ["parse.name", "parse.match.exact", "parse.match.compact", "parse.match.prefix",
                  "parse.match.contains", "parse.match.fuzzy", "parse.match.pinyin", "parse.match.nickname"]
    reuse_keys += ["nick." + k for k in ("slang", "legacy", "translit", "abbrev", "misnomer", "folk", "class",
                                         "street", "synonym")]
    lit: dict[str, object] = {}
    for node in tree.body:
        name = None
        val = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name, val = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, val = node.targets[0].id, node.value
        if name in ("I18N", "FR_I18N", "KO_I18N", "JA_I18N", "CS_I18N", "LV_I18N", "NB_I18N", "MS_I18N"):
            try:
                lit[name] = ast.literal_eval(val)
            except (ValueError, SyntaxError) as exc:  # pragma: no cover
                errors.append(f"无法提取 {name}: {exc}")
    main_i18n = lit.get("I18N") or {}
    flat = {"fr": "FR_I18N", "ko": "KO_I18N", "ja": "JA_I18N", "cs": "CS_I18N", "lv": "LV_I18N", "nb": "NB_I18N", "ms": "MS_I18N"}
    for lang in LANGS:
        src_table = dict((main_i18n.get(lang) or {}) if isinstance(main_i18n, dict) else {})
        if lang in flat:
            src_table.update(lit.get(flat[lang]) or {})
        for key in reuse_keys:
            if src_table.get(key):
                tables[lang][key] = src_table[key]
    for key in reuse_keys[:8]:
        for lang in LANGS:
            if key not in tables[lang] and lang == "zh-Hant":
                # 运行时 T() 对 zh-Hant 缺键回落简体 zh（i18n.js），夹具同口径
                tables[lang][key] = tables["zh"].get(key, "")
            elif key not in tables[lang]:
                errors.append(f"复用键 {key} 在 {lang} 缺失（夹具需要）")
    # 静态断言
    if re.search(r"\blet matchLabel\b", src) or re.search(r"\blet matchKey\b", src):
        errors.append("普通查询的整页 matchKey/matchLabel 应已删除")
    for fn in ("function whyBits(", "function whyLineHTML(", "function whyRel(", "function whyNickTrace(",
               "function whyTargetTrace(", "function whyStrengthHit(", "function whyQueryStrength("):
        if fn not in src:
            errors.append(f"缺少 helper {fn}")
    if "if(eids.length === aset.length) same.push(e);" in src:
        errors.append("R1 same 分组仍是旧的「集合等长」判定")
    if "whyRel(aset, eids)" not in src:
        errors.append("R1 分组未改用 whyRel 严格集合相等")
    if errors:
        print("FAIL:")
        for e in errors:
            print("  -", e)
        return 1
    TMP.mkdir(exist_ok=True)
    out = TMP / "next2_i18n.json"
    out.write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")
    node = os.environ.get("NODE_EXE") or shutil.which("node") or r"C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.run([node, str(ROOT / "tests" / "next2_why_fixture.js"), str(out)],
                          cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", env=env)
    sys.stdout.write(proc.stdout)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        return proc.returncode
    print(f"i18n: {len(WHY_KEYS)} why.* keys × {len(LANGS)} languages OK（占位符 / 非伪译）")
    print("static: matchLabel removed; helper block present; R1 same strict-set OK")
    print("NEXT-2 fixture: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
