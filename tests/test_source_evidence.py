"""来源证据注册表测试（NEXT-1A：data/source_evidence.json 的静态门禁）。

运行（仓库根目录）：

    & $py -m unittest tests.test_source_evidence -v

纯静态：只读 data/source_evidence.json，不连 DB、不写文件、不跑 site/build.py，
因此无 data/drugs.db 的 CI 也能跑。

依据：reports/2026-12-20-next1-evidence-audit.md §2.1 / §4 / §5 / §6 与 Lead 2026-12-20
决议（docs/谷段需求队列.md NEXT-1 条目）：

    - schema 1，sources 恰好覆盖在用 23 个 source_id（审计 §2.1，2026-12-20 现查）；
    - kind：审计 §5 的 21 项 + Lead 定稿 openfda_ndc=marketed、cima=registry（无待确认项）；
    - identifier_label：JP=jp_item_code、KR=item_code、openfda_ndc/dmd/pbs/tga_cmi=source_code
      （非批准号的来源编号，Lead 2026-12-20 补定），其余 approval；
    - scope_key 只在有仓内明文依据时写；其余源省略（不是空串、不是 null）；
    - missing 只显式写 source_absent / not_parsed；未写默认 unknown（三分口径的第三档）；
      source_absent 仅限明文证明源无该列/字段的源×字段，TW/KR/FR strength 只能是 not_parsed，
      MX strength 带 public_note 限定（主清单不载浓度、回填未命中）；
    - derived 只放源级可证规则（rule_key / 可选 confidence），不伪装成逐行 provenance；
    - public_note 可选、简短、中立，不得夹带 source.notes / product.note 内部原文。
"""

from __future__ import annotations

import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_JSON = ROOT / "data" / "source_evidence.json"

KINDS = ("registry", "reimbursement", "marketed", "dictionary", "other", "unconfirmed")
IDENTIFIER_LABELS = ("approval", "item_code", "jp_item_code", "source_code")
SCOPE_KEYS = ("registration_only", "reimbursement_only", "price_list_leaving")
# 缺值三分口径（审计 §4）：unknown 是默认值，不在 missing 里显式写。
MISSING_REASONS = ("source_absent", "not_parsed", "unknown")
DECLARED_MISSING_REASONS = ("source_absent", "not_parsed")
CONFIDENCE_LEVELS = ("low", "medium", "high")
FIELD_KEYS = ("strength", "form", "release", "pack", "mah", "approval", "status")
ENTRY_KEYS = {"kind", "identifier_label", "scope_key", "missing", "derived", "public_note"}
DERIVED_KEYS = {"rule_key", "confidence"}

# 审计 §2.1 现查（product.source_id distinct）：23 个在用源，一个不多一个不少。
EXPECTED_KINDS: dict[str, str] = {
    # 注册库 14（审计 §5 的 13 + Lead 定稿 cima=registry）
    "sukl_dlp": "registry",
    "hc_dpd": "registry",
    "artg_export": "registry",
    "artg_detail": "registry",
    "artg_enrich": "registry",
    "my_npra_products": "registry",
    "zva_lv_register": "registry",
    "tfda_tw": "registry",
    "bdpm_fr": "registry",
    "hk_dh": "registry",
    "cofepris_mx": "registry",
    "hsa_sg": "registry",
    "eu_union_register": "registry",
    "cima": "registry",
    # 医保目录 4
    "nhsa": "reimbursement",
    "jp_yakka": "reimbursement",
    "hira_kr_medprice": "reimbursement",
    "pbs": "reimbursement",
    # 药品字典 1
    "dmd": "dictionary",
    # 其他 3
    "dmp_fest": "other",
    "tga_cmi": "other",
    "manual_seed": "other",
    # 在售/上市产品目录 1（Lead 定稿）
    "openfda_ndc": "marketed",
}
EXPECTED_SOURCE_IDS = frozenset(EXPECTED_KINDS)
EXPECTED_KIND_COUNTS = {
    "registry": 14, "reimbursement": 4, "marketed": 1,
    "dictionary": 1, "other": 3, "unconfirmed": 0,
}

