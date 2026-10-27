"""Run frozen diagnostics and verify generated evidence."""
import subprocess
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
exe = root/'dist/PyleMetrics/PyleMetrics.exe'
for flag, output in [('--spike', root/'output/frozen-spike'), ('--smoke', root/'output/frozen-ui')]:
    result = subprocess.run([str(exe), flag, str(output)], timeout=45, capture_output=True)
    assert result.returncode == 0, (flag, result.returncode, result.stderr)
subprocess.run([sys.executable, str(root/'tools/verify_spike.py'), str(root/'output/frozen-spike')], check=True)
assert len(list((root/'output/frozen-ui').glob('*.png'))) == 39
print('Frozen Qt/resources, 12 routes at three sizes, NumPy/PDF/XLSX: PASS')
