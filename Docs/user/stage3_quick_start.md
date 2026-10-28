# Protocol planning - Stage 3

Launch from the repository in PowerShell:

```powershell
.venv\Scripts\python.exe -m pylemetrics
```

Alternatively build with `.\packaging\windows\build.ps1` and run `dist\PyleMetrics\PyleMetrics.exe`, keeping its `_internal` folder beside it.

1. Create/open a local `.pmetrics` project. Save a pile and test in Setup, including SWL and planned maximum test load. Open Protocol.
2. Select the saved test, then load a starter as a new plan. Its kN target scale uses that test's saved SWL. The initial editor before selecting a test uses a labelled synthetic 200 kN scale; reload after selecting the intended test. Save refuses a mismatched scale or targets above the saved planned maximum.
3. Edit cycle, branch, target kN, hold minutes, reading pattern and its intervals. Supported branch values are `initial`, `loading`, `peak`, `unloading`, `zero_recovery`. Patterns are `gaps`, `checkpoints`, `clock_aligned`. Clock-aligned patterns require a note and one spacing of 1, 5, 10, 15, 30 or 60 minutes. Add/remove rows to define a custom chronological plan.
4. Enter preview start with a full date and UTC offset, and the project's IANA timezone. Set separate inter-cycle rest minutes and maximum turnaround seconds (default 180). Set the source/custom planning basis. Draft and reviewed-plan are local planning states, not standards approval.
5. Resolve Preview. Review the entered intervals, stage elapsed, overall elapsed, full wall times, overall maximum hold and **each peak-load hold**. Enter a confirmation basis, resolve again after configuration edits, and explicitly check confirmation. Enter author and Save. Corrections load a saved plan and need a reason; each save preserves prior versions and activities. Unsaved entries survive a save failure.
6. Create Saved Protocol PDF exports the selected saved version, excluding unsaved editor changes. In Reports select its activity for draft/issue generation; select a registered artifact for native Preview, Save As, Open, Show in folder or **Save protocol table as CSV**. CSV uses that artifact's frozen configuration and schedule, so later edits cannot change it. Previous issued bytes remain immutable. CSV is the Stage 3 table format; production XLSX protocol reporting remains Stage 8.

Arowojobe uses the exact planning table in the [PRD](../Product/PyleMetrics_PRD.md): initial zero 10 min; cycle 1 loading 25/50/75% and 100% peak; cycle 2 reloading 100/125% and 150% peak; 30-minute loading, 360-minute peaks, 10-minute short unloading and 60-minute zero recovery. Peak elapsed checkpoints are 0,5,15,30,60,120,180,240,300,360 minutes. Inter-cycle rest defaults to zero and must be chosen separately; the observed 46-minute source gap is not a requirement.

CHARVET offers source-derived chronological load increments and ten-minute clock-aligned observations with explicitly **provisional custom 60-minute holds**. After a 14:41 target, observation times 14:50 through 15:40 resolve to offsets 9 through 59 minutes. This does not turn an observed 59-minute span into a standard-required hold or establish a universal overnight peak duration. Set the adopted project's hold durations and confirm them. The labelled five-minute unloading user variant replaces source unloading with editable 10-minute short holds at elapsed 0,5,10, and a 60-minute zero recovery at elapsed 0,5,15,30,60. These are user planning rules, not the historical CHARVET pattern. Original-source replay/import belongs to Stage 5.

Preview assumes instantaneous target transitions; it cannot predict physical ramp time. Runtime deadlines anchor to operator-confirmed targets. Turnaround is peak observation completion to **unloading begun**, not next target reached or an inter-cycle rest. Exceeding it is a procedural deviation, never geotechnical failure. There are no live operator controls, pump commands, generated readings or engineering conclusions in Stage 3.

See [verification and limits](../implementation/stages/prompt-3.md).