# 标识符语义（Lead 2026-12-20 定稿）：JP=jp_item_code（医保收载品目代码）、KR=item_code（品目码）；
# openfda_ndc/dmd/pbs/tga_cmi 的 approval_id 实为 NDC 码 / dm+d 码 / PBS item 码 / CMI 文档码，
# 不是批准号 → source_code（通用来源编号；前端用通用 'Source identifier' + public_note）；其余 approval。
SOURCE_CODE_SOURCES = ("openfda_ndc", "dmd", "pbs", "tga_cmi")
EXPECTED_LABELS: dict[str, str] = {
    sid: ("jp_item_code" if sid == "jp_yakka" else
          "item_code" if sid == "hira_kr_medprice" else
          "source_code" if sid in SOURCE_CODE_SOURCES else "approval")
    for sid in EXPECTED_KINDS
}

# scope_key 只写有依据的源（审计 §3/§4/§5 + data/markets.json notes 明文）：
#   registration_only：hk_dh「在册≠在售」(markets:388)、hsa_sg「在冊名冊≠在售」(:350)、
#                      eu_union_register「授权有效≠各国在售」(:466)
#   reimbursement_only：jp_yakka「不是注册库，也不等于当前在售」(:506)、
#                        nhsa（医保药品分类与代码数据库）、pbs（PBS 补贴处方药目录）
#   price_list_leaving：hira_kr_medprice 的 status=unknown 是「不在 HIRA 药价表」，不是撤销批文（审计 §3）
EXPECTED_SCOPES: dict[str, str] = {
    "hk_dh": "registration_only",
    "hsa_sg": "registration_only",
    "eu_union_register": "registration_only",
    "nhsa": "reimbursement_only",
    "jp_yakka": "reimbursement_only",
    "pbs": "reimbursement_only",
    "hira_kr_medprice": "price_list_leaving",
}

# 显式缺值声明（审计 §4 + Lead 决议 ②）。未列出的源×字段一律默认 unknown，不写进 JSON。
EXPECTED_MISSING: dict[str, dict[str, str]] = {
    # HK 只入名称/成分层：无规格/剂型/注册状态（许可清单:98,100；14,056 行全空）；release/pack 一并按审计 §4
    "hk_dh": {
        "strength": "source_absent", "form": "source_absent", "release": "source_absent",
        "pack": "source_absent", "status": "source_absent",
    },
    # EU 中心审批注册表：无规格/剂型/释放机制/包装（db/schema.sql:24；2,112 行全空）
    "eu_union_register": {
        "strength": "source_absent", "form": "source_absent",
        "release": "source_absent", "pack": "source_absent",
    },
    # ARTG 导出 32 列无条目状态列（许可清单:79；32,904 行 status=unknown）
    "artg_export": {"status": "source_absent"},
    # 挪威 FEST 注册清单无注册号，approval_id 全空（许可清单:70 附近 / etl/ingest_no.py；9,010 行）
    "dmp_fest": {"approval": "source_absent"},
    # HIRA 药价清单：approval_id 是 품목기준코드 不是 허가번호（source_absent）；
    # 规格空 47,770 是本站一般名码 join 不上，只说 not_parsed（审计 §3/§4）
    "hira_kr_medprice": {"strength": "not_parsed", "approval": "source_absent"},
    # JP 药价收载品目：无包装、无批准号（approval_id 实为医保收载品目代码；jp.py:27-28,34-35）
    "jp_yakka": {"approval": "source_absent", "pack": "source_absent"},
    # TW 规格只写入 name_parse/medium，其余为空不代表官方没提供（审计 §3/§4；空 8,970）
    "tfda_tw": {"strength": "not_parsed"},
    # FR 成分剂量缺失时品名补足未命中，不能证明源缺（审计 §4；空 1,963）
    "bdpm_fr": {"strength": "not_parsed"},
    # MX：仅限「COFEPRIS 主清单无浓度列」；有值的是补充来源回填，空=回填未命中（Lead 决议 ②）
    "cofepris_mx": {"strength": "source_absent"},
}

