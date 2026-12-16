param([Parameter(Mandatory)][string]$WorkerHome)
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path $WorkerHome).Path
$exe = Join-Path $base 'portable523/AtlasWorker.exe'
$atlas = (Resolve-Path "$base/atlas-integration").Path
$cache = (Resolve-Path "$base/local523b/AtlasWorker/research-cache/nlg-2104346").Path
if (!(Test-Path "$base/local523b/AtlasWorker/source-budget.json")) {throw 'Missing Worker budget'}
$previous = $env:LOCALAPPDATA
$encoding = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $env:LOCALAPPDATA = "$base/local523b"
    foreach ($job in 'audit-atlas','replay-atlas','nlg-catalogue') {
        $raw = & $exe "--$job" $atlas
        if ($LASTEXITCODE) {throw "Failed $job"}
        $result = $raw | ConvertFrom-Json
        $dest = "$PSScriptRoot/qa/worker-$job.json"
        if (Test-Path $dest) {
            if ((Get-Content $dest -Raw).Trim() -cne $raw.Trim()) {
                $raw | Set-Content "$dest.pending" -Encoding utf8
                throw "Changed report saved for review at $dest.pending"
            }
        } else {
            $raw | Set-Content $dest -Encoding utf8
        }
    }
} finally {
    $env:LOCALAPPDATA = $previous
    [Console]::OutputEncoding = $encoding
}
python -B "$PSScriptRoot/atlas_worker_import.py" $cache
if ($LASTEXITCODE) {throw 'Import failed'}
