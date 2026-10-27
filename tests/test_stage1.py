from pathlib import Path
import ast
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from pylemetrics.infrastructure.exports import export_spike

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('layer,forbidden', [
    ('domain', {'PySide6','sqlite3','numpy','reportlab','xlsxwriter','pathlib','os'}),
    ('engineering', {'PySide6','sqlite3','reportlab','xlsxwriter'}),
    ('application', {'PySide6','sqlite3','reportlab','xlsxwriter','pylemetrics.infrastructure','pylemetrics.presentation'}),
    ('presentation', {'sqlite3','numpy','reportlab','xlsxwriter','pylemetrics.infrastructure','pylemetrics.engineering'})])
def test_layer_imports(layer, forbidden):
    for path in (ROOT/'src/pylemetrics'/layer).rglob('*.py'):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            modules = [node.module or ''] if isinstance(node, ast.ImportFrom) else [n.name for n in node.names] if isinstance(node, ast.Import) else []
            for module in modules:
                assert not any(module == f or module.startswith(f+'.') for f in forbidden), (path, module)

def test_planning_links():
    for path in (ROOT/'Docs').rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+\.md)\)', path.read_text(encoding='utf-8')):
            assert (path.parent/target).exists(), (path, target)

def test_export_snapshot_and_chart(tmp_path):
    export_spike(tmp_path)
    formula = load_workbook(tmp_path/'synthetic-spike.xlsx', data_only=False)
    cached = load_workbook(tmp_path/'synthetic-spike.xlsx', data_only=True)
    assert formula.active['E12'].value == '=AVERAGE(A12:D12)'
    assert cached.active['E12'].value == pytest.approx(.24)
    assert [cached.active.cell(i,1).value for i in range(5,10)] == [0,50,100,50,0]
    chart = formula.active._charts[0]
    assert chart.series[0].xVal.numRef.f == 'Synthetic!$A$5:$A$9'
    assert chart.series[0].yVal.numRef.f == 'Synthetic!$B$5:$B$9'
    with ZipFile(tmp_path/'synthetic-spike.xlsx') as archive:
        xml = archive.read('xl/charts/chart1.xml')
        assert b'scatterChart' in xml
        assert b'100' in xml and b'0.61' in xml
    pdf = PdfReader(tmp_path/'synthetic-spike.pdf')
    assert len(pdf.pages) == 1
    text = pdf.pages[0].extract_text()
    assert 'SYNTHETIC' in text and '0.240 mm' in text and '0.610' in text

def test_shell_routes_and_static_fields():
    from PySide6.QtWidgets import QApplication, QPushButton
    from pylemetrics.presentation.shell import MainWindow
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window.nav.count() == 12
    for index in range(12):
        window.nav.setCurrentRow(index)
        assert window.stack.currentIndex() == index
    buttons = window.findChildren(QPushButton)
    assert all(not b.isEnabled() for b in buttons if 'unavailable' in b.text())
    assert window.minimumWidth() <= 900
    window.close()