# 源级派生规则（审计 §3/§4，仅上已证实、可按源×字段声明者）。
# TW strength = name_parse/medium；JP form = 品名尾缀 name、区分 kubun 兜底（逐条方式未落库）；
# MX strength = 有值即来自补充目录回填（corroboration；3,832/3,832，逐条回填明细留 v2）。
# FR strength 只有任务级“可能由品名补足”，逐行无法证明 → 不进 derived，只写 public_note。
EXPECTED_DERIVED: dict[str, dict[str, dict[str, str]]] = {
    "tfda_tw": {"strength": {"rule_key": "name_parse", "confidence": "medium"}},
    "jp_yakka": {"form": {"rule_key": "name/kubun"}},
    "cofepris_mx": {"strength": {"rule_key": "corroboration_backfill"}},
}

# public_note 不得夹带内部 note / ETL 痕迹（Lead 决议 ④：内部 notes 不上公开页）。
FORBIDDEN_PUBLIC_MARKERS = ("抓取", "ETL", "入库", "快照", "待确认", "source.notes", "product.note")


class EvidenceBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = EVIDENCE_JSON.read_bytes()
        cls.raw = json.loads(cls.raw_bytes.decode("utf-8"))
        cls.sources: dict[str, dict] = cls.raw["sources"]


class TestFileAndShape(EvidenceBase):
    def test_file_is_utf8_lf_json(self) -> None:
        self.assertTrue(EVIDENCE_JSON.is_file(), "缺 data/source_evidence.json")
        self.assertTrue(self.raw_bytes.strip(), "注册表为空")
        self.assertNotIn(b"\r", self.raw_bytes, "新文件必须 LF，不准 CRLF")
        self.assertTrue(self.raw_bytes.endswith(b"\n"), "文件应以换行结尾")
        self.assertIsInstance(self.raw, dict)

    def test_top_level_contract(self) -> None:
        self.assertIs(type(self.raw.get("schema")), int)
        self.assertEqual(1, self.raw["schema"])
        self.assertEqual("2026-12-20", self.raw.get("updated"))
        self.assertTrue(str(self.raw.get("description") or "").strip())
        self.assertEqual(list(FIELD_KEYS), self.raw.get("field_keys"))
        self.assertIsInstance(self.sources, dict)

    def test_sources_exactly_cover_23_in_use(self) -> None:
        self.assertEqual(23, len(self.sources))
        self.assertEqual(set(EXPECTED_SOURCE_IDS), set(self.sources),
                         "sources 与审计 §2.1 现查的 23 个在用 source_id 不一致")
        for sid in self.sources:
            self.assertIsInstance(sid, str)
            self.assertTrue(sid.strip())

    def test_entry_shape_and_no_internal_notes(self) -> None:
        for sid, entry in self.sources.items():
            with self.subTest(source=sid):
                self.assertIsInstance(entry, dict)
                extra = set(entry) - ENTRY_KEYS
                self.assertFalse(extra, f"{sid} 含合同外键（禁止 notes 等内部字段）: {sorted(extra)}")
                for key in ("kind", "identifier_label", "missing", "derived"):
                    self.assertIn(key, entry, f"{sid} 缺 {key}")
                self.assertIsInstance(entry["missing"], dict)
                self.assertIsInstance(entry["derived"], dict)


