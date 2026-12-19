# 2026-12-20 TOOL-1：`db/q.py` 只读连接交付报告

> 结论：`db/q.py` 仅改连接一行，临时查询改为 SQLite `mode=ro`。改后 `SELECT COUNT(*) AS n FROM product` 正常返回 **736189**、退出码 **0**；`CREATE TABLE _ro_probe(x)` 被拒（`sqlite3.OperationalError: attempt to write a readonly database`，退出码 **1**）；改前、改后、写探针被拒后的 `data/drugs.db` 大小与 SHA-256 完全一致。未 build / 发布 / commit / 写库，未改其他文件。

## 1. 改了什么

只改 [db/q.py](../db/q.py) 第 14 行；其他逻辑、依赖、参数均未动。

```diff
--- a/db/q.py
+++ b/db/q.py
@@ -11,7 +11,7 @@ DB = Path(__file__).resolve().parent.parent / "data" / "drugs.db"
 
 def main() -> None:
     sql = sys.argv[1] if len(sys.argv) > 1 else "SELECT 1"
-    db = sqlite3.connect(DB)
+    db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
     cur = db.execute(sql)
     cols = [d[0] for d in cur.description] if cur.description else []
     if cols:
```

`& .\tools\git\cmd\git.exe diff --numstat -- db/q.py` → `1	1	db/q.py`（仅此一行替换）。

| 文件 | 状态 |
|---|---|
| [db/q.py](../db/q.py) | 修改第 14 行 |
| [reports/2026-12-20-tool1-qpy-readonly.md](2026-12-20-tool1-qpy-readonly.md) | 新建本证据报告 |

## 2. 怎么验的

`$py = 'C:\Users\asus\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'`，以下命令均在仓库根目录执行。

### 2.1 查询正常

```powershell
& $py db/q.py 'SELECT COUNT(*) AS n FROM product'
```

改前（旧连接）输出、退出码：

```text
n
736189
exit=0
```

改后（只读 URI）输出、退出码：

```text
n
736189
exit=0
```

表头与行正常打印，行数口径与改前一致。

### 2.2 写语句被拒（在真实库上验证护栏）

只在改后执行这一次探针；改前是读写连接，**没有**用旧代码运行任何写语句。

```powershell
& $py db/q.py 'CREATE TABLE _ro_probe(x)'
```

结果：退出码 **1**，标准错误末尾为：

```text
sqlite3.OperationalError: attempt to write a readonly database
```

### 2.3 库文件 SHA-256 / 大小 / 修改时间（跑写探针前后先记后跑）

```powershell
$f = Get-Item -LiteralPath 'data\drugs.db'
(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
$f.Length
$f.LastWriteTimeUtc.ToString('o')
```

| 时点 | 大小（字节） | SHA-256 | `LastWriteTimeUtc` |
|---|---:|---|---|
| 改前（编辑前基线） | 831275008 | `9340f086bcea3ec31f37a6cd1e9a807871ad167c4c30b5d3aded0ce27906f960` | `2026-12-16T19:27:55.7407994Z` |
| 改后、只读 `SELECT` 后、写探针前 | 831275008 | `9340f086bcea3ec31f37a6cd1e9a807871ad167c4c30b5d3aded0ce27906f960` | `2026-12-16T19:27:55.7407994Z` |
| 写探针被拒后 | 831275008 | `9340f086bcea3ec31f37a6cd1e9a807871ad167c4c30b5d3aded0ce27906f960` | `2026-12-16T19:27:55.7407994Z` |

- 三次 SHA-256、大小、修改时间完全相同，确认只读查询与写探针均未改动库文件；写探针被拒，未创建表。
- 写探针后 `Get-ChildItem -LiteralPath 'data' -Filter 'drugs.db*'` 仅有 `drugs.db 831275008`，无新增 `-wal` / `-shm` / `-journal` 残留。

### 2.4 改动范围

`& .\tools\git\cmd\git.exe diff -- db/q.py` 只含上述一行 `-` / 一行 `+`；`& .\tools\git\cmd\git.exe status --short -- db/q.py reports/2026-12-20-tool1-qpy-readonly.md data/drugs.db` 仅显示 `db/q.py` 修改与本报告新增；库文件不显示，未改由 §2.3 的 SHA-256 / 大小一致确认。

## 3. 还剩什么

- 已完成本工位实现与指定验收，剩 Lead 验收 / 按需提交。
- 未跑 `site/build.py`、`sync_r2.ps1`、`verify_live`、全量 CI 或其他测试套件，未 commit / push；本任务仅授权 `db/q.py` 一行与这份报告。
