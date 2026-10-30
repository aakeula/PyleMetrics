# Clean Windows qualification — outstanding gate

Use a fresh supported Windows11 x64 machine/VM with 8 GB+ RAM, SSD,1280×720+, normal user, no Python/Qt/Excel/developer tools and no previous PyleMetrics. Record Windows build, CPU/RAM/storage, display scaling, artifact SHA256 and the exact `BUILD-MANIFEST.json` commit. A developer-machine install is not this qualification. The current environment has Python, development packages and Excel; no clean offline VM is claimed.

1. On a connected preparation machine, build the exact commit with the locked Windows Python3.12 environment. Install compiler Inno Setup6.7.4 from its official signed distribution. In PowerShell at the repository root run:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\packaging\windows\build.ps1 -RunId clean-qualification -Iscc 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
```

Use a new RunId each time. Build refuses existing destination/work directories. Keep all deliverables, manifests and SHA256SUMS. Verify the original compiler publisher/signature and checksum. Qt/PDF redistribution rights and signing are separate unresolved distribution gates; do not publish automatically.

2. Transfer the installer/ZIP/checksum file to the clean target using approved removable media. Verify with `Get-FileHash -Algorithm SHA256`. Disconnect network before installation; record that it remained disconnected. Install per user, launch from Start, confirm no developer runtime is required and the correct0.10.0 PE/bundle version. No installer download step is permitted offline.
3. Create a labelled synthetic project under Documents, configure four baselined gauges and explicit pressure calibration. Save, close, Recent/Open, correct a record with reason and verify version history. Add a synthetic attachment. Verify another writer is refused. Record failures without overwriting prior evidence.
4. Create/review a short custom plan and confirm maximum holds. Capture zero/target observations, await a visible overdue countdown, verify local sound audibility and keyboard/number-pad entry. Pause reminders and prove elapsed time continues. Record physical actions manually. Navigate with the active banner, restart, acknowledge clock uncertainty and verify saved anchors/readings. Separately exercise sleep/resume and wall-clock change under an approved test plan, never during real testing.
5. Generate Preview/Save As/Open/Show folder for field/complete PDF/XLSX without Excel. Check chart direction, units, dates, warnings, formulas/cached values and the shared issue/cutoff. Cancel Save As, decline overwrite and test a denied destination. Record reader/version and inspect print layout. Excel recalculation, if later tested on another machine with Excel, is a separate result.
6. Backup, restore to a fresh folder, reopen and compare readings, amendments, evidence hashes and issued artifacts. Refuse corrupted/path-traversal/newer-schema input. Do not alter the sole original. Optional bundled diagnostics (each destination must be NEW) provide repeatable synthetic evidence:

```powershell
$app = "$env:LOCALAPPDATA\Programs\PyleMetrics Preview\PyleMetrics.exe"
& $app --operator-smoke "$env:USERPROFILE\Documents\PM-operator-new"
& $app --qualification-smoke "$env:USERPROFILE\Documents\PM-profiles-new"
& $app --alarm-smoke "$env:USERPROFILE\Documents\PM-awake-new"
```

GUI executables may return control immediately from PowerShell; use `Start-Process -Wait -PassThru` with quoted argument paths to record exit codes. Confirm new `result.json` files, not stale evidence. Full-duration profiles use FakeClock and do not establish physical multi-hour attendance.

7. For genuine upgrade qualification, use the separately built0.9.0 source commit07e683e61a7c97454f75baf9af20a495e8d207e7 to create a baseline portable installation/project first (there was no Stage9 installer). Close it; install0.10.0 into the chosen program location. Verify migration backup where applicable and unchanged saved/issued evidence. Reinstall0.10.0 to exercise installer replacement too; same-version reinstall alone is not cross-version upgrade. Never downgrade the only migrated copy.
8. With PyleMetrics open, start upgrade/uninstall and confirm refusal; cancel without closing the attended session. Then close safely. Uninstall via Windows Installed apps. Confirm program files/shortcut removed and project/external backup hashes unchanged; reinstall and reopen the retained project. Confirm there is no automatic updater/network access during capture. Do not infer this from the installer recipe alone.

Record each step PASS/FAIL/UNPERFORMED with exact commit/artifact hash, times, observed screens, operator and failure details. Preserve permitted synthetic evidence only. Clean-machine acceptance, pilot scope and independent engineering review require separate named sign-off; CI and FakeClock cannot supply it.
