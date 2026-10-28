# Dependency and export decisions

27 October 2026. Python 3.12.14 x64 / Windows 11 build 22621. Exact installed versions are in requirements.lock; runtime constraints are in pyproject.toml. Chosen through documentation and the local Windows build, not by an assumption of universal compatibility.

- PySide6 Essentials 6.12.0: native Qt Widgets and bundled Qt binaries; Python 3.12 meets the documented Python 3.10+ requirement. https://doc.qt.io/qtforpython-6/gettingstarted.html
- NumPy 2.5.4: prove a native numeric extension is included; no production settlement kernels yet.
- XlsxWriter 3.3.0: sole XLSX writer, native XY scatter and explicit cached formula results. It does not calculate formulas itself. https://xlsxwriter.readthedocs.io/faq.html and https://xlsxwriter.readthedocs.io/working_with_charts.html
- ReportLab 5.1.0: PDF generation from the same frozen synthetic snapshot. https://docs.reportlab.com/install/Installation/
- openpyxl 3.1.5 and pypdf 6.21.3: developer-only reopen checks.
- PyInstaller 6.22.3 one-folder Windows build. https://pyinstaller.org/en/stable/requirements.html

The export path calculates the sample mean in Python and writes both the formula and cached value. Excel may recalculate on opening; caches do not replace its calculation engine. Only the sample AVERAGE formula has been qualified here. No claim for all Excel versions/viewers, future formulas or arbitrary imported workbook formulas. No macros/external workbook links are generated. The fixed synthetic values are not source-client observations.

First Qt startup failed after uninstalling overlapping optional Qt distributions. Reinstalling Essentials and shiboken repaired it. A fresh environment from the final lock is the reproducibility check; do not reproduce the exploratory installation sequence.

No SciPy, Matplotlib, storage adapter or timing service is needed for this stage. Add them only when their feature arrives. Report contracts and registry implementation begin with the first persisted activity in Prompt 2; this spike is deliberately separate.

Frozen-runtime finding: the Codex development Python directory ships ICU 78 with suffixed exports (for example u_strToLower_78). Qt 6.12 imports the Windows system ICU unsuffixed ABI. PyInstaller initially selected the incompatible development DLL, causing a packaged-only QtWidgets import failure. The spec excludes icuuc/icuin/icudt from collected binaries; supported Windows 11 supplies system ICU. The frozen app then passed all three-size route captures and export verification. This is a Windows 11 recipe, not a portability claim to older Windows.

Stage 2: SQLite through the Python standard library; `Connection.backup` creates consistent DB snapshots rather than copying a live WAL database: https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup . Native PDF preview uses matching PySide6-Pdf 6.12.0.140 with QPdfDocument/QPdfView: https://doc.qt.io/qtforpython-6/PySide6/QtPdfWidgets/QPdfView.html . tzdata 2026.5 supplies offline IANA timezone data on Windows; both new dependencies have tested-wheel hashes in requirements.lock and are included in the Windows recipe. Existing XLSX/numeric/export choices remain unchanged.

Stage 3 (28 October 2026): no new dependencies or lock changes. Standard-library aware UTC/monotonic clocks and a session ID implement the clock port; FakeClock exercises long holds without wall-time waits. Protocol/execution revisions use the existing append-only schema 2 envelope. Schedule previews are plans with unknown physical load-change time, not asserted physical events. Clock-aligned observations are resolved from the selected local timezone. Readings never advance an automatic pump or shift anchored deadlines. PDF/CSV share a registered immutable protocol snapshot; production XLSX remains on the established XlsxWriter path in Stage 8. Source-profile values follow the PRD table, while provisional CHARVET planning durations require explicit project confirmation. See [Stage 3 record](../implementation/stages/prompt-3.md).
