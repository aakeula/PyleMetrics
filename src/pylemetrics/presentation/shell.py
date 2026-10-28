from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QStackedWidget, QScrollArea, QPushButton, QGridLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit, QFileDialog, QMessageBox, QInputDialog)
from pylemetrics.application.demo import ROUTES, DESCRIPTIONS, SNAPSHOT
from pylemetrics.presentation.components import (status_panel, gauge_field, unavailable,
    report_actions, CountdownDisplay, quantity_field)
from pylemetrics.presentation.plot import SyntheticPlot
from pylemetrics.presentation.setup_workspace import SetupWorkspace, ReportWorkspace
from pylemetrics.presentation.protocol_workspace import ProtocolWorkspace

class MainWindow(QMainWindow):
    def __init__(self, service=None):
        super().__init__()
        self.service = service
        self.setup_workspace = None
        self.protocol_workspace = None
        self.report_workspace = None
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
                    if service:
                        button = QPushButton(action)
                        callback = {"New project":self.new_project,"Open project":self.open_project,
                                    "Recent projects":self.recent_projects,"Restore backup":self.restore_project}[action]
                        button.clicked.connect(callback)
                        layout.addWidget(button)
                    else:
                        layout.addWidget(unavailable(action))
                demo = QPushButton("Open synthetic example")
                demo.setObjectName("openSynthetic")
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
        self.nav.currentRowChanged.connect(self.route_changed)
        self.nav.setCurrentRow(0)
        self.setCentralWidget(root)
        self.original_pages = [self.stack.widget(i) for i in range(self.stack.count())]
        if service:
            toolbar = self.addToolBar("Project")
            toolbar.setMovable(False)
            for name, callback in (("New",self.new_project),("Open",self.open_project),
                                   ("Recent",self.recent_projects),("Close",self.close_project),
                                   ("Backup",self.backup_project),("Restore",self.restore_project)):
                toolbar.addAction(name,callback)
            self.project_label = QLabel("No project open | No live test")
            toolbar.addWidget(self.project_label)
        self.statusBar().showMessage("Africa/Lagos | Synthetic preview | No background jobs | Backup unavailable")

    def live(self, layout):
        layout.addWidget(QLabel("DEMO-P01 / DEMO-T01 | Cycle 1 / Loading | Target 100 kN | Actual 100 kN (synthetic)"))
        row = QHBoxLayout()
        row.addWidget(CountdownDisplay("Next reading", "04:32", "Due 14:15 / Africa/Lagos (illustrative)"))
        row.addWidget(CountdownDisplay("Stage elapsed", "00:10:28", "Display only; no clock is running"))
        row.addWidget(status_panel("Turnaround", "03:00 illustrative limit; inactive"))
        layout.addLayout(row)
        layout.addWidget(QLabel("No clock is running. Due time and physical transitions are unavailable."))
        gauges = QGridLayout()
        gauges.addWidget(quantity_field("Actual load", "kN", 100), 0, 0, 1, 2)
        gauges.addWidget(quantity_field("Pressure", "bar", 20), 0, 2, 1, 2)
        for i, value in enumerate(SNAPSHOT.gauges):
            gauges.addWidget(gauge_field(i+1, value), 1, i)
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
        layout.addWidget(status_panel("Stage timeline - static synthetic plan", "Target reached: elapsed 00:00 | Reading checkpoints: 00:00 / 00:05 / 00:15 / 00:30. No events have been recorded."))

    def error(self, error):
        QMessageBox.warning(self, "PyleMetrics - operation not completed", str(error))

    def new_project(self):
        if self.service.path:
            self.error("Close the current project before creating another")
            return
        from PySide6.QtWidgets import QDialog, QFormLayout, QDialogButtonBox
        dialog = QDialog(self)
        dialog.setWindowTitle("New PyleMetrics project")
        form = QFormLayout(dialog)
        values = {}
        for key,label,default in (("name","Project name",""),("code","Project code",""),
                                  ("location","Site / location",""),("timezone","IANA timezone","Africa/Lagos"),
                                  ("author","Operator / author","")):
            control=QLineEdit(default);form.addRow(label,control);values[key]=control
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        while dialog.exec() == QDialog.DialogCode.Accepted:
            path,_=QFileDialog.getSaveFileName(self,"New managed project directory","Project.pmetrics","PyleMetrics project (*.pmetrics)")
            if not path:return
            if not path.lower().endswith(".pmetrics"):path+=".pmetrics"
            try:
                data={key:control.text().strip() for key,control in values.items() if key!="author"}
                self.service.new(path,data,values["author"].text())
                self.show_project()
                return
            except Exception as error:
                self.error(error)
                # Reopen the same dialog with entered values intact.

    def open_project(self):
        if self.service.path:
            self.error("Close the current project before opening another")
            return
        path=QFileDialog.getExistingDirectory(self,"Open .pmetrics project directory")
        if path:self.open_path(path)

    def open_path(self,path):
        try:
            self.service.open(path)
            self.show_project()
        except Exception as error:self.error(error)

    def recent_projects(self):
        paths=self.service.recent()
        if not paths:
            self.error("No recent projects are recorded")
            return
        path,ok=QInputDialog.getItem(self,"Recent projects","Project",paths,0,False)
        if ok:self.open_path(path)

    def close_project(self):
        if not self.service.path:return
        if QMessageBox.question(self,"Close project","Close project? Unsaved form changes will be discarded; saved revisions are retained.") != QMessageBox.StandardButton.Yes:return
        self.service.close()
        for index,original in enumerate(self.original_pages):
            current=self.stack.widget(index)
            if current is not original:
                self.stack.removeWidget(current);current.deleteLater();self.stack.insertWidget(index,original)
        self.setup_workspace=None;self.report_workspace=None;self.protocol_workspace=None
        self.project_label.setText("No project open | No live test")
        self.setWindowTitle("PyleMetrics - development preview")
        self.statusBar().showMessage("No project open | Synthetic preview available | No timers")
        self.nav.setCurrentRow(0)

    def backup_project(self):
        path,_=QFileDialog.getSaveFileName(self,"Save new consistent backup","PyleMetrics-backup.zip","Backup (*.zip)")
        if not path:return
        try:
            self.service.backup(path)
            QMessageBox.information(self,"Backup complete","Verified project snapshot saved to "+path)
        except Exception as error:self.error(error)

    def restore_project(self):
        source,_=QFileDialog.getOpenFileName(self,"Select backup","","Backup (*.zip)")
        if not source:return
        destination,_=QFileDialog.getSaveFileName(self,"Restore to NEW project directory","Restored.pmetrics","Project (*.pmetrics)")
        if not destination:return
        if not destination.lower().endswith(".pmetrics"):destination+=".pmetrics"
        try:
            result=self.service.restore(source,destination)
            QMessageBox.information(self,"Restore complete","Restored to "+result+". Open it after closing any current project.")
        except Exception as error:self.error(error)

    def replace_page(self,index,widget):
        current=self.stack.widget(index)
        self.stack.removeWidget(current)
        if current not in self.original_pages:current.deleteLater()
        self.stack.insertWidget(index,widget)

    def show_project(self):
        self.setup_workspace=SetupWorkspace(self.service)
        self.setup_workspace.refresh()
        self.report_workspace=ReportWorkspace(self.service)
        self.report_workspace.refresh()
        self.protocol_workspace=ProtocolWorkspace(self.service)
        for index,widget in ((3,self.setup_workspace),(4,self.protocol_workspace),(9,self.report_workspace)):
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(widget)
            self.replace_page(index,scroll)
        self.refresh_project_pages()
        self.nav.setCurrentRow(3)
        self.stack.setCurrentIndex(3)
        project=self.service.records("project")
        name=project[0]["data"]["name"] if project else "Project setup incomplete"
        self.project_label.setText(name+" | No live test")
        self.project_label.setToolTip(self.service.path)
        self.setWindowTitle("PyleMetrics - "+name)
        self.statusBar().showMessage("Project open for writing | Setup revisions stored locally | No timers")

    def refresh_project_pages(self):
        for index,title,kinds in ((1,"Project overview",None),(2,"Piles & Tests",("pile","test")),(10,"Equipment & Calibration",("equipment","calibration","gauges")),(11,"Audit & Files",())):
            page=QWidget();layout=QVBoxLayout(page)
            label=QLabel(title);label.setObjectName("title");layout.addWidget(label)
            layout.addWidget(QLabel("Saved project records | No live test is running"))
            records=self.service.records()
            if index==11:
                lines=[f"Activity {a['seq']}: {a['kind']} / {a['author']} / {a['entered_at']} / {a['reason']}" for a in self.service.activities()]
                lines += ["Evidence: "+a["name"]+" / SHA256 "+a["sha256"] for a in self.service.attachments()]
                attach=QPushButton("Attach evidence file");attach.clicked.connect(self.attach_evidence);layout.addWidget(attach)
            else:
                lines=[f"{r['kind'].title()}: {r['data']['name']} / v{r['version']} / {r['entered_at']}" for r in records if kinds is None or r["kind"] in kinds]
                edit=QPushButton("Open setup forms");edit.clicked.connect(lambda:self.nav.setCurrentRow(3));layout.addWidget(edit)
            for line in lines:
                item=QLabel(line);item.setWordWrap(True);layout.addWidget(item)
            if not lines:layout.addWidget(QLabel("No records yet"))
            layout.addStretch()
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(page)
            self.replace_page(index,scroll)

    def attach_evidence(self):
        path,_=QFileDialog.getOpenFileName(self,"Attach original evidence (max 256 MiB)")
        if not path:return
        author,ok=QInputDialog.getText(self,"Evidence author","Operator / author")
        if not ok:return
        try:
            self.service.attach(path,author)
            self.refresh_project_pages();self.report_workspace.refresh()
        except Exception as error:self.error(error)

    def closeEvent(self,event):
        if self.service and self.service.path:
            if QMessageBox.question(self,"Exit PyleMetrics","Close project and exit? Unsaved form changes will be discarded.") != QMessageBox.StandardButton.Yes:
                event.ignore();return
            self.service.close()
        event.accept()

    def route_changed(self,index):
        if self.service and self.service.path and self.setup_workspace:
            if index in (1,2,10,11):self.refresh_project_pages()
            if index==9:self.report_workspace.refresh()
            if index==4:self.protocol_workspace.refresh_links()
            self.stack.setCurrentIndex(index)
