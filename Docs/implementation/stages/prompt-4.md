# Stage 4 - attended capture, arithmetic and recovery

28 October 2026. PyleMetrics 0.4.0 development preview. All four planning documents, repository standing instruction and existing code were read. Prompt 4 only. No GeoPy.lePRO code, client originals, corporate evidence or real projects were copied/modified/committed. All fixtures are synthetic.

## Implemented scope

- Native Live Test and Readings routes connected to saved tests/protocol stages, frozen gauge/calibration/test setup and immutable execution revisions. One active execution per project/process. Stage/overall elapsed, next due/countdown/overdue, optional local beep/pre-alert and same-cycle turnaround status. A compact persistent banner remains during navigation. Qt's 250 ms refresh consumes anchored DTOs; it does not drive a physical timer or hydraulic equipment.
- Gauge-first keyboard entry with Enter focus progression and explicit Save/Ctrl+Enter, fresh entry UUIDs, separate editable acquisition UTC and immutable entry UTC, actual measured load/pressure, notes, channel exclusions/reason and explicit slot/additional selection. Duplicate entries/slot saves are refused; a failed write retains draft fields and never consumes a slot/advances state. Late observations retain due anchors; missed slots have explicit events and never become fake zero readings. Observations can be captured during transitions/interruption and amended after completion/abort. Corrections preserve raw originals, attribution and arithmetic.
- Pure Decimal kernels for compatible units, explicit equipment calibration/inverse/range, absolute versus zero-referenced movement, mean/denominator/spread, compatible same-stage change/increment/rate, residual/recovery. Missing channels/baselines stay missing. Reduced arithmetic requires a frozen policy and channel exception reason. Raw strings and full method precision are retained; no global coefficient, automatic capacity, standards approval or acceptance limit is introduced.
- Physical-action confirmations persist before reducer state changes. Peak observation complete -> unloading begun is the procedural turnaround; next target reached remains separate. Out-of-plan occurrences can be journaled as physical exceptions without guessing state. Restart/clock/UI-refresh gaps require explicit recovery acknowledgement; old anchors and offsets remain, UTC overdue estimates are labelled uncertain, and uncertain alarms stay suppressed. Reminder pause never pauses elapsed physical time. No reminders while closed.
- Independent bounded Windows sleep-request thread, six hours at attended Start/Resume, visible status/manual renew 1-24 hours/release, automatic expiry and close/complete/abort/exit cleanup. No global power plan edits. Forced sleep/lid/shutdown/battery loss remain limitations.
- Schema 3 compatibility gate plus revision-kind index; pre-migration backup for existing schema 1/2 and refusal of newer schemas. Observation/event/slot data use one immutable transaction. Saved activity queries avoid loading every historical snapshot for UI selectors.
- Capture PDF provider preserves exact saved cutoff/configuration/method/versions, raw/normalized readings, exclusions, times, notes, physical events and procedural deviations. Existing native preview/Save As/issue register retained. Rendering and consistent SQLite/object/report backups run off the capture thread; publication stays on the writer. Close waits for pending jobs. Restore remains a safe new destination.

## Verification record

| Check | Result |
|---|---|
| Before-change startup/regression | PASS: `--smoke output/stage4-before-ui`; 57 existing tests |
| Final source tests | PASS: 75 tests against final reviewed source (`output/stage4-review-final-tests`, 39.19 s) |
| Boundaries / compileall / pip check | PASS |
| Durable reading / duplicate / failure | PASS: actual SQLite persistence, stable entry IDs, duplicate slot/save refusal, query-only failure rollback/no state advance, retry |
| Arithmetic | PASS: exact supplied synthetic decimal checks, dimensional conversion, explicit inverse calibration/range, no double baseline, missing/excluded channels, documented reduced means, signed rate and zero-duration refusal |
| Timing | PASS: simulated midnight, late/additional/missed records, unchanged deadlines, reminder pause, pre-alert/due dedup; Stage 3 180/181-second boundary suite retained |
| Recovery / corrections | PASS: close/reopen, old anchors/session uncertainty, UTC overdue estimates, explicit reconcile, simulated clock/pulse gap, post-abort amendment, one active execution |
| Concurrent slow work | PASS: deliberately gated background renderer while capture saves; renderer failure is reported without losing capture; close refuses until publication; consistent worker backup while capture continues; restore succeeds |
| Native operator flow | PASS: gauge Enter focus without accidental save, explicit save/failure retention, reachable recovery fields, persistent banner/compact size; actual callback-driven synthetic workflow |
| Windows sleep request | PASS: actual one-second request accepted on this Windows host and automatically released/expired; injected failure and independent expiry tests pass |
| Optional sound | PASS: application dispatch/dedup tested with beep mocked; audible hardware alarm not qualified |
| Source interface / PDF | PASS: `output/stage4-final-ui` real callbacks/DB, 3 observations / 1 report / 19 captures / 3 PDF pages / restart uncertainty / backup+restore. Three-size layouts and all PDF pages inspected |
| Windows packaging/frozen diagnostics | PASS: actual Windows PyInstaller build; all five frozen diagnostics from outside the source tree, including Qt/resources, numerics, native XLSX scatter/formula cache, setup/protocol/capture PDFs, persistence and backup/restore |
| Older-reader refusal | PASS: actual Stage 3 reader refuses schema 3; manifest and SQLite hashes unchanged |

