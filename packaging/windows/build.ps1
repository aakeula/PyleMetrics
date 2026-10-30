param([string]$RunId = (Get-Date -Format 'yyyyMMdd-HHmmss'), [string]$Iscc = '')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
Set-Location -LiteralPath $root
if ($RunId -notmatch '^[A-Za-z0-9_-]+$') { throw 'Unsafe build identifier' }
$python = Join-Path $root '.venv/Scripts/python.exe'
$version = (& $python -c 'from pylemetrics import __version__; print(__version__)').Trim()
$destination = Join-Path $root "dist/$version/$RunId"
$work = Join-Path $root "build/$version/$RunId"
if ((Test-Path -LiteralPath $destination) -or (Test-Path -LiteralPath $work)) { throw 'Fresh build directories required' }
New-Item -ItemType Directory -Path $destination,$work | Out-Null
function CheckExit([string]$step) { if ($LASTEXITCODE -ne 0) { throw "$step failed ($LASTEXITCODE)" } }
& $python -m PyInstaller --clean --noconfirm --distpath "$destination/bundle" --workpath $work packaging/windows/pylemetrics.spec
CheckExit 'PyInstaller'
$bundle = Join-Path $destination 'bundle/PyleMetrics'
& $python tools/release_manifest.py prepare $bundle
CheckExit 'Notices/manifest'
& $python -c 'import sys; from pathlib import Path; sys.path.insert(0,"tools"); from verify_frozen_source import verify; verify(Path.cwd(),Path(sys.argv[1]))' "$bundle/PyleMetrics.exe"
CheckExit 'Source correspondence'
& $python tools/release_manifest.py seal $bundle
CheckExit 'Bundle sealing'
if (-not $Iscc) { $Iscc = (Get-Command ISCC.exe -ErrorAction Stop).Source }
& $Iscc "/DBundleDir=$bundle" "/DOutputDirPath=$destination" "/DAppVersion=$version" packaging/windows/installer.iss
CheckExit 'Installer'
Compress-Archive -LiteralPath $bundle -DestinationPath "$destination/PyleMetrics-$version-windows-x64.zip" -CompressionLevel Optimal
Get-ChildItem -LiteralPath $destination -File | Where-Object { $_.Extension -in '.exe','.zip' } | ForEach-Object {
    $hash = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    "$hash  $($_.Name)"
} | Set-Content -LiteralPath "$destination/SHA256SUMS.txt" -Encoding ascii
Write-Output "Deliverables: $destination"
