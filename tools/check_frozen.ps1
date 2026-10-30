param([string]$Exe='dist/PyleMetrics/PyleMetrics.exe')
$ErrorActionPreference = 'Stop'
& .venv/Scripts/python.exe tools/check_frozen.py --exe $Exe
if ($LASTEXITCODE -ne 0) { throw 'Frozen diagnostics failed' }
