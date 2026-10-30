"""Run frozen diagnostics and verify generated evidence."""
import subprocess
from pathlib import Path
import sys
import tempfile

import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--exe',type=Path)
args=parser.parse_args()
root = Path(__file__).resolve().parents[1]
from verify_frozen_source import verify
exe = (args.exe or root/'dist/PyleMetrics/PyleMetrics.exe').resolve()
verify(root,exe)
output_root = root/'output'
output_root.mkdir(exist_ok=True)
# Each run uses a fresh directory and a working directory outside the source tree.
# Keep its evidence for visual inspection; stale captures cannot satisfy this run.
run = Path(tempfile.mkdtemp(prefix='frozen-audit-', dir=output_root))
for flag, output in [('--spike', run/'spike'), ('--smoke', run/'ui'), ('--project-smoke', run/'project'), ('--protocol-smoke',run/'protocol'),('--live-smoke',run/'live'),('--import-smoke',run/'import'),('--analysis-smoke',run/'analysis'),('--assessment-smoke',run/'assessment'),('--report-smoke',run/'reports'),('--operator-smoke',run/'operator')]:
    result = subprocess.run([str(exe), flag, str(output)], cwd=run,
                            timeout=45, capture_output=True)
    assert result.returncode == 0, (flag, result.returncode, result.stderr)
subprocess.run([sys.executable, str(root/'tools/verify_spike.py'), str(run/'spike')], check=True)
captures = list((run/'ui').glob('*.png'))
assert len(captures) == 39
assert all(path.stat().st_size > 1000 for path in captures)
import json
operator=json.loads((run/'operator/result.json').read_text())
assert operator['readings']==4 and operator['captures']==8
assert len(operator['accessible_names'])==14 and len(operator['tasks'])==11
result = json.loads((run/'project/result.json').read_text())
assert result['records'] == 6 and result['reports'] == 2
assert result['captures'] == 28 and result['preview_pages'] > 0
assert result['backup_restore'] == 'passed'
protocol=json.loads((run/'protocol/result.json').read_text())
assert protocol['protocols']==3 and protocol['reports']==1 and protocol['captures']==28
assert protocol['preview_pages']>0 and protocol['backup_restore']=='passed'
from pypdf import PdfReader
assert 'Protocol plan' in PdfReader(run/'protocol/protocol-issued-copy.pdf').pages[0].extract_text()
import csv
with (run/'protocol/protocol-issued-table.csv').open(encoding='utf-8-sig',newline='') as stream:
    rows=list(csv.DictReader(stream))
assert rows and all(r['status']=='issued' and r['protocol_version']=='1' for r in rows)
live=json.loads((run/'live/result.json').read_text())
assert live['readings']==3 and live['reports']==1 and live['captures']==19 and live['preview_pages']>0
assert live['turnaround_seconds']==181 and live['backup_restore']=='passed' and live['recovery']=='uncertain anchors preserved'
captured=' '.join(page.extract_text() for page in PdfReader(run/'live/capture-issued-copy.pdf').pages)
assert 'Capture activity' in captured and 'PROCEDURAL DEVIATION' in captured and '181' in captured
historical=json.loads((run/'import/result.json').read_text())
assert historical['imports']==1 and historical['included']==2 and historical['excluded']==1 and historical['reports']==1
assert historical['captures']==16 and historical['preview_pages']>0 and historical['live_executions']==0 and historical['backup_restore']=='passed'
assert 'Historical import summary' in PdfReader(run/'import/import-summary.pdf').pages[0].extract_text()
from pylemetrics.infrastructure.import_files import read_source
excluded=read_source(run/'import/excluded.xlsx')
assert not any(c['formula'] for cells in excluded['sheets'].values() for c in cells.values())
assert 'P110 AROWOJOBE!15' in str(excluded)
analysis=json.loads((run/'analysis/result.json').read_text())
assert analysis['revisions']==3 and analysis['point_navigation']=='passed' and analysis['stale_state']=='passed'
assert analysis['backup_restore']=='passed' and analysis['captures']==28 and analysis['preview_pages']>0
assert 'Analysis snapshot' in PdfReader(run/'analysis/analysis-issued.pdf').pages[0].extract_text()
with (run/'analysis/analysis.csv').open(encoding='utf-8-sig',newline='') as stream:points=list(csv.DictReader(stream))
assert next(r for r in points if r['view']=='direct' and r['target_kn']=='200')['id']=='synthetic-s5-r2'
import zipfile
with zipfile.ZipFile(run/'analysis/analysis.xlsx') as archive:
    chart=archive.read('xl/charts/chart1.xml').decode()
    assert 'scatterChart' in chart and 'maxMin' in chart and '<c:axPos val="t"' in chart
assessment=json.loads((run/'assessment/result.json').read_text())
assert assessment['criteria']==1 and assessment['criterion_revisions']==2 and assessment['assessment_revisions']==2
assert assessment['reviews']==2 and assessment['reports']==2 and assessment['captures']==16 and assessment['preview_pages']>0
assert assessment['configured_performance']=='not_evaluated' and assessment['failure_interpretation']=='not_reached'
assert assessment['ultimate_failure_load_kn'] is None and assessment['stale_state']=='passed' and assessment['backup_restore']=='passed'
assessment_text=' '.join(p.extract_text() for p in PdfReader(run/'assessment/assessment-issued.pdf').pages)
assert 'Assessment and review activity' in assessment_text and '38.10' in assessment_text and '45.0' in assessment_text
assert 'Not independently engineering-validated' in assessment_text and 'Procedural deviation, not geotechnical failure' in assessment_text
print(f'Evidence: {run}')
reporting=json.loads((run/'reports/result.json').read_text())
assert reporting['reports']==2 and reporting['artifacts']==6 and reporting['captures']==7 and reporting['preview_pages']>0
assert reporting['backup_restore']=='passed'
from openpyxl import load_workbook
wb=load_workbook(run/'reports/complete.xlsx',data_only=True)
assert wb['Field Record']['K22'].value==38.1 and wb['Direct Loading']['B33'].value=='synthetic-s5-r2'
assert 'Original gauge entries' in ' '.join(p.extract_text() for p in PdfReader(run/'reports/complete.pdf').pages)
print('Frozen Qt/resources, 12 routes at three sizes, NumPy/PDF/XLSX: PASS')
print('Frozen versioned protocols, schedule, PDF/CSV, backup/restore: PASS')
print('Frozen live capture, background PDF, timing deviations and restart/backup recovery: PASS')
print('Frozen historical import, provenance, exclusions, PDF/XLSX/CSV and no live clocks: PASS')
print('Frozen chronological analysis, reviewed selections, point navigation, immutable PDF/XLSX/CSV/SVG and stale state: PASS')
print('Frozen configured criteria, separate outcomes, preserved analyst text, local review/issue, PDF and stale-state recovery: PASS')
