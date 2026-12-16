param([switch]$NoInstall,[int]$Port=8765)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Refresh-Path {
    $machine=[Environment]::GetEnvironmentVariable('Path','Machine')
    $user=[Environment]::GetEnvironmentVariable('Path','User')
    $env:Path="$machine;$user;$env:Path"
}
function Find-Python {
    foreach($name in @('py','python')) {
        $cmd=Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
        if(!$cmd -or $cmd.Source -like '*\Microsoft\WindowsApps\python.exe'){continue}
        $prefix=@();if($name -eq 'py'){$prefix=@('-3')}
        & $cmd.Source @prefix -c "import sys,sqlite3; assert sys.version_info >= (3,10); sqlite3.connect(':memory:').execute('create virtual table t using fts5(x)')" 2>$null
        if($LASTEXITCODE -eq 0){return @{Exe=$cmd.Source;Args=$prefix}}
    }
    foreach($base in @("$env:LOCALAPPDATA\Programs\Python\Python312","$env:ProgramFiles\Python312")) {
        $exe=Join-Path $base 'python.exe';if(Test-Path $exe){return @{Exe=$exe;Args=@()}}
    }
    return $null
}
function Install-FreeRuntime($id) {
    if($NoInstall){return}
    if(!(Get-Command winget -ErrorAction SilentlyContinue)){Write-Warning "winget not available: install $id manually";return}
    Write-Host "Installing free runtime $id (no paid services)." -ForegroundColor Cyan
    & winget install --id $id --exact --source winget --accept-package-agreements --accept-source-agreements
    if($LASTEXITCODE -ne 0){Write-Warning "winget returned $LASTEXITCODE for $id"}
    Refresh-Path
}
$runtime=Find-Python
if(!$runtime){Install-FreeRuntime 'Python.Python.3.12';$runtime=Find-Python}
if(!$runtime){throw 'Python 3.10+ with SQLite FTS5 required. Install Python and run this script again.'}
$node=Get-Command node -ErrorAction SilentlyContinue | Select-Object -First 1
if(!$node){Install-FreeRuntime 'OpenJS.NodeJS.LTS';$node=Get-Command node -ErrorAction SilentlyContinue | Select-Object -First 1}
if($node){$env:ATLAS_NODE=$node.Source}elseif(Test-Path "$env:ProgramFiles\nodejs\node.exe"){$env:ATLAS_NODE="$env:ProgramFiles\nodejs\node.exe"}else{Write-Warning 'Node.js absent. Pilot and FRUS work; master imports wait.'}
$exe=$runtime.Exe;$pyArgs=@($runtime.Args)
Write-Host 'Running local offline QA...' -ForegroundColor Cyan
& $exe @pyArgs -m unittest discover -s tests -v
if($LASTEXITCODE -ne 0){throw 'Offline QA failed; no server started.'}
Write-Host 'Starting Atlas Workstation. Keep this PowerShell window open.' -ForegroundColor Green
& $exe @pyArgs atlas.py serve --port $Port
if($LASTEXITCODE -ne 0){throw "Atlas exited with code $LASTEXITCODE"}
