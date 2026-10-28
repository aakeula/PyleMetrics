# PyleMetrics

Stage 4 development preview: a native offline Windows desktop workspace with managed projects, versioned protocols, durable manual live capture, anchored clocks, gauge/load arithmetic, recovery and immutable activity PDFs. Reports and consistent backups run in background jobs. Engineering interpretation and production field qualification remain deferred. Diagnostics and the unopened-project demonstration are clearly synthetic.

[Live capture quick start](Docs/user/stage4_quick_start.md) · [Protocol quick start](Docs/user/stage3_quick_start.md) · [Project format](Docs/architecture/project_format.md)

## Launch on this workstation

From PowerShell:

```powershell
cd C:\Users\My_PC\Documents\ChatGPT\PyleMetrics
.venv\Scripts\python.exe -m pylemetrics
```

After building, run `dist\PyleMetrics\PyleMetrics.exe`. Keep the entire PyleMetrics folder together, including `_internal`; the executable alone is insufficient.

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
.\packaging\windows\build.ps1
.\tools\check_frozen.ps1
```

`--smoke` checks all routes at three sizes and captures screenshots, including the scrolled live-screen content. Frozen verification uses a fresh `output/frozen-audit-*` directory for every run and prints its path, so stale outputs cannot pass a check. `--spike` proves NumPy, ReportLab and XlsxWriter with a fixed synthetic snapshot. It writes PDF and XLSX, an editable native scatter chart and an AVERAGE formula with explicit 0.240 cached value. Reopening with openpyxl validates formula/cached value, chart ranges and chronological point order. Excel edits do not change app state. Excel is optional for the app/export; the developer COM check needs installed Excel and an interactive user session. The CLI spike is a packaging diagnostic, not an activity report or issued record.

[Planning specification](Docs/Product/PyleMetrics_PRD.md) · [Architecture](Docs/architecture/PyleMetrics_Architecture.md) · [Build prompts](Docs/implementation/PyleMetrics_Codex_Build_Prompts.md) · [Stage verification](Docs/implementation/stages/prompt-1.md)

Generated samples, screenshots and bundles remain in ignored `output/`, `build/`, `dist/`. No installer or clean-machine qualification is claimed. Prompt 5 adds historical import and source discrepancy handling; live capture never imports or invents source observations.

[Prompt 1 completion audit](Docs/implementation/stages/prompt-1-audit.md) records the corrections, fresh-environment and keyboard checks, and remaining qualification limits.

Stage 2 diagnostic (choose a NEW output directory): `.venv/Scripts/python.exe -m pylemetrics --project-smoke output/my-stage2-check`. It creates only labelled synthetic fixtures, captures all six setup forms and the native PDF preview, and verifies report preservation plus backup/restore. Frozen checks also run this diagnostic in a fresh evidence directory.

[Stage 2 verification](Docs/implementation/stages/prompt-2.md) records performed and unperformed checks.

Stage 3 diagnostic (choose a NEW directory): `.venv/Scripts/python.exe -m pylemetrics --protocol-smoke output/my-stage3-check`. It saves three synthetic profile plans, captures the editor and resolved tables at three sizes, previews a protocol PDF, exports a matching CSV snapshot and verifies backup/restore. Frozen checks include this diagnostic. [Stage 3 verification](Docs/implementation/stages/prompt-3.md).

Stage 4 diagnostic (choose a NEW directory): `.venv/Scripts/python.exe -m pylemetrics --live-smoke output/my-stage4-check`. It uses real native save callbacks and SQLite with a labelled synthetic FakeClock, verifies midnight/late/excluded-channel observations, physical turnaround overrun, background report generation, preview and restart/backup recovery. Frozen checks include this diagnostic. [Stage 4 verification and qualification limits](Docs/implementation/stages/prompt-4.md).
