# 2026-12-23 ANTI-1A：detail-other 分片 + manifest 交付报告

## 结论先行

- `data/idx/detail-other.json`（32,397,317 B / 116,140 key / 121,982 行）已拆成 **22 个连续区间分片** `data/idx/detail-other-00.json` … `detail-other-21.json`，并生成 `data/idx/detail-manifest.json`（v1，5,743 B）。
- **单片最大 1,499,993 B**（`detail-other-17.json`，4,883 key），严格 ≤ 1,500,000 B；其余分片 916,505–1,499,993 B。最坏一次点击 = manifest 5,743 B + 1 片 1,499,993 B = **1,505,736 B 原始字节**（< 2 MB）；gzip 最坏 1,404 + 240,543 = 241,947 B。
- **覆盖与等价全量通过**：22 片合并后 116,140 个 key（去重 116,140、无漏无重）、121,982 行，与生成前备份逐 key 比较 `merged == orig["k"]`；`v/t/r/s/p` 共享表逐片与原件一致；key 拼接顺序 == `sorted(orig["k"])`。
- **非 other 桶 50/50 字节与 SHA-256 完全不变**；旧的 `detail-other.json` 已由生成脚本清理（只删本脚本命名空间，本次清理 1 个）。
- 自检：`other_shards_check.all_ok = true`（errors=[]）；DB 抽样对拍 `sample_check.all_ok = true`（含 other 样本 `#1 body`）；新增测试 10/10 PASS，既有明细字段测试 6/6 PASS，ETL 套件 105/105 OK。
- 未写库、未跑 ingest、未改 `site/build.py` / `site/dist` / deploy / CHANGELOG、未 build、未发布、未 commit。

## 基线（改动前只读记录）

记录文件：`.tmp/anti1-detail/baseline.json`、`.tmp/anti1-detail/backup/detail-other.json`（均未入库；备份与原文件 SHA 一致）。

| 项 | 基线值 |
|---|---|
| `data/idx` 文件数 / 总字节 | 51 个 / 108,612,534 B |
| `detail-other.json` 字节 | 32,397,317 B |
| `detail-other.json` SHA-256 | `0032d91a43ddda3475b7e1b79c3869d9fb0a6bae25ff2f0c6ba0b0b304bb6d98` |
| `detail-other.json` gzip（level 9, mtime=0） | 4,667,432 B |
| `other` key / 行 | 116,140 / 121,982 |
| `other` 首 / 尾 key | `#1 body` / `ワーファリン颗粒0 2%` |
| 共享表规模 | `t` 4、`r` 7、`s` 23、`p` 23 |
| 非 other 分片 | 50 个，逐文件 SHA-256 已记录，生成后 50/50 相同 |

## 改动（写作用域内）

1. **`etl/build_detail_buckets.py`**
   - 新增 `OTHER_BUCKET`、`OTHER_SHARD_MAX_BYTES = 1_500_000`、`MANIFEST_FILENAME`、`_SCRIPT_OUTPUT_RE`。
   - 新增 `split_other_bucket()`：按 key 的 Python 字符串序贪心切连续区间，直接按 UTF-8 JSON 片段字节精确计量/拼接；每片共享 `v/t/r/s/p`，`k` 为区间子集；单片超限会明确抛错，不会生成超限文件。输出与既有 `json.dumps(..., ensure_ascii=False, separators=(",", ":"))` 逐字节同构（有单测锁定）。
   - `encode_buckets()`：非 other 桶仍为 `detail-<bucket>.json`；other 输出 `detail-other-NN.json`（宽度至少 2 位），返回 `other_shards` 元数据及每片统计；共享表与 URL 前缀压缩沿用桶级结果（`p` 与原件一致）。
   - 新增 `manifest_ref()` / `build_manifest()`：manifest 为 `{"v":1,"buckets":{"other":[{"f","first","last","n","bytes"}]}}`；默认 `f` 为相对仓库根的 `data/idx/detail-other-NN.json`（隔离 `--out-dir` 在仓库内时写实际相对路径）。
   - 新增 `verify_other_shards()`：写入前自检字节上限、共享表、逐片 key 升序、first/last、区间连续、全量覆盖无漏无重、逐 key 明细等价、行数；结果写入 `.tmp/a1-detail/other_shards_check.json` 与 `stats.json`，失败时进程返回 1。
   - `sample_check()`：支持分片定位，3 个抽样桶中必含 `other`（本次 3 个样本：`other` / `digit` / `a`）。
   - 新增 `write_outputs()`：写文件 + manifest 后，按 `_SCRIPT_OUTPUT_RE` 仅清理 `detail-{a..z,digit,cjk-x,other,other-NN}.json` 中过期的本脚本产物；不碰 `detail-manifest.json`（覆盖写）和其它文件。
   - CLI 保持原参数不变，另增 `--out-dir`（默认 `data/idx`）与 `--shard-bytes`（默认 1,500,000）；`--stats-only` 仍不写输出目录。`ROW_FIELDS` 未变。
   - 统计字段向后兼容：保留 `chosen` / `buckets_written`（=51 逻辑桶）/ `bucket_sizes` / `sample_check` 等；新增 `files_written=72`、`chosen.files`、`chosen.other_shards`、`other_shards` 汇总、`other_shards_check`、`manifest`。
