# Acceptance matrix — Stage 10 development preview

Scope: [PRD acceptance conditions](../Product/PyleMetrics_PRD.md), development preview0.10.0, application code commit `ac0b7f5850458f15ea42b3cea2fe333b5f614bef`, final build commit `37a87e1332b5594164316b142f7eb2495fdb3be1` (offline guide layout correction, unchanged application code). “PASS” below applies to the named software check, not independent engineering approval or a whole field trial. “UNPERFORMED” remains open; “FAIL against target” is retained rather than averaged away. [Stage10 actual results](stages/prompt-10.md), [Stage9 hardware/performance](stages/prompt-9.md), [reproduction](../release/clean_windows_qualification.md). Final documentation follows the build commit without changing application code/recipes. Evidence directories are ignored and contain only synthetic projects/artifacts. CI evidence, when run, is named by its exact Git SHA; a recipe is not a CI pass.

Stage10 source suite: `output/stage10-tests.xml` / `.log`, **149 passed**,253.61s. Full profile evidence: `output/stage10-profiles/result.json` and `export-verification.json`; separate real awake clock: `output/stage10-awake/result.json`. Actual installer/frozen outcomes and hashes are in the Stage10 record; pending checks are not inferred from source tests.

| ID | Current evidence | Status / remaining gate |
|---|---|---|
| AC-01 | Ten frozen diagnostics; versioned x64 installer; installed alarm/three profiles/report workflow; portable0.9 upgrade, reinstall, running-app and project-destination refusals, uninstall/data preservation | PASS development-workstation scope. Clean/offline supported Windows without developer tools, cross-version installer upgrade, signing and redistribution entitlement **UNPERFORMED / unresolved** |
| AC-02 | `test_stage3.py`, full-duration Arowojobe18stages/76slots, gaps/checkpoints/zero recovery | PASS synthetic. No blanket conformity assertion |
| AC-03 | Explicit user variant13stages/63slots, CHARVET custom13/85, separate physical events | PASS synthetic. Observed59-minute spans are not mandatory holds; variant remains labelled |
| AC-04 | `test_stage3.py`, full profiles180/181s, separately chosen7-minute rest | PASS synthetic;181s is procedural deviation only |
| AC-05 | `test_stage4.py`, native operator smoke, late/additional/missed slots and correction history | PASS real SQLite + simulated time; short actual awake overdue observation separate |
| AC-06 | `test_stage3/4/9.py`, full profiles across midnight, restart/clock jumps/refresh gaps | PASS software/FakeClock and actual abrupt child exit. Physical sleep/resume/power cut **UNPERFORMED** |
| AC-07 | `test_stage4/7.py`, full-profile four-channel mean0.010015mm and explicit2.5kN/bar calibration | PASS numerical regression; independent field-instrument validation **UNPERFORMED** |
| AC-08 | `test_stage5.py` synthetic adapter/source-flag/rollback/amendment cases; frozen import smoke | PASS synthetic source compatibility. Client originals excluded from Git/CI; no new private-original qualification claim |
| AC-09 | `test_stage6.py`, frozen analysis smoke, three complete chronological/direct datasets | PASS known cases/repeated200 endpoint/manual overrides/source navigation; no smoothing/virgin-loading claim |
| AC-10 | `test_stage7.py` and frozen assessment smoke:450mm/38.10mm/45mm non-crossing | PASS arithmetic/claim boundary. No automatic pass or ultimate capacity |
| AC-11 | `test_stage7.py` missing limits/evidence, configured outcomes and deterministic narrative; three full-profile reviews | PASS synthetic. Limits remain project inputs; independent applicability/engineering review **UNPERFORMED** |
| AC-12 | `test_stage4/8/9.py`, native operator and background report/import/backup checks | PASS software responsiveness under exercised work; full-backup capture outlier retained below. No equipment automation |
| AC-13 | `test_stage8.py`; six full-profile paired exports independently reopened; actual Excel12.0 recalculation and print PDFs for all3 complete workbooks | PASS values/caches/native charts/snapshot identities/print settings. Selected PDF/worksheet pages visually inspected; all-page/all-Excel-version qualification **UNPERFORMED** |
| AC-14 | `test_stage2/8/9.py`, native previews/register/actions/cancellation/overwrite/failure/paged cutoffs | PASS native Qt handlers/diagnostics; every physical OS-dialog action **UNPERFORMED** |
| AC-15 | `test_stage2/8/9/10.py`; all3 full-profile attachments/revisions/issued reports/reopen/backup/restore | PASS real files/SQLite. Corrupt/traversal/checksum/duplicate archives and injected size boundary rejected; periodic auto-backup incomplete |
| AC-16 | `test_stage2/4/5/8/9.py`: actual read-only/abort-trigger/share-denied/abrupt exit; injected ENOSPC/worker/oversize limit | PASS named actual/injected cases; prior committed data preserved. Physical disk-full/power-cut **UNPERFORMED** |
| AC-17 | Native QTest keypad/Enter/Ctrl+Enter/duplicates/focus,1280×720/900×600,150% process-scale/high contrast/accessibility names | PASS exercised native Qt + selected visual QA; physical keypad, OS DPI transitions and screen-reader session **UNPERFORMED** |
| AC-18 | `test_stage7.py`, report narrative lineage; profile/method register distinguishes evidence classes | PASS separation. Independent engineering review **UNPERFORMED** |
| AC-19 | Versioned source/custom profiles, explicit maximum confirmations/departures; full-duration three-profile exercise | PASS software provenance/configuration. Licensed clause/adoption review **UNPERFORMED**; no numeric default limits or false approval |
| AC-20 | Task branch `codex/prompt-10-qualification`, source/tests/docs/recipes, freshly confirmed private PyleMetrics remote | Final commit/push verification in Git and completion response. No tag/release/merge/visibility change. Manual Windows CI recipe added; remote run **UNPERFORMED** |

Reference workload and timing targets are separate performance gates, measured on declared hardware rather than inferred from small fixtures. A passed synthetic kernel test is not an adopted standard clause, source-report classification or independent engineering validation.

| Performance / qualification gate | Actual evidence | Status |
|---|---|---|
| First visible selected10000-reading page after project open <=2s | Stage9 declared workstation1.547s | PASS measured scope |
| Total cold open with1GiB attachment verification | Stage9 separate cold integrity3.695s | Measured limitation; the <=2s first-visible target does not establish sub2s total cold startup |
| Normal capture<=500ms | Stage9 normal20samples max247.06ms | PASS measured samples |
| Capture while full backup<=500ms | Stage9 30samples max526.63ms | FAIL one sample under combined I/O |
| Representative1000-reading paired report<=30s | Stage9 native13.027s, largest UI probe gap697.71ms | PASS measured scope; not a field alarm certification |
| Awake countdown/due indication<=1s | Stage10 real5.109s probe, overdue31ms, Qt pre-alert/due dispatch2.110/3.110s | PASS short awake observation; speaker audibility/full shift/sleep **UNPERFORMED** |
| Workload100×10000observations+1GiB evidence | Stage9 bulk-seeded capacity and consistent backup/restore | PASS volume scope; not one million attended acquisitions |
| Clean offline Windows11, upgrade/uninstall, no developer tools | No clean target provided; exact reproduction guide supplied | UNPERFORMED |
| Supervised pilot / production engineering acceptance | No independent reviewer/field qualification | UNPERFORMED; development preview only |
