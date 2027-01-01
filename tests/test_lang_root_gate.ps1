# 离线提取纯门禁函数，不执行发布脚本或写入工具。
$ErrorActionPreference = 'Stop'
$source = Get-Content deploy/sync_r2.ps1 -Raw -Encoding UTF8
$ast = [scriptblock]::Create($source).Ast
foreach ($name in 'Test-FallbackPython','Assert-LangRootReady','Assert-LangRootResult') {
    $fn = $ast.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name}, $true)
    if (!$fn) { throw "missing $name" }
    . ([scriptblock]::Create($fn.Extent.Text))
}
function Expect-Error([scriptblock]$Action, [string]$Message) {
    try { & $Action } catch {
        if ($_.Exception.Message -like "*$Message*") { return }
        throw
    }
    throw "expected $Message"
}
Expect-Error { Assert-LangRootReady $null . @('fr') } 'botocore'
Expect-Error { Assert-LangRootReady 'python' . @('missing-language') } 'missing-language'
& {
    function Test-Path($LiteralPath, $PathType) { return $true }
    Assert-LangRootReady 'python' . @('fr','ko','ja','cs','lv','nb','ms')
}
Assert-LangRootResult 0
foreach ($code in 1,2,9009) { Expect-Error { Assert-LangRootResult $code } "exit $code " }
$gate = $source.IndexOf('Assert-LangRootReady $fallbackPy')
if ($gate -lt 0 -or $gate -gt $source.IndexOf('$conf = Join-Path')) { throw 'preflight order' }
if ($source -notmatch "fix_fr_root.py'\)[^\r\n]+\s+Assert-LangRootResult \u0024LASTEXITCODE") { throw 'missing result gate' }
'OK'
