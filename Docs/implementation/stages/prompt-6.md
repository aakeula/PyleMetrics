# Stage 6 - chronological curves and traceable analysis

28 October 2026. PyleMetrics 0.6.0 development preview. Prompt 6 only under the repository standing instruction. All four planning documents and repository instructions were read. GeoPy.lePRO was not accessed, copied or changed. Source fixtures and diagnostic projects are synthetic; generated reports, projects, logs and bundles stay outside Git.

## Delivered

- Analysis selection/review, charts/source rows and snapshot export tabs. Executions use their frozen protocol/capture setup. Historical imports require reviewed contiguous stage/cycle/branch/target assignments with a reason; no physical events, dates or clock anchors are invented.
- Pure versioned selection kernels preserve chronological loading/unloading/reloading, distinct repeated loads and residual movement. Default stage representative is latest eligible acquisition with a valid mean and load. Missing representatives break the path. Actual load is default; explicit target fallback is labelled in axes, tooltips and tables. Incomplete physical/reading stages are provisional and optionally excluded. Source precision and original baselines remain intact.
- Direct loading requires explicit selection and is labelled an across-cycle loading-only composite. Latest loading endpoint at each increasing target is default; only initial zero is eligible. Synthetic repeated 200 kN selects later cycle-2 0.616 mm instead of cycle-1 0.598 mm. Reviewed representative/direct overrides and analytical exclusions preserve reasons, reviewer, stage/cycle/reading IDs and original source data. No virgin-loading, smoothing, acceptance, capacity or failure claim.
- Raw observation mean overlay, gauge movements, stage settlement versus acquisition time, load-time and signed timing adherence. Missing gauges break paths. Unknown chronology disables elapsed views and labels source-order gauge plots. Timing misses/unresolved slots remain evidence, not zero deviations. Clock/restart warnings and UTC-estimate labels remain visible. Endpoint, maximum observed mean and latest observation have separate values/IDs. Native mouse selection and keyboard table selection open source details.
- Append-only `analysis` revisions and activity cutoffs within schema 3; no DDL change or new dependency. Snapshot holds source record/version, rows and original cells/formulas/caches/raw values, grouping/selection configuration, method version, chart/selected datasets, timing, reviewer/reason and conservative dependency versions. Source/setup amendments mark review stale; rebuilding requires a new revision. Existing issued artifacts remain unchanged.
- Background analysis PDF provider extends central register/Preview/Issue/native Save As. SVG figures, selected-point CSV and native XY XLSX companions use the chosen registered report snapshot, never current preview state. UI/PDF/SVG share chart geometry and all formats share point datasets/labels/units. XLSX has frozen numeric values plus exact strings, source details and inert lineage. Excel precision and 255-series limit are explicit; oversize chart export fails without publishing a workbook.

## Launch and reproduce

```powershell
cd C:\Users\My_PC\Documents\ChatGPT\PyleMetrics
.venv\Scripts\python.exe -m pylemetrics
# Fresh diagnostic destination required:
.venv\Scripts\python.exe -m pylemetrics --analysis-smoke output/my-new-stage6-check
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe tools/check_boundaries.py
.\packaging\windows\build.ps1
.\tools\check_frozen.ps1
```

Bundled launch: `dist\PyleMetrics\PyleMetrics.exe`; keep its entire directory and `_internal` together. [Workflow and exact selection rules](../../user/stage6_analysis.md). Existing hash-locked dependencies are unchanged.

## Verification record

Windows 11 x64 build 22621 / Python 3.12.14, existing locked Qt/numerics/PDF/XLSX libraries. Final source, Windows build and frozen audits passed.

- Final complete source suite: **100 passed** (`output/stage6-complete-tests`, 94.63 seconds), including 10 Stage 6 tests. Earlier iteration failures (unconfirmed synthetic protocol, interrupted-edit indentation and a documentation link whose target was not yet created) were corrected; none remain. Cases cover chronological hysteresis, repeated loads, initial/residual zero distinction, endpoints versus maximum/latest, overrides/exclusions, corrections, missing channels/actual load, wholly unobserved stages, incomplete slots, uncertain historical chronology, full target precision, save failure, stale dependencies and issued-artifact preservation. Planning-document links passed.
- Architecture boundaries and `pip check`: passed. `git diff --check`: passed (line-ending normalization warnings only).
- Fresh final source diagnostic `output/stage6-release-ui`: one analysis, three immutable revisions, one issued PDF, 28 captures, 15 PDF preview pages; later-200 endpoint, manual override/default restoration, point-source navigation, stale state, reopening and backup/restore passed. Inspected selection, full/direct/gauge/load/stage/timing views and source details at 1440x900, 1280x720 and 900x600. Small-screen wrapping and chart scaling corrected.
- All 15 corrected source PDF pages rendered with Poppler and visually inspected, plus full curve at readable size; chart directions, labels, tables, legend, footer and pagination checked. Native Qt PDF preview passed. Poppler emits its existing `Symbol` display-font diagnostic, but the rendered content is readable.
- XLSX reopened with openpyxl: numeric point/ID correspondence, exact strings, native scatter XML, reverse Y, top X, straight segments and matching labels passed. Bundled spreadsheet renderer rendered selected and per-series cell ranges for visual inspection. This is renderer evidence, not Excel print qualification.
- Installed Excel COM reported version 12.0, nine full-curve series, Y reversed, X labels high, later 200 endpoint ID and 0.616 mm before/after full recalculation. PNG export failed; PDF export returned without creating a file. Helper now explicitly checks file existence and reports native printing **UNVERIFIED**. No native Excel image/print-render success is claimed.
- Clean PyInstaller build on this workstation passed. All seven diagnostics passed from the bundle with a separate working directory: packaging spike, shell/startup, managed project, protocol, live capture, historical import and analysis. Fresh evidence: `output/frozen-audit-gkky4f_d`. Actual executable archive matches **47 source modules**. Frozen analysis independently passed three revisions, point navigation, later repeated-200 default, registered immutable PDF/XLSX/CSV/SVG, stale review and backup/restore. Stage 1 native chart/formula cache packaging smoke remains passing.
- Bundle executable SHA256: `6231BBFF508A9B9FAC85E6CFA9581DB509A1FB583FBA259A6E5DF3BE03833170`. The full bundle is under ignored `dist/PyleMetrics`; no build artifacts are committed.

## Remaining qualification limits

No clean/offline Windows VM, installer/signing/upgrade qualification, hardware disk-full/power-loss test, field/hardware trial, independent engineering approval, full DPI/accessibility audit, or high-volume performance qualification. Simulated write failure is not a power-cut test. Historical analytical grouping does not establish procedure compliance. Excel has no role in app calculations; native Excel print rendering remains unverified. Stage 8 full report templates and Stage 7 interpretation are not implemented here.

## Repository stage

Branch `codex/prompt-6-analysis`, based on Stage 5 commit `2aa3b8a2e17b7da275220d39d70440dcc280ba5e`. Confirmed intended remote `https://github.com/aakeula/PyleMetrics.git`; GitHub metadata freshly confirms private visibility and push permission. The stage commit contains only reviewed source/tests/documentation. Commit/push and remote-SHA results are reported in the completion message. No force push, merge, tag or release.

Ready for Prompt 7, subject to the stated qualification limits. No standards approval or engineering acceptance is implied.
