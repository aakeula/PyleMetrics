from pathlib import Path
import re
from zipfile import ZipFile
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from pylemetrics.infrastructure.exports import export_spike

ROOT = Path(__file__).resolve().parents[1]

def test_architecture_boundaries():
    from tools.check_boundaries import check_repository
    assert check_repository(ROOT) == []

@pytest.mark.parametrize('source', [
    'import pylemetrics.presentation.shell',
    'from pylemetrics import infrastructure',
    'from ..infrastructure import exports',
    'from ..bootstrap import main',
    'from PySide6 import QtCore',
])
def test_boundary_checker_rejects_forbidden_import_forms(source):
    from tools.check_boundaries import violations
    assert violations(source, 'pylemetrics.application.demo', 'application')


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

def test_keyboard_navigation_and_readonly_gauges():
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QPushButton, QDoubleSpinBox
    from pylemetrics.presentation.shell import MainWindow
    from pylemetrics.presentation.components import CountdownDisplay
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    window.activateWindow()
    app.processEvents()
    button = window.findChild(QPushButton, 'openSynthetic')
    button.setFocus()
    QTest.keyClick(button, Qt.Key.Key_Space)
    assert window.nav.currentRow() == 1
    window.nav.setFocus()
    QTest.keyClick(window.nav, Qt.Key.Key_Down)
    assert window.stack.currentIndex() == 2
    window.nav.setCurrentRow(5)
    app.processEvents()
    fields = window.stack.currentWidget().findChildren(QDoubleSpinBox)
    assert len(fields) == 6 and all(field.isReadOnly() for field in fields)
    fields[2].setFocus()
    before = fields[2].value()
    QTest.keyClick(fields[2], Qt.Key.Key_9)
    assert fields[2].value() == before
    QTest.keyClick(fields[2], Qt.Key.Key_Tab)
    assert app.focusWidget() is fields[3]
    clocks = window.findChildren(CountdownDisplay)
    assert len(clocks) == 2
    assert all('STATIC MOCK' in clock.title() for clock in clocks)
    window.close()
