# Stage 5 - historical imports and source discrepancies

28 October 2026. PyleMetrics 0.5.0 development preview. Prompt 5 only under the repository standing instruction. Product, architecture, source review and build prompts were read. No GeoPy.lePRO code was read/copied/modified. All committed fixtures and generated diagnostic projects are labelled synthetic; private compatibility checks are read-only and no original source files enter Git.

## Delivered

- Readings > Historical import provides CSV/XLSX templates, explicit adapter/sheet selection, editable field-column mapping, units/date/gauge/calibration forms, background parsing/validation, pageable preview, source-cell details, duplicate Keep/Exclude decisions, author/reason amendments and explicit durable import. Unimplemented live/analysis/engineering actions are not simulated by imports.
- The bounded standard-library OpenXML reader preserves file SHA256, all supplied cell XML raw values, decoded values, formula text/attributes, cached values, number formats, workbook date epoch and chart XML. Blank mapped cells are represented explicitly. CSV fields remain original text. Originals become private content-addressed evidence. Macro/embedded-object files and unsafe ZIP paths are refused. External relationships are retained/quarantined and flagged, never resolved/fetched/executed. Raw input formulas with external/structured references cannot silently supply numbers. No workbook calculation engine is claimed.
- Explicit Arowojobe and CHARVET coordinate adapters preserve the reviewed source identity/helper/chart/timing/unit/rounding inconsistencies. The field/chart comparison identifies chart pairs absent from the derived field record; it does not automatically associate pile IDs. Header ULT values remain source labels, never capacity or new-test maximums. Actual measured load and pressure/calibration-derived load remain separate. Target-test identity and source settings need explicit confirmation.
- Versioned Decimal kernels recalculate means/spread from valid raw channels with original convention/baselines. Missing values are never zero; reduced means require an explicit frozen policy. Original mean/differential cells, including blank/error/hardcoded/formula/cache, remain separate. Exact adjacent and contiguous-load signed changes identify their definition/reference row; neither is asserted as stage creep. Excel binary numeric lexemes are preserved rather than rounded away.
- Calendar/date-order/time parsing does not infer midnight rollover or repair B103. A reversed source sequence makes its absolute chronology unavailable until reviewed amendments resolve it. Missing/ambiguous dates require explicit uncertainty before import. DST fold/gap times remain uncertain. Pre-1970 dates are conservatively unavailable in this preview, with explicit uncertainty instead of fabricated dates. Historical rows never create physical events, target-reached anchors or live clocks; activity timestamp records ingestion only.
- Evidence is durably published by hash before one SQLite transaction inserts attachment, complete batch revision and immutable activity. A transaction failure rolls back every metadata row and leaves a retryable preview; an unreferenced hash object may remain and is excluded from backups. No recovery silently commits it. Preview tokens are consumed only on successful commit; source hash and existing historical versions are checked again. Amendments append revisions and preserve issued cutoffs.
- Summary PDFs use the existing immutable provider/worker/register and native Preview/Save As/issue actions. Rejected/excluded XLSX/CSV exports include exact source references and inert formula text. The runtime continues the selected XlsxWriter export path; no Node/artifact runtime or extra dependency is shipped. XLSX audit fields are text deliberately; CSV hazardous prefixes are escaped only in the copy. Saved imports can export their review rows after reopening.

## Verification

| Check | Result |
|---|---|
| Stage 4 baseline | PASS: 75 tests before changes |
| Initial Stage 5 tests | PASS: initial 10 tests; final import/UI/report coverage comprises 15 tests |
| Full regression | PASS: 90 tests against the final application source (`output/stage5-resume-final-tests`, 69.22 s), including link, real-tab layout and setup-report-after-import checks |
| Private adapter compatibility | PASS: both original SHA256 values match the source review; 78 Arowojobe and 96 CHARVET source rows reviewed, mapping/cell provenance/means/source conflicts/AM-PM and chronology assertions pass. Source files are only read; no private row dump committed |
| Transaction failures | PASS: injected SQLite trigger failure rolls back revision/activity/attachment together; same token retries; duplicate save is refused; source changes/stale previews are refused |
| Arithmetic/validation | PASS: invalid units, incompatible calibration result, missing/reduced channels, original mean error, source formula/cache, exact/rounded differences and configurable count |
| Historical chronology | PASS: missing dates, interval-like B13, Excel rollover, ambiguous date order, DST fold/gap, B103 reversal/no repair, authorized correction retaining original |
| Isolation/recovery | PASS: importing during an active FakeClock capture leaves execution identity/events and clock stamp unchanged; real DB reopen, immutable issued report and source/object backup/restore |
| Exports | PASS: CSV/XLSX reopened independently, formula-text cells inert, source hash/cells present; template and excluded workbook ranges rendered with the bundled artifact renderer; import PDF rendered and every page inspected |
| Existing setup reports after import | PASS: setup PDF cites a concise source/hash/batch reference instead of dumping the full imported cell document; all three synthetic setup-report pages rendered and inspected in `output/stage5-setup-report-review` |
| Native forms | PASS: actual callbacks/worker/SQLite, 900x600 / 1280x720 / 1440x900, scroll/mapping/row decisions/source details, PDF preview, no live execution. Visual overlap was corrected and a styled geometry regression added |
| Boundaries/compile/dependencies | PASS; no new third-party dependency and hash lock unchanged; editable metadata installed as 0.5.0 |
| Frozen/source correspondence | PASS: 42 packaged Python modules match reviewed source semantics in the actual EXE archive. Frozen entry uses `packaging/windows/entry.py`; CLI `__main__.py` is not a bundled module |
| Windows frozen diagnostics | PASS: final clean Windows build and all six diagnostics from outside the source tree (`output/frozen-audit-cfkki42s`), including Qt, numerics, PDF/XLSX chart/cache spike, setup/protocol/live/import persistence and backup/restore |

