from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QLabel, QDoubleSpinBox, QPushButton

def status_panel(title, text, clock=False):
    box = QGroupBox(title)
    layout = QVBoxLayout(box)
    label = QLabel(text)
    label.setWordWrap(True)
    if clock:
        label.setObjectName("clock")
    layout.addWidget(label)
    return box

def gauge_field(number, value):
    box = QGroupBox(f"Gauge {number} (mm)")
    layout = QVBoxLayout(box)
    field = QDoubleSpinBox()
    field.setDecimals(3)
    field.setRange(-999, 999)
    field.setValue(value)
    field.setReadOnly(True)
    field.setAccessibleName(f"Synthetic gauge {number} in millimetres, read only")
    layout.addWidget(field)
    return box

def unavailable(text):
    button = QPushButton(text + " (unavailable)")
    button.setEnabled(False)
    button.setToolTip("Not implemented in Prompt 1; no data will be recorded.")
    return button

def report_actions():
    box = QGroupBox("Report actions - future activity pipeline")
    layout = QVBoxLayout(box)
    for text in ("Generate report", "Preview", "Save As"):
        layout.addWidget(unavailable(text))
    return box
