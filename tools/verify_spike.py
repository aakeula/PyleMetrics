"""Verify outputs made by the frozen executable without importing application code."""
import sys
from pathlib import Path
from openpyxl import load_workbook
from pypdf import PdfReader

folder = Path(sys.argv[1])
formula = load_workbook(folder/'synthetic-spike.xlsx', data_only=False)
cached = load_workbook(folder/'synthetic-spike.xlsx', data_only=True)
assert formula.active['E12'].value == '=AVERAGE(A12:D12)'
assert abs(cached.active['E12'].value - .24) < 1e-12
assert len(formula.active._charts) == 1
chart = formula.active._charts[0]
assert chart.series[0].xVal.numRef.f == 'Synthetic!$A$5:$A$9'
assert chart.series[0].yVal.numRef.f == 'Synthetic!$B$5:$B$9'
assert [cached.active.cell(row, 1).value for row in range(5,10)] == [0,50,100,50,0]
text = PdfReader(folder/'synthetic-spike.pdf').pages[0].extract_text()
assert 'SYNTHETIC-SPIKE-001' in text and '0.240 mm' in text
print('Frozen PDF/XLSX snapshot, formula cache, native chart and ranges: PASS')