Early visual review caught clipped audit text and blank shared-string rendering artifacts in the inspection renderer. Exports now size wrapped rows and write actual blank cells; originals/precision are unaffected. An initial Windows render-helper module import needed `file:` URL conversion; the rerun rendered both exports successfully. Final review compares chart quantities as Decimals (equal trailing-zero representations are not mismatches), and makes unsupported offset-bearing datetime strings explicitly uncertain rather than replacing their offset with project timezone. Targeted tests cover both. Final packaged screenshots exposed a nested-tab compression issue that the standalone form test missed: the import tab now owns its own scroll area, and the actual MainWindow tab arrangement has a regression check. Fresh three-size captures show the settings, mapping and decisions separated without overlap. The source/bundle verifier initially expected CLI `__main__` inside the archive; it now checks the 42 shipped modules, with the separate frozen entry documented. Poppler reports an unused Symbol display-font notice; inspected Latin text has no visible missing glyphs.

The user pause intentionally stopped an in-progress test/build run. After resuming, the complete 90-test suite was rerun from a fresh temporary directory. Interrupted runs are not counted as verification passes.

Reproduce from repository PowerShell with new output paths:

```powershell
.venv/Scripts/python.exe -m pytest --basetemp output/my-stage5-tests -p no:cacheprovider -q
.venv/Scripts/python.exe tools/check_boundaries.py
.venv/Scripts/python.exe -m pylemetrics --import-smoke output/my-stage5-ui
.venv/Scripts/python.exe tools/check_private_imports.py <authorized-private-reference-directory>
./packaging/windows/build.ps1
./tools/check_frozen.ps1
```

Private checks use the original hash identities and assert arithmetic to 1e-14 where Excel XML contains binary serialization artifacts; synthetic exact Decimal checks are separate. That tolerance is a reader regression check, not a field or standards acceptance tolerance. Official references: [OpenXML cell values/formula cache semantics](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.cellvalue) and [XlsxWriter formula result limitations](https://xlsxwriter.readthedocs.io/working_with_formulas.html). Source caches are never presented as fresh Excel recalculation.

## Unperformed checks and limitations

- No clean/offline Windows VM, installer/signing/upgrade qualification, forced power loss/hardware disk-full, field observation test, independent engineering approval or full accessibility/DPI qualification. Controlled DB failure is not a power-cut test. Audible hardware and full overnight timing remain Stage 4 limits.
- No real Excel COM recalculation/print qualification repeated for Stage 5. Runtime review files contain inert text and do not need recalculation; native chart/formula-cache packaging spike is rechecked separately. Spreadsheet previews are renderer evidence, not native Excel behavior.
- Reader accepts UTF-8 CSV and bounded macro-free XLSX, not every Excel feature/legacy format. Original external links remain evidence but their behavior is blocked. No imported formula is evaluated. Date inference, stage/physical-event reconstruction, pressure coefficient inference and client-source repairs are deliberately unavailable. Unsupported chronology remains explicit uncertainty.
- Large/high-rate imports, reference 10,000-observation workloads, worker latency and simultaneous heavy commit/capture performance are unqualified. Parse/validation/render jobs run off-thread; final serialization/metadata commit stays on the single writer and can briefly block on large input. The append-only batch/activity snapshot model is simple, not a qualified high-volume store.
- Fingerprints detect exact source/row/ID repeats; differing formats without IDs may need operator duplicate review. Amendments recalculate a batch and preserve previous snapshots; production analysis/stale result handling is Prompt 6 onward. No conformity, ultimate capacity or acceptance conclusion is generated.

## Bundle, Git and next stage

Final bundle evidence: `output/frozen-audit-cfkki42s`. The historical workflow produced one persisted batch with two included/one excluded synthetic rows, one issued PDF, 16 screenshots, two PDF preview pages, zero live executions and successful reopen/backup/restore. Final import PDF pages and three-size layouts were visually inspected; workbook template/review exports were also independently reopened and rendered during the stage. Setup reports after import were separately rendered on all three pages.

Entry executable: `dist/PyleMetrics/PyleMetrics.exe`; SHA256 `22158016200B1A1AF2F5A287F07E9DD9A199358E81D15A659488689F4271B84E`. This identifies the EXE, not the complete onedir bundle; keep `_internal` and resources alongside it. The 42-module correspondence check reads the actual embedded EXE archive.

Branch `codex/prompt-5-historical-imports` from Stage 4 `38504c1`. Stage files are reviewed for commit/push to confirmed private `aakeula/PyleMetrics`; the resulting commit ID and verified push are recorded in Git and the stage completion message. No force push, merge, release/tag or original client data. Generated sources/projects/reports/screenshots/logs/bundles stay ignored. [Operator workflow](../../user/stage5_imports.md).

Ready for Prompt 6. Production field readiness remains limited by the unperformed qualifications above.
