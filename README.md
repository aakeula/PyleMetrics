# PyleMetrics

Stage 10 development preview (0.10.0): a native offline Windows desktop workspace with managed projects, protocols, live capture, historical import, traceable curves, configured criteria/review and immutable PDF/XLSX reports. Versioned Windows bundle/installer recipes, full-duration synthetic workflows and a separate real awake-clock probe support qualification. Clean-machine, physical field and independent engineering gates remain outstanding. No universal acceptance limits or exact capacity model is supplied.

[Install/quick start](Docs/release/quick_start.md) · [Release notes/scope](Docs/release/release_notes.md) · [Timing/recovery](Docs/release/field_timing_recovery.md) · [Profiles/method validation](Docs/release/profile_method_register.md) · [Clean Windows reproduction](Docs/release/clean_windows_qualification.md) · [Stage 10 actual evidence](Docs/implementation/stages/prompt-10.md).

Stage 9: [Operator guide](Docs/user/stage9_operator_guide.md) · [Limitations](Docs/user/limitations.md) · [Acceptance matrix](Docs/implementation/acceptance_matrix.md) · [Verification record](Docs/implementation/stages/prompt-9.md).

Native operator diagnostic (NEW directory): `.venv/Scripts/python.exe -m pylemetrics --operator-smoke output/my-stage9-audit`. Reference workload qualification: `.venv/Scripts/python.exe tools/qualify_stage9.py output/my-stage9-reference`; this creates a large synthetic project and 1 GiB of evidence. Bulk fixture seeding is separate from measured individual saves. Interrupted seeding can resume with the same folder and `--resume`.

After seeding, run `tools/qualify_stage9_ui.py output/my-stage9-reference` with the venv Python for native first-visible/report timings. `tools/qualify_stage9_background.py output/my-stage9-reference` exercises actual full-workload backup/restore with concurrent captures. Run timing checks on an idle workstation; each writes ignored evidence and preserves earlier backup destinations. The final recorded reading page took 1.55 s, a 1,000-reading report 13.03 s; cold evidence verification and one backup-save outlier remain [documented limitations](Docs/user/limitations.md).

[Live capture quick start](Docs/user/stage4_quick_start.md) · [Protocol quick start](Docs/user/stage3_quick_start.md) · [Project format](Docs/architecture/project_format.md)

Stage 8: [Field/complete reporting workflow](Docs/user/stage8_reports.md), [verification record](Docs/implementation/stages/prompt-8.md). Diagnostic: `.venv/Scripts/python.exe -m pylemetrics --report-smoke output/my-new-stage8-check`. Native Excel check: `./tools/check_report_excel.ps1 -Workbook output/my-new-stage8-check/complete.xlsx -Output output/my-new-stage8-check`.

## Launch on this workstation

From PowerShell:

```powershell
cd C:\Users\My_PC\Documents\ChatGPT\PyleMetrics
.venv\Scripts\python.exe -m pylemetrics
```

Installed default launch: `& "$env:LOCALAPPDATA\Programs\PyleMetrics Preview\PyleMetrics.exe"`. After building, use the printed `dist\0.10.0\<RunId>\bundle\PyleMetrics\PyleMetrics.exe`. Keep the entire PyleMetrics folder together, including `_internal`; the executable alone is insufficient.

## Recreate the development environment

Install Windows x64 Python 3.12 (tested: 3.12.14), then:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.venv\Scripts\python.exe -m pylemetrics
```

The lock contains exact tested Windows runtime, build and test dependencies with wheel hashes for Windows x64 / Python 3.12. A fresh environment installation has been verified; these platform-specific wheel hashes are not a cross-platform lock. PySide6 Essentials supplies Qt Widgets without optional WebEngine/PDF/Addons modules. Do not mix overlapping Qt distributions in the environment. Python is not currently on this workstation's PATH; the existing venv uses the Codex bundled Python runtime.

## Verify and package

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m pylemetrics --smoke output/ui
.venv\Scripts\python.exe -m pylemetrics --spike output/spike
.\tools\check_excel.ps1
.\packaging\windows\build.ps1 -RunId my-new-build -Iscc 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
.venv\Scripts\python.exe tools/check_frozen.py --exe dist/0.10.0/my-new-build/bundle/PyleMetrics/PyleMetrics.exe
.venv\Scripts\python.exe -m pylemetrics --qualification-smoke output/my-new-profiles
.venv\Scripts\python.exe -m pylemetrics --alarm-smoke output/my-new-awake-check
```

