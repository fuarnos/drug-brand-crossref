# -*- coding: utf-8 -*-
"""捷克 SÚKL 药品数据库（DLP）ETL 骨架 —— **只做干跑，不写库**。

许可状态（这一页最重要）
------------------------
SÚKL 开放数据使用条款明示允许**复制 / 分发 / 公开传播 / 商用 / 引用**，条件三条：
  1. 必须注明数据来源是 SÚKL；
  2. 不得以任何方式改变或歪曲数据的含义（我们的归一化/拆分属「派生」，页面必须写明
     「派生自官方字段，原文见来源链接」，且不覆盖原文）；
  3. 再分发时须附条款链接。
**排除项**：上述条款**不覆盖含第三方知识产权的文档**（SPC / PIL / OBALY 三个 PDF/DOC 包）
→ 本站只取 DLP 的 CSV 事实表，**绝不入库 SPC/PIL/OBALY**（本脚本的白名单只读 8 张事实表）。

评估与证据：`reports/2026-11-12-eu-member-states-scan.md` §2.1 / §3.2、
`reports/2026-11-12-cz-sukl-acquisition.md`（本工位）、`docs/许可清单.md`（CZ 行由 Lead 统一落）。

M1 数据窗口（2026-11-16，task-1）起本脚本补了写库路径，照 `etl/ingest_eu.py` 的三段式：
`--apply`（写库，真实库需 `--allow-real`）/ `--rollback`（按 manifest 只删本次写入的行）/
`--manifest`（撤销清单，默认 `data/sources/cz_ingest_manifest_20261116.json`）。
写库口径（不猜）：
  - 产品 = DLP 一行（`KOD_SUKL` 唯一）；排除 `REG ∈ {P, J}`（FSMP / PZLÚ 非药品，1,451 行）；
  - 成分 = `dlp_slozeni.S='L'`，**全部成分都映射成功才写**（复方缺一个整条不写，同 EU 层口径）；
  - 新成分只收有出处的：英文名（或去盐母体）在 `data/who_inn_names.csv`（WHO INN 名录）里
    精确命中才建，其余判不了的不写库并计数；
  - 强度按 `dlp_slozeni.AMNT × UN` 原文落库，不换算、不四舍五入；
  - 途径按 `dlp_cesty.NAZEV_EN` 派生，**只有单一含义才填**（多义如「Auricular/ocular」留空）。

数据源
------
数据集页：https://opendata.sukl.gov.cz/katalog-otevrenych-dat/databaze-lecivych-pripravku-dlp
月度 ZIP：`https://opendata.sukl.gov.cz/soubory/SOD20261027/DLP20261027.zip`（9,551,535 B）
  - `dlp_lecivepripravky` **70,032 行 × 44 列**：一条 = 一个注册药品（含包装规格，不按成分拆行）
  - `dlp_slozeni` **811,168 行**：成分-含量（`S=L` 为活性成分 94,066 行；`S=X` 为辅料）
  - `dlp_latky` 21,587 行 / `dlp_lecivelatky` 3,390 行：成分码表（`NAZEV_INN` 拉丁学名、
    `NAZEV_EN` 英文名、`NAZEV` 捷克名）
  - `dlp_formy` 643 行（剂型 + EDQM 码）、`dlp_cesty` 178 行（途径 + EDQM）、`dlp_obaly` 83 行
  - `dlp_stavyreg` 16 行（注册状态码表）、`dlp_organizace` 3,606 行（MAH/生产商）
  - 编码 **CP1250**、分隔符 **`;`**、小数用**逗号**（`0,3MG`）；按 UTF-8 硬读会静默出乱码。

复用（不另起一套）
-----------------
- 剂型：`etl/ingest_openfda_ndc.py:form_base_of()`（吃码表里的英文剂型名）
- 单位：`etl/normalize_strength.py:norm_unit()`
- 成分：优先按库里 `substance.inn_en` 精确匹配；不命中时再去盐/去标点重试
- 重音折叠：本文件的 `fold_cs()`（捷克语专用，见 `--self-check` 的断言）

Q15（2026-11-19）——Q6 两张窄表折进 ETL
---------------------------------------
2026-11-18 写库窗口的 Q6 组件补写原本只在 `db/q6_cz_component_fill.py` 里（15 条去限定词
精确映射 + 15 条 non-substance），CZ 重跑 ingest 会回退。现折进本文件：
`NAME_MAP`（名字 → 库内 substance）与 `NON_SUBSTANCE`（不建成分、写组件时摘掉）是唯一真相源，
q6 脚本改为从这里 import。表只做**身份对应**，不带剂量/等效判断；重跑口径见
`reports/2026-11-19-q15-q17-cz-etl-fold.md`。

CLI：
    python etl/markets/cz.py --fetch        # 抓快照到 data/raw/cz_sukl_20261112/
    python etl/markets/cz.py --dry-run      # 默认：读快照 → 解析 → 统计（只读开库，不写库）
    python etl/markets/cz.py --self-check   # 离线断言：44 列 / CP1250 / 变音符号归一 / 样例行
    python etl/markets/cz.py --dry-run --db .tmp/cz-ingest/drugs-copy.db
    python etl/markets/cz.py --apply --db .tmp/cz-ingest/drugs-copy.db            # 副本演练
    python etl/markets/cz.py --apply --allow-real --db data/drugs.db             # 窗口正式写
    python etl/markets/cz.py --rollback --allow-real --manifest data/sources/…

产物：`.tmp/cz-ingest/cz_dry_run.json`（统计）+ 控制台摘要。`.tmp/`、`data/raw/` 都不入库。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
import sys
import time
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "etl"))
sys.path.insert(0, str(ROOT / "etl" / "markets"))

from ingest_openfda_ndc import form_base_of  # noqa: E402
from ingest_ema_medicines import _variant_resolver  # noqa: E402
from normalize_name import normalize  # noqa: E402
from normalize_strength import norm_unit  # noqa: E402
import _ingest_common as common  # noqa: E402

UA = {"User-Agent": "drug-brand-crossref/0.2 (public-data research)"}
DATASET_PAGE = ("https://opendata.sukl.gov.cz/katalog-otevrenych-dat/"
                "databaze-lecivych-pripravku-dlp")
TERMS_PAGE = "https://opendata.sukl.gov.cz/podminky-uziti-otevrenych-dat"
ZIP_URL = "https://opendata.sukl.gov.cz/soubory/SOD20261215/DLP20261215.zip"
DICT_URL = "https://opendata.sukl.gov.cz/soubory/DLP_datove_rozhrani20260701.csv"
RAW = ROOT / "data" / "raw" / "cz_sukl_20261215"
ZIP_PATH = RAW / "DLP20261215.zip"
WORK = ROOT / ".tmp" / "cz-ingest"
LICENSE_DIR = RAW / "license"
CSV_ENCODING = "cp1250"          # 实测；按 UTF-8 读会出替换字符
DELIM = ";"
PRODUCT_TABLE = "dlp_lecivepripravky.csv"
EXPECTED_COLS = 44

# 只读事实表白名单：许可条款明确排除第三方 IP 文档（SPC/PIL/OBALY 的 zip），
# 所以这里**不**读 dlp_nazvydokumentu / dlp_splp / dlp_vpois 等说明书/文献表。
ALLOWED_TABLES = {
    PRODUCT_TABLE, "dlp_slozeni.csv", "dlp_latky.csv", "dlp_lecivelatky.csv",
    "dlp_formy.csv", "dlp_cesty.csv", "dlp_obaly.csv", "dlp_stavyreg.csv",
    "dlp_organizace.csv", "dlp_jednotky.csv", "dlp_atc.csv", "dlp_zeme.csv",
    "dlp_platnost.csv",
}

# 注册状态码 → 本站 status（值见 dlp_stavyreg.csv；映射理由写在报告 §3.3）
STATUS_MAP = {
    "R": "active",        # 已注册
    "B": "active",        # 变更后可上市 6 个月
    "F": "active",        # 特定治疗程序
    "I": "active",        # 卫生部长特别措施
    "G": "discontinued",  # 特定治疗程序结束
    "K": "discontinued",  # 集中审批决定暂停
    "M": "discontinued",  # 注册/使用暂停
    "C": "withdrawn",     # 注销，限期撤市
    "N": "withdrawn",     # 撤销或有效期届满
    "Y": "withdrawn",     # 失效，限期撤市
    "Z": "withdrawn",     # 失效/未续期/续期被拒
    "ZS": "withdrawn",    # SUNSET 注销
    "U": "withdrawn",     # 豁免被撤销
    "ZI": "withdrawn",    # 特别措施被撤销
    "J": "withdrawn",     # PZLÚ 从数据库移除
    "P": "excluded",      # 特殊医学用途食品（FSMP）：不是药品，不入库
}
EXCLUDED_REG = {"P", "J"}

# 捷克语变音符号 → 无重音写法（NFKD 折不掉的几个要手写：ď/ť 是带笔画的预组合字符）
CZ_FOLD = {
    "á": "a", "č": "c", "ď": "d", "é": "e", "ě": "e", "í": "i", "ň": "n",
    "ó": "o", "ř": "r", "š": "s", "ť": "t", "ú": "u", "ů": "u", "ý": "y",
    "ž": "z", "Á": "A", "Č": "C", "Ď": "D", "É": "E", "Ě": "E", "Í": "I",
    "Ň": "N", "Ó": "O", "Ř": "R", "Š": "S", "Ť": "T", "Ú": "U", "Ů": "U",
    "Ý": "Y", "Ž": "Z",
}
# 顺势疗法稀释度 / 计数型单位：不是可比较的「规格」，按 not_numeric 处理
HOMEOPATHIC_UNITS = {"CH", "DH", "D", "C", "H", "X", "MK", "K"}
# 顺式/盐名尾巴：匹配 substance.inn_en 时先去掉（只用于「生成候选」，不改数据）
SALT_TAIL = re.compile(
    r"\s+(HYDROCHLORIDE|HYDROBROMIDE|SULFATE|SULPHATE|SODIUM|POTASSIUM|CALCIUM|"
    r"MAGNESIUM|TARTRATE|CITRATE|MALEATE|FUMARATE|SUCCINATE|ACETATE|PHOSPHATE|"
    r"DIHYDRATE|MONOHYDRATE|TRIHYDRATE|ANHYDROUS|BESILATE|MESILATE|OXALATE)$")
# 「CZ 名 = 库里 INN + 盐/水合物尾巴」判定用的尾巴词表（`<base> TOSILATE MONOHYDRATE` 这类）
SALT_WORDS = {
    "HYDROCHLORIDE", "DIHYDROCHLORIDE", "HYDROBROMIDE", "SULFATE", "SULPHATE",
    "SULFONATE", "TOSILATE", "TOSYLATE", "BESILATE", "MESILATE", "MALEATE", "FUMARATE",
    "TARTRATE", "HYDROGEN", "DIHYDROGEN", "CITRATE", "SUCCINATE", "ACETATE",
    "PHOSPHATE", "DIPHOSPHATE", "NITRATE", "OXALATE", "LACTATE", "GLUCONATE",
    "CARBONATE", "BICARBONATE", "SODIUM", "POTASSIUM", "CALCIUM", "MAGNESIUM", "ZINC",
    "DIHYDRATE", "MONOHYDRATE", "TRIHYDRATE", "SESQUIHYDRATE", "HEMIHYDRATE",
    "ANHYDROUS", "HYDRATE", "PROPYLENE", "GLYCOL", "DISODIUM", "DIPOTASSIUM",
    "TERT", "BUTYLAMINE", "ERBUMINE", "ARGININE", "DIETHYLAMINE", "ETHYLENEDIAMINE",
    "MEGLUMINE", "TROMETAMOL", "LYSINE", "CHOLINE", "BROMIDE", "CHLORIDE", "IODIDE",
}
# INN 与 USAN（美国名）的固定异名对：库里只有其中一个时，按这张表对齐。
# 依据：本次快照的未命中 top（PARACETAMOL / ACETYLSALICYLIC ACID 等），
# 扩展时以 WHO INN 名单为准，不要凭感觉加。
INN_SYNONYMS = {
    "PARACETAMOL": "ACETAMINOPHEN",
    "ACETYLSALICYLIC ACID": "ASPIRIN",
    "SODIUM HYDROGEN CARBONATE": "SODIUM BICARBONATE",
    "ADRENALINE": "EPINEPHRINE",
    "NORADRENALINE": "NOREPINEPHRINE",
    "SALBUTAMOL": "ALBUTEROL",
    "FRUSEMIDE": "FUROSEMIDE",
    "AMOXYCILLIN": "AMOXICILLIN",
    "CICLOSPORIN": "CYCLOSPORINE",
    "GLYCERYL TRINITRATE": "NITROGLYCERIN",
    "HYOSCINE BUTYLBROMIDE": "SCOPOLAMINE BUTYLBROMIDE",
    "RIFAMPICIN": "RIFAMPIN",
    "MESALAZINE": "MESALAMINE",
    "LIDOCAINE": "LIDOCAINE",
    "BECLOMETASONE": "BECLOMETHASONE",
}

# Q15：下面两张窄表原在 `db/q6_cz_component_fill.py`（2026-11-18 Q6 写库窗口，5,695 行组件 /
# 684 个产品），CZ 重跑 ingest 会回退，2026-11-19 折进本文件作为唯一真相源；q6 脚本从这里 import。
# 口径见 `reports/2026-11-18-write-window-q3q2q6.md` §5：只做身份对应，逐条写明去掉什么，
# 不做任何剂量 / 等效 / 可互换判断。
# ① 去掉性状 / 剂型 / 浓度限定词后**精确**命中库内成分：CZ 英文成分名 → (substance_id, 依据)
NAME_MAP: dict[str, tuple[str, str]] = {
    "SODIUM (S)-LACTATE SOLUTION": ("sodium-s-lactate", "去 SOLUTION；库内 Sodium (S)-Lactate 同名"),
    "SODIUM LACTATE SOLUTION (50 PER CENT)": ("sodium-lactate", "去 (50 PER CENT) + SOLUTION"),
    "CHOLECALCIFEROL CONCENTRATE (POWDER FORM)": ("cholecalciferol", "去 (POWDER FORM) + CONCENTRATE"),
    "CHOLECALCIFEROL CONCENTRATE": ("cholecalciferol", "去 CONCENTRATE"),
    "CHLORHEXIDINE DIGLUCONATE SOLUTION": ("chlorhexidine-digluconate", "去 SOLUTION"),
    "BENZALKONIUM CHLORIDE SOLUTION": ("benzalkonium-chloride", "去 SOLUTION"),
    "HUMAN ALBUMIN SOLUTION": ("human-albumin", "去 SOLUTION"),
    "HYDROGEN PEROXIDE SOLUTION (30 PER CENT)": ("hydrogen-peroxide", "去 (30 PER CENT) + SOLUTION"),
    "GLYCERYL TRINITRATE SOLUTION": ("nitroglycerin", "去 SOLUTION；硝酸甘油 = nitroglycerin（库内同物）"),
    "ALGELDRATE SUSPENSION": ("algeldrate", "去 SUSPENSION"),
    "OLIVE OIL, REFINED": ("olive-oil", "去 REFINED；库内 Olive Oil 同名"),
    "ARACHIS OIL, REFINED": ("arachis-oil", "去 REFINED；库内 Arachis Oil 同名"),
    "SOYA-BEAN OIL, REFINED": ("soya-oil", "去 REFINED + 连字符；库内 Soya Oil 同名"),
    "TRIGLYCERIDES, MEDIUM-CHAIN": ("medium-chain-triglycerides",
                                    "词序倒装 + 去逗号；库内 Medium Chain Triglycerides 同名"),
    "HUMAN PLASMA PROTEIN": ("human-plasma-proteins", "单复数归一；库内 Human Plasma Proteins"),
}

# ② 窄 non-substance 词表：多组分配方 / 特殊生物制品。库里没有单一化学实体、EU 层也不当
# 单一活性成分（同 `etl/markets/jp.py::is_non_substance` 口径）；同产品至少 1 个成分能落地时，
# 这些名字在写组件时被摘掉并计数，不建 substance、不硬塞。
NON_SUBSTANCE: dict[str, str] = {
    "OLIVE OIL AND SOYA-BEAN OIL (4:1), REFINED": "两种植物油的复方（4:1）",
    "FRACTIONATED SOYA-BEAN OIL": "分馏大豆油（配方级混合物）",
    "UNSAPONIFIABLE SOYA-BEAN OIL": "大豆油不皂化物（多组分）",
    "UNSAPONIFIABLE AVOCADO OIL": "鳄梨油不皂化物（多组分）",
    "OMEGA-3-ACID TRIGLYCERIDES": "多组分 omega-3 甘油三酯（非单一脂肪酸）",
    "OIL MIX": "复方油混合物",
    "CARAWAY OIL": "挥发油（多组分）",
    "PINE SYLVESTRIS OIL": "挥发油（多组分）",
    "DISTILLATE OF A MIXTURE OF RECTIFIED ESSENTIAL OILS OF EUCALYPTUS, "
    "SWEET ORANGE, MYRTLE AND LEMON (66:32:1:1)": "复方挥发油馏出物",
    "VIPER VENOM ANTISERUM, EUROPEAN": "抗蛇毒血清（多克隆）",
    "FREEZE-DRIED POLYVALENT SNAKE VENOM ANTISERUM I": "抗蛇毒血清（多价）",
    "FREEZE-DRIED POLYVALENT SNAKE VENOM ANTISERUM II": "抗蛇毒血清（多价）",
    "UNEXPANDED CD34- CELLS (ZEMCELPRO)": "自体细胞制品",
    "TRANSDUCED CD34+ CELLS (ADA CDNA) (STRIMVELIS)": "基因修饰自体细胞制品",
    "AUTOLOGOUS HUMAN CORNEAL EPITHELIAL CELLS": "自体细胞制品",
}


# ---------------------------------------------------------------------------
# 归一化
# ---------------------------------------------------------------------------
def fold_cs(text: str) -> str:
    """捷克语变音符号折叠：先 NFKD 去组合音标，再补 CZ_FOLD 里折不掉的那几个。"""
    s = unicodedata.normalize("NFKD", text or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return "".join(CZ_FOLD.get(ch, ch) for ch in s)


def norm_inn(text: str) -> str:
    """成分名归一：折叠 + 大写 + 空白压缩（用于和 substance.inn_en 比）。"""
    s = fold_cs(text).upper().replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def strip_salt(name: str) -> str:
    """迭代剥盐/水合物尾巴（`EDOXABAN TOSILATE MONOHYDRATE` → `EDOXABAN`）。"""
    prev = name
    for _ in range(4):
        cur = SALT_TAIL.sub("", prev).strip()
        if cur == prev or not cur:
            break
        prev = cur
    return prev


def map_inn(name_en: str, db_inn: dict[str, str]) -> tuple[str | None, str]:
    """成分名 → 库内 substance_id。返回 (substance_id, 命中层级)。

    层级：exact → salt（迭代剥盐）→ prefix（<INN> + 纯盐词尾巴）→ synonym（INN/USAN 异名）。
    只用于**生成候选映射**；不写库、不改原文。
    """
    key = norm_inn(name_en)
    if not key:
        return None, "empty"
    # 去括号补充说明：`CHOLECALCIFEROL CONCENTRATE (POWDER FORM)` → `CHOLECALCIFEROL CONCENTRATE`
    key = re.sub(r"\s*\([^)]*\)", "", key).strip()
    if key in db_inn:
        return db_inn[key], "exact"
    stripped = strip_salt(key)
    if stripped and stripped != key and stripped in db_inn:
        return db_inn[stripped], "salt"
    # prefix：CZ 名以某个库内 INN 开头，且剩下的词全是盐/水合物词（从最长前缀试起）
    toks = key.split()
    for n in range(len(toks) - 1, 0, -1):
        base = " ".join(toks[:n])
        if base not in db_inn:
            continue
        tail = toks[n:]
        if tail and all(t in SALT_WORDS or t.isdigit() for t in tail):
            return db_inn[base], "prefix"
        break
    syn = INN_SYNONYMS.get(key)
    if syn:
        for cand in (syn, strip_salt(syn)):
            if cand in db_inn:
                return db_inn[cand], "synonym"
    return None, "miss"


def split_strength(sila: str) -> list[dict]:
    """把 `SILA` 拆成若干 (数值, 单位[, 每 X]) 片段。

    覆盖：`500MG` / `0,3MG` / `300MCG` / `450MG/50MG`（两个成分）/ `1MG/ML`（浓度）/
    `20MG/G+10MG/G`（两个成分、各自按 g 计）。规则：
      * `+` 一律是成分分隔；
      * `/` 只有**后面紧跟数字**时才算第二个成分（`450MG/50MG`），否则是分母（`1MG/ML`）；
      * 顺势疗法稀释度（`5CH`/`30DH`）与计数型判为 not_numeric，不做数值解析。
    """
    out: list[dict] = []
    segments: list[str] = []
    for plus_part in (sila or "").split("+"):
        segments.extend(p.strip() for p in re.split(r"/(?=\s*\d)", plus_part) if p.strip())
    for seg in segments:
        m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*([A-Za-z%]+)?(?:\s*/\s*([A-Za-z%]+))?", seg)
        if not m:
            out.append({"raw": seg, "value": None, "unit": None,
                        "kind": "not_numeric"})
            continue
        value = float(m.group(1).replace(",", "."))
        unit_raw = (m.group(2) or "").upper()
        per_raw = (m.group(3) or "").upper()
        if unit_raw in HOMEOPATHIC_UNITS:
            out.append({"raw": seg, "value": None, "unit": None,
                        "unit_raw": unit_raw, "kind": "not_numeric"})
            continue
        unit, _kind = norm_unit(unit_raw)
        per_unit = norm_unit(per_raw)[0] if per_raw else None
        out.append({"raw": seg, "value": value, "unit": unit, "unit_raw": unit_raw,
                    "per_volume_unit": per_unit,
                    "kind": "numeric" if unit else "unit_unmapped"})
    return out


def classify_atc(atc: str) -> str:
    """ATC 粒度：substance（7 位）/ group（3–5 位）/ other / none。"""
    a = (atc or "").strip().upper()
    if not a:
        return "none"
    if re.fullmatch(r"[ABCDGHJLMNPRSV]\d{2}[A-Z]{2}\d{2}", a):
        return "substance"
    if re.fullmatch(r"[ABCDGHJLMNPRSV]\d{2}[A-Z]{0,2}", a):
        return "group"
    return "other"


# ---------------------------------------------------------------------------
# 读取
# ---------------------------------------------------------------------------
def read_table(zf: zipfile.ZipFile, name: str) -> list[dict]:
    if name not in ALLOWED_TABLES:
        raise ValueError(f"{name} 不在事实表白名单里（许可条款排除第三方 IP 文档表）")
    text = zf.read(name).decode(CSV_ENCODING)
    return list(csv.DictReader(io.StringIO(text), delimiter=DELIM))


def load_snapshot() -> dict:
    if not ZIP_PATH.exists():
        raise SystemExit(f"没有快照：{ZIP_PATH}（先跑 --fetch）")
    with zipfile.ZipFile(ZIP_PATH) as zf:
        tables = {n: read_table(zf, n) for n in sorted(ALLOWED_TABLES)
                  if n in zf.namelist()}
        names = zf.namelist()
    return dict(tables=tables, members=names)


def codebook(rows: list[dict], key: str, val: str) -> dict[str, str]:
    return {(r.get(key) or "").strip(): (r.get(val) or "").strip() for r in rows}


# ---------------------------------------------------------------------------
# 抓取
# ---------------------------------------------------------------------------
def _get(url: str, timeout: int = 60) -> tuple[bytes, dict]:
    req = Request(url, headers=UA)
    with urlopen(req, timeout=timeout) as r:
        body = r.read()
        meta = {
            "url": url, "status": r.status, "bytes": len(body),
            "content_type": r.headers.get("Content-Type"),
            "content_length": r.headers.get("Content-Length"),
            "last_modified": r.headers.get("Last-Modified"),
            "etag": r.headers.get("ETag"),
            "sha256": hashlib.sha256(body).hexdigest(),
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    return body, meta


def fetch() -> int:
    """抓许可页 / 数据集页 / 字段说明 / DLP ZIP，写 fetch_meta.json。"""
    RAW.mkdir(parents=True, exist_ok=True)
    LICENSE_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        (TERMS_PAGE, LICENSE_DIR / "podminky-uziti-otevrenych-dat.html"),
        (DATASET_PAGE, LICENSE_DIR / "dataset-dlp.html"),
        (DICT_URL, RAW / "DLP_datove_rozhrani20260701.csv"),
        (ZIP_URL, ZIP_PATH),
    ]
    meta = {"source_id": "sukl_dlp", "dataset_page": DATASET_PAGE,
            "terms_page": TERMS_PAGE, "fetched": []}
    for url, dest in items:
        t0 = time.time()
        body, m = _get(url, timeout=300)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        m["path"] = dest.relative_to(ROOT).as_posix()
        m["seconds"] = round(time.time() - t0, 2)
        meta["fetched"].append(m)
        print(f"  {dest.name:<46} {m['bytes']:>10,} B {m['seconds']:>6.1f}s  "
              f"sha256={m['sha256'][:16]}…")
    (RAW / "fetch_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n快照 -> {RAW.relative_to(ROOT)}（fetch_meta.json 已写）")
    return 0


# ---------------------------------------------------------------------------
# 干跑
# ---------------------------------------------------------------------------
def connect_ro(db_path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=60)
    con.row_factory = sqlite3.Row
    return con


def db_substances(con: sqlite3.Connection) -> dict[str, str]:
    """inn_en（归一后）→ substance_id。"""
    return {norm_inn(r["inn_en"]): r["substance_id"]
            for r in con.execute("SELECT substance_id, inn_en FROM substance")
            if r["inn_en"]}


def dry_run(db_path: Path) -> int:
    t0 = time.time()
    snap = load_snapshot()
    T = snap["tables"]
    prod = T[PRODUCT_TABLE]
    slozeni = T["dlp_slozeni.csv"]
    latky = {r["KOD_LATKY"]: r for r in T["dlp_latky.csv"]}
    formy = codebook(T["dlp_formy.csv"], "FORMA", "NAZEV_EN")
    cesty = codebook(T["dlp_cesty.csv"], "CESTA", "NAZEV_EN")
    orgs = codebook(T["dlp_organizace.csv"], "ZKR_ORG", "NAZEV")
    stavy = codebook(T["dlp_stavyreg.csv"], "REG", "NAZEV")
    platnost = T.get("dlp_platnost.csv") or [{}]

    stats: dict = {}
    stats["snapshot"] = {
        "zip_bytes": ZIP_PATH.stat().st_size,
        "zip_sha256": hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest(),
        "members": len(snap["members"]),
        "platnost_od": platnost[0].get("platnost_od") if platnost else None,
        "platnost_do": platnost[0].get("platnost_do") if platnost else None,
    }

    # ---- 产品层 ----
    cols = list(prod[0].keys())
    stats["product"] = {
        "rows": len(prod),
        "columns": len(cols),
        "distinct_name": len({r["NAZEV"].strip().upper() for r in prod}),
        "distinct_name_reg": len({r["NAZEV_REG"].strip().upper()
                                 for r in prod if r["NAZEV_REG"].strip()}),
    }
    status = Counter(STATUS_MAP.get((r["REG"] or "").strip(), "unknown") for r in prod)
    stats["status"] = dict(status)
    stats["status_raw"] = dict(Counter((r["REG"] or "").strip() for r in prod))
    stats["dodavky"] = dict(Counter((r["DODAVKY"] or "").strip() for r in prod))
    stats["fill"] = {
        col: sum(1 for r in prod if (r[col] or "").strip())
        for col in ("NAZEV", "NAZEV_REG", "SILA", "FORMA", "CESTA", "BALENI",
                    "DRZ", "AKT_DRZ", "ATC_WHO", "RC", "LL", "VYDEJ", "TYP_LP",
                    "DDDAMNT_WHO", "PRAVNI_ZAKLAD_REGISTRACE")
    }

    # ---- 规格 ----
    sila_tokens = Counter()
    sila_samples: list[dict] = []
    multi_part = 0
    for r in prod:
        sila = (r["SILA"] or "").strip()
        if not sila:
            sila_tokens["empty"] += 1
            continue
        parts = split_strength(sila)
        kinds = {p["kind"] for p in parts}
        if len(parts) > 1:
            multi_part += 1
        if "not_numeric" in kinds:
            sila_tokens["not_numeric"] += 1
            if len(sila_samples) < 12:
                sila_samples.append({"kod": r["KOD_SUKL"], "sila": sila,
                                     "parts": [p["raw"] for p in parts]})
        elif "unit_unmapped" in kinds:
            sila_tokens["unit_unmapped"] += 1
            if len(sila_samples) < 12:
                sila_samples.append({"kod": r["KOD_SUKL"], "sila": sila,
                                     "parts": [p["raw"] for p in parts]})
        else:
            sila_tokens["numeric"] += 1
    stats["strength"] = {"classes": dict(sila_tokens), "multi_part": multi_part,
                         "samples": sila_samples,
                         "parse_rate": round(sila_tokens["numeric"] / max(len(prod), 1), 4)}

    # ---- 剂型 / 途径 ----
    form_base = Counter()
    form_unmapped = Counter()
    for r in prod:
        code = (r["FORMA"] or "").strip()
        en = formy.get(code, "")
        base = form_base_of(en) if en else ""
        if base:
            form_base[base] += 1
        else:
            form_unmapped[code or "(空)"] += 1
    stats["form"] = {"base": dict(form_base.most_common()),
                     "unmapped_rows": sum(form_unmapped.values()),
                     "unmapped_codes": dict(form_unmapped.most_common(15))}
    route_ok = sum(1 for r in prod if (r["CESTA"] or "").strip() in cesty)
    stats["route"] = {"mapped": route_ok,
                      "unmapped": len(prod) - route_ok - sum(
                          1 for r in prod if not (r["CESTA"] or "").strip())}

    # ---- ATC ----
    atc_kind = Counter(classify_atc(r["ATC_WHO"]) for r in prod)
    stats["atc"] = {"classes": dict(atc_kind),
                    "coarse_samples": [r["ATC_WHO"] for r in prod
                                       if classify_atc(r["ATC_WHO"]) == "group"][:8]}

    # ---- 成分 ----
    active = [r for r in slozeni if (r["S"] or "").strip() == "L"]
    per_product = Counter(r["KOD_SUKL"] for r in active)
    amount_numeric = 0
    inn_missing = 0
    for r in active:
        m = re.fullmatch(r"\d+(?:[.,]\d+)?", (r["AMNT"] or "").strip())
        if m:
            amount_numeric += 1
        if r["KOD_LATKY"] not in latky:
            inn_missing += 1
    stats["composition"] = {
        "rows": len(slozeni), "active_rows": len(active),
        "products_with_active": len(per_product),
        "ingredient_count_dist": dict(Counter(per_product.values()).most_common(8)),
        "amount_numeric": amount_numeric,
        "amount_numeric_rate": round(amount_numeric / max(len(active), 1), 4),
        "latky_missing": inn_missing,
    }

    # ---- 与库内 substance 的匹配 ----
    con = connect_ro(db_path)
    db_inn = db_substances(con)
    db_products = {r[0] for r in con.execute("SELECT product_id FROM product")}
    eu_rows = con.execute(
        "SELECT pn.key_id FROM product_name pn JOIN product p ON p.product_id = pn.product_id "
        "WHERE p.region = 'EU' AND pn.name_type = 'trade'").fetchall()
    eu_keys = {r[0] for r in eu_rows}
    con.close()

    hit = strip_hit = miss = 0
    tiers: Counter = Counter()
    new_inn: Counter = Counter()
    used_latky: set[str] = set()
    for r in active:
        lk = latky.get(r["KOD_LATKY"])
        if not lk:
            continue
        name_en = (lk.get("NAZEV_EN") or "").strip() or (lk.get("NAZEV_INN") or "").strip()
        if not name_en:
            continue
        used_latky.add(r["KOD_LATKY"])
        sid, tier = map_inn(name_en, db_inn)
        if not sid:
            # Q15 ①：Q6 窄映射表（精确名字）
            mapped = NAME_MAP.get(name_en)
            if mapped:
                sid, tier = mapped[0], "name-map"
        if not sid and name_en in NON_SUBSTANCE:
            # Q15 ②：non-substance 名字不算 miss（不建成分，写组件时摘掉）
            tiers["non-substance"] += 1
            continue
        tiers[tier] += 1
        if sid:
            hit += 1
        else:
            miss += 1
            new_inn[name_en] += 1
    stats["substance_map"] = {
        "active_rows": len(active),
        "exact_hit": tiers["exact"],
        "salt_stripped_hit": tiers["salt"],
        "prefix_hit": tiers["prefix"],
        "synonym_hit": tiers["synonym"],
        "name_map_hit": tiers["name-map"],
        "non_substance_rows": tiers["non-substance"],
        "miss": miss,
        "hit_rate": round(hit / max(hit + miss, 1), 4),
        "tiers": dict(tiers),
        "distinct_latky": len(used_latky),
        "new_inn_top": new_inn.most_common(20),
        "new_inn_count": len(new_inn),
        "synonym_pairs": len(INN_SYNONYMS),
    }

    # ---- 与 region='EU' 去重 ----
    eu_rc = [r for r in prod if (r["RC"] or "").upper().startswith("EU/")]
    stats["eu_overlap"] = {
        "rc_eu_prefix_rows": len(eu_rc),
        "rc_eu_prefix_pct": round(len(eu_rc) / max(len(prod), 1), 4),
        "note": "EU 集中审批产品在 DLP 里同样有记录；入库时必须按「名称×剂型×规格×成分」"
                "与 region='EU' 层比对，不能只按 RC 前缀丢行（部分 EU 产品同时有 CZ 包装）",
    }

    # ---- 预测入库量 ----
    ingestible = [r for r in prod if (r["REG"] or "").strip() not in EXCLUDED_REG]
    products_with_active = sum(1 for r in ingestible if per_product.get(r["KOD_SUKL"]))
    stats["projection"] = {
        "products": len(ingestible),
        "products_excluded_fsmp_pzlu": len(prod) - len(ingestible),
        "products_with_component": products_with_active,
        "components": sum(per_product[r["KOD_SUKL"]] for r in ingestible
                          if per_product.get(r["KOD_SUKL"])),
        "trade_names": len({r["NAZEV"].strip() for r in ingestible
                            if r["NAZEV"].strip()}),
        "name_keys_est": len({norm_inn(r["NAZEV"]) for r in ingestible
                              if r["NAZEV"].strip()}),
        "substances_new_est": stats["substance_map"]["new_inn_count"],
        "db_products": len(db_products),
        "db_eu_name_keys": len(eu_keys),
    }
    stats["elapsed_s"] = round(time.time() - t0, 1)

    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "cz_dry_run.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- 摘要 ----
    print(f"== 快照 == {stats['snapshot']['zip_bytes']:,} B  "
          f"sha256={stats['snapshot']['zip_sha256'][:16]}…  "
          f"platnost {stats['snapshot']['platnost_od']}–{stats['snapshot']['platnost_do']}")
    p = stats["product"]
    print(f"== 产品 == {p['rows']:,} 行 × {p['columns']} 列；"
          f"商品名去重 {p['distinct_name']:,}；注册名去重 {p['distinct_name_reg']:,}")
    print("   状态:", stats["status"])
    print("   供货标记 DODAVKY:", stats["dodavky"])
    print(f"== 规格 == 可数值解析 {stats['strength']['parse_rate']:.1%}  分类 {stats['strength']['classes']}")
    print(f"   多段（复方/浓度）行 {stats['strength']['multi_part']:,}")
    for s in stats["strength"]["samples"][:6]:
        print("   样例:", s)
    print(f"== 剂型 == form_base 覆盖 {sum(stats['form']['base'].values()):,} 行；"
          f"未映射 {stats['form']['unmapped_rows']:,} 行")
    print("   top:", list(stats["form"]["base"].items())[:8])
    print(f"== 途径 == 可映射 {stats['route']['mapped']:,}；未映射 {stats['route']['unmapped']:,}")
    print(f"== ATC == {stats['atc']['classes']}")
    c = stats["composition"]
    print(f"== 成分 == {c['active_rows']:,} 行活性成分，覆盖 {c['products_with_active']:,} 个产品；"
          f"含量可数值 {c['amount_numeric_rate']:.1%}")
    print(f"   每产品成分数:", c["ingredient_count_dist"])
    m = stats["substance_map"]
    print(f"== 成分映射 == 命中 {m['hit_rate']:.1%}（{m['tiers']}）；未命中 {m['miss']:,}；"
          f"新成分 {m['new_inn_count']:,}")
    print(f"   Q15 窄表：NAME_MAP 命中 {m['name_map_hit']:,} 行；"
          f"non-substance 摘掉 {m['non_substance_rows']:,} 行")
    print("   未命中 top:", m["new_inn_top"][:10])
    print(f"== EU 去重 == RC 以 EU/ 开头 {stats['eu_overlap']['rc_eu_prefix_rows']:,} 行"
          f"（{stats['eu_overlap']['rc_eu_prefix_pct']:.1%}）")
    pr = stats["projection"]
    print("== 预测入库 ==")
    for k in ("products", "products_excluded_fsmp_pzlu", "products_with_component",
              "components", "trade_names", "name_keys_est", "substances_new_est"):
        print(f"   {k:<28} {pr[k]:,}")
    print(f"\n耗时 {stats['elapsed_s']}s；明细 -> {(WORK / 'cz_dry_run.json').relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------------------
# 写库 / 回滚（M1 数据窗口，2026-11-16；照 etl/ingest_eu.py 三段式）
# ---------------------------------------------------------------------------
SOURCE_ID = "sukl_dlp"
RETRIEVED_AT = "2026-12-16"          # fetch_meta.json 抓取日（2026-12-16T19:23Z；快照 DLP20261215）
DATA_AS_OF = "2026-12-15"            # dlp_platnost.platnost_od = 15.12.2026（源自己的有效期）
REAL_DB = ROOT / "data" / "drugs.db"
WHO_CSV = ROOT / "data" / "who_inn_names.csv"
MANIFEST_DEFAULT = ROOT / "data" / "sources" / "cz_ingest_manifest_20261116.json"
SOURCE_META = {
    "name": "Státní ústav pro kontrolu léčiv (SÚKL) — Databáze léků (DLP)",
    "url": DATASET_PAGE,
    "license": "SÚKL 开放数据使用条款（须署名 SÚKL、不得改变数据含义、再分发须附条款链接）",
    "license_url": TERMS_PAGE,
    "retrieved_at": RETRIEVED_AT,
    "data_as_of": DATA_AS_OF,
    "data_as_of_note": "DLP 快照 DLP20261215 的 dlp_platnost.platnost_od=15.12.2026（platnost_do=31.12.2026）；抓取 2026-12-16",
    "notes": "捷克药品注册库 DLP 事实表（商品名/成分/规格/剂型/途径/ATC/状态）；"
             "SPC/PIL/OBALY 第三方文档不取不发布；排除 FSMP/PZLU；注册 ≠ 当前在售。",
}

# EDQM 途径名（NAZEV_EN）→ 本站 route 词表。只认单一含义：多义/无信号一律留空（不猜）。
ROUTE_KEYS = (
    ("dental", ("dental", "gingival")),
    ("ophthalmic", ("ophthalmic", "ocular")),
    ("transdermal", ("transdermal",)),
    ("nasal", ("nasal",)),
    ("rectal", ("rectal",)),
    ("inhalation", ("inhalation", "endotracheopulmonary")),
    ("injection", ("intravenous", "intramuscular", "subcutaneous", "intraarterial",
                   "intraarticular", "intrathecal", "intraperitoneal", "intrapleural",
                   "intraosseous", "intracardiac", "intradermal", "epidural", "perineural",
                   "intravesical", "intracavitary", "intracameral", "intravitreal",
                   "intralymphatic", "intraamniotic", "intrauterine", "intracerebral",
                   "injection", "infusion", "infiltration")),
    ("oral", ("oral", "peroral", "buccal", "sublingual", "oromucosal", "gastric")),
    ("topical", ("cutaneous", "dermal", "epilesional")),
)
_SPLIT_ROUTE_RE = re.compile(r"[/,;]| and ")


def route_of(cesta_en: str) -> tuple[str | None, str]:
    """EDQM 途径英文名 → (route, 判定)。只有唯一含义才填，多义返回 (None, 'multi')。"""
    tokens = [t.strip() for t in _SPLIT_ROUTE_RE.split((cesta_en or "").lower()) if t.strip()]
    classes: set[str] = set()
    for token in tokens:
        for route, keys in ROUTE_KEYS:
            if any(k in token for k in keys):
                classes.add(route)
                break
    if len(classes) == 1:
        return classes.pop(), "single"
    return None, ("multi" if classes else "none")


def release_of(form_en: str) -> str:
    """剂型原文 → release 枚举（只认原文里的释放词，不改写剂型）。"""
    f = (form_en or "").lower()
    if "prolonged" in f or "extended" in f:
        return "ER"
    if "modified" in f:
        return "MR"
    if "gastro-resistant" in f or "delayed" in f:
        return "DR"
    return "none"


def load_who_inn() -> dict[str, str]:
    """WHO INN 名录（`data/who_inn_names.csv`）→ {归一名字: 名录里的写法}。

    只用来给「新成分」找出处：名字或去盐母体在名录里命中时用名录写法（出处更强）。
    """
    out: dict[str, str] = {}
    if not WHO_CSV.exists():
        raise SystemExit(f"缺 WHO INN 名录：{WHO_CSV}（新成分必须有出处）")
    with WHO_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name = re.sub(r"\s+", " ", (row.get("inn_en") or "").strip())
            key = norm_inn(name)
            if key:
                out.setdefault(key, name[:1].upper() + name[1:])
    return out


# 新成分黑名单：这些名字说的是辅料 / 溶剂 / 疫苗株 / 混合物，不是单一活性成分，
# 判不了就不写库（在报告里计数）。词表只收「一看就不是 INN」的词，宁少不滥。
NEW_SUBSTANCE_BLOCKLIST = (
    "OIL", "VIRUS", "VACCINE", "TOXOID", "SOLUTION", "TRIGLYCERID", "CONCENTRATE",
    "SUSPENSION", "EXTRACT", "ADJUVANT", "DILUTION", "PLASMA", "SERUM", "CELLS",
    "TISSUE", "REFINED", "MEDIUM-CHAIN", "FLAVONOID",
)


def new_substance_name(name_en: str) -> str | None:
    """CZ 英文成分名 → 可建的新成分名（Title Case）；判不了返回 None（不写库）。

    出处是 SÚKL DLP 自己的英文成分名（`dlp_latky.NAZEV_EN/NAZEV_INN`），不是猜的：
    只做「去盐/水合物尾巴 + 大小写整形」，不改词义；黑名单里的辅料/疫苗株一律不建。
    """
    name = re.sub(r"\s+", " ", (name_en or "").strip())
    if len(name) < 3:
        return None
    if any(b in name.upper() for b in NEW_SUBSTANCE_BLOCKLIST):
        return None
    base = strip_salt(norm_inn(name)) or norm_inn(name)
    if len(base) < 3:
        return None
    return base.title()


def _component_strength(amnt: str, un: str) -> tuple[dict | None, str]:
    """`AMNT × UN`（来源原文）→ strength 字典；不换算、不四舍五入。返回 (strength, 分类)。"""
    raw = (amnt or "").strip()
    if not re.fullmatch(r"\d+(?:[.,]\d+)?", raw):
        return None, ("empty" if not raw else "not_numeric")
    value = float(raw.replace(",", "."))
    unit_raw = (un or "").strip().upper()
    if not unit_raw:
        return None, "no_unit"
    if "/" in unit_raw:
        num, den = [x.strip() for x in unit_raw.split("/", 1)]
        unit, _ = norm_unit(num)
        per_unit, _ = norm_unit(den)
        if not unit or not per_unit:
            return None, "unit_unmapped"
        return {"value": value, "unit": unit, "per_volume_value": 1.0,
                "per_volume_unit": per_unit}, "numeric"
    unit, _ = norm_unit(unit_raw)
    if not unit:
        return None, "unit_unmapped"
    return {"value": value, "unit": unit, "per_volume_value": None,
            "per_volume_unit": None}, "numeric"


def _load_write_inputs() -> dict:
    """读快照 + 码表（写库路径专用；`load_snapshot()` 同一份缓存，不重复下载）。"""
    snap = load_snapshot()
    T = snap["tables"]
    return {
        "products": T[PRODUCT_TABLE],
        "slozeni": T["dlp_slozeni.csv"],
        "latky": {r["KOD_LATKY"]: r for r in T["dlp_latky.csv"]},
        "formy_en": codebook(T["dlp_formy.csv"], "FORMA", "NAZEV_EN"),
        "formy_cz": codebook(T["dlp_formy.csv"], "FORMA", "NAZEV"),
        "cesty": codebook(T["dlp_cesty.csv"], "CESTA", "NAZEV_EN"),
        "orgs": codebook(T["dlp_organizace.csv"], "ZKR_ORG", "NAZEV"),
        "stavy": codebook(T["dlp_stavyreg.csv"], "REG", "NAZEV"),
        "platnost": T.get("dlp_platnost.csv") or [{}],
    }


def _resolve_ingredient(name_en: str, db_inn: dict[str, str], who: dict[str, str],
                        new_map: dict[str, list[str]]) -> tuple[str | None, str | None, str,
                                                                    tuple[str, str, str] | None]:
    """成分英文名 → (substance_id, variant_id, 层级, 待建新成分(key, inn, evidence))。

    优先级：库内 exact/salt/prefix/synonym → Q15 `NAME_MAP`（去限定词精确映射）→
    `NON_SUBSTANCE`（摘掉，不建成分）→ 本次待建（new_map）→ WHO INN 出处 →
    CZ 英文成分名（去盐后）→ miss（判不了，不写库）。
    """
    sid, tier = map_inn(name_en, db_inn)
    if sid:
        return sid, None, tier, None
    # Q15 ①：Q6 窄映射表（精确名字；只去限定词，不做剂量 / 等效判断）
    mapped = NAME_MAP.get((name_en or "").strip())
    if mapped:
        return mapped[0], None, "name-map", None
    # Q15 ②：non-substance 名字不建成分、也不挡同产品其它成分（由 build_plan 摘掉并计数）
    if (name_en or "").strip() in NON_SUBSTANCE:
        return None, None, "non-substance", None
    key = re.sub(r"\s*\([^)]*\)", "", norm_inn(name_en)).strip()
    base = strip_salt(key) or key
    for cand in (key, base):
        if cand and cand in new_map:
            return new_map[cand][0], new_map[cand][1], "new-substance", None
    for cand in (key, base):
        if cand and cand in who:
            return None, None, "who-inn-pending", (base, who[cand], "who-inn")
    inn = new_substance_name(name_en)
    if inn:
        return None, None, "cz-name-pending", (base, inn, "cz-regulator-name")
    return None, None, "miss", None


def build_plan(db: sqlite3.Connection, who: dict[str, str],
               new_map: dict[str, list[str]] | None = None) -> dict:
    """快照 → 待写产品（含名称/组件）+ 待建新成分清单。**只读库**（不写）。"""
    data = _load_write_inputs()
    resolve = _variant_resolver(db)
    db_inn = db_substances(db)
    new_map = new_map or {}

    active_by: dict[str, list[dict]] = {}
    for r in data["slozeni"]:
        if (r.get("S") or "").strip() != "L":
            continue
        active_by.setdefault((r.get("KOD_SUKL") or "").strip(), []).append(r)
    for rows in active_by.values():
        rows.sort(key=lambda r: int(r.get("SQ") or 0) if (r.get("SQ") or "").isdigit() else 0)

    stats: Counter = Counter()
    products: list[dict] = []
    pending: dict[str, tuple[str, str]] = {}
    for r in data["products"]:
        stats["rows"] += 1
        reg = (r.get("REG") or "").strip()
        if reg in EXCLUDED_REG:
            stats["skip_excluded_fsmp_pzlu"] += 1
            continue
        status = STATUS_MAP.get(reg, "unknown")
        code = (r.get("KOD_SUKL") or "").strip()
        form_code = (r.get("FORMA") or "").strip()
        form_en = data["formy_en"].get(form_code, "")
        form_cz = data["formy_cz"].get(form_code, "")
        form_base = form_base_of(form_en) if form_en else ""
        route, route_how = route_of(data["cesty"].get((r.get("CESTA") or "").strip(), ""))
        stats[f"route:{route_how}"] += 1
        if route:
            stats["route_filled"] += 1
        names: list[tuple[str, str, int]] = []
        nazev = (r.get("NAZEV") or "").strip()
        nazev_reg = (r.get("NAZEV_REG") or "").strip()
        if nazev:
            names.append((nazev, "trade", 1))
        if nazev_reg and nazev_reg != nazev:
            names.append((nazev_reg, "trade", 0))
        elif not nazev_reg:
            stats["no_registered_name"] += 1

        # ---- 成分：全部映射成功才写（复方缺一个整条不写） ----
        comps: list[dict] = []
        raw_comps = active_by.get(code) or []
        all_ok = bool(raw_comps)
        for cr in raw_comps:
            lk = data["latky"].get(cr["KOD_LATKY"])
            name_en = ""
            if lk:
                name_en = (lk.get("NAZEV_EN") or "").strip() or (lk.get("NAZEV_INN") or "").strip()
            if not name_en:
                stats["component_no_name"] += 1
                all_ok = False
                continue
            sid, vid, tier, pending_new = _resolve_ingredient(name_en, db_inn, who, new_map)
            if tier == "non-substance":
                # Q15 ②：摘掉 non-substance 名字，但不算「映射失败」，同产品其它成分仍可写
                stats["skip_non_substance_name"] += 1
                continue
            if pending_new:
                pending[pending_new[0]] = (pending_new[1], pending_new[2])
                stats[f"pending:{pending_new[2]}"] += 1
            if not sid:
                stats[f"unmapped:{tier}"] += 1
                if tier == "miss":
                    stats["new_substance_blocked"] += 1
                all_ok = False
                continue
            stats[f"map:{tier}"] += 1
            if not vid:
                vid = resolve(sid, name_en)
            if not vid:
                stats["component_no_variant"] += 1
                all_ok = False
                continue
            strength, kind = _component_strength(cr.get("AMNT"), cr.get("UN"))
            stats[f"strength:{kind}"] += 1
            comps.append({"variant_id": vid, "strength": strength, "token": name_en})
        if raw_comps and all_ok and comps:
            stats["products_with_components"] += 1
            stats["components"] += len(comps)
        elif raw_comps:
            if all_ok and not comps:
                stats["products_only_non_substance"] += 1
            stats["products_components_skipped"] += 1
            comps = []
        else:
            stats["products_without_ingredient"] += 1

        mah = data["orgs"].get((r.get("DRZ") or "").strip(), "") if (r.get("DRZ") or "").strip() else ""
        note_bits = [
            f"捷克 SÚKL DLP（KOD_SUKL={code}）",
            f"注册状态 REG={reg}（{data['stavy'].get(reg, '?')}）",
            f"SILA={r.get('SILA', '').strip()}" if (r.get("SILA") or "").strip() else "",
            f"FORMA={form_cz or form_code}" if (form_cz or form_code) else "",
            f"CESTA={data['cesty'].get((r.get('CESTA') or '').strip(), '')}",
            f"ATC={r.get('ATC_WHO', '').strip()}" if (r.get("ATC_WHO") or "").strip() else "",
            f"RC={r.get('RC', '').strip()}" if (r.get("RC") or "").strip() else "",
            f"TYP_LP={r.get('TYP_LP', '').strip()}" if (r.get("TYP_LP") or "").strip() else "",
            "注册库授权 ≠ 当前在售",
        ]
        products.append({
            "product_id": f"CZ-{code}"[:64],
            "country": "CZ",
            "dosage_form": form_en or form_cz or "unknown",
            "form_base": form_base or "other",
            "route": route,
            "release": release_of(form_en or form_cz),
            "pack": (r.get("BALENI") or "").strip() or None,
            "mah": mah or None,
            "approval_id": (r.get("RC") or "").strip() or code,
            "category": (r.get("TYP_LP") or "").strip() or None,
            "is_branded": 1,
            "status": status,
            "status_date": None,
            "source_id": SOURCE_ID,
            "source_url": DATASET_PAGE,
            "retrieved_at": RETRIEVED_AT,
            "note": " · ".join(b for b in note_bits if b)[:500],
            "names": names,
            "components": comps,
        })
        stats[f"status:{status}"] += 1
    stats["products"] = len(products)
    stats["pending_new_substances"] = len(pending)
    return {"products": products, "stats": dict(stats), "pending_new": pending,
            "snapshot": {"zip_bytes": ZIP_PATH.stat().st_size,
                         "zip_sha256": hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest(),
                         "platnost": data["platnost"][0] if data["platnost"] else {}}}


def write_plan(db: sqlite3.Connection, plan: dict) -> dict:
    """把 plan 写进正式表（调用方管事务）；返回按表统计的写入行数。"""
    written: Counter = Counter()
    for p in plan["products"]:
        written["product"] += common.write_product(db, p)
        for raw, name_type, is_primary in p["names"]:
            for key, value in common.write_name(
                    db, p["product_id"], raw, name_type, is_primary, SOURCE_ID,
                    normalize).items():
                written[key] += value
        for ord_, comp in enumerate(p["components"]):
            written["product_component"] += common.write_component(
                db, p["product_id"], ord_, comp["variant_id"], comp.get("strength"))
    return dict(written)


def _created_names(plan: dict, existing_keys: set[str],
                   existing_pairs: set[tuple[str, str]]) -> tuple[list[str], list[list[str]]]:
    keys: set[str] = set()
    pairs: set[tuple[str, str]] = set()
    for p in plan["products"]:
        for raw, _ntype, _primary in p["names"]:
            nm = normalize(raw)
            if not nm or not nm.norm:
                continue
            if nm.norm not in existing_keys:
                keys.add(nm.norm)
            if (nm.norm, raw) not in existing_pairs:
                pairs.add((nm.norm, raw))
    return sorted(keys), [list(x) for x in sorted(pairs)]


def cmd_apply(args: argparse.Namespace) -> int:
    """写 CZ 国别层（真实库需 --allow-real）：source + 新产品/名称/组件 + ingest_run。"""
    db_path = args.db if args.db.is_absolute() else (ROOT / args.db)
    common.guard_real(db_path, REAL_DB, "apply", args.allow_real)
    if not db_path.exists():
        raise SystemExit(f"库不存在：{db_path}（先复制一份副本演练）")
    manifest_path = args.manifest if args.manifest.is_absolute() else (ROOT / args.manifest)
    t0 = time.perf_counter()
    sha_before = common.sha256_file(db_path)
    who = load_who_inn()

    db = common.connect(db_path, write=False)
    try:
        common.require_country(db, "CZ")
        before = common.table_counts(db, "CZ", SOURCE_ID)
        existing_keys = {r[0] for r in db.execute("SELECT key_id FROM name_key")}
        existing_pairs = {(r[0], r[1]) for r in db.execute("SELECT key_id, raw FROM name_variant")}
        plan_dry = build_plan(db, who)
    finally:
        db.close()
    pending = plan_dry["pending_new"]

    db = common.connect(db_path, write=True)
    created_substances: list[str] = []
    new_map: dict[str, list[str]] = {}
    try:
        db.execute("BEGIN IMMEDIATE")
        source_existed, source_before = common.insert_source(db, SOURCE_ID, SOURCE_META)
        removed = db.execute("DELETE FROM product WHERE country=? AND source_id=?",
                             ("CZ", SOURCE_ID)).rowcount
        for key, (inn, evidence) in pending.items():
            sid, vid, created_sub, _created_var = common.ensure_substance(
                db, inn, SOURCE_ID, RETRIEVED_AT,
                confidence="high" if evidence == "who-inn" else "medium")
            new_map[key] = [sid, vid]
            if created_sub:
                created_substances.append(sid)
        plan = build_plan(db, who, new_map)
        written = write_plan(db, plan)
        common.write_ingest_run(db, f"{SOURCE_ID}-{RETRIEVED_AT}", SOURCE_ID, RETRIEVED_AT,
                                plan["stats"].get("rows", 0), len(plan["products"]),
                                {"country": "CZ", "layer": "country", "source_id": SOURCE_ID,
                                 "components": written.get("product_component", 0),
                                 "new_substances": len(created_substances),
                                 "note": "DLP 注册库；注册≠在售；SPC/PIL 不取"})
        db.commit()
        after = common.table_counts(db, "CZ", SOURCE_ID)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    created_keys, created_pairs = _created_names(plan, existing_keys, existing_pairs)
    manifest = {
        "tool": "etl/markets/cz.py",
        "db": str(db_path),
        "country": "CZ",
        "source_id": SOURCE_ID,
        "run_id": f"{SOURCE_ID}-{RETRIEVED_AT}",
        "created_at": common.now(),
        "data_as_of": DATA_AS_OF,
        "snapshot": plan["snapshot"],
        "db_sha256_before": sha_before,
        "db_sha256_after": common.sha256_file(db_path),
        "product_ids": [p["product_id"] for p in plan["products"]],
        "created_name_keys": created_keys,
        "created_name_variants": created_pairs,
        "created_substances": created_substances,
        "source_existed": source_existed,
        "source_before": source_before,
        "counts_before": before,
        "counts_after": after,
        "counts_planned": plan["stats"],
        "written": written,
        "removed_products_before_write": removed,
        "rollback_hint": (
            "python etl/markets/cz.py --rollback --allow-real --db <同一个库> --manifest <本文件>；"
            "或从备份恢复 data/drugs.db。校验：SELECT COUNT(*) FROM product WHERE country='CZ'"
            " AND source_id='sukl_dlp' 应为 0。"),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== CZ（SÚKL DLP）写入完成 ===")
    print(json.dumps({"written": written, "counts_before": before, "counts_after": after},
                     ensure_ascii=False, indent=1))
    print(f"  新成分 {len(created_substances):,}（WHO INN / CZ 英文成分名出处）· "
          f"旧 CZ 行删除 {removed}")
    print(f"  撤销清单 {manifest_path}")
    print(f"  db sha256 {sha_before[:16]}… → {manifest['db_sha256_after'][:16]}… · "
          f"耗时 {time.perf_counter() - t0:.1f}s")
    return 0


def cmd_rollback(args: argparse.Namespace) -> int:
    """按 manifest 只删本次写入的行，并核对是否回到写前计数。"""
    db_path = args.db if args.db.is_absolute() else (ROOT / args.db)
    common.guard_real(db_path, REAL_DB, "rollback", args.allow_real)
    manifest_path = args.manifest if args.manifest.is_absolute() else (ROOT / args.manifest)
    if not manifest_path.exists():
        raise SystemExit(f"找不到撤销清单：{manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    removed, after, diff = common.rollback(db_path, manifest, "CZ", SOURCE_ID)
    nonzero = {k: v for k, v in diff.items() if v}
    print("=== CZ（SÚKL DLP）回滚完成 ===")
    print(json.dumps({"removed": removed, "counts_after": after,
                      "diff_vs_counts_before": diff}, ensure_ascii=False, indent=1))
    if nonzero:
        print(f"  !! 与写前计数不一致：{nonzero}")
        return 1
    print("  逐表差异 0（已回到写前基线）")
    return 0


# ---------------------------------------------------------------------------
# 自检（离线，不读库）
# ---------------------------------------------------------------------------
def self_check() -> int:
    fails: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            fails.append(msg)

    # 1) 变音符号归一（本任务是硬要求：数据侧必须给出折叠规则）
    for raw, want in (("LÉČIVA", "LECIVA"), ("ŘEBŘÍČKOVÁ NAŤ", "REBRICKOVA NAT"),
                      ("ĎÁBEL", "DABEL"), ("ŤUKAT", "TUKAT"), ("ŮČET", "UCET"),
                      ("PŘÍPRAVEK", "PRIPRAVEK"), ("ŽLUŤOUČKÝ", "ZLUTOUCKY")):
        got = fold_cs(raw)
        check(got == want, f"fold_cs({raw!r}) = {got!r}，期望 {want!r}")
    # NFKD 本身就能折掉 ů/ď/ť（预组合字符有 canonical decomposition），CZ_FOLD 是显式兜底；
    # 这里断言「表里的 15 个字母确实覆盖了捷克语字母表」，改表时不会漏。
    cs_letters = "áčďéěíňóřšťúůýž"
    check(all(ch in CZ_FOLD for ch in cs_letters),
          "CZ_FOLD 没覆盖全部捷克语变音字母")
    check(not re.search(r"[^\x00-\x7f]", fold_cs(cs_letters.upper() + cs_letters)),
          "fold_cs 后仍含非 ASCII 字符")

    # 2) 规格解析
    cases = [
        ("500MG", [(500.0, "mg")]),
        ("0,3MG", [(0.3, "mg")]),
        ("300MCG", [(300.0, "mcg")]),
        ("450MG/50MG", [(450.0, "mg"), (50.0, "mg")]),
        ("1MG/ML", [(1.0, "mg")]),
        ("20MG/G+10MG/G", [(20.0, "mg"), (10.0, "mg")]),
    ]
    for sila, want in cases:
        got = [(p.get("value"), p.get("unit")) for p in split_strength(sila)]
        check(got == want, f"split_strength({sila!r}) = {got}，期望 {want}")
    check(split_strength("1MG/ML")[0]["per_volume_unit"] == "mL",
          "1MG/ML 应识别出「每 mL」")
    check(split_strength("5CH")[0]["kind"] == "not_numeric", "5CH 应判为 not_numeric")
    check(split_strength("") == [], "空串应返回 []")

    # 3) ATC 粒度
    check(classify_atc("N02BE01") == "substance", "N02BE01 应为 7 位")
    check(classify_atc("V06XX") == "group", "V06XX 应为组码")
    check(classify_atc("") == "none", "空应判 none")

    # 4) 剂型映射（复用 openFDA 词典）
    for en, want in (("Tablet", "tablet"), ("Solution for injection", "injection"),
                     ("Suppository", "suppository")):
        got = form_base_of(en)
        check(got == want, f"form_base_of({en!r}) = {got!r}，期望 {want!r}")

    # 5) 编码 / 表结构 / 行数（金值：快照 DLP20261027）
    check(ZIP_PATH.exists(), f"缺快照 {ZIP_PATH}（先 --fetch）")
    if ZIP_PATH.exists():
        with zipfile.ZipFile(ZIP_PATH) as zf:
            names = set(zf.namelist())
            check(PRODUCT_TABLE in names, "ZIP 里没有产品表")
            check(len(names) >= 25, f"ZIP 成员数异常：{len(names)}")
            raw = zf.read(PRODUCT_TABLE)
            try:
                text = raw.decode(CSV_ENCODING)
            except UnicodeDecodeError as exc:  # pragma: no cover
                fails.append(f"CP1250 解码失败：{exc}")
                text = ""
            check("LÉČIVÝ" in text or "PŘÍPRAVEK" in text or "Č" in text,
                  "CP1250 解码后没看到捷克语变音符号（编码可能变了）")
            rows = list(csv.DictReader(io.StringIO(text), delimiter=DELIM))
            check(len(rows[0]) == EXPECTED_COLS,
                  f"产品表列数 {len(rows[0])} != {EXPECTED_COLS}")
            check(len(rows) == 70032, f"产品行数 {len(rows)} != 70,032（快照换了就改金值）")
            check("NAZEV" in rows[0] and "SILA" in rows[0] and "ATC_WHO" in rows[0],
                  "产品表缺关键列")
            # 许可红线：只读事实表，说明书/文献表一律不读
            for bad in ("dlp_nazvydokumentu.csv", "dlp_splp.csv", "dlp_vpois.csv"):
                check(bad not in ALLOWED_TABLES, f"{bad} 不应在白名单里（第三方 IP 文档）")

    for f in fails:
        print(f"  !! {f}")
    print("自检通过" if not fails else f"自检失败 {len(fails)} 项")
    return 1 if fails else 0


def main() -> None:
    ap = argparse.ArgumentParser(description="捷克 SÚKL DLP：抓快照 / 干跑 / 自检 / 写库 / 回滚")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--fetch", action="store_true", help="抓快照（写 data/raw）")
    g.add_argument("--dry-run", action="store_true", help="读快照 → 解析 → 统计（默认）")
    g.add_argument("--self-check", action="store_true", help="离线断言")
    g.add_argument("--apply", action="store_true", help="写库（副本默认允许，真实库需 --allow-real）")
    g.add_argument("--rollback", action="store_true", help="按 manifest 回滚")
    ap.add_argument("--db", type=Path, default=None, help="库路径（默认 data/drugs.db）")
    ap.add_argument("--allow-real", action="store_true", help="允许写真实库 data/drugs.db")
    ap.add_argument("--manifest", type=Path, default=MANIFEST_DEFAULT, help="撤销清单路径")
    args = ap.parse_args()
    if args.fetch:
        raise SystemExit(fetch())
    if args.self_check:
        raise SystemExit(self_check())
    if args.rollback:
        raise SystemExit(cmd_rollback(args))
    db = Path(args.db) if args.db else ROOT / "data" / "drugs.db"
    if not db.exists():
        raise SystemExit(f"库不存在：{db}")
    if args.apply:
        raise SystemExit(cmd_apply(args))
    raise SystemExit(dry_run(db))


if __name__ == "__main__":
    main()