2. **新增 `tests/test_detail_other_shards.py`**（10 测试）
   - 纯函数：字节上限/排序/连续区间/无漏无重/共享表/明细等价、单 key 超限报错、空桶、单片字节与既有编码一致、manifest 字段与路径、清理白名单；并验证自检能发现被篡改的明细。
   - 生成物：manifest 结构、各片实际字节/`n`/`first`/`last`、≤1,500,000 B、旧 `detail-other.json` 不存在、跨片 key 全局升序不重复、共享表一致。
   - 本地附加上下文测试：有备份时逐 key 与原产物对比；有基线时核对 50 个非 other 分片字节与 SHA-256 未变（CI 无 `.tmp` 时自动 skip）。
3. **重生成产物**：`data/idx/detail-other-00.json` … `detail-other-21.json`、`data/idx/detail-manifest.json`；删除旧 `data/idx/detail-other.json`；其余 50 个分片未重写内容（SHA 与基线一致）。

## 分片实测

| 文件 | key 数 | 原始字节 | gzip（level 9, mtime=0） |
|---|---:|---:|---:|
| detail-other-00.json | 5,803 | 1,499,841 | 205,269 |
| detail-other-01.json | 5,539 | 1,499,897 | 215,826 |
| detail-other-02.json | 6,032 | 1,499,957 | 198,920 |
| detail-other-03.json | 4,999 | 1,499,852 | 204,917 |
| detail-other-04.json | 4,805 | 1,499,820 | 201,597 |
| detail-other-05.json | 5,006 | 1,499,992 | 225,787 |
| detail-other-06.json | 5,288 | 1,499,734 | 224,900 |
| detail-other-07.json | 5,648 | 1,499,799 | 229,354 |
| detail-other-08.json | 5,267 | 1,499,898 | 222,438 |
| detail-other-09.json | 5,131 | 1,499,801 | 211,521 |
| detail-other-10.json | 4,965 | 1,499,706 | 215,576 |
| detail-other-11.json | 4,788 | 1,499,878 | 213,020 |
| detail-other-12.json | 5,233 | 1,499,778 | 218,715 |
| detail-other-13.json | 5,019 | 1,499,747 | 214,203 |
| detail-other-14.json | 5,535 | 1,499,783 | 219,775 |
| detail-other-15.json | 5,036 | 1,499,701 | 229,221 |
| detail-other-16.json | 4,974 | 1,499,871 | 202,679 |
| **detail-other-17.json（最大）** | 4,883 | **1,499,993** | 224,711 |
| detail-other-18.json | 5,065 | 1,499,761 | 217,327 |
| detail-other-19.json | 6,091 | 1,499,925 | 207,604 |
| detail-other-20.json | 6,540 | 1,499,954 | 240,543（gzip 最大） |
| detail-other-21.json（最小） | 4,493 | 916,505 | 151,100 |

体积对比：

| 项 | 改动前 | 改动后 | 变化 |
|---|---:|---:|---:|
| other 原始字节 | 32,397,317 | 32,413,193（22 片）+ 5,743（manifest）= 32,418,936 | +21,619（+0.067%） |
| other gzip | 4,667,432 | 4,695,003（22 片）+ 1,404（manifest） | +27,571（+0.59%，不含 manifest 时） |
| `data/idx` 总物理字节 | 108,612,534（51 文件） | 108,634,153（73 文件 = 50 桶 + 22 片 + manifest） | +21,619（+0.020%） |
| 全部详情文件 gzip（不含 manifest） | 20,984,884 | 21,012,455 | +27,571（+0.13%） |

`chosen` 仍为 `cap=8`（自动从 12 降级）且 `fits=false`：全局 raw/gzip 仍超过既有 70 MB / 14 MB 预算（改前 108,612,534 / 20,984,884，改后 108,628,410 / 21,012,455），属既有漂移，本次未改降级/预算逻辑，留 Lead 排后续治理。

## 覆盖 / 等价 / 自检证据

- **自检文件**（脚本返回 0）：`.tmp/a1-detail/other_shards_check.json`
  `all_ok=true, shards=22, keys=116140, unique_keys=116140, expected_keys=116140, rows=121982, expected_rows=121982, max_shard_bytes=1499993, total_bytes=32413193, errors=[]`。