class TestClassification(EvidenceBase):
    def test_kind_every_source_and_enum(self) -> None:
        for sid, entry in self.sources.items():
            self.assertIn(entry["kind"], KINDS, f"{sid} 的 kind 非法")
            self.assertEqual(EXPECTED_KINDS[sid], entry["kind"], f"{sid} 的 kind 与审计 §5/Lead 定稿不符")

    def test_kind_counts(self) -> None:
        counts = Counter(e["kind"] for e in self.sources.values())
        self.assertEqual(EXPECTED_KIND_COUNTS, {k: counts.get(k, 0) for k in KINDS})
        self.assertEqual(set(), set(counts) - set(KINDS), "出现了枚举外的 kind")
        self.assertEqual(23, sum(counts.values()))

    def test_lead_decisions_on_two_unconfirmed_sources(self) -> None:
        # Lead 2026-12-20：两项待确认定稿，v1 不再有 unconfirmed
        self.assertEqual("marketed", self.sources["openfda_ndc"]["kind"])
        self.assertEqual("registry", self.sources["cima"]["kind"])
        self.assertNotIn("unconfirmed", {e["kind"] for e in self.sources.values()})

    def test_identifier_labels(self) -> None:
        self.assertEqual("jp_item_code", self.sources["jp_yakka"]["identifier_label"])
        self.assertEqual("item_code", self.sources["hira_kr_medprice"]["identifier_label"])
        # Lead 2026-12-20 补定：这 4 源的 approval_id 是来源编号（NDC / dm+d / PBS item / CMI 文档码），不是批准号
        for sid in SOURCE_CODE_SOURCES:
            with self.subTest(source=sid):
                self.assertEqual("source_code", self.sources[sid]["identifier_label"])
                self.assertTrue(self.sources[sid].get("public_note"), f"{sid} 需 public_note 说明非批准号")
        self.assertEqual(set(SOURCE_CODE_SOURCES),
                         {s for s, e in self.sources.items() if e["identifier_label"] == "source_code"},
                         "source_code 只允许这 4 源，不得扩散")
        for sid, entry in self.sources.items():
            self.assertIn(entry["identifier_label"], IDENTIFIER_LABELS, sid)
            self.assertEqual(EXPECTED_LABELS[sid], entry["identifier_label"], sid)

    def test_scope_keys_only_where_evidenced(self) -> None:
        actual = {sid: e["scope_key"] for sid, e in self.sources.items() if "scope_key" in e}
        self.assertEqual(EXPECTED_SCOPES, actual)
        for sid, scope in actual.items():
            self.assertIn(scope, SCOPE_KEYS, sid)
            self.assertIsInstance(scope, str)
            self.assertTrue(scope.strip())
        # 三档限定句都有对应来源（不空转）
        self.assertEqual(set(SCOPE_KEYS), set(actual.values()))


class TestMissingReasons(EvidenceBase):
    def test_exact_missing_map(self) -> None:
        actual = {sid: e["missing"] for sid, e in self.sources.items() if e["missing"]}
        self.assertEqual(EXPECTED_MISSING, actual)

    def test_missing_values_in_declared_enum_only(self) -> None:
        for sid, entry in self.sources.items():
            for field, reason in entry["missing"].items():
                with self.subTest(source=sid, field=field):
                    self.assertIn(field, FIELD_KEYS, f"{sid} 的 missing 字段名不在合同内")
                    self.assertIn(reason, MISSING_REASONS, f"{sid}.{field} 原因码非法")
                    self.assertIn(reason, DECLARED_MISSING_REASONS,
                                  f"{sid}.{field} 显式写了 {reason}；unknown 是默认值，不写进 JSON")
                    self.assertIsInstance(reason, str)

    def test_tw_kr_fr_strength_never_source_absent(self) -> None:
        # Lead 决议 ②：TW/KR 强度缺口一律写「本站尚未解析」；FR 审计 §4 同列 not_parsed
        for sid in ("tfda_tw", "hira_kr_medprice", "bdpm_fr"):
            reason = self.sources[sid]["missing"].get("strength")
            with self.subTest(source=sid):
                self.assertEqual("not_parsed", reason)
                self.assertNotEqual("source_absent", reason)

    def test_source_absent_only_for_explicit_evidence(self) -> None:
        # 防扩散门禁：source_absent 只能出现在审计 §4 明文列出的源×字段
        allowed = {
            ("hk_dh", "strength"), ("hk_dh", "form"), ("hk_dh", "release"),
            ("hk_dh", "pack"), ("hk_dh", "status"),
            ("eu_union_register", "strength"), ("eu_union_register", "form"),
            ("eu_union_register", "release"), ("eu_union_register", "pack"),
            ("artg_export", "status"), ("dmp_fest", "approval"),
            ("hira_kr_medprice", "approval"), ("jp_yakka", "approval"),
            ("jp_yakka", "pack"), ("cofepris_mx", "strength"),
        }
        actual = {
            (sid, field)
            for sid, e in self.sources.items()
            for field, reason in e["missing"].items()
            if reason == "source_absent"
        }
        self.assertEqual(allowed, actual)
        # 审计 §4 明确「未证明无该列」的两处：AU CMI status、KR 在售状态 → 不写 source_absent
        self.assertNotIn("status", self.sources["tga_cmi"]["missing"])
        self.assertNotIn("status", self.sources["hira_kr_medprice"]["missing"])

    def test_mx_strength_is_qualified_not_generic(self) -> None:
        mx = self.sources["cofepris_mx"]
        self.assertEqual("source_absent", mx["missing"]["strength"])
        note = mx.get("public_note", "")
        self.assertIn("concentration column", note, "MX strength 必须带「主清单不载浓度」限定")
        self.assertIn("backfill", note.lower(), "MX strength 必须带「回填未命中」限定")
        # 不是「本站未解析」：主清单确实无浓度列，只是不能泛称所有官方来源都未提供
        self.assertNotEqual("not_parsed", mx["missing"]["strength"])


