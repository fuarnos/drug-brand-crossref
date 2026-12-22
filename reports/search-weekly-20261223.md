# 搜索词 / 零结果周报 — 2026-12-23

> GoatCounter API v0 · 区间 `2026-12-17T00:00:00Z` → `2026-12-24T00:00:00Z` · 生成于 2026-12-22T16:38:09+00:00

> 站点口径：`https://drugcrossref.com/` 根路径；历史 `/drug-brand-crossref` 前缀已归一。搜索词已去掉 `?lang` / `q_len` 参数并按词合并计数。

## 结论（先看这里）

- 搜索事件 **8** 次 / 不同查询 **8** 个；零结果 **1** 次 / **1** 个不同词；零结果率 **12.5%**。

## Top 搜索词

| # | 查询 | 次数 |
|---|---|---|
| 1 | `dapagliflozin` | 1 |
| 2 | `imatinib` | 1 |
| 3 | `phenergan poland` | 1 |
| 4 | `tadalafil` | 1 |
| 5 | `tyenol` | 1 |
| 6 | `tylenol` | 1 |
| 7 | `vc` | 1 |
| 8 | `维生素c` | 1 |

## 零结果 Top

| # | 零结果查询 | 次数 |
|---|---|---|
| 1 | `phenergan poland` | 1 |

## 零结果词聚类

| # | 代表词 | 合并词 | 次数 |
|---|---|---|---|
| 1 | `phenergan poland` | — | 1 |

## 语言（浏览器语言）

| 语言 | 次数 |
|---|---|
| eng | 137 |
| zho | 34 |
| (unknown) | 2 |
| deu | 2 |
| jpn | 1 |
| rus | 1 |
| vie | 1 |

## 国家

| 国家 | 次数 |
|---|---|
| US | 69 |
| BR | 17 |
| GB | 9 |
| BD | 6 |
| IN | 6 |
| MX | 5 |
| RU | 4 |
| AR | 3 |
| CL | 3 |
| CN | 3 |
| CO | 3 |
| FR | 3 |
| MA | 3 |
| PE | 3 |
| UA | 3 |
| VN | 3 |
| ZA | 3 |
| BO | 2 |
| CA | 2 |
| DE | 2 |
| ES | 2 |
| ET | 2 |
| GT | 2 |
| PK | 2 |
| SA | 2 |
| AL | 1 |
| AU | 1 |
| BT | 1 |
| BY | 1 |
| EC | 1 |
| ID | 1 |
| IL | 1 |
| JP | 1 |
| MZ | 1 |
| NG | 1 |
| PH | 1 |
| PT | 1 |
| TH | 1 |
| TZ | 1 |
| VE | 1 |
| ZW | 1 |

## 口径与局限

- 主域根路径与历史 /drug-brand-crossref 前缀（及旧域名绝对 URL）统一归一；search-* / search0-* 去掉 ?lang=…&q_len=… 后按搜索词合并计数。
- search-<term> 事件在有/无结果时都会发送；search0-<term> 仅零结果（v0.8.2 埋点）。
- 零结果率 = search0 次数 / search 次数（近似值；两者独立去重）。
- 语言维度为浏览器/系统语言（GoatCounter languages），不是站点 UI 语言；事件本身不带页面路径，无法把零结果词精确归到 /es//zh//zh-hant/ 页面。
- 国家维度沿用 GoatCounter locations（含事件、按访问者计）。
- 无 UA/IP/账号；只统计归一化查询文本，事件路径 ≤64 字符。
