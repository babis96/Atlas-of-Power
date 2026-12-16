param([int]$Port=8765)
$ErrorActionPreference='Continue'
$logDir=Join-Path (Split-Path -Parent $PSScriptRoot) 'Atlas-logs'
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$log=Join-Path $logDir 'runtime-output.txt'
Set-Content -LiteralPath $log -Value ('Atlas runtime | '+(Get-Date -Format s)) -Encoding UTF8
try {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Start-Atlas.ps1') -NoInstall -Port $Port 2>&1 | ForEach-Object {
        $line=[string]$_; Write-Host $line; Add-Content -LiteralPath $log -Value $line -Encoding UTF8
    }
    $code=$LASTEXITCODE
    Add-Content -LiteralPath $log -Value "Server process exit: $code" -Encoding UTF8
} finally {
    try { Set-Clipboard -Value ((Get-Content -LiteralPath $log -Tail 200) -join [Environment]::NewLine); Write-Host 'Runtime output copied to clipboard.' } catch { Write-Host "Clipboard unavailable. Log: $log" }
}