class TestDerivedRules(EvidenceBase):
    def test_exact_derived_map(self) -> None:
        actual = {sid: e["derived"] for sid, e in self.sources.items() if e["derived"]}
        self.assertEqual(EXPECTED_DERIVED, actual)

    def test_derived_entry_format(self) -> None:
        for sid, entry in self.sources.items():
            for field, rule in entry["derived"].items():
                with self.subTest(source=sid, field=field):
                    self.assertIn(field, FIELD_KEYS, f"{sid} 的 derived 字段名不在合同内")
                    self.assertIsInstance(rule, dict)
                    extra = set(rule) - DERIVED_KEYS
                    self.assertFalse(extra, f"{sid}.{field} 含合同外键: {sorted(extra)}")
                    self.assertIn("rule_key", rule)
                    self.assertIsInstance(rule["rule_key"], str)
                    self.assertTrue(rule["rule_key"].strip())
                    if "confidence" in rule:
                        self.assertIn(rule["confidence"], CONFIDENCE_LEVELS)

    def test_tw_strength_name_parse_medium(self) -> None:
        rule = self.sources["tfda_tw"]["derived"]["strength"]
        self.assertEqual("name_parse", rule["rule_key"])
        self.assertEqual("medium", rule["confidence"])

    def test_jp_form_rule(self) -> None:
        rule = self.sources["jp_yakka"]["derived"]["form"]
        self.assertEqual("name/kubun", rule["rule_key"])
        # 逐条 name/kubun 方式未落库，不编 confidence；只声明规则
        self.assertEqual({"rule_key"}, set(rule))

    def test_fr_strength_not_declared_as_derived(self) -> None:
        # 审计 §4：FR strength 只有任务级“可能由品名补足”，逐行无法证明，v1 不显示逐行 derived
        self.assertEqual({}, self.sources["bdpm_fr"]["derived"])
        self.assertIn("product name", self.sources["bdpm_fr"].get("public_note", ""))


class TestPublicNote(EvidenceBase):
    def test_public_note_shape_and_neutrality(self) -> None:
        notes = {sid: e["public_note"] for sid, e in self.sources.items() if "public_note" in e}
        self.assertTrue(notes, "应至少有 MX 等策展公开说明")
        for sid, note in notes.items():
            with self.subTest(source=sid):
                self.assertIsInstance(note, str)
                self.assertTrue(note.strip())
                self.assertEqual(note, note.strip())
                self.assertLessEqual(len(note), 400)
                self.assertNotIn("\n", note)
                for bad in FORBIDDEN_PUBLIC_MARKERS:
                    self.assertNotIn(bad, note, f"{sid} 的 public_note 夹带内部 notes 痕迹: {bad}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
