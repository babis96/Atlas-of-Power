param([Parameter(Mandatory=$true)][string]$Target,[int]$Port=8765)
$ErrorActionPreference='Stop'
$runtime=$null
foreach($name in @('py','python')) {
    $cmd=Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
    if(!$cmd -or $cmd.Source -like '*\Microsoft\WindowsApps\python.exe'){continue}
    $prefix=@();if($name -eq 'py'){$prefix=@('-3')}
    & $cmd.Source @prefix -c "import sys; assert sys.version_info >= (3,10)" 2>$null
    if($LASTEXITCODE -eq 0){$runtime=@{Exe=$cmd.Source;Args=$prefix};break}
}
if(!$runtime){foreach($base in @("$env:LOCALAPPDATA\Programs\Python\Python312","$env:ProgramFiles\Python312")){ $exe=Join-Path $base 'python.exe';if(Test-Path $exe){$runtime=@{Exe=$exe;Args=@()};break}}}
if(!$runtime){throw 'Existing Python runtime not found. No changes made.'}
$exe=$runtime.Exe;$pyArgs=@($runtime.Args)
& $exe @pyArgs (Join-Path $PSScriptRoot 'apply_update.py') --target $Target --port $Port
if($LASTEXITCODE -ne 0){throw 'Update failed. Server not restarted.'}
& (Join-Path $Target 'Start-Atlas.ps1') -NoInstall -Port $Port
