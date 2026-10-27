# Stage 2 - durable projects, setup and activity reports

27 October 2026. PyleMetrics 0.2.0 development preview. Stage 1 native startup was verified with `--smoke output/stage2-startup` before implementation. AGENTS and all four planning documents were read. No GeoPy.lePRO code, client originals, signatures or branding were copied or modified.

## Implemented scope

- Native New/Open/Recent/Close, local `.pmetrics` directories, project identity and separate runtime recent settings. Setup tabs cover project, pile, test, equipment, calibration and gauge/baseline records. Related records are selected from saved records. Identifiers are unique within their setup kind (case-insensitive). Corrections preserve IDs and append revisions with reason and optimistic version checks.
- SQLite schema/migrations, UUIDs/versions, IANA timezone, distinct acquired/entered aware timestamps, append-only immutable activity snapshots, WAL/FULL synchronous settings and nonblocking Windows single-writer OS lock. Update/delete triggers guard saved records, activities, attachments and reports.
- Content-addressed SHA256 evidence, original filename/author, staged publication journal, recovery on reopen and checksum verification. Save failures retain form entries, do not show success, and roll back DB changes. A failed first setup save closes its writer and explicitly preserves an incomplete project directory for reopening/completion.
- Default four configurable gauge channels (1-16), explicit resolution, missing baselines retained as missing, convention/sign direction, finite numeric validation. SWL/planned maximum remain separate from unavailable actual load/failure interpretation. Calibration direction, pressure/input/output units, coefficient, offset and range are explicit; no global source coefficient or production conversion.
- Manual SQLite backup API snapshot plus all referenced objects/reports, checksums and ZIP CRC check. Restore checks archive paths, duplicate/case collisions, size limits, hashes, DB integrity and referenced files, then publishes only to a new destination. Pre-migration backup and newer-schema refusal. Existing projects and backups are not overwritten.
- Frozen typed setup report contract, exact saved activity cutoff, real PDF renderer, native Qt PDF preview, native Save As, Open/Show in folder and central immutable report register. Regeneration/issue appends report revisions; old issued bytes/snapshots are preserved. Document issue state is not authenticated engineering approval.
- Runtime Qt PDF and tzdata dependencies pinned with actual Windows wheel hashes; bundled metadata/licences and timezone resources. Protocol/timing and live capture remain unavailable; Live Test remains a labelled synthetic mock.

## Actual verification

| Check | Result |
|---|---|
| Stage 1 startup before change | PASS |
| Primary full pytest | PASS: 35 tests |
| Architecture import boundaries | PASS |
| pip check / compileall | PASS |
| Separate locked environment | Earlier 34-case suite passed after hash-verified dependency installation; final added validation/recovery case checked separately below |
| Reopening / revisions / timestamps | PASS: earlier cutoffs unchanged, stale version refused, reasons required, IDs and timestamps retained |
| Single writer | PASS: actual second Python process refused while lock held, reopen succeeds after release |
| DB failure handling | PASS: injected activity-write failure and SQLite query-only failure roll back, prior state preserved; failed first save is recoverable |
| Evidence / staged recovery | PASS: source unchanged, duplicate content stored once, interrupted journal recovered on reopen, corruption refused |
| Reports | PASS: saved-cutoff rendering, draft/issued revisions, preserved issued bytes, export failure/cancellation, register reopening and native PDF load |
| Backup / restore | PASS: records/reports/evidence roundtrip, prior backup/destination refusal, malformed traversal/backslash/duplicate/extra/checksum archives rejected, expanded-size guard exercised with a reduced synthetic limit |
| Migration | PASS: 1 -> 2 with pre-migration backup; newer schema refused without modifying DB contents |
| Native actions/forms | PASS: actual application callbacks with automated dialog hooks; New/Open/Recent/Close/Backup/Restore and form-save workflows; unrelated tab drafts survive saves |
| Interface / PDF inspection | PASS: setup/report/audit screens captured at 1440x900, 1280x720 and 900x600; representative source and frozen screens inspected. All three PDF pages rendered and inspected; no clipped tables. Native preview visibly renders |
| Windows packaging | Initial clean Stage 2 PyInstaller build passed, including sqlite3/QtPdf/QtPdfWidgets/tzdata; final rebuild details recorded below |
| Frozen integration | Initial Stage 2 run passed: 39 shell screenshots plus 28 project screenshots; six record kinds, two reports, native preview, external PDF copy, backup and restored project verified |

