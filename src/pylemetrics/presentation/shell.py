from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QStackedWidget, QScrollArea, QPushButton, QGridLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit, QFileDialog, QMessageBox, QInputDialog,QTabWidget,QSpinBox)
from pylemetrics.application.demo import ROUTES, DESCRIPTIONS, SNAPSHOT
from pylemetrics.presentation.components import (status_panel, gauge_field, unavailable,
    report_actions, CountdownDisplay, quantity_field)
from pylemetrics.presentation.plot import SyntheticPlot
from pylemetrics.presentation.setup_workspace import SetupWorkspace, ReportWorkspace
from pylemetrics.presentation.protocol_workspace import ProtocolWorkspace
from pylemetrics.presentation.live_workspace import LiveWorkspace,ReadingsWorkspace
from pylemetrics.presentation.import_workspace import ImportWorkspace

class MainWindow(QMainWindow):
    def __init__(self, service=None):
        super().__init__()
        self.service = service
        self.setup_workspace = None
        self.protocol_workspace = None
        self.report_workspace = None
        self.live_workspace=None;self.readings_workspace=None;self.seen_jobs=set()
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
        self.original_pages = [self.stack.widget(i) for i in range(self.stack.count())]
        from pylemetrics.presentation.accessibility import contrast
        display=self.menuBar().addMenu('Display')
        high_contrast=display.addAction('High contrast');high_contrast.setCheckable(True);high_contrast.toggled.connect(contrast)
        self.high_contrast_action=high_contrast
        if service:
            toolbar = self.addToolBar("Project")
            toolbar.setMovable(False)
            for name, callback in (("New",self.new_project),("Open",self.open_project),
                                   ("Recent",self.recent_projects),("Close",self.close_project),
                                   ("Backup",self.backup_project),("Restore",self.restore_project)):
                toolbar.addAction(name,callback)
            self.project_label = QLabel("No project open | No live test")
            toolbar.addWidget(self.project_label)
            self.active_banner=QLabel("No active test | No reminders while closed")
            self.active_banner.setWordWrap(True);self.active_banner.setMaximumHeight(56)
            central=QWidget();central_layout=QVBoxLayout(central);central_layout.setContentsMargins(8,2,8,0)
            central_layout.addWidget(self.active_banner);central_layout.addWidget(root,1);self.setCentralWidget(central)
            self.refresh_timer=QTimer(self);self.refresh_timer.setInterval(250);self.refresh_timer.timeout.connect(self.refresh_live);self.refresh_timer.start()
        else:self.setCentralWidget(root)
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
        active=self.service.live and self.service.live.view().get("active")
        message=("An attended test is active. Closing records interruption; physical elapsed time continues, reminders stop while closed, and reopening requires recovery acknowledgement. Unsaved entries will be discarded." if active else "Close project? Unsaved form changes will be discarded; saved revisions are retained.")
        if QMessageBox.question(self,"Close project",message) != QMessageBox.StandardButton.Yes:return
        try:self.service.close()
        except Exception as error:self.error(error);return
        for index,original in enumerate(self.original_pages):
            current=self.stack.widget(index)
            if current is not original:
                self.stack.removeWidget(current);current.deleteLater();self.stack.insertWidget(index,original)
        self.setup_workspace=None;self.report_workspace=None;self.protocol_workspace=None
        self.live_workspace=None;self.readings_workspace=None
        self.analysis_workspace=None;self.results_workspace=None;self.import_workspace=None
        self.active_banner.setText("No active test | No reminders while closed")
        self.project_label.setText("No project open | No live test")
        self.setWindowTitle("PyleMetrics - development preview")
        self.statusBar().showMessage("No project open | Synthetic preview available | No timers")
        self.nav.setCurrentRow(0)

    def backup_project(self):
        path,_=QFileDialog.getSaveFileName(self,"Save new consistent backup","PyleMetrics-backup.zip","Backup (*.zip)")
        if not path:return
        try:
            if self.service.jobs:
                self.service.begin_backup(path)
                self.statusBar().showMessage("Consistent backup queued in background; capture remains available")
                return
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
            if self.service.jobs:
                self.service.begin_restore(source,destination)
                self.statusBar().showMessage("Restore queued to a safe NEW destination; capture remains available")
                return
            result=self.service.restore(source,destination)
            QMessageBox.information(self,"Restore complete","Restored to "+result+". Open it after closing any current project.")
        except Exception as error:self.error(error)

    def replace_page(self,index,widget):
        current=self.stack.widget(index)
        self.stack.removeWidget(current)
        if current not in self.original_pages:current.deleteLater()
        self.stack.insertWidget(index,widget)

    def show_project(self):
        self.setUpdatesEnabled(False)
        self.stack.layout().setEnabled(False)
        try:self.populate_project()
        finally:
            self.stack.layout().setEnabled(True)
            self.setUpdatesEnabled(True)

    def populate_project(self):
        self.setup_workspace=SetupWorkspace(self.service)
        self.setup_workspace.refresh()
        self.report_workspace=None;self.protocol_workspace=None;self.live_workspace=None;self.readings_workspace=None
        self.analysis_workspace=None;self.results_workspace=None;self.import_workspace=None
        if self.service.live and not self.service.live.engine:self.service.live.discover()
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(self.setup_workspace);self.replace_page(3,scroll)
        self.nav.setCurrentRow(3)
        self.stack.setCurrentIndex(3)
        project=self.service.records('project');self.project_name=project[0]['data']['name'] if project else 'Project setup incomplete'
        self.project_label.setText(self.project_name+' | No live test');self.project_label.setToolTip(self.service.path)
        self.setWindowTitle('PyleMetrics - '+self.project_name)
        self.statusBar().showMessage('Project open for writing | Durable records | Live capture available for configured tests')
        from pylemetrics.presentation.accessibility import label_forms
        label_forms(self.setup_workspace)

    def ensure_project_page(self,index):
        """Build only the requested native workspace; clocks remain application-owned."""
        widget=None
        if index==9 and self.report_workspace is None:
            self.report_workspace=ReportWorkspace(self.service);widget=self.report_workspace
        elif index==4 and self.protocol_workspace is None:
            self.protocol_workspace=ProtocolWorkspace(self.service);widget=self.protocol_workspace
        elif index==8 and self.service.assessments and self.results_workspace is None:
            from pylemetrics.presentation.results_workspace import ResultsWorkspace
            self.results_workspace=ResultsWorkspace(self.service)
            widget=self.results_workspace
        elif index==7 and self.service.analysis and self.analysis_workspace is None:
            from pylemetrics.presentation.analysis_workspace import AnalysisWorkspace
            self.analysis_workspace=AnalysisWorkspace(self.service)
            widget=self.analysis_workspace
        elif index==5 and self.service.live and self.live_workspace is None:
            self.live_workspace=LiveWorkspace(self.service.live);widget=self.live_workspace
        elif index==6 and self.service.live and self.readings_workspace is None:
            self.readings_workspace=ReadingsWorkspace(self.service.live)
            if self.service.imports:
                tabs=QTabWidget();tabs.addTab(self.readings_workspace,'Captured readings')
                self.import_workspace=ImportWorkspace(self.service)
                import_scroll=QScrollArea();import_scroll.setWidgetResizable(True);import_scroll.setWidget(self.import_workspace)
                tabs.addTab(import_scroll,'Historical import')
                widget=tabs
            else:widget=self.readings_workspace
        if widget is not None:
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(widget)
            self.replace_page(index,scroll)
            from pylemetrics.presentation.accessibility import label_forms
            label_forms(widget)

    def refresh_project_pages(self):
        for index,title,kinds in ((1,"Project overview",None),(2,"Piles & Tests",("pile","test")),(10,"Equipment & Calibration",("equipment","calibration","gauges")),(11,"Audit & Files",())):
            page=QWidget();layout=QVBoxLayout(page)
            label=QLabel(title);label.setObjectName("title");layout.addWidget(label)
            layout.addWidget(QLabel("Saved project records | Active-test status remains visible in the top banner"))
            records=self.service.record_headers()
            if index==11:
                lines=[f"Activity {a['seq']}: {a['kind']} / {a['author']} / {a['entered_at']} / {a['reason']}" for a in self.service.activity_options(200)]
                layout.addWidget(QLabel('Latest 200 activities. Older cutoffs are available by page in Reports.'))
                lines += ["Evidence: "+a["name"]+" / SHA256 "+a["sha256"] for a in self.service.attachments()]
                attach=QPushButton("Attach evidence file");attach.clicked.connect(self.attach_evidence);layout.addWidget(attach)
            else:
                lines=[f"{r['kind'].title()}: {r['data']['name']} / v{r['version']} / {r['entered_at']}" for r in records if kinds is None or r["kind"] in kinds]
                edit=QPushButton("Open setup forms");edit.clicked.connect(lambda:self.nav.setCurrentRow(3));layout.addWidget(edit)
            listing=QTableWidget(0,1);listing.setHorizontalHeaderLabels(['Saved records / evidence']);listing.setAccessibleName(title+' saved records')
            listing.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            page_number=QSpinBox();page_number.setRange(1,max(1,(len(lines)+199)//200));page_number.setAccessibleName(title+' page, 200 records per page')
            def populate_page(value,table=listing,entries=lines):
                rows=entries[(value-1)*200:value*200];table.setRowCount(len(rows))
                for row,line in enumerate(rows):table.setItem(row,0,QTableWidgetItem(line))
                table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            page_number.valueChanged.connect(populate_page);populate_page(1);layout.addWidget(page_number);layout.addWidget(listing)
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
            active=self.service.live and self.service.live.view().get("active")
            message=("An attended test is active. Exit records interruption; physical elapsed continues, reminders stop while closed, and reopening needs recovery acknowledgement. Unsaved entries will be discarded." if active else "Close project and exit? Unsaved form changes will be discarded.")
            if QMessageBox.question(self,"Exit PyleMetrics",message) != QMessageBox.StandardButton.Yes:
                event.ignore();return
            try:self.service.close()
            except Exception as error:self.error(error);event.ignore();return
        event.accept()

    def route_changed(self,index):
        if self.service and self.service.path and self.setup_workspace:
            self.ensure_project_page(index)
            if index in (1,2,10,11):self.refresh_project_pages()
            if index==9:self.report_workspace.refresh()
            if index==4:self.protocol_workspace.refresh_links()
            if index==6 and self.readings_workspace:self.readings_workspace.refresh()
            if index==7 and self.service.analysis:self.analysis_workspace.refresh()
            if index==8 and self.service.assessments:self.results_workspace.refresh()
            self.stack.setCurrentIndex(index)

    def refresh_live(self):
        if not self.service:return
        if self.service.jobs:
            for key,result in self.service.jobs.poll().items():
                if key not in self.seen_jobs:
                    self.seen_jobs.add(key)
                    self.statusBar().showMessage("Background job "+result["status"]+": "+str(result.get("error",result.get("result",""))))
                    if self.report_workspace and self.service.path and self.nav.currentRow()==9:self.report_workspace.refresh()
        if not self.service.path or not self.service.live:return
        try:
            self.service.live.pulse();view=self.live_workspace.refresh() if self.live_workspace else self.service.live.view()
            self.project_label.setText(self.project_name+(" | Active attended test" if view.get("active") else " | Recovery required" if self.service.live.pending else " | No active test"))
            self.active_banner.setText(view["banner"]+(" | Stage "+view.get("stage_elapsed","--")+" | Overall "+view.get("overall_elapsed","--")+" | Next "+view.get("countdown","--") if "stage" in view else "")+(" | "+view["next_due"]["status"] if view.get("next_due") else "")+(" | Turnaround OVERRUN" if view.get("turnaround",{} ) and view["turnaround"].get("exceeded") else "")+(" | "+view["uncertainty"] if view.get("uncertainty") else ""))
        except Exception as error:self.active_banner.setText("Live refresh/save issue: "+str(error)+" | Entered observations are retained")