- **DB 抽样对拍**（`.tmp/a1-detail/sample_check.json`）：`all_ok=true`，3 个样本 `other` / `digit` / `a` 全过；other 样本 key `#1 body` → `AU-ARTG-340313`（AU，status `unknown`，release `none`，source_id `artg_export`，URL 重建与 DB 一致、全部字段匹配）。
- **全量文件复核**（本地脚本 `.tmp/anti1-detail/postcheck.py`，未入库）：逐片读取 22 个文件并断言——
  - 每片 `len(bytes) == manifest.bytes <= 1,500,000`、`len(k) == manifest.n`、`first/last == k` 首尾、片内 key 按 Python 字符串序；
  - 拼接 key 列表 == `sorted(orig["k"])`、`merged == orig["k"]`（无漏无重、逐明细行等价）；
  - 每片 `v/t/r/s/p` == 原 `detail-other.json` 的共享表；
  - 旧 `data/idx/detail-other.json` 不存在；非 other 50/50 SHA-256 与字节不变。
- manifest：`data/idx/detail-manifest.json`，5,743 B，SHA-256 `07bd936e06f38bc1545afd2b8dd326603435ba06848ace4fcfa805af06de17fe`；首条 `f=data/idx/detail-other-00.json, first="#1 body", n=5803, bytes=1499841`，末条 `f=data/idx/detail-other-21.json, last="ワーファリン颗粒0 2%", n=4493, bytes=916505`。
- 契约逐项：manifest 顶层只有 `v` / `buckets`，桶只含 `other`；每条只有 `f/first/last/n/bytes`；`f` 为 `data/idx/detail-other-NN.json`；`detail-manifest.json` 不会命中旧客户端的 `detail-<bucket>.json` 请求（旧客户端只请求 `detail-other.json`，该文件已按约定移除，需 ANTI-1B 同版切到 manifest）。

## 自检 / 测试命令与结果

```powershell
$env:PYTHONUTF8='1'; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new()
$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

& $py -m py_compile etl/build_detail_buckets.py tests/test_detail_other_shards.py   # OK
& $py etl/build_detail_buckets.py
# cap=8: keys=366,047 rows=570,527 buckets=51 files=72 other_shards=22 raw=108.6MB gz=21.0MB fits=False
# 写文件：72 个详情文件 + detail-manifest.json → data\idx；清理过期旧产物 1 个
# max_shard=1,499,993B sample_ok=True shards_ok=True；exit 0
& $py -m unittest tests.test_detail_other_shards -v     # Ran 10 tests — OK
& $py -m unittest tests.test_detail_row_fields -v       # Ran 6 tests — OK
& $py -m unittest discover -s etl -t etl                # Ran 105 tests — OK（既有 ResourceWarning 不影响）
& $py .tmp/anti1-detail/postcheck.py                    # 全量等价/体积复核通过（本地）
```

- 生成脚本只读 `data/drugs.db`（`mode=ro`），未写库、未跑 ingest；`site/build.py` 仅在加载桶函数时被 import（未执行构建）。
- `tests/test_detail_other_shards.py` 中备份/基线两项依赖 `.tmp`，CI 无文件时自动 skip；其余结构/纯函数测试与仓库内生成物一起可独立跑。

## 方案检索（AGENTS §12）

- 候选：`jsonreshape`（通用 JSON 拆分，按 parts/size；不保留本仓 `t/r/s/p` 共享表与紧凑行结构、manifest 契约不匹配）、`file-split-kit`（任意二进制定长分块 + 清单重组，会在 JSON 中间切断，客户端无法单片解析）、`geosplit`（只针对 GeoJSON FeatureCollection）、`splitter-mr` / LangChain `RecursiveJsonSplitter`（按字符数递归切树，不保证字节硬上限/逐字节同构，且引入额外依赖）。
- 结论：不引入第三方包，用标准库在现有 ETL 内做确定性区间切分（与 README「无 npm / 静态构建 / 零新增依赖」一致）。参考链接：<https://pypi.org/project/jsonreshape/>、<https://pypi.org/project/file-split-kit/>、<https://pypi.org/project/geosplit/0.4.3/>、<https://pypi.org/project/splitter-mr/1.4/>。

## 遗留 / 下游注意

1. **ANTI-1B 前端**需按 `detail-manifest.json` 对 `other` 做区间二分并懒加载分片；旧 `detail-other.json` 已移除，前端未切之前旧路径会 404（本任务契约要求，发布前必须与 frontend 同版合入）。
2. `site/build.py` 的 `glob("detail-*.json")` 会自动复制 manifest；发布时需确认 manifest 与 22 个分片一并上传且旧 `detail-other.json` 从 R2 删除/不再引用（由 release 执行）。
3. 全局 detail 预算 70 MB / 14 MB 在改前改后都超（当前 `cap=8`、`fits=false`，108.6 MB raw / 21.0 MB gzip）；不是本次分片引入，建议后续单独评估预算/降级策略，本次未改。
4. `.tmp/anti1-detail/`（baseline / backup / postcheck / stats / 自检 JSON）仅供本机复核，不入库；CI 依赖新单测与已生成分片本身。
