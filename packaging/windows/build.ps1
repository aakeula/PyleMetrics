$ErrorActionPreference = "Stop"
& .venv/Scripts/python.exe -m PyInstaller --clean --noconfirm packaging/windows/pylemetrics.spec
if ($LASTEXITCODE -ne 0) { throw "Packaging failed" }
