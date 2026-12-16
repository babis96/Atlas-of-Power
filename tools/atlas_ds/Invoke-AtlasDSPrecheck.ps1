param([Parameter(Mandatory)][string]$Workstation,[Parameter(Mandatory)][string]$ReceiptDirectory)
$ErrorActionPreference = 'Stop'
Write-Output 'ATLAS DS PRECHECK'
python -B "$PSScriptRoot/precheck.py" $Workstation $ReceiptDirectory
if($LASTEXITCODE){throw 'BLOCKED: inspect precheck.json'}