The first layout inspection exposed an oversized toolbar banner; it was replaced with a compact full-width central banner and a regression check. Save/confirmation moved beside gauges so 1280x720 retains critical capture controls. A synthetic diagnostic initially imported the domain FakeClock directly from presentation; the architecture check caught it and the fixture clock moved behind the application layer. Final boundaries pass. Poppler emitted an unused Symbol display-font notice; rendered Latin-text PDF pages had no visible missing glyphs or clipping.

Final review also locks the saved entry until New/Correction, avoids claiming an async protocol report has already generated, and isolates returned observation DTOs from the reducer's payload. Tests were rerun against these final changes. A sandbox read of an interactive-user diagnostic directory hit its separate Windows ACL; the read-only compatibility check was rerun in the same interactive-user context, without changing permissions.

Reproduce from repository PowerShell, using new output/temp paths:

```powershell
.venv/Scripts/python.exe -m pytest --basetemp output/my-new-stage4-tests -p no:cacheprovider
.venv/Scripts/python.exe tools/check_boundaries.py
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m pylemetrics --live-smoke output/my-new-stage4-check
./packaging/windows/build.ps1
./tools/check_frozen.ps1
```

Install with the unchanged Windows hash lock, then `pip install --no-deps --no-build-isolation -e .`; local metadata was refreshed to 0.4.0. [Live quick start](../../user/stage4_quick_start.md) gives exact operator steps.

## Unperformed checks and limits

- No real attended overnight/load test, actual forced sleep/lid/power-loss test, clean supported-Windows/offline VM, installer/signing/uninstall/upgrade qualification or independent engineering approval. The accepted API request and one-second expiry do not prove field sleep resilience. Forced OS actions can interrupt reminders; audio can be muted. Native OS dialogs may delay Qt refresh; a refresh gap is recorded as uncertainty rather than pretending continuity.
- No actual hardware disk-full/power-cut or bounded latency qualification. DB failures are controlled read-only/fault injections. Background rendering/backup was tested concurrently, but high-volume event-prefix/activity snapshots, large projects, long report workloads and device capture remain unqualified. Existing original-source confidentiality exclusions apply. UI still uses a development append-only prefix model, not a qualified high-rate acquisition store.
- Gauge/load inputs are manual. There is no pump control, live sensor integration, historical-client import/replay, production plots/criteria/acceptance or inferred ultimate failure load. Actual and target loads remain distinct. Missing calibration/baselines or channels can make derived values unavailable without blocking preservation of genuine raw observations.
- Decimal arithmetic uses a versioned 50-significant-digit context, with raw source strings retained. Reduced means identify their channel membership; rates do not compare changing stages/channel sets. After corrections, earlier derived payloads/comparison IDs remain immutable rather than being silently rewritten; downstream review/recalculation is a later analytical workflow. Latest zero-recovery residual is selected by acquisition time; maximum captured mean and endpoint are distinct summaries.
- No physical standards clauses, universal tolerances, automatic acceptance decisions or independent review are asserted. Two-second drift/fifteen-second refresh-gap thresholds are conservative continuity signals, not calibrated engineering tolerances or definitive suspend detection. Restart wall estimates can be wrong if the system clock changed; labels and original anchors stay visible.
- Full 100-200% DPI/high contrast/screen-reader/number-pad/hardware alarm qualification, every OS dialog/external viewer and non-Latin PDF fonts remain unperformed. Actual Excel recalculation was not repeated: the unchanged native-scatter/formula-cache spike is independently reopened in frozen checks.

## Final bundle, Git and readiness

Final frozen evidence: `output/frozen-audit-9nuivu6k`. Live diagnostics produced 19 screenshots at 900x600, 1280x720 and 1440x900, three saved synthetic observations, one issued report, three preview/PDF pages, 181-second turnaround evidence, restart uncertainty and successful backup/restore. Final PDF pages and live layouts at all three sizes were visually inspected; text is readable, controls scroll, and the active banner persists. PDF page 3 has spare whitespace. Poppler's unused Symbol display-font notice remains; no visible missing glyphs were found.

Windows onedir entry executable: `dist/PyleMetrics/PyleMetrics.exe`, SHA256 `4CE1D7BDF9A188F90A714DEE12F580053B2A5B72F6C11101A8331048B771B22A`. This hash identifies the entry executable, not the complete onedir bundle; bundled modules/resources are also required.

Branch `codex/prompt-4-live-capture` from Stage 3 `e605f60`. Stage files are reviewed for commit/push to confirmed private `aakeula/PyleMetrics`; the resulting commit ID and verified push are recorded in Git and the stage completion message. No force push, merge, release/tag or visibility change. Generated projects, reports, logs and bundles remain ignored.

Ready for Prompt 5 historical imports; production/field readiness remains constrained by the gates above.
