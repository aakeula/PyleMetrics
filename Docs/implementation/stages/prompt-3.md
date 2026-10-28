# Stage 3 - protocols, schedule resolution and timing services

28 October 2026. PyleMetrics 0.3.0 development preview. All four planning documents and the repository standing instruction were read. Scope is Prompt 3 only. No GeoPy.lePRO code/client originals were copied or modified. All committed fixtures and generated demonstrations are synthetic.

## Implemented

- Native resizable Protocol workspace with new/saved version selection, test linkage, source/custom starter, editable cycles/branches, absolute kN targets, hold minutes, successive-gap/checkpoint/clock-aligned patterns, notes, preview anchor/timezone, rest and editable default-180-second turnaround settings. Resolve displays entered pattern plus stage/overall elapsed and full dated wall times. Save requires author, explicit current maximum/every peak-hold confirmation and a basis; corrections require reason/expected version. Failed saves preserve draft fields. Target scales are checked against saved SWL and planned maximum, separate from unavailable actual/failure loads.
- Arowojobe matches PRD section 7.2: initial zero 10 min; cycle 1 loading 25/50/75% then 100% peak; cycle 2 reloading 100/125% then 150% peak; 30-min intermediates, 360-min peaks, 10-min short unloading, 60-min zero recovery. Peak elapsed checkpoints 0,5,15,30,60,120,180,240,300,360; loading 0,5,15,30; unloading 0,5,10; zero recovery 0,5,15,30,60. Inter-cycle rest is a separate user setting, default zero; the source's observed 46 minutes is not made a requirement.
- CHARVET source-derived chronological 0/25/.../150/.../0% load plan and ten-minute clock-aligned pattern, with **provisional custom 60-minute holds** requiring confirmation. A 14:41 target resolves 14:50 through 15:40 observations (9...59 minutes) without defining a required 59-minute hold or universal ASTM overnight peak duration. The separately labelled user variant adopts editable short unloading holds of 10 min with 5/5 gaps, then zero recovery of 60 min with 5/10/15/30 gaps, explicitly replacing the historical clock-aligned source pattern. Exact original-source import/replay remains Stage 5.
- Pure Clock/FakeClock contracts, system UTC/monotonic/session adapter, anchored Scheduler, physical-event reducer and application Execution service. Events distinguish peak observation complete, unloading begun and next target reached. Turnaround is peak-complete -> unloading-begun; next-target delay is separate. Exactly 180 seconds passes the configured procedural rule; 181 exceeds it. No geotechnical classification follows from this. Rest and reminder pause do not alter physical anchors.
- Protocol and execution use the existing immutable schema-2 revision/activity transactions, not an unnecessary SQL migration. Execution freezes protocol ID/version/configuration, persists resolved offsets with target anchors and replays its event prefix. Bootstrap injects the concrete system clock; services accept FakeClock in tests. A failed persistent write never advances state or consumes a slot. Duplicate event IDs, stale saves, skipped stages/wrong cycles and invalid transitions are refused. New process/session and wall/monotonic divergence remain explicit uncertainties; interrupt/reconcile preserves old anchors rather than inventing elapsed time. Reminders are suppressed while uncertain. Runtime API is not connected to Live Test widgets in this stage.
- Real protocol PDF with configuration identity/version/status, peak confirmation, source/custom notes, full resolved table and scope warning. Central report register, native Qt PDF preview, issue revisions, Save As/Open/Show in folder reused. CSV export uses that registered artifact's identical immutable schedule/configuration; later edits cannot change issued snapshots. CSV is the Stage 3 table path; production XLSX remains Stage 8. Backups/restores include new revisions and reports automatically.
- No added dependencies: existing Windows wheel hash lock remains unchanged. Package metadata is 0.3.0. Boundaries, freeze-safe entry points, resource loading and bundled timezone data retained.

## Performed checks

| Check | Actual result |
|---|---|
| Pre-change startup | PASS: native `--smoke output/stage3-before-ui`, 39 route captures |
| Pre-change tests | PASS: 35 tests |
| Stage 3 + regression tests | PASS: 57 tests against final source (`output/stage3-variant-final-tests`, 25.03 s) |
| Architecture / compileall / pip check | PASS |
| Simulated long test | PASS: complete two-cycle Arowojobe state sequence, six-hour holds advanced instantly; no real-hour wait |
| Source-profile contracts | PASS: exact Arowojobe cycles/holds/peak checkpoints; gaps versus checkpoints; CHARVET clock-aligned offsets and separate five-minute variant |
| Timing / physical endpoints | PASS: 180/181-second unloading-start boundary, editable 240-second boundary, separate next-target delay, midnight, reminder pause, late/additional/missed observations, duplicate event refusal |
| Discontinuities | PASS: simulated wall clock jump/new process identity produce uncertainty; explicit interrupt/reconcile preserves anchors; no automatic resumed elapsed claim |
| Durable storage | PASS: reopen/revision preservation, issued snapshot unchanged after correction, backup/restore, query-only DB failure without state advancement, frozen protocol unaffected by later revision |
| Native editor | PASS: confirmation/refusal, save failure retains entered text, corrected revision; source diagnostic `output/stage3-final-ui` creates 3 plans / 1 report / 28 captures / backup+restore |
| Window sizes | PASS: actual 1440x900, 1280x720, 900x600 sizes asserted; top/stage/resolved areas captured for all 3 profiles; horizontal/vertical scrolling available; representative captures visually inspected |
| Protocol PDF | PASS: final frozen PDF reopened, all 5 pages rendered with Poppler and visually inspected; native Qt preview inspected |
| Windows bundle | PASS: final PyInstaller Windows 11 x64 build and all four frozen diagnostics from outside the source directory |