`--smoke` checks all routes at three sizes and captures screenshots, including the scrolled live-screen content. Frozen verification uses a fresh `output/frozen-audit-*` directory for every run and prints its path, so stale outputs cannot pass a check. `--spike` proves NumPy, ReportLab and XlsxWriter with a fixed synthetic snapshot. It writes PDF and XLSX, an editable native scatter chart and an AVERAGE formula with explicit 0.240 cached value. Reopening with openpyxl validates formula/cached value, chart ranges and chronological point order. Excel edits do not change app state. Excel is optional for the app/export; the developer COM check needs installed Excel and an interactive user session. The CLI spike is a packaging diagnostic, not an activity report or issued record.

[Planning specification](Docs/Product/PyleMetrics_PRD.md) · [Architecture](Docs/architecture/PyleMetrics_Architecture.md) · [Build prompts](Docs/implementation/PyleMetrics_Codex_Build_Prompts.md) · [Stage verification](Docs/implementation/stages/prompt-1.md)

Generated samples, screenshots, installers and bundles remain in ignored `output/`, `build/`, `dist/`. Development-machine installer evidence is distinct from outstanding clean-machine qualification. Historical import, analysis and assessment never start live clocks or invent physical events. Windows CI is manual (`workflow_dispatch`), read-only to repository contents, retains only whitelisted synthetic evidence by commit and does not publish installers/releases.

[Prompt 1 completion audit](Docs/implementation/stages/prompt-1-audit.md) records the corrections, fresh-environment and keyboard checks, and remaining qualification limits.

Stage 2 diagnostic (choose a NEW output directory): `.venv/Scripts/python.exe -m pylemetrics --project-smoke output/my-stage2-check`. It creates only labelled synthetic fixtures, captures all six setup forms and the native PDF preview, and verifies report preservation plus backup/restore. Frozen checks also run this diagnostic in a fresh evidence directory.

[Stage 2 verification](Docs/implementation/stages/prompt-2.md) records performed and unperformed checks.

Stage 3 diagnostic (choose a NEW directory): `.venv/Scripts/python.exe -m pylemetrics --protocol-smoke output/my-stage3-check`. It saves three synthetic profile plans, captures the editor and resolved tables at three sizes, previews a protocol PDF, exports a matching CSV snapshot and verifies backup/restore. Frozen checks include this diagnostic. [Stage 3 verification](Docs/implementation/stages/prompt-3.md).

Stage 4 diagnostic (choose a NEW directory): `.venv/Scripts/python.exe -m pylemetrics --live-smoke output/my-stage4-check`. It uses real native save callbacks and SQLite with a labelled synthetic FakeClock, verifies midnight/late/excluded-channel observations, physical turnaround overrun, background report generation, preview and restart/backup recovery. Frozen checks include this diagnostic. [Stage 4 verification and qualification limits](Docs/implementation/stages/prompt-4.md).

Stage 5: **Readings > Historical import**. [Import workflow](Docs/user/stage5_imports.md). Diagnostic: `.venv/Scripts/python.exe -m pylemetrics --import-smoke output/my-new-stage5-check`. It exercises synthetic adapters, native validation/import, provenance, excluded CSV/XLSX, PDF preview and backup/restore. Frozen checks include it. [Stage 5 verification](Docs/implementation/stages/prompt-5.md).

Stage 6: **Analysis**. [Analysis workflow and selection policy](Docs/user/stage6_analysis.md). Diagnostic: `.venv/Scripts/python.exe -m pylemetrics --analysis-smoke output/my-new-stage6-check`. It creates a synthetic two-cycle execution, checks the later repeated 200 kN endpoint, reviewed overrides, source-row navigation, immutable exports and stale-state/backup recovery. [Stage 6 verification](Docs/implementation/stages/prompt-6.md).

Stage 7: **Results & Review**. [Criteria/review workflow](Docs/user/stage7_criteria.md) and [method/evidence specification](Docs/engineering/methods/assessment-1.md). Diagnostic: `.venv/Scripts/python.exe -m pylemetrics --assessment-smoke output/my-new-stage7-check`. It proves the labelled synthetic 450 mm / 38.10 mm / 45 mm non-crossing case without automatic acceptance/capacity, preserved analyst text, separate reference classification, local checked/issued records, activity PDFs and stale/backup recovery. [Stage 7 verification](Docs/implementation/stages/prompt-7.md).
