from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QLabel, QDoubleSpinBox, QPushButton

class CountdownDisplay(QGroupBox):
    """Display-only component: accepts text, never reads or advances a clock."""

    def __init__(self, title, remaining, detail):
        super().__init__(title + " - STATIC MOCK")
        layout = QVBoxLayout(self)
        self.value = QLabel(remaining)
        self.value.setObjectName("clock")
        self.value.setAccessibleName(f"{title}: {remaining}, static synthetic display")
        layout.addWidget(self.value)
        label = QLabel(detail)
        label.setWordWrap(True)
        layout.addWidget(label)


def quantity_field(label, unit, value):
    box = QGroupBox(f"{label} ({unit}) - synthetic")
    layout = QVBoxLayout(box)
    field = QDoubleSpinBox()
    field.setDecimals(3)
    field.setRange(-9999, 9999)
    field.setValue(value)
    field.setReadOnly(True)
    field.setAccessibleName(f"Synthetic {label} in {unit}, read only")
    layout.addWidget(field)
    return box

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
    for text in ("Generate report", "Preview", "Save As", "Open file", "Show in folder"):
        layout.addWidget(unavailable(text))
    return box
