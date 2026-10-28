# Stage 7 - configured criteria, narrative and review

28 October 2026. PyleMetrics 0.7.0 development preview. Prompt 7 only, under the standing instruction and repository layer boundaries. All four planning documents and existing code were inspected; Stage 6 startup smoke passed before implementation. GeoPy.lePRO was not accessed/copied/modified. Fixtures are synthetic; private originals, projects, logs and builds stay out of Git.

## Delivered

- Versioned criteria registry and ordinary Results & Review forms with units, source/applicability, draft/approved attribution, explicit analysis selection, minimum evidence and user-entered limits. No numeric project acceptance limits or diameter fraction defaults. Configured SWL/stage settlement, maximum-load movement, residual/recovery, within-stage movement/rate, diameter fraction and sustained rapid-movement alert.
- Pure `assessment-1` kernels separate physical execution state, data quality, recorded plan adherence, configured performance, failure interpretation and local review/issue. Measured crossing/brackets are traceable; target fallback cannot supply engineering evidence. No smoothing, tangent fit/interpolation, exact capacity or automated remedial design.
- Deterministic comments cite values, units, limits, criterion/version/source, selection and reading IDs/reasons. Analyst text, qualitative interpretation, reference classification and unverified independent-validation references remain separate. Numerical tests and source classification do not become independent engineering validation.
- Append-only criteria/assessment/review records in existing schema 3. Frozen source/configuration/dependency versions; optimistic revisions; stale check/issue refusal; draft -> checked -> issued -> superseded with actor/role/restrictions/acknowledgement. Issued content is preserved. Central criterion and assessment/review PDF providers support existing background rendering, Preview, Save As and report register; generic report issue cannot bypass recorded assessment issue.
- [Method specification](../../engineering/methods/assessment-1.md), [user workflow](../../user/stage7_criteria.md), updated project format/README and a frozen-capable synthetic diagnostic.

## Launch / reproduce

```powershell
cd C:\Users\My_PC\Documents\ChatGPT\PyleMetrics
.venv\Scripts\python.exe -m pylemetrics
# Choose a NEW diagnostic directory:
.venv\Scripts\python.exe -m pylemetrics --assessment-smoke output/my-new-stage7-check
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe tools/check_boundaries.py
.\packaging\windows\build.ps1
.\tools\check_frozen.ps1
```

Bundle: `dist\PyleMetrics\PyleMetrics.exe`, keeping the entire directory and `_internal` together. Dependencies/lockfile are unchanged; no new runtime library is introduced.

## Checks

- **127 source tests passed** in 118.80 seconds (`output/stage7-final-audit-tests`), including 27 Stage 7 tests. Cases cover the 450/38.10/45 non-crossing boundary without automatic acceptance/capacity; measured crossing and compatible brackets; cycles/unloading/exclusions/gaps; configured SWL/stage/max-load/residual/recovery/creep; missing limits and minimum evidence; unknown/duplicate times, changing channels and measured load; sustained-rate alert versus average; unrounded tolerance boundaries; separate reference classification and analyst text; write failure; stale review/issue refusal; superseded/stale PDF issue-path refusal; preserved issued copies; and review-chain order under injected entry-clock rollback. No real Windows clock was changed.
- Architecture boundaries, `pip check`, planning-document links and staged diff checks passed. Line-ending normalization warnings are harmless and are not build/test failures.
- Fresh native workflow `output/stage7-release-ui` passed one criterion/two revisions, one assessment/two revisions, two review records, two registered PDFs, 16 captures, stale-state preservation, reopening and consistent backup/restore. Actual views inspected at 1440x900, 1280x720 and 900x600: criterion form, separate outcomes, generated comments, analyst interpretation and review/issue. Irrelevant criterion fields are hidden; small-window scrolling keeps the relevant controls usable.
- Native Qt PDF preview passed with four assessment pages. Poppler rendered and visual inspection covered all four assessment pages and the one-page criterion report; values, IDs, distinct classifications, attribution, current/cutoff review state, units, tables, footers and pagination are readable without clipped evidence. Activity templates remain basic; complete report-template design belongs to Stage 8. Poppler's existing `Symbol` display-font diagnostic was emitted; rendered text remained readable. Export/copy bytes were verified; interactive native Save As cancellation/overwrite was not manually re-exercised in Stage 7.
- Windows packaging recipe succeeded; final source refresh also succeeded. An intermediate archive check correctly rejected a bundle made before the precision correction; rebuilt artifacts alone were accepted. The final executable archive matches **53 source modules**. All **eight frozen workflows passed** from a separate working directory: packaging spike, shell/startup, managed project, protocol, live capture, historical import, analysis, and criteria/review. Fresh evidence: `output/frozen-audit-hb4x7v_d`. Frozen Stage 7 independently passed the synthetic 38.10/45 finding, separate not-evaluated performance, local review/issue and preserved comments, PDF/preview, stale state and backup/restore. Existing native chart/formula-cache packaging checks remain passing.
- Final executable SHA256: `0CB9D0D6B62235ADFC888DDDFA182D84C323C54A467382C5E2A6ADF360EA06B2`. Complete bundle: ignored `dist/PyleMetrics`. Source, tests and documentation only are committed; no builds, client originals or real projects.

## Unperformed / limitations

No independent engineering/standards approval, tangent fitting validation, real field trial, hardware disk-full/power-loss, clean offline Windows VM, installer/signing/upgrade qualification, high-volume performance or full accessibility/DPI qualification. Local attribution is not an authenticated signature. Controlled save failure is not a power-cut test. Source-derived schedules and catalogue references do not establish standards conformity. No whole-test acceptance or exact ultimate capacity is inferred from the synthetic diameter case. Full Stage 8 report templates/XLSX integration remain deferred.

## Repository / next stage

Branch `codex/prompt-7-criteria`, based on Stage 6 commit `1628811c799950e910b5ecc9578ebe3cc8f0d4b7`. Intended remote: `https://github.com/aakeula/PyleMetrics.git`; fresh GitHub metadata confirmed private visibility and push permission. Commit/push and remote SHA are reported in the completion message; no force push, merge, tag or release. Ready for Prompt 8 within these stated qualification limits.
