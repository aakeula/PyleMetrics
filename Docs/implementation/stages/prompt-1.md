# Prompt 1 - actual verification record

27 October 2026. Development preview 0.1.0. Scope: bootstrap, native interface shell, packaging/export spike only. No GeoPy.lePRO files were read, copied or changed.

## Environment and implementation

Initial workspace contained four untracked planning documents, an unborn local master and confirmed PyleMetrics origin. Remote inspection found initial main commit d588e9fe12cdf5a27cfd41fe0b2e3294b16472ce; stage branch is based on that history. Planning files retain their supplied Docs/Product casing; companion Markdown links now resolve from their actual folders.

Windows 11 x64 build 22621; bundled CPython 3.12.14; no python/py on PATH. CIM hardware inspection was denied, so CPU/RAM and performance targets are not qualified. Exact packages are pinned in requirements.lock. Local .venv was created for this project. Upstream compatibility sources and selection rationale are in ../../architecture/decisions.md.

Created src/pylemetrics with domain snapshot, application demo DTOs, presentation components/pages, infrastructure export spike and bootstrap composition. Frozen entry points use freeze_support. Package resource theme is loaded through importlib.resources. Native routes: Start plus all eleven requested project routes. Navy/teal, read-only unit-labelled gauges, disabled future actions, fixed mock clocks, synthetic table/curve, scrollable content and no fake save success.

## Verification

| Check | Actual result |
|---|---|
| Source pytest | PASS: 7 cases: four import boundary rules, planning links, export snapshot/chart/cache/PDF agreement and all shell routes/unavailable actions |
| pip check | PASS: no broken requirements |
| compileall | PASS |
| UI captures | PASS: all 12 routes rendered at 1440x900, 1280x720 and 900x600; live bottom captures include table/plot/checklist |
| Visual review | Start and live top/bottom inspected at these sizes. Readable, scrolling reaches lower content; axis label overlap found and fixed |
| PDF | One-page ReportLab sample reopened with pypdf; rendered by Poppler and visually inspected; no clipping. Poppler emitted a Symbol display-font warning, with no observed effect on sample text |
| XLSX | Reopened formula and data-only views: E12 = AVERAGE(A12:D12), cached 0.24; native scatter XML and exact numeric ranges verified; chronological loads 0,50,100,50,0 retained |
| Actual Excel | PASS: installed Excel 12.0 COM: one native chart; formula value 0.24 before and after CalculateFullRebuild. ExportAsFixedFormat worksheet rendered and inspected |
| PyInstaller | Initial one-folder Windows x64 build succeeded; final build and frozen smoke outcomes recorded below |
| Git diff | Checked before commit; generated samples/builds excluded |

Exploratory failures: sandbox network denied downloads/Git until approved execution; first Qt import failed after overlapping optional Qt packages were removed, repaired with clean Essentials/shiboken reinstall; first spec used incorrect relative entry path, fixed to resolve from SPECPATH; Excel COM denied sandbox logon session, passed in approved execution. These are not unresolved failures.

## Limits and unperformed checks

No clean Windows machine, installer, signing, offline machine isolation, upgrade/uninstall, Windows 100-200% DPI/high-contrast qualification, independent engineering review, real field test, long-duration timing, performance workload or recovery/disk fault tests. No manual keyboard/number-pad end-to-end capture test: capture is unavailable. Native keyboard focus styles exist, but full accessibility qualification is outstanding. Fresh-environment reinstall of the complete lock is not separately performed. Screenshots are Qt widget captures, not an independent physical display inspection. Excel 12.0 coverage does not establish all modern Excel/viewer compatibility.

No persisted activities exist yet, so no activity-report registry or issuance claim. Synthetic CLI exports are packaging diagnostics only. No production settlement function, SQL, authoritative clock, timer, physical-control action, acceptance criterion or capacity interpretation exists.

## Artifact locations and reproduction

Run commands in README.md. Source screenshots: output/ui/. Sample exports: output/spike/. Frozen outputs: dist/PyleMetrics/ (keep entire folder). Build diagnostics: build/pylemetrics/. All generated outputs are ignored by Git. Package is unsigned and a development preview.

Prompt 2 readiness depends on the final rebuilt frozen smoke checks: durable projects, setup forms and first persisted activity report. Live timing remains deferred until storage is ready.

## Frozen runtime correction

Initial packaged QtWidgets startup failed because PyInstaller selected the development Python runtime ICU 78 DLL (suffixed exports) instead of the Windows ICU ABI expected by Qt. Excluding the incompatible development ICU files resolved it. The Windows spec now records this exclusion and explicitly includes the resource package. After applying the recipe correction, frozen checks passed: process exit 0 for exports and UI, 39 screenshots, all routes at three sizes, native numeric extension, PDF, XLSX cache and chart ranges. Final recipe rebuild is verified separately below. The earlier failed startup log may remain under %LOCALAPPDATA%/PyleMetrics/startup-error.log; it records the earlier failure, not a current failure.

No Git identity was configured. The stage commit uses the explicit agent identity Codex <codex@openai.com> for that command only; user/global configuration is unchanged.

## Final recipe verification

PASS: final PyInstaller rebuild completed from the corrected spec, followed by `tools/check_frozen.py` with exit 0. Both frozen diagnostic commands exited 0; independent PDF/XLSX assertions passed; 39 frozen screenshots were produced. Frozen live bottom screenshot visually inspected. No manual DLL removal is needed with the final recipe. EXE SHA256: 36168557295B8491B8DA512600C795A616800256EDB69CFE10CF4E7EBA5F45CD (whole one-folder bundle is required).

Final source checks: 7 pytest cases passed; pip check and compileall passed; Excel assertion script passed; staged diff whitespace checked after removing supplied Markdown trailing spaces. The build warning file contains optional/platform imports and NumPy dynamic names; the exercised Qt/numeric/PDF/XLSX paths pass, but unexercised optional providers are not qualified.

Prompt 2: READY for durable project/setup work. No implementation blocker remains for that stage. Clean-machine and distribution qualification remain outstanding. Branch: codex/prompt-1-bootstrap, preserving origin/main initial commit. Commit/push identity and verified remote SHA are reported in the stage handover; no release, merge, visibility change or force push is performed.

## Subsequent completion audit

See [Prompt 1 audit](prompt-1-audit.md) for the follow-up corrections and current verification. Earlier seven-test and unperformed fresh-environment/keyboard statements above describe the original build; the audit supersedes them with current results.