Reproduction in repository PowerShell:

```powershell
.venv/Scripts/python.exe -m pytest --basetemp output/my-new-stage3-tests -p no:cacheprovider
.venv/Scripts/python.exe tools/check_boundaries.py
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m pylemetrics --protocol-smoke output/my-new-stage3-check
./packaging/windows/build.ps1
./tools/check_frozen.ps1
```

Use new diagnostic/temp paths on this workstation: sandbox and interactive-user temp ACLs can differ. Build/evidence/projects remain ignored and must not be committed. Full source/build correspondence and push verification are recorded after final checks.

## Limits and unperformed checks

- No live operator capture/timers, raw gauge records, calculations, pump control, source-client import or engineering interpretation. Runtime event API is a Stage 3 foundation; Stage 4 must connect responsive capture, independent worker jobs, acquisition/entry correction flows and recovery UI.
- FakeClock validates algorithms and persisted lineage; it does not prove real unattended hours, Windows alarms, actual sleep/resume detection, hardware timing, DST policy for every IANA zone, or physically attended tests. Two-second UTC/monotonic divergence is an uncertainty signal, not an engineering acceptance tolerance. Within-session clock changes suppress reminders; restart elapsed remains unknown rather than guessed from wall time.
- No new clean-machine/offline VM installation, installer, signing, release, power-cut/disk-full hardware tests, reference-load throughput, Windows DPI/high-contrast/full screen-reader qualification, every OS dialog/external viewer, or non-Latin font qualification. Existing Stage 2 fault-injection and backup checks remain regression coverage, not hardware-loss certification.
- Actual Excel COM recalculation was not repeated in Stage 3. The unchanged Stage 1 Excel sample's native scatter chart, formula/cache and ranges were reopened independently during frozen checks; this does not qualify arbitrary Excel formulas/viewers.
- Planning resource caps (200 stages, one year per hold, 10000 entered intervals and 50000 resolved rows) protect the desktop and are not field workload qualification. Event prefixes and whole-activity snapshots grow with each revision; high-volume capture/storage performance is unqualified. Current report/backup operations are synchronous and must be isolated from live capture before use in Stage 4.
- No standards approval or universal BS/ASTM hold/acceptance criterion is claimed. Local reviewed-plan/issued status is not independent engineering review, authentication or signing. CHARVET durations and inter-cycle rest require the adopted project's decisions. Full standards conformity and supervised field qualification remain later gates.

## Final verification and Git

Final frozen evidence: ignored `output/frozen-audit-j8bu3ood`. All four diagnostics passed: synthetic PDF/XLSX spike (independent chart/formula-cache/range check), 39 shell route captures, 28 setup/report captures plus backup/restore, and 28 protocol captures plus 3 plans, 1 issued report, 5-page native preview and backup/restore. Actual final frozen captures at 1440x900, 1280x720 and 900x600 were inspected, including the native PDF preview. All five final protocol PDF pages were rendered and inspected for readable rows, full dates, repeated headers and footers. Poppler emitted a missing Symbol display-font notice; the rendered Latin-text document had no visible missing glyphs or clipping. Source tests, boundaries, compileall, pip check, all relative Markdown links and diff whitespace check passed. No additional source changes followed the final build.

Final executable: `dist/PyleMetrics/PyleMetrics.exe`, SHA256 `8CBBA6865AF44EE8878E44E9100CE732FA9331A74DF95220CDCA8A2EA1AB4831`. Keep the complete folder including `_internal`. The bundle is local development evidence, not a published installer/release. Dependency lock remains unchanged; editable package metadata was refreshed successfully to 0.3.0.

Stage branch: `codex/prompt-3-protocols`, based on Stage 2 `5aa87c2`. Origin was verified through local Git configuration and GitHub repository metadata as private `aakeula/PyleMetrics` with push permission. Commit task source/docs/tests only; generated builds, projects, images, logs and artifacts stay ignored. The handover reports the resulting commit and verified remote ref after the stage push. No force push, merge, release/tag or visibility change is authorized or performed.

Ready for Prompt 4's live operator integration on this foundation. Production/field readiness remains constrained by the unperformed checks above, especially responsive capture/background work and real Windows timing/recovery qualification.
