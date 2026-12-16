[中文](README.md) | English

# Cross-Border Drug Brand Name Locator

Given a name (or a line of text on a package), identify which drug it is and what strength it has, then show the corresponding products in other countries.

**Scope**: Publicly live · United States / United Kingdom / Spain / Mexico / China / South Korea (v1.2.0) / Australia / Canada / Taiwan / Singapore / Hong Kong SAR, China / France / Japan / **Czechia / Latvia (v0.13.0)** / **Malaysia (v0.18.0)** / **Norway (v1.1.0)** **+ EU regional layer (centralised EU authorisations)** · Macao pending launch/audit · We use only sources with a public licence (or clear official permission to republish); per-source licence notes are in [docs/许可清单.md](docs/许可清单.md).
**Current status**: **All 18 markets are loaded (17 countries + EU regional layer)**, with **736,189** products / **950,207** product names, generated as a static site. The United States, United Kingdom, China and Canada are complete; Spain, Mexico, Australia and Hong Kong each have their own gaps, stated on the pages. Taiwan has been live since v0.7.0 (17,179 TFDA products; strengths parsed from product names, with limited confidence); Hong Kong since v0.9.0 at the name/ingredient layer (14,056 registered products; no strength, dosage form or status); Japan since v0.12.0 (12,590 items from the NHI price list — a reimbursement list, not a register); **South Korea since v1.2.0 (97,968 products from HIRA's 약가마스터 reimbursement price list: 65,306 in the price list and 32,662 not; 50,198 (51.2%) have a resolvable strength; this is not the full register and has no registration number)**; **Czechia v0.13.0 (SÚKL DLP, 68,825 products) and Latvia v0.13.0 (ZVA, 18,865 registration numbers)** — both are registers, so "listed/authorised ≠ currently on sale"; **Malaysia v0.18.0 (NPRA/QUEST3+, 30,006 records: 28,378 approved + 1,628 cancelled, CC BY 4.0)**; **Norway v1.1.0 (DMP FEST 2.5.1: 9,010 brands / 10,877 packages, NLOD 2.0)** — a prescription-chain data service, not a full register, active entries only, no registration number.

![Search example](docs/img/search-tainuo.png)

## What it can do today

| Capability | Status |
|---|---|
| United States — 112,701 products loaded (openFDA NDC) | ✅ |
| United Kingdom — 61,335 products loaded (full dm+d, 167,958 AMP records → 61,332 after filtering out devices + 3 manual seeds) | ✅ |
| China — 145,051 products loaded (NHSA drug classification and code database, chemical drugs only; traditional Chinese medicines not included) | ✅ |
| South Korea — 97,968 products loaded (HIRA 약가마스터 reimbursement price list; KOGL Type 1, attribution required; a price list ≠ a register, no registration number) | ✅ |
| Spain — 25,395 products loaded (full CIMA / AEMPS + 102 restored combinations) | ✅ |
| Mexico — 10,878 registrations loaded (26 annual COFEPRIS PDFs + 3 renewal lists; 1,040 are pre-2001 registration numbers) | ✅ |
| Australia — 44,794 products loaded (PBS 5,452 + TGA CMI 4,730 + ARTG details 1,559 + ARTG enrichment 144 + TGA ARTG Medicines 2026-10-28 32,904 + 5 manually checked) | ✅ |
| Canada — 44,029 products loaded (full Health Canada DPD; one row = one DIN; homeopathic/veterinary/disinfectant products excluded) | ✅ |
| Taiwan — 17,179 products loaded (TFDA "All Drug Permit Data"; strengths parsed from product names because the official list has no structured strength column) | ✅ |
| Singapore — 5,511 products loaded (HSA "Listing of Registered Therapeutic Products"; SODL v1.0) | ✅ |
| Hong Kong SAR, China — 14,056 registered products (Drug Office, Department of Health; name/ingredient layer only, no strength/dosage form/status; registered ≠ on sale) | ✅ |
| France — 15,884 products loaded (BDPM / ANSM; Licence Ouverte / etalab-2.0, attribution required; data as of 2026-11-30) | ✅ |
| Japan — 12,590 items (MHLW "NHI price-listed items"; a reimbursement list, not a register) | ✅ |
| Czechia — 68,825 products (SÚKL "Drug Database DLP", 46 registration fields; open-data terms, attribution required; SPC/PIL not taken or republished) | ✅ |
| Latvia — 18,865 registration numbers (ZVA "HumanProducts"; 41,008 package-level records grouped by registration number; CC0 1.0, attribution customary) | ✅ |
| Malaysia — 30,006 records loaded (NPRA/QUEST3+: 28,378 approved + 1,628 cancelled; CC BY 4.0; administrative records ≠ currently on sale) | ✅ |
| Norway — 9,010 products (DMP "FEST 2.5.1", brand + package layers; NLOD 2.0 attribution; prescription-chain data service, active entries only, no registration number; discontinuation inferred from package-level flags) | ✅ |
| EU regional layer — 2,112 centrally authorised products (EC Union Register + EMA; no strength/dosage form/package; authorisation valid ≠ on sale in each country) | ✅ |
| Input normalisation for Chinese / full-width / Cyrillic / dose-bearing names | ✅ |
| Search enhancements: pinyin / initials, typo tolerance, short Chinese fragments, autocomplete, results grouped by ingredient | ✅ P50 match ~1 ms |
| First-search index sharding: only the shard for the first character is fetched | ✅ 68 MB → ~150 KB (gz) |
| Nickname / internet alias / former name search (两只青蛙 → metformin) | ✅ **396 `nickname` records** (pointing to ingredients) |
| Folk / category / Chinese-internet names (water pill, blood thinner, 必理痛, 减肥针…; no illicit or recreational drugs) | ✅ 1,017 `drug_term` / 1,413 `alias_all` |
| /warn "same name, different drug / not interchangeable" warning page | ✅ header entry + ingredient-page notice |
| Visit statistics (GoatCounter, cookieless, admin-only, counts not public) | ✅ privacy note on About |
| Confusable drug pairs (FDA tall-man, hydrALAZINE ↔ hydrOXYzine…) | ✅ 22 pairs |
| Candidate-set search + scoring + country / dose / dosage-form disambiguation | ✅ |
| Automatic same-name collision derivation (different ingredients → severe; release-mechanism differences → warning) | ✅ |
| Cross-language brand families (Tylenol ↔ 泰诺 ↔ 泰诺林) | ✅ 4 groups |
| BAN↔USAN synonyms (paracetamol ↔ acetaminophen, salbutamol ↔ albuterol, 34 groups) | ✅ |
| Ingredient identity cards (brand names across countries) | ✅ **16,371 ingredient pages** + brand/combination/manufacturer page layers (since v0.10.1) |
| Name-collision pages | ✅ **165,907 name pages** (since v0.10.1) |

## Running it

```powershell
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

& $py run_all.py          # 建库 → 美国入库 → 种子 → 品牌家族 → 建站
& $py serve.py 8000       # 预览 http://127.0.0.1:8000/
```

Run individual steps:

```powershell
& $py db/init_db.py                     # 建/升级库
& $py etl/ingest_openfda_ndc.py         # 美国入库（读 data/raw/openfda 缓存）
& $py etl/trud_fetch.py                 # 用 TRUD key 下载 dm+d（英国）
& $py etl/ingest_dmd.py                 # 英国入库（读 data/raw/dmd 缓存）
& $py etl/mx_discover.py --download alop   # 墨西哥：抓 COFEPRIS 26 个按年 PDF
& $py etl/extract_cofepris_alop.py     # 墨西哥：PDF → CSV
& $py etl/extract_cofepris_status.py   # 墨西哥：注销/撤销清单 → 状态
& $py etl/fetch_mx_catalogs.py         # 墨西哥：ISSSTE 采购目录 + PROFECO 价格（回填浓度用）
& $py etl/build_mx_inn_map.py          # 墨西哥：西语通用名 → 英文 INN
& $py etl/ingest_mx.py                 # 墨西哥入库
& $py etl/fetch_pbs.py                  # 澳洲：PBS 官方 API（3 次请求，20 秒/次限速）
& $py etl/ingest_pbs.py                 # 澳洲入库（读 data/raw/pbs/api 缓存）
& $py etl/fetch_ca_dpd.py               # 加拿大：Health Canada DPD Open API（9 个端点，一次全量）
& $py etl/ingest_ca_dpd.py              # 加拿大入库（读 data/raw/ca/dpd 缓存）
& $py etl/ingest_artg_index.py          # 澳洲 ARTG 名称层入库（artg_entry 表）
& $py etl/ingest_artg_enrich.py         # 用 ARTG 名字给已认识品牌补规格/剂型
& $py data/seed_manual.py               # 英/中人工种子
& $py data/seed_families.py             # 品牌家族
& $py data/seed_nicknames.py            # 俗称 / 网络别名 / 旧名
& $py etl/ingest_us_terms.py            # 民间/类别叫法（NIDA/DEA/MedlinePlus 快照）
& $py etl/ingest_community_terms.py     # 各国社区叫法（逐条 URL）
& $py etl/clean_drug_terms.py --apply   # 清除毒品/娱乐性用药黑话（只留合法药品俗名）
& $py etl/ingest_cn_slang.py --apply    # 中文互联网俗名（Tier B → drug_term，候选 CSV 在 data/）
& $py etl/ingest_fda_confusable.py     # FDA tall-man 易混淆药对
& $py etl/normalize_salts.py --apply --confirm-real-db   # 盐型规范化（D2 折算基础）
& $py data/seed_warnings.py --apply --confirm-real-db    # /warn 警示种子（41 条）
& $py etl/ingest_chembl_atc.py --apply --allow-real-db   # ChEMBL ATC 补空值（CC BY-SA）
& $py etl/ingest_mx_pervolume.py --apply --allow-real     # MX「每 mL/每瓶」浓度
& $py etl/fix_dmd_salts.py --apply --confirm-real-db     # 英国 dm+d 盐型恢复
& $py db/source_dates.py                # 覆盖表的「数据截止」：从各源自己的发布/生效/快照日期推
& $py site/build.py                     # 生成静态站到 site/dist
```

`site/build.py` writes only the columnar index `data/idx/core.json` by default (decoded in the browser by `decodeCore()`; the default path and `?legacy=1` share the same data). The old `data/index.json` is no longer written; during the transition you can temporarily re-enable dual writes with `$env:WRITE_LEGACY_INDEX='1'; & $py site/build.py`.

```powershell
& $py cli.py "泰诺"                      # 命令行查一条
& $py db/check_data.py                  # 数据体检
```

Put the TRUD key in `.env` as `TRUD_API_KEY=`; do not commit it.

Tests:

```powershell
& $py -m unittest discover -s etl -t etl   # 归一化 + 各入库（25 项）
& $py -m unittest discover -s lib -t lib   # 检索/碰撞（29 项）
& $py tests/trilingual/run_tests.py        # 三语检索一致性（354 条查询）
& $py -m unittest discover -s mobile -t .  # 手机指令队列
```

### CI matches the local gate

GitHub Actions (`.github/workflows/ci.yml`) runs `deploy/ci_checks.py` on push / PR to `main` — the **same entry point** used locally before release:

```powershell
& $py deploy/ci_checks.py            # 全量（含三语检索，约 10 分钟）
& $py deploy/ci_checks.py --fast     # 跳过三语检索（改代码时用）
```

CI has no `data/drugs.db` or `site/dist` (both are in `.gitignore`), so checks that depend on the database or build output (trilingual, `db/check_data.py`, dist integrity) are automatically SKIPped in CI; **the full suite must be run locally before release**.
Four known vocabulary gaps in the trilingual search (metformin/combo, and the dup_inn cases for ciclosporin/beclometasone/chlorphenamine) are registered as allowed failures in the script; any other failure, or a result below the baseline, turns the run red. Remove them from the allowlist once they are fixed.

## Layout

```
docs/    design notes, data model, source-licence conclusions, screenshots
db/      schema.sql (single source of truth) + init_db.py + check_data.py + q.py
etl/     normalize_name.py (normalisation) + ingest_openfda_ndc.py (US ingest)
         ingest_us_terms.py (NIDA/DEA/MedlinePlus snapshots) + clean_drug_terms.py (remove illicit-drug slang)
         fetch_cn_slang.py / extract_cn_slang.py / ingest_cn_slang.py (Chinese-internet slang)
         classify_entity_type.py / fetch_chembl_atc.py / ingest_chembl_atc.py (ATC backfill)
         normalize_salts.py / fix_dmd_salts.py (salt forms) + seed_warnings / verify_warnings (/warn)
         ingest_ca_dpd.py (Canada DPD ingest; fetched by fetch_ca_dpd.py) / tests for ingest_ca_dpd
lib/     search.py (search/scoring/collision/aliases) + tests
data/    seed_*.py + sources/ (small NIDA/DEA/FDA snapshots, committed) + drugs.db (rebuildable, not committed)
site/    build.py (static generation, including /confused.html) + dist/ (build output)
```

## Three design principles

1. **A brand name is not a primary key** — a query always returns a candidate set; uniqueness is defined by "country × dosage form × strength × active ingredient".
2. **Collisions are derived automatically** — the `collision` view grades by "number of distinct ingredients" and "release mechanism"; nothing is hand-labelled. Only the "brand family" table is manual, because no data source states that "泰诺 and Tylenol are the same brand".
3. **No medication advice** — we only map identities and warn that products are "not interchangeable"; we do not output dosing regimens after strength conversion.

## Nicknames are not product names

"两只青蛙" (two frogs) is not a product name. It is a Chinese-internet nickname for metformin — `胍` (guā, the "guanidine" in metformin) sounds like `呱` (guā, a frog's croak). Such names live in the `nickname` table and point to the **active ingredient**, not to a particular product:

| Nickname | Points to | Type | Source |
|---|---|---|---|
| 两只青蛙 | metformin | internet nickname | user-provided |
| 伟哥 | sildenafil | internet nickname | common Chinese-internet name |
| 心得安 | propranolol | former name | old Chinese drug name |
| 扑热息痛 | acetaminophen | former name | old Chinese name for paracetamol |

The design makes three choices:

1. **Not written into `product_name`**: otherwise `collision` would treat "两只青蛙" as a product name with thousands of packages, and would also generate a meaningless same-name page.
2. **Explain the hit before listing products**: the page labels it "internet nickname / former name", then lists the ingredient's brand names in each country; it never presents a nickname as a name printed on a package.
3. **Exact matching only**: a one-character difference in a nickname is often a different joke, and fuzzy matching would produce embarrassing errors; every entry has a manually written source.

To add one: edit `data/seed_nicknames.py`, then run `python data/seed_nicknames.py` and `python site/build.py`. There are currently **396 entries** (internet nicknames / former names / originator brand names / Spanish names / pre-merge Chinese salt-form names), pointing to 40+ ingredients.

## Folk terms / category words / Chinese-internet slang are not "another nickname table"

Some names cannot point to a single ingredient; forcing them into `nickname` would be a lie:

| Case | Examples | Why it cannot go into `nickname` |
|---|---|---|
| Category word | water pill = diuretic, blood thinner = anticoagulant, 睡前药 (sleeping pill) | not a single ingredient |
| Chinese-internet slang | 减肥针 / 瘦瘦针 (weight-loss injection) → GLP-1 class (semaglutide, tirzepatide) | one name may map to several ingredients |
| Regional brand name | 必理痛 (Hong Kong) / 普拿疼 (Taiwan) → acetaminophen | a product/brand alias, not an ingredient name |

So `drug_term` is a separate table: `substance_id` may be empty, and the `alias_all` view combines `nickname` + `drug_term` into the single search-layer entry point. A single source is marked `community`; two sources are marked `documented`.

**Illicit / recreational drugs are out of scope**: street slang from NIDA / DEA / FRANK / ADF / PNSD has been removed from the database (337 rows); `drug_term` keeps only folk/category names for legitimate medicines. Sources and licences are in [docs/许可清单.md](docs/许可清单.md).

When a term is not found, the page distinguishes three cases: a category word (no products listed), no marketed product in this database (the ingredient is explained), and an ambiguous name (several ingredients are listed for the user to check). These three messages are implemented in both `lib/search.py` and the client-side search in `site/build.py`, with the same wording.

## Data reality (which determines the order of difficulty)

| Market | Official bulk file | Includes brand names | Public re-use | Status |
|---|---|---|---|---|
| United States | openFDA NDC / RxNorm | Yes | Yes | ✅ 112,701 records loaded |
| United Kingdom | dm+d (OGL) | Yes | Yes (attribution required) | ✅ 61,335 records loaded |
| Spain | full CIMA / AEMPS | Yes | Yes (attribution required) | ✅ 25,395 records loaded |
| Mexico | annual COFEPRIS PDFs + renewal lists | Yes | No open licence stated (attribute if used) | ✅ 10,878 records loaded, **no strength column** |
| China | NHSA drug classification and code database | Has a column, mostly empty | No licence found | ✅ 145,051 chemical-drug records |
| Australia | PBS API v3 + TGA CMI directory + ARTG name layer + **TGA ARTG Medicines 2026-10-28** + manual seeds | Yes | PBS API may be republished (keep copyright notice); CMI/ARTG factual fields only, attribute TGA/ARTG | ✅ 44,794 = PBS 5,452 + CMI 4,730 + ARTG details 1,559 + enrichment 144 + ARTG Medicines 2026-10-28 32,904 + Gaviscon 5; **3,911 products without ingredients are shown at the name layer**; the ARTG export has no registration-status column, so status is always unconfirmed |
| Canada | DPD data extract (if the authorised download path is unavailable, the DPD Open API on the same host) | Yes | Non-commercial re-use, source acknowledgement required | ✅ 44,029 records loaded (Human, DPD 2026-12-15) |
| Taiwan | TFDA "All Drug Permit Data" (data.gov.tw #9122) | Yes | Open Government Data Licence (OGDL v1.0), attribution required | ✅ 17,179 records loaded (strengths parsed from product names, limited confidence; data as of 2026-12-16) |
| Singapore | HSA "Listing of Registered Therapeutic Products" (data.gov.sg) | Yes | Singapore Open Data Licence (SODL v1.0), attribution required | ✅ 5,511 records loaded (registered ≠ on sale; data as of 2026-08-07, updated every 6 months) |
| Hong Kong SAR, China | Drug Office, Department of Health, "Registered Pharmaceutical Products" list (data.gov.hk) | Yes | DATA.GOV.HK terms of use; source attribution only in the style of TGA/ARTG, no licensing wording | ✅ 14,056 records loaded (**name/ingredient layer only; no strength/dosage form/status**; registered ≠ on sale; data as of 2026-12-11) |

**TW (Taiwan)**: live since v0.7.0 — 17,179 TFDA products loaded, quick_check ok / FK 0; TW is enabled in `data/markets.json` and zh-Hant in `data/languages.json`; at v0.7.0 the site covered **14 countries + the EU regional layer (15 markets)** in five languages (including full-site zh-Hant and fr), and About carries the TFDA / OGDL v1.0 attribution (data as of 2026-12-16). TW strengths are parsed from product names, and ingredient pages state the limited confidence. **HK (Hong Kong SAR, China)** has been live since v0.9.0 at the name/ingredient layer (14,056 registered products; no strength/dosage form/status). **EU (regional layer)** has been live since v0.11.0 — EC Union Register (CC BY 4.0) + EMA, **2,112** centrally authorised products and 2,195 ingredient records (no strength/dosage form/package; authorisation valid ≠ on sale in each country). **JP (Japan)** since v0.12.0 — 12,590 items from the MHLW "NHI price-listed items" list (a reimbursement list, not a register). **CZ (Czechia) / LV (Latvia)** since v0.13.0 — SÚKL DLP **68,825** products (data as of 2026-12-15) / ZVA HumanProducts **18,865** registration numbers (data as of 2026-12-16); both are registers, and listed ≠ on sale. **MO (Macao)** starts with a link layer + an application letter (not loaded before approval). The database now holds **736,189** products (KR 97,968; AU 44,794; EU 2,112; FR 15,884, data as of 2026-11-30; TGA ARTG Medicines 2026-10-28 loaded).

The 61,335 UK records (dm+d 61,332 + 3 manual seeds) were filtered from 167,958 AMP records (61,332 kept, skip_device 106,626): the dm+d entry also contains **devices/consumables** (stoma bags, compression stockings, dressings, braces), and the single rule "does the name contain a dose" removed about 100,000 of them.

**UK salt-form recovery**: dm+d ingredient names carry salt forms (besilate / fumarate / trihydrate…), but the early ingest created only the base variant and dropped the salt. `etl/fix_dmd_salts.py` parses salt forms from `f_ingredient2`, preparing the ground for D2 base conversion. **After the v1.2.15 refresh it was re-run**, remapping **10,596 GB components** (0 new variants). **DB check on 2026-12-17**: of 65,914 GB dm+d components, **11,911 (18.1%)** sit on a variant with a non-empty `variant.salt`. The historical first-round figure (2026-10: 15,083 components / 25.0%, [reports/gb-salt-recovery.md](reports/gb-salt-recovery.md)) is no longer the current number; see [reports/2026-12-17-data3-write-window.md](reports/2026-12-17-data3-write-window.md) for the v1.2.15 handling.

**ATC coverage** (as queried on 2026-12-17; `site/dist/about.html` matches the DB): **41.4%** of all substances (6,878 / 16,606); counting drug entities only (`inn_drug` in `entity_type.csv` that exist in the current database), **69.2%** (5,853 / 8,459). Historical note: v0.13.3 added all 908 Czech substances introduced in v0.13.0 to `data/entity_type.csv` (519 with a type; 389 counted as "cannot decide, leave blank"; denominator then 8,447 → 8,458); v0.13.6 merged 3 groups of synonyms (acetic acid / micronised ethinylestradiol / dried ferrous sulfate; all-substance denominator then 13,648 → 13,645). With the new sources loaded the denominators are now 8,459 / 16,606. Non-INN entities such as crude drugs / homeopathics / materials are no longer chased for ATC gaps — `data/entity_type.csv` classifies entities, and ChEMBL (CC BY-SA) only fills blanks.

> 2026-10 review: the NHSA "drug classification and code database" has a separate brand-name column, but the public entry point only offers increments by "announcement batch" and cannot export the whole database; in a sample of 1,768 rows, 5.1% had a brand name. The CN layer is therefore designed around **generic name + manufacturer + strength + approval number**, with the brand name optional.

For China, product identity is **generic name + manufacturer + strength + approval number**: all 145,051 chemical-drug records are loaded, while traditional Chinese medicines (98,703 rows, 42 real brand names) are excluded by design. Only a minority of rows have a brand name, so Chinese products are mainly searched by generic name; the pages explicitly state the coverage boundary: **not found ≠ does not exist**.

### Canada: one official full set, but the download path is awkward

Canada has no second list that combines prescription and OTC products; Health Canada's **DPD (Drug Product Database)** is everything — one row = one **DIN** (Drug Identification Number):

| Field | Content |
|---|---|
| brand_name | Product name. Many older products put the dosage form/strength in the name (`APO-AMOXI CAP 500MG`); stripped before indexing |
| activeingredient | Ingredient + **strength**. Double-parenthesis form `ATORVASTATIN (ATORVASTATIN CALCIUM)`; the parentheses hold the salt |
| pharmaceutical_form | Dosage form; `status` gives Marketed / Approved / Dormant / Cancelled |
| therapeuticclass | ATC (4 characters); `schedule` gives prescription / non-prescription |

**Why not the official allfiles.zip**: it sits behind `www.canada.ca/content/dam/…`, and on this machine programmatic HEAD/GET both time out after 30 seconds (the browser UA behaves the same), tested in 2026-10. **Why not the DPD web query**: the results are served by a server-side DataTables instance that returns only the first page; the paging endpoint `getNextPage` requires a bound search session, and a direct request always returns 500. We therefore use the public **DPD Open API** on the **same host** (`/api/drug/<endpoint>/?lang=en&type=json`, 9 endpoints, full JSON, no key, fields identical to the data extract), cached under `data/raw/ca/dpd/`.

The ingest does four things:

1. **Ingredient names unified**: Canada uses old-style English names — `ACETYLSALICYLIC ACID` → aspirin, `ADRENALINE` → epinephrine, `GLYCERYL TRINITRATE` → nitroglycerin; the salt in parentheses is recorded as a variant. This puts Canada on the same ingredient card as the US/China/Australia (acetylsalicylic acid and aspirin are no longer split).
2. **Combination doses converted to "per N tablets / per N mL"**: DPD gives ranges (`1 g / 4 TAB`, `355 mg / 30 ML`), which are converted to per-tablet / per-mL; otherwise a "1 g per 4 tablets" formulation would display as 1 g/tablet.
3. **Three exclusions**: homeopathics (`SCHEDULE=HOMEOPATHIC`, where strength is a CH/DH/X dilution, not a dose); veterinary/radiopharmaceutical/disinfectant products (non-Human); and excipients registered in DPD as "active ingredients" (HYPROMELLOSE, BENZYL ALCOHOL… — without this, one corneal storage solution would attach 40,000 products to hypromellose).
4. **Name key kept separate from display name**: many DPD names are themselves product descriptions (`15 SPF FPS PREMIUM SUNSCREEN`); they are displayed as-is, while the key strips another layer of dosage-form words — otherwise words like "Sunscreen" would never be found.

| Item | Value |
|---|---|
| DPD product rows | 58,566 |
| Loaded (Human, non-homeopathic, ≤8 ingredients, excipients removed) | **44,029** (active 14,645 / discontinued 29,379 / withdrawn 5) |
| With strength | 43,958 / 44,029 ≈ 99.8% |
| Excluded | veterinary/radiopharmaceutical/disinfectant 7,341 · homeopathic 5,571 · multivitamins (ingredients >8) 1,169 · no ingredient 371 |
| Names (index keys) with CA | 30,364; names that occur only in Canada 28,177 |

**Known gaps**: DPD has no package quantity or price; many OTC consumer packs (older Tylenol / Advil / Motrin packs) were approved before computerisation, only some DINs are in DPD, and some OTC products on the shelf may not be found.

### Mexico: has registration numbers, no strengths

COFEPRIS publishes 26 annual PDFs of *Registros Sanitarios de Medicamentos Alopáticos Expedidos* (2001–2026); the columns are: registration number · holder · brand name · generic name · Article 226 classification · dosage form · expiry date. **There is no strength column** — the biggest difference between Mexico and the other markets.

Two walls were bypassed: gob.mx's HTML has JavaScript anti-scraping (it blocks pages but not `cms/uploads/attachment/file/...`), so we use r.jina.ai to get links and then download directly; datos.gob.mx's repodatos returns 403 on direct access (Akamai), so we use the CKAN `datastore_search` endpoint to get the same data.

Strengths can only be back-filled, and only when the value is unique: 2,837 come from the ISSSTE procurement catalogue (unique strength for generic name + dosage form), 215 are solid dosage forms relaxed to "generic name only" uniqueness, 72 come from the PROFECO retail price survey, plus CC-BY procurement catalogues and "per mL / per bottle" parsing (`reports/mx-strength-audit.md`, `reports/mx-pervolume.md`). Total **3,832 / 10,878 ≈ 35.2%** (125 records have a per_volume field). The remaining ~65% have a blank strength on the page — **a blank is a data fact, not a bug**.

Tried and not useful: pulling all 150,876 PROFECO rows still leaves only 378 distinct brand names after deduplication (the price survey repeats too much); CBCISS / CNIS exist only in DOF and a web application, with no bulk file. So brand-level strength coverage is essentially at its ceiling.

Mapping Spanish generic names to English INNs is the key to this layer: of 3,154 Spanish names (including older drugs from the renewal lists), 1,513 are mapped (manual 377 · exact 637 · rule-based 256 · fuzzy 219 · word-formation 14 · whitespace-stripped 10); the rest become substances that "occur only in Mexico" (IDs prefixed `mx-es-` so that the next mapping round does not match itself).

### Australia: only PBS, no bulk ARTG

Australia's "master register" is the **TGA's ARTG** (Australian Register of Therapeutic Goods) — every legally marketed medicine/device is in it, and the entry name carries brand + strength + dosage form (e.g. `Atorvastatin Sandoz 40 mg tablet`). But it has **no bulk export**: there is no ARTG dataset on data.gov.au, the official site only has record-by-record query pages, and programmatic access gets a direct 403 (Akamai: *Your request has been blocked*; browser UA, Node and r.jina.ai all behave the same). The only way to get the full set is an FOI (freedom-of-information) request.

The bulk data that can be obtained stably and legally is **PBS** (the Pharmaceutical Benefits Scheme, which covers only government-subsidised prescription medicines):

| Channel | Data | Licence |
|---|---|---|
| PBS website (pbs.gov.au) | brand / ingredient / strength / manufacturer all present | ❌ the copyright page allows copying only for "personal reference" |
| **PBS official API v3** | updated on the 1st of each month, 13 months, JSON/CSV | ✅ `_meta` explicitly permits republication, with the copyright notice retained |

The API is public: no registration needed, the `subscription-key` is published in the official Postman collection's public variables, and the rate limit is **one request per 20 seconds** (shared by all users), so `etl/fetch_pbs.py` sends only 3 requests (schedules / items / organisations) and hard-codes the sleep. The three requests return 15,073 item × brand rows (schedule 4751, effective 2026-10-01); after deduplication by "brand + ingredient + strength + dosage form + package" there are **5,452 products**.

A few trade-offs:

- The same brand/strength often sits under several PBS codes (restricted vs unrestricted, public vs private hospital); deduplication keeps one row, otherwise the product count would be inflated roughly twofold.
- `program R1` (stoma/incontinence: dressings, bandages, tape, 631 rows) is not a medicine and is excluded by the same logic used to filter devices from dm+d.
- 159 rows have no dosage form (extemporaneous prescriptions) and are skipped; 179 rows have no parseable strength (nutrition formulas; Zolgensma's `20 trillion vector genomes/mL`), so the strength is left blank — a blank is a data fact.
- PBS does not include OTC products: **Panadol, Nurofen and Gaviscon cannot be found**, because they are not in the subsidy list — which does not mean they are unavailable in Australia. Covering that would require ARTG (FOI) or a commercial database (eMIMS / AMH / AusDI).
- Australia uses BAN names: 10 more groups were added on top of the 24 from dm+d (ethinyloestradiol, pethidine, glibenclamide, colestyramine, sodium cromoglycate…), otherwise the same ingredient would split from the US/UK.

### How status is derived

These 26 files list only registrations **approved in the given year**; anything approved before 2001 is not included. Three clues are combined before a status is written:

| Status | Criterion | Count |
|---|---|---|
| active | expiry date in the future | 1,772 |
| discontinued | expiry date has passed | 4,044 |
| withdrawn | appears in the revocados / cancelados lists | 699 |
| unknown | the 2001–2010 files have no expiry column at all | 4,363 |

Three additional prórrogas (2011 / 2012 / 2013 renewal lists) recover **1,040 pre-2001 registration numbers** (such as 3790, 0136M79), with brand, generic name, dosage form, holder and a new expiry date — the only remedy for "old drugs cannot be found". Mexico's coverage is therefore "new approvals since 2001 + older drugs that appear in the renewal lists", still not "everything currently registered".
