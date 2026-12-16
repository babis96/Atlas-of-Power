param([int]$Port=8765)
$logDir=Join-Path (Split-Path -Parent $PSScriptRoot) 'Atlas-logs'
$parts=@('ATLAS DIAGNOSTICS | '+(Get-Date -Format s))
foreach($name in @('update-output.txt','runtime-output.txt')) {
    $path=Join-Path $logDir $name
    if(Test-Path -LiteralPath $path) { $parts+=('=== '+$name+' ==='); $parts+=@(Get-Content -LiteralPath $path -Tail 200) }
}
try { $parts+='=== LIVE STATS ==='; $parts+=(Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/stats" -TimeoutSec 3 | ConvertTo-Json -Depth 8) } catch { $parts+='Server stats not available.' }
$text=$parts -join [Environment]::NewLine
Set-Clipboard -Value $text
Write-Host 'Atlas diagnostics copied. Paste into ChatGPT with Ctrl+V.'
