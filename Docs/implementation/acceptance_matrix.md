# Acceptance matrix — Stage 9

Scope: [PRD acceptance conditions](../Product/PyleMetrics_PRD.md), development preview 0.9.0. “Automated” means synthetic software evidence, not independent engineering validation or a field trial. [Stage 9 record](stages/prompt-9.md) gives actual runs and hardware; prior stage records retain their own evidence. A release requires the outstanding gates below.

| ID | Current evidence | Status / remaining gate |
|---|---|---|
| AC-01 | Windows frozen startup and export diagnostics | Clean/offline supported Windows installation without developer tools **unperformed**; installer/signing/upgrade/uninstall are Stage 10 |
| AC-02 | Protocol kernel tests: gap/checkpoint resolution and zero recovery | Automated regression; no blanket conformity assertion |
| AC-03 | Explicit five-minute-unloading user variant, separate physical events | Automated regression; not relabelled as a standard requirement |
| AC-04 | FakeClock 180/181 seconds and separate inter-cycle rest | Automated regression; procedural deviation only |
| AC-05 | Late/additional/missed slots preserve anchors and history | Real SQLite plus simulated time; native overdue/correction audit |
| AC-06 | Midnight, wall-clock jumps, refresh gap, restart session, interrupted writes | Automated/FakeClock plus actual abrupt child-process exits before/after commit; physical sleep/resume/power-cut trials **unperformed** |
| AC-07 | Pure Decimal arithmetic/unit/baseline/exclusion cases | Numerical regression and independent arithmetic examples; no independent field-instrument validation |
| AC-08 | Synthetic Arowojobe/CHARVET layouts, source discrepancies, raw/formula/cache provenance | Automated import regression; no confidential originals committed |
| AC-09 | Chronological cycles, repeated-load endpoint and reviewed overrides | Automated analysis/point-navigation/export checks; no smoothed invented curve |
| AC-10 | Synthetic 450 mm / 38.10 mm / 45 mm non-crossing | Automated arithmetic/assessment regression; no automatic pass or ultimate capacity |
| AC-11 | Missing limits/evidence, configured applicable outcomes, deterministic reasons | Automated assessment/review regression; limits are project inputs |
| AC-12 | Capture during transitions/warnings/overdue and background work | Native Qt workflow and real persistence; no automatic equipment operation |
| AC-13 | Immutable PDF/XLSX agreement, formulas/caches/chart ranges/print inspection | Stage 8 native Excel/print inspection plus Stage 9 regressions/frozen diagnostics; current large-report evidence in Stage 9 record |
| AC-14 | Activity providers, native preview/actions, central register and paged cutoffs | Automated native handlers/diagnostics; not every OS file-dialog click manually observed |
| AC-15 | Consistent snapshots, issued hashes, staged recovery, streamed backup/restore | Automated real files/SQLite; corrupt archives and injected expanded-size boundary rejected |
| AC-16 | SQLite read-only mode, transaction-trigger failure, injected ENOSPC/worker failure | Actual Windows exclusive-share denied replacement and abrupt process exits retain previous bytes; physical disk-full/power-cut **unperformed** |
| AC-17 | QTest decimal/keypad/Enter/Ctrl+Enter, duplicate keys, focus, 1280x720/900x600, 150% process scaling, high contrast/accessibility names | Automated native Qt plus visual inspection; actual Windows scaling transitions, physical keypad and screen-reader session **unperformed** |
| AC-18 | Source comments/reference classification separated from numerical and independent evidence | Automated source/criteria/report lineage regressions; independent engineering review still outstanding |
| AC-19 | Versioned source/custom profiles, configured procedure/criteria, explicit departures | Existing protocol/criteria behavior preserved; no new limits or false approvals |
| AC-20 | Task-scoped branch, source/tests/docs, Windows build and private remote verification | Exact final commit/push in Git and Stage 9 completion response; no release/tag/merge |

Reference workload and timing targets are separate performance gates, measured on declared hardware rather than inferred from small fixtures. A passed synthetic kernel test is not an adopted standard clause, source-report classification or independent engineering validation.
