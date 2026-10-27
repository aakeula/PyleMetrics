# Prompt 1 completion audit

27 October 2026. Audited initial stage commit 23e6ab6 against the exact Prompt 1 and standing instruction. Result: core scope was present, but reusable countdown, keyboard verification, import-boundary enforcement and packaging-verification reliability needed completion. This audit supersedes earlier readiness claims where noted below. Prompt 2 has not been implemented.

| Prompt 1 requirement | Final evidence / disposition |
|---|---|
| Inspect actual environment and existing files | Windows 11 x64 build 22621, CPython 3.12.14; existing code, AGENTS and four planning documents reviewed; confirmed PyleMetrics origin retained |
| Source, project configuration, real lock, README, instructions | Present; lock now includes SHA256 hashes for every tested Windows x64 / Python 3.12 wheel, covering runtime and build/test dependencies |
| Compatible dependencies / actual Windows build | Existing documented official sources retained; no runtime versions changed; clean PyInstaller Windows build passed |
| Start screen and all eleven named routes | Present; all twelve screens render in source and frozen app; unavailable project/report/recording actions remain disabled |
| Intended live layout / synthetic separation | Read-only load (kN), pressure (bar), four gauges (mm), static countdown/elapsed display, due-time/timezone label, notes, unavailable capture actions, numeric table, chronological curve, quality/checklist and static timeline |
| Professional navy/teal, units, readable tables | Retained and visually inspected in new captures; synthetic values are not live observations |
| Reusable fields, status, countdown and report actions | Dedicated display-only CountdownDisplay added; no clock access or tick logic. Reusable quantity/gauge/status fields; report action group includes Generate, Preview, Save As, Open file and Show in folder, all unavailable |
| Keyboard focus / small-screen scrolling | Automated Space activation, arrow navigation, gauge Tab order and read-only edit rejection pass; top/bottom layouts inspected at 1440x900, 1280x720 and 900x600 |
| Qt / numerics / PDF / native XLSX chart / formula cache bundling | Final rebuilt executable passed independent export reopen verification and 39 fresh GUI captures; package resources load without source-tree working directory |
| One export path / Excel limitations | XlsxWriter + explicit Python-calculated cache, ReportLab PDF. Existing Excel 12.0 recalculation evidence remains applicable: sample formula 0.24 before/after rebuild, one native scatter chart. Only this sample formula/version is qualified; no universal viewer/Excel compatibility claim |
| Windows spawn-safe entry and resources | Main guards and freeze_support retained; installed console launcher now also calls freeze_support. Resource package explicitly bundled. Runtime dependency metadata/licence files and third-party notice now included |
| Architecture checks | Enforce allowed internal layer graph, external dependency restrictions, relative imports and from-package imports; negative tests demonstrate rejection, including imports of bootstrap |
| No live test / production interpretation | No timing engine, persisted project, live capture, production engineering calculation, acceptance or conformity decision added |
| Stage commit/push | Task-only diff reviewed, committed and pushed to confirmed origin on codex/prompt-1-bootstrap; final SHA reported in handover |

## Checks performed

- Fresh venv at `output/audit-venv` created and all locked wheels installed with `--no-index --find-links output/audit-wheels --require-hashes -r requirements.lock`. Editable project installation and `pip check` passed. Installed console launcher produced GUI captures; PDF/XLSX spike and independent reopen check passed.
- Fresh-environment pytest: **10 passed**. First attempt had 9 passes and one setup error because the default shared pytest temp directory belonged to another execution identity. Rerun with `-p no:cacheprovider --basetemp output/audit-pytest-fresh1` passed all 10. No product failure was masked.
- Source architecture command and compileall passed. Source and frozen screenshots reviewed; live controls visible at the supported 1280x720 minimum, lower table/curve/checklist/timeline reachable by scrolling. At 900x600 additional scrolling is expected.
- Clean Windows PyInstaller build passed. Fixed the prior stale-evidence risk: frozen checks use a unique directory each run, verify process exits and nonempty images, and run outside the source working directory. Current evidence: `output/frozen-audit-crr49jfs/` (39 screenshots plus exports).
- Runtime distribution metadata/licence files inspected under `dist/PyleMetrics/_internal/`. Unsigned development preview; public redistribution/licence qualification is not asserted.
- EXE SHA256: `E0FD6704362B3B3B1941E9680D12F572400B42AA94C74B567906D33C7EF5E624`. Entire one-folder bundle required.

## Remaining qualification limits

A fresh Python environment on this developer workstation is **not** a clean Windows machine test. Clean-machine offline deployment, installer/signing, upgrade/uninstall, Windows 100-200% DPI/high contrast, assistive-technology/full accessibility qualification and independent engineering review remain unperformed. Those are later qualification work, not missing Prompt 1 functionality. Capture number-pad workflows cannot be qualified before capture exists. No original client files or GeoPy.lePRO code were used.

## Launch and readiness

From repository root: `.venv/Scripts/python.exe -m pylemetrics`, or run `dist/PyleMetrics/PyleMetrics.exe` with its companion folder intact. Generated captures/exports/wheels/venv/builds remain ignored. See README for build/check commands. Prompt 1 is complete within its development-preview scope; Prompt 2 is ready and remains unstarted.