Initial development findings: transient Windows directory rename PermissionError affected creation/restore tests; exact external cause was not established. A bounded retry for sharing/scanner-style locks was added, with persistent failure still surfaced; later full suites passed. The first preview screenshot was taken before asynchronous rendering completed; the diagnostic now waits for render events, and the preview was visually verified. The first PDF split record tables between pages; keeping record sections together and repeating table headers corrected it. Poppler emits a Symbol display-font warning with no visible effect on the inspected ASCII fixture report.

## Limits / unperformed checks

No clean Windows machine or isolated offline deployment, installer/signing, upgrade/uninstall, physical power-cut/crash or actual disk-full test. Storage failure/recovery checks are controlled fault injections and SQLite read-only enforcement, not hardware qualification. No 1 GiB/reference workload, large-archive stress, comprehensive Unicode/non-Latin PDF font, Windows DPI/high contrast or assistive-technology qualification. Native dialog APIs were exercised with test hooks; full manual acceptance of every OS dialog and installed external PDF/file handlers was not independently qualified. Local records are not encrypted or tamper-proof. Known OneDrive/UNC locations are refused; operators must avoid other sync clients.

Setup/report/backup operations are serialized and synchronous while no live capture exists. Bounded background jobs and responsiveness qualification remain prerequisites before concurrent live capture is introduced. This stage does not validate any engineering method, acceptance limit or formal standard conformity.

## Reproduction and outputs

Launch: from repository root, `.venv/Scripts/python.exe -m pylemetrics`; or run the whole `dist/PyleMetrics/` bundle using `PyleMetrics.exe`.

Tests: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp output/NEW-test-directory` (choose a fresh directory to avoid cross-identity temp ACLs). Boundaries: `.venv/Scripts/python.exe tools/check_boundaries.py`. Build: `./packaging/windows/build.ps1`. Frozen verification: `.venv/Scripts/python.exe tools/check_frozen.py`.

Synthetic source diagnostic: `.venv/Scripts/python.exe -m pylemetrics --project-smoke output/NEW-stage2-diagnostic` (must be new). Current source visual evidence: `output/stage2-final-preview/`. Initial frozen integration evidence: `output/frozen-audit-q7bzxne_/`, including `project/setup-issued-copy.pdf`, projects, ZIP and 28 project captures. Generated artifacts, project data, installers, wheel downloads and test environments are ignored by Git.

See [quick start](../../user/stage2_quick_start.md) and [project format](../../architecture/project_format.md). Stage branch: `codex/prompt-2-projects`, based on the verified Stage 1 commit. Commit/push SHA is reported in the final handover; no force push, merge, release or visibility change.

Stage 3 readiness: durable setup/storage and first activity reporting are available. Proceed with protocol models, state machine and FakeClock tests only when requested. No live physical timers have been started.

## Final verification and handover

Final Windows rebuild: PASS. Final frozen run `output/frozen-audit-_kytas05/`: PASS for all three diagnostic commands, 39 shell captures, 28 setup/report/audit/preview captures, six setup kinds, two immutable report revisions, three preview pages, external PDF copy and matching restored records/reports. SQLite runtime: 3.53.1 on CPython 3.12.14 / Windows 11 x64. Executable SHA256: `100CBCC9A0409F1DD96D78D175FC0630F3F48648128850A8595B26B57DE3B2FA` (the whole companion folder is required).

Primary suite: 35 passed. Separate locked environment: 34-case full suite passed, followed by the final added duplicate-identifier/initial-failure recovery case passing independently. Final planning links, boundary command, compilation and staged whitespace checks passed. All three pages of the packaged setup report in `output/frozen-audit-q7bzxne_/project/setup-issued-copy.pdf` were rendered and visually inspected; the native packaged preview was also inspected. Final application changes after that visual run affected validation/recovery/help text, not the report layout.

No unresolved implementation blocker for Stage 3. Clean-machine/offline/installer/physical-fault and broader performance/accessibility qualifications remain unperformed as listed above. Task source/docs/tests/build recipe are committed on `codex/prompt-2-projects`; the exact verified push SHA is included in the final response. No generated artifacts or real project data are committed.
