$ErrorActionPreference = 'Stop'
& .venv/Scripts/python.exe tools/check_frozen.py
if ($LASTEXITCODE -ne 0) { throw 'Frozen diagnostics failed' }
