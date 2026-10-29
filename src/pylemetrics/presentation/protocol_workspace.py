"""Ordinary versioned planning editor. No authoritative clocks in widgets."""
from copy import deepcopy
from PySide6.QtCore import Qt,QDateTime,QTimeZone
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFormLayout,QLabel,QLineEdit,
    QComboBox,QPushButton,QTableWidget,QTableWidgetItem,QHeaderView,QCheckBox,QMessageBox,QDateTimeEdit)
from pylemetrics.application.protocols import profile, preview

class PlanningTime(QDateTimeEdit):
    def __init__(self):
        super().__init__();self.setTimeZone(QTimeZone.utc());self.setCalendarPopup(True);self.setDisplayFormat("yyyy-MM-dd HH:mm:ss 'UTC'")
        self.textChanged=self.dateTimeChanged
    def text(self):return self.dateTime().toUTC().toString(Qt.DateFormat.ISODate)
    def setText(self,value):
        date=QDateTime.fromString(value,Qt.DateFormat.ISODate)
        if date.isValid():self.setDateTime(date.toUTC())

class ProtocolWorkspace(QWidget):
    HEADERS=("Cycle","Branch","Target (kN)","Hold (min)","Pattern","Entered intervals (min)","Pattern / source note")
    def __init__(self,service):
        super().__init__();self.service=service;self.current=None;self.base={}
        layout=QVBoxLayout(self)
        title=QLabel("Protocol planning");title.setObjectName("title");layout.addWidget(title)
        warning=QLabel("Project workflow - standard conformity not verified. No live test is running. Preview assumes immediate load changes; physical durations are unknown.")
        warning.setWordWrap(True);layout.addWidget(warning)
        self.selector=QComboBox();self.selector.setAccessibleName("Saved protocol revision")
        layout.addWidget(self.selector);self.selector.activated.connect(self.load_saved)
        row=QHBoxLayout();self.profiles=QComboBox()
        self.profiles.addItems(("Arowojobe","CHARVET","CHARVET five-minute unloading user variant","Custom"))
        layout.addWidget(self.profiles)
        load=QPushButton("Load starter as NEW plan");load.clicked.connect(self.load_profile);layout.addWidget(load)
        scale=QLabel("Select a saved test, then load the starter to use its SWL. Before selection, targets use a 200 kN synthetic example scale. All targets are planned kN, not actual loads.")
        scale.setWordWrap(True);layout.addWidget(scale)
        self.controls={};form=QFormLayout()
        for key,label,default in (("name","Plan name",""),("preview_start","Preview start (UTC calendar date and time)",""),
            ("timezone","IANA timezone","Africa/Lagos"),("inter_cycle_rest_minutes","Separate inter-cycle rest (min)","0"),
            ("max_turnaround_seconds","Maximum same-cycle turnaround (s)","180"),("confirmation_note","Maximum hold confirmation / basis",""),
            ("basis","Source / procedure and custom planning basis",""),("author","Operator / author",""),("reason","Revision reason","")):
            control=PlanningTime() if key=='preview_start' else QLineEdit(default);control.setAccessibleName(label);self.controls[key]=control;form.addRow(label,control)
        self.test=QComboBox();self.test.setAccessibleName("Related saved test");form.addRow("Saved test",self.test)
        self.status=QComboBox();self.status.addItems(("draft","reviewed_plan"));form.addRow("Plan status (not approval)",self.status)
        self.confirm=QCheckBox("I confirm the displayed maximum hold and its basis for this test")
        form.addRow(self.confirm);layout.addLayout(form)
        hint=QLabel("Intervals: comma-separated minutes. Gaps 5,10,15 resolve to elapsed 0,5,15,30. Checkpoints 5,10,15 resolve to 0,5,10,15. Clock-aligned: one spacing, with a documented note. Branches: initial, loading, peak, unloading, zero_recovery.")
        hint.setWordWrap(True);layout.addWidget(hint)
        self.stages=QTableWidget(0,7);self.stages.setHorizontalHeaderLabels(self.HEADERS)
        self.stages.setMinimumHeight(280);self.stages.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.stages);self.stages.itemChanged.connect(self.invalidate_confirmation)
        actions=QGridLayout()
        for index,(label,callback) in enumerate((("Add stage",self.add_stage),("Remove selected stage",self.remove_stage),
                               ("Resolve preview",self.resolve),("Save protocol revision",self.save),("Create saved protocol PDF",self.report))):
            button=QPushButton(label);button.clicked.connect(callback);actions.addWidget(button,index//2,index%2)
        layout.addLayout(actions)
        self.feedback=QLabel("Nothing saved");self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        self.resolved=QTableWidget(0,8)
        self.resolved.setHorizontalHeaderLabels(("Stage / cycle / branch","Target kN","Entered pattern (min)","Hold min","Stage elapsed min","Overall elapsed min","Wall time (full date / offset)","Rest before min"))
        self.resolved.setMinimumHeight(300);self.resolved.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.resolved.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);layout.addWidget(self.resolved)
        for key,control in self.controls.items():
            if key not in ("author","reason"):control.textChanged.connect(self.invalidate_confirmation)
        self.test.currentIndexChanged.connect(self.invalidate_confirmation)
        self.status.currentIndexChanged.connect(self.invalidate_confirmation)
        self.refresh_saved();self.load_profile()

    def refresh_links(self):
        selected=self.test.currentData();self.test.blockSignals(True)
        self.test.clear();self.test.addItem("Select saved test",None)
        for record in self.service.records("test"): self.test.addItem(record["data"]["name"],record["id"])
        self.test.setCurrentIndex(max(0,self.test.findData(selected)))
        self.test.blockSignals(False)

    def refresh_saved(self,selected=None):
        self.selector.clear();self.selector.addItem("New plan",None)
        for record in self.service.records("protocol"):
            self.selector.addItem(f"{record['data']['name']} / v{record['version']}",record)
            if record["id"]==selected:self.selector.setCurrentIndex(self.selector.count()-1)
        self.refresh_links()

    def load_profile(self):
        if self.stages.rowCount() and QMessageBox.question(self,"Replace draft", "Replace the unsaved editor contents with a new starter plan?")!=QMessageBox.StandardButton.Yes:return
        swl=200
        selected=self.test.currentData()
        for record in self.service.records("test"):
            if record["id"]==selected:swl=float(record["data"]["swl_kn"])
        self.current=None;self.selector.setCurrentIndex(0)
        self.load_data(profile(self.profiles.currentText(),swl))

    def load_saved(self):
        selected=self.selector.currentData()
        if not selected:return
        if QMessageBox.question(self,"Load saved plan","Replace unsaved editor contents with this saved revision?")!=QMessageBox.StandardButton.Yes:return
        self.current=selected;self.load_data(selected["data"])

    def load_data(self,data):
        self.base=deepcopy(data)
        for key,control in self.controls.items():control.setText(str(data.get(key,"")))
        self.test.setCurrentIndex(max(0,self.test.findData(data.get("test_id"))))
        self.status.setCurrentText(data["status"])
        self.stages.blockSignals(True);self.stages.setRowCount(0)
        for stage in data["stages"]:self.append_stage(stage)
        self.stages.blockSignals(False)
        # Confirmation is intentionally required again when creating or revising a plan.
        self.confirm.setChecked(False);self.resolved.setRowCount(0)
        self.feedback.setText(data["basis"]+" | Confirm maximum hold before preview/save.")

    def append_stage(self,stage):
        row=self.stages.rowCount();self.stages.insertRow(row)
        values=(stage["cycle"],stage["branch"],stage["target_kn"],stage["hold_minutes"],stage["pattern"],
                ",".join(str(v) for v in stage["intervals_minutes"]),stage["pattern_note"])
        for col,value in enumerate(values):self.stages.setItem(row,col,QTableWidgetItem(str(value)))

    def invalidate_confirmation(self):
        self.previewed_maximum=None
        self.confirm.setChecked(False)
        self.feedback.setText("Configuration changed. Resolve again and explicitly reconfirm maximum hold before saving.")
        self.resolved.setRowCount(0)

    def add_stage(self):
        self.stages.blockSignals(True)
        self.append_stage(dict(cycle=1,branch="loading",target_kn=0,hold_minutes=30,pattern="gaps",intervals_minutes=[5,10,15],pattern_note="Custom stage"))
        self.stages.blockSignals(False);self.invalidate_confirmation()

    def remove_stage(self):
        if self.stages.currentRow()>=0:self.stages.removeRow(self.stages.currentRow());self.invalidate_confirmation()

    def values(self,require_confirmation=True):
        data=deepcopy(self.base)
        data.update({key:control.text().strip() for key,control in self.controls.items() if key not in ("author","reason")})
        data.update(test_id=self.test.currentData(),status=self.status.currentText(),stages=[])
        for row in range(self.stages.rowCount()):
            values=[self.stages.item(row,col).text().strip() for col in range(7)]
            data["stages"].append(dict(cycle=int(values[0]),branch=values[1],target_kn=float(values[2]),hold_minutes=float(values[3]),
                pattern=values[4],intervals_minutes=[float(v.strip()) for v in values[5].split(",") if v.strip()],pattern_note=values[6]))
        data["maximum_hold_confirmed"]=self.confirm.isChecked() if require_confirmation else True
        data["confirmed_maximum_minutes"]=max((s["hold_minutes"] for s in data["stages"]),default=0)
        data["confirmed_peak_holds"]=[dict(cycle=s["cycle"],target_kn=s["target_kn"],hold_minutes=s["hold_minutes"])
                                      for s in data["stages"] if s["branch"]=="peak"]
        if require_confirmation and data["confirmed_maximum_minutes"]!=getattr(self,"previewed_maximum",None):
            raise ValueError("Resolve the current preview and review its displayed maximum hold before saving")
        if not require_confirmation and not data["confirmation_note"]:data["confirmation_note"]="UNCONFIRMED preview only"
        return data

    def resolve(self):
        try:
            data=self.values(False);rows=preview(data);self.resolved.setRowCount(len(rows))
            self.previewed_maximum=data["confirmed_maximum_minutes"]
            for index,row in enumerate(rows):
                values=(f"{row['stage']} / {row['cycle']} / {row['branch']}",row["target_kn"],
                        f"{row['pattern']}: {row['entered_intervals']}",row["hold_minutes"],row["stage_elapsed_seconds"]/60,
                        row["elapsed_seconds"]/60,row["wall_time"],row["rest_before_seconds"]/60)
                for col,value in enumerate(values):self.resolved.setItem(index,col,QTableWidgetItem(str(value)))
            peaks=", ".join(f"cycle {s['cycle']}: {s['target_kn']:g} kN / {s['hold_minutes']:g} min" for s in data["confirmed_peak_holds"]) or "No peak configured"
            self.feedback.setText(f"PREVIEW ONLY - maximum hold {data['confirmed_maximum_minutes']:g} min. Peak holds: {peaks}. Explicit confirmation required to save.")
            return True
        except Exception as error:self.feedback.setText("PREVIEW FAILED: "+str(error));return False

    def save(self):
        try:
            data=self.values()
            result=self.service.save("protocol",data,self.controls["author"].text(),
                self.current["id"] if self.current else None,self.current["version"] if self.current else 0,self.controls["reason"].text())
            self.refresh_saved(result["id"]);self.current=self.selector.currentData()
            self.feedback.setText(f"Saved immutable protocol version {result['version']}. Live controls remain unavailable in Stage 3.")
            return True
        except Exception as error:self.feedback.setText("NOT SAVED - draft retained: "+str(error));return False

    def report(self):
        try:
            if not self.current:raise ValueError("Save a protocol first")
            activity_id=self.service.latest_activity(self.current["id"],self.current["version"])
            report_id=self.service.begin_report(activity_id)
            self.feedback.setText(("Protocol report queued: " if self.service.jobs else "Generated saved revision PDF ")+report_id+". Completion/failure appears in the status bar; Preview/Save As/issue/table export are in Reports. Unsaved editor changes are excluded.")
        except Exception as error:self.feedback.setText("REPORT NOT GENERATED: "+str(error))
