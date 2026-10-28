"""Run frozen diagnostics and verify generated evidence."""
import subprocess
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
exe = root/'dist/PyleMetrics/PyleMetrics.exe'
output_root = root/'output'
output_root.mkdir(exist_ok=True)
# Each run uses a fresh directory and a working directory outside the source tree.
# Keep its evidence for visual inspection; stale captures cannot satisfy this run.
run = Path(tempfile.mkdtemp(prefix='frozen-audit-', dir=output_root))
for flag, output in [('--spike', run/'spike'), ('--smoke', run/'ui'), ('--project-smoke', run/'project'), ('--protocol-smoke',run/'protocol')]:
    result = subprocess.run([str(exe), flag, str(output)], cwd=run,
                            timeout=45, capture_output=True)
    assert result.returncode == 0, (flag, result.returncode, result.stderr)
subprocess.run([sys.executable, str(root/'tools/verify_spike.py'), str(run/'spike')], check=True)
captures = list((run/'ui').glob('*.png'))
assert len(captures) == 39
assert all(path.stat().st_size > 1000 for path in captures)
import json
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
print(f'Evidence: {run}')
print('Frozen Qt/resources, 12 routes at three sizes, NumPy/PDF/XLSX: PASS')
print('Frozen versioned protocols, schedule, PDF/CSV, backup/restore: PASS')
