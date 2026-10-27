from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QStackedWidget, QScrollArea, QPushButton, QGridLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit)
from pylemetrics.application.demo import ROUTES, DESCRIPTIONS, SNAPSHOT
from pylemetrics.presentation.components import status_panel, gauge_field, unavailable, report_actions
from pylemetrics.presentation.plot import SyntheticPlot

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyleMetrics - development preview")
        self.resize(1440, 900)
        self.setMinimumSize(800, 540)
        root = QWidget()
        outer = QHBoxLayout(root)
        self.nav = QListWidget()
        self.nav.setAccessibleName("Workspace navigation")
        self.nav.addItems(["Start", *ROUTES])
        self.nav.setFixedWidth(210)
        outer.addWidget(self.nav)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        for route in ["Start", *ROUTES]:
            page = QWidget()
            layout = QVBoxLayout(page)
            title = QLabel("PyleMetrics" if route == "Start" else route)
            title.setObjectName("title")
            layout.addWidget(title)
            banner = QLabel("SYNTHETIC DEMONSTRATION | No active test | Nothing is saved")
            banner.setWordWrap(True)
            banner.setObjectName("banner")
            layout.addWidget(banner)
            if route == "Start":
                layout.addWidget(QLabel("An offline workspace for pile load test records."))
                for action in ("New project", "Open project", "Recent projects", "Restore backup"):
                    layout.addWidget(unavailable(action))
                demo = QPushButton("Open synthetic example")
                demo.clicked.connect(lambda: self.nav.setCurrentRow(1))
                layout.addWidget(demo)
            elif route == "Live Test":
                self.live(layout)
            else:
                text = QLabel(DESCRIPTIONS[route])
                text.setWordWrap(True)
                layout.addWidget(status_panel("Stage 1 preview", text.text()))
                if route == "Overview":
                    layout.addWidget(status_panel("Workspace status", "DEMO-P01 / DEMO-T01 | Synthetic profile v1 | Standard conformity not verified"))
                    open_live = QPushButton("Explore live-test layout")
                    open_live.clicked.connect(lambda: self.nav.setCurrentRow(5))
                    layout.addWidget(open_live)
                if route == "Reports":
                    layout.addWidget(report_actions())
            layout.addStretch()
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        self.setCentralWidget(root)
        self.statusBar().showMessage("Africa/Lagos | Synthetic preview | No background jobs | Backup unavailable")

    def live(self, layout):
        layout.addWidget(QLabel("DEMO-P01 / DEMO-T01 | Cycle 1 / Loading | Target 100 kN | Actual 100 kN (synthetic)"))
        row = QHBoxLayout()
        row.addWidget(status_panel("Next reading - STATIC MOCK", "04:32", True))
        row.addWidget(status_panel("Stage elapsed - STATIC MOCK", "00:10:28", True))
        row.addWidget(status_panel("Turnaround", "03:00 illustrative limit; inactive"))
        layout.addLayout(row)
        layout.addWidget(QLabel("No clock is running. Due time and physical transitions are unavailable."))
        gauges = QGridLayout()
        for i, value in enumerate(SNAPSHOT.gauges):
            gauges.addWidget(gauge_field(i+1, value), i//2, i%2)
        layout.addLayout(gauges)
        notes = QLineEdit("Synthetic notes - entry disabled in this stage")
        notes.setReadOnly(True)
        notes.setAccessibleName("Synthetic notes, read only")
        layout.addWidget(notes)
        layout.addWidget(QLabel("Mean / spread: unavailable | Acquisition / entry timestamps: not captured"))
        buttons = QGridLayout()
        for i, text in enumerate(("Save reading", "Additional reading", "Begin load change", "Confirm target reached")):
            buttons.addWidget(unavailable(text), i//2, i%2)
        layout.addLayout(buttons)
        table = QTableWidget(len(SNAPSHOT.points), 3)
        table.setHorizontalHeaderLabels(["Synthetic row", "Load (kN)", "Movement (mm)"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        for i, point in enumerate(SNAPSHOT.points):
            for j, value in enumerate((f"DEMO-{i+1}", *point)):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(i, j, item)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setMinimumHeight(225)
        layout.addWidget(table)
        layout.addWidget(SyntheticPlot(SNAPSHOT.points))
        layout.addWidget(status_panel("Checklist / quality", "Illustrative only: calibration not reviewed; criteria not configured; capture unavailable."))
