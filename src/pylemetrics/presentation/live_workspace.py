"""Native live entry and timing DTOs. Qt refresh is never the authoritative clock."""
from PySide6.QtCore import Qt,QDateTime,QTimeZone
from PySide6.QtGui import QShortcut,QKeySequence
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFormLayout,QLabel,QLineEdit,
    QComboBox,QPushButton,QCheckBox,QGroupBox,QDateTimeEdit,QMessageBox,QTableWidget,QTableWidgetItem,QHeaderView,QSpinBox,QApplication)

ACTIONS=(("Physical load change begun","load_change_begun"),("Confirm next target reached","target_reached"),
    ("Peak observation complete","peak_observation_complete"),("Physical unloading begun","unloading_begun"),
    ("Separate inter-cycle rest begun","inter_cycle_rest"),("Begin next cycle","begin_cycle"),
    ("Pause reminders only","pause_reminders"),("Resume reminders","resume_reminders"),
    ("Interrupt / suspend test","interrupt"),("Acknowledge recovery (keep uncertain anchors)","reconcile"),
    ("Complete execution","complete"),("Abort execution","abort"),("Record physical exception without inferred transition","physical_exception"))

class ReadingsWorkspace(QWidget):
    def __init__(self,live):
        super().__init__();self.live=live;layout=QVBoxLayout(self)
        title=QLabel("Captured readings - immutable history");title.setObjectName("title");layout.addWidget(title)
        self.table=QTableWidget(0,8)
        self.table.setHorizontalHeaderLabels(("ID / correction of","Stage / slot","Acquired UTC","Entered UTC","Raw gauges / excluded","Actual kN / pressure","Mean / spread mm","Warnings"))
        self.table.setMinimumHeight(260);self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for col,width in enumerate((280,110,190,190,240,170,170,300)):self.table.setColumnWidth(col,width)
        self.table.setWordWrap(False);layout.addWidget(self.table)
        self.rows=[];self.page=QSpinBox();self.page.setMinimum(1);self.page.setAccessibleName('Readings page, 200 records per page')
        self.page.valueChanged.connect(self.refresh);self.page_label=QLabel()
        paging=QHBoxLayout();paging.addWidget(self.page_label);paging.addWidget(self.page);layout.addLayout(paging)
    def refresh(self,*unused):
        count=self.live.reading_count();self.page.blockSignals(True);self.page.setMaximum(max(1,(count+199)//200));self.page.blockSignals(False)
        self.page_label.setText(f'{count} saved observations / page {self.page.value()} of {self.page.maximum()}')
        self.rows=self.live.readings((self.page.value()-1)*200,200);self.table.setRowCount(len(self.rows))
        for index,row in enumerate(self.rows):
            values=(row["id"]+" / "+str(row["supersedes"]),f"{row['stage']} / {row['slot']}",row["acquired_at"],row["entered_at"],
                f"{row['raw']} {row['gauge_unit']} / {row['excluded']}",f"{row['actual_load_kn']} / {row['pressure_raw']} {row['pressure_unit']}",
                f"{row['mean_mm']} / {row['spread_mm']}","; ".join(row["warnings"]))
            for col,value in enumerate(values):
                item=QTableWidgetItem(str(value));item.setToolTip(str(value));self.table.setItem(index,col,item)

class LiveWorkspace(QWidget):
    def __init__(self,live):
        super().__init__();self.live=live;self.token=None;self.supersedes=None;self.first_edit=True;self.gauges=[];self.excluded=[]
        layout=QVBoxLayout(self)
        title=QLabel("Live Test - attended manual capture");title.setObjectName("title");layout.addWidget(title)
        self.status=QLabel("No active test");self.status.setWordWrap(True);layout.addWidget(self.status)
        clocks=QGridLayout();self.clock_labels={}
        for index,key in enumerate(("Stage elapsed","Overall elapsed","Next reading","Turnaround")):
            label=QLabel(key+": --");label.setWordWrap(True);label.setObjectName("timing");self.clock_labels[key]=label;clocks.addWidget(label,index//2,index%2)
        layout.addLayout(clocks)
        self.warning=QLabel();self.warning.setWordWrap(True);layout.addWidget(self.warning)
        self.start_group=QGroupBox("Start or recover a saved test");form=QFormLayout(self.start_group)
        self.protocol=QComboBox();self.arrangement=QComboBox();self.calibration=QComboBox()
        for label,control in (("Saved protocol",self.protocol),("Gauge arrangement",self.arrangement),("Calibration (optional)",self.calibration)):
            control.setAccessibleName(label);form.addRow(label,control)
        self.author=QLineEdit();self.author.setAccessibleName("Live operator")
        self.reduced=QCheckBox("Permit reduced-channel mean under documented policy")
        self.policy=QLineEdit();self.policy.setAccessibleName("Reduced channel policy")
        self.recovery_note=QLineEdit();self.recovery_note.setAccessibleName("Recovery acknowledgement and physical status")
        form.addRow("Operator",self.author);form.addRow(self.reduced);form.addRow("Reduced-channel policy",self.policy)
        form.addRow("Recovery acknowledgement / actual physical status",self.recovery_note)
        self.start_button=QPushButton("Start persisted execution");self.start_button.clicked.connect(self.start)
        self.recover_button=QPushButton("Resume interrupted execution") ;self.recover_button.clicked.connect(self.resume)
        refresh=QPushButton("Refresh saved setup choices");refresh.clicked.connect(self.refresh_options)
        form.addRow(self.start_button);form.addRow(self.recover_button);form.addRow(refresh);layout.addWidget(self.start_group)
        self.saved_execution=QComboBox();self.saved_execution.setAccessibleName("Saved execution history")
        history_open=QPushButton("Open completed / aborted execution") ;history_open.clicked.connect(self.open_saved)
        form.addRow(self.saved_execution);form.addRow(history_open)
        self.capture_group=QGroupBox("Observation - blank gauge stays missing")
        capture_layout=QVBoxLayout(self.capture_group);self.gauge_grid=QGridLayout();capture_layout.addLayout(self.gauge_grid)
        entry=QFormLayout();self.acquired=QDateTimeEdit();self.acquired.setTimeZone(QTimeZone.utc());self.acquired.setDisplayFormat("yyyy-MM-dd HH:mm:ss.zzz 'UTC'");self.acquired.setCalendarPopup(True)
        self.acquired.setAccessibleName("Observation acquisition time UTC")
        self.acquired.dateTimeChanged.connect(self.acquisition_edited)
        self.read_stage=QComboBox();self.read_stage.setAccessibleName("Observation stage");self.read_stage.currentIndexChanged.connect(self.refresh_slots)
        self.slot=QComboBox();self.slot.setAccessibleName("Scheduled slot or additional observation")
        self.gauge_unit=QComboBox();self.gauge_unit.addItems(("mm","cm","m"))
        self.load=QLineEdit();self.load.setAccessibleName("Actual measured load")
        self.load_unit=QComboBox();self.load_unit.addItems(("kN","N"));load_row=QHBoxLayout();load_row.addWidget(self.load);load_row.addWidget(self.load_unit)
        self.pressure=QLineEdit();self.pressure.setAccessibleName("Measured pressure")
        self.pressure_unit=QComboBox();self.pressure_unit.addItems(("bar","MPa","kPa"));pressure_row=QHBoxLayout();pressure_row.addWidget(self.pressure);pressure_row.addWidget(self.pressure_unit)
        self.exclusion_reason=QLineEdit();self.notes=QLineEdit();self.notes.setAccessibleName("Observation notes or correction reason")
        for label,control in (("Acquired (editable UTC)",self.acquired),("Observed stage",self.read_stage),("Slot / additional",self.slot),("Gauge input units",self.gauge_unit)):
            entry.addRow(label,control)
        entry.addRow("Actual measured load (optional)",load_row);entry.addRow("Measured pressure (optional)",pressure_row)
        entry.addRow("Gauge exclusion reason",self.exclusion_reason);entry.addRow("Notes / delayed-entry or correction reason",self.notes);capture_layout.addLayout(entry)
        save_row=QHBoxLayout();self.save_button=QPushButton("Save observation durably (Ctrl+Enter)");self.save_button.setAutoDefault(False);self.save_button.setShortcut("Ctrl+Return");self.save_button.clicked.connect(self.save)
        new=QPushButton("New / additional observation");new.clicked.connect(self.new_entry);save_row.addWidget(self.save_button);save_row.addWidget(new);capture_layout.insertLayout(1,save_row)
        self.keypad_save=QShortcut(QKeySequence('Ctrl+Enter'),self);self.keypad_save.activated.connect(self.save_button.click)
        self.entered=QLabel("Nothing saved");self.entered.setWordWrap(True);capture_layout.insertWidget(2,self.entered);layout.addWidget(self.capture_group)
        missed=QPushButton("Mark selected overdue slot missed (notes required)");missed.clicked.connect(self.mark_missed);capture_layout.addWidget(missed)
        self.actions=QGroupBox("Operator-confirmed physical actions - no pump control");action_form=QFormLayout(self.actions)
        self.action_choice=QComboBox()
        for title,kind in ACTIONS:self.action_choice.addItem(title,kind)
        self.action_note=QLineEdit();self.action_note.setAccessibleName("Physical action / recovery note")
        self.physical_time=QCheckBox("Use edited acquisition time for this physical event")
        action_form.addRow(self.action_choice);action_form.addRow("Required action / recovery note",self.action_note);action_form.addRow(self.physical_time)
        confirm=QPushButton("Confirm physical event");confirm.clicked.connect(self.action);action_form.addRow(confirm);layout.addWidget(self.actions)
        reminders=QHBoxLayout();self.sound=QCheckBox("Local sound");self.prealert=QSpinBox();self.prealert.setRange(0,300);self.prealert.setSuffix(" s pre-alert (0 off)")
        reminders.addWidget(self.sound);reminders.addWidget(self.prealert);layout.addLayout(reminders)
        power=QHBoxLayout();self.lease_hours=QSpinBox();self.lease_hours.setRange(1,24);self.lease_hours.setValue(6);self.lease_hours.setSuffix(" h sleep request")
        keep=QPushButton("Request / renew idle sleep prevention");keep.clicked.connect(self.sleep_request)
        release=QPushButton("Release");release.clicked.connect(self.release_sleep)
        power.addWidget(self.lease_hours);power.addWidget(keep);power.addWidget(release);layout.addLayout(power)
        self.power_status=QLabel("Sleep request off. Forced sleep, lid closure and shutdown can interrupt reminders.");self.power_status.setWordWrap(True);layout.addWidget(self.power_status)
        self.summary=QLabel();self.summary.setWordWrap(True);layout.addWidget(self.summary)
        report=QPushButton("Generate capture activity PDF in background");report.clicked.connect(self.report);layout.addWidget(report)
        self.feedback=QLabel();self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        self.history=ReadingsWorkspace(live);layout.addWidget(self.history)
        correct=QPushButton("Correct selected observation (preserve original)");correct.clicked.connect(self.correct);layout.addWidget(correct)
        self.refresh_options();self.configure();self.refresh()
        for control,name in ((self.gauge_unit,'Gauge input units'),(self.load_unit,'Actual load units'),(self.pressure_unit,'Measured pressure units'),(self.exclusion_reason,'Gauge exclusion or missing channel reason'),(self.action_choice,'Observed physical action'),(self.prealert,'Pre-alert seconds'),(self.lease_hours,'Bounded sleep request hours')):control.setAccessibleName(name)

    def refresh_options(self):
        options=self.live.start_options()
        for kind,control in (("protocol",self.protocol),("gauges",self.arrangement),("calibration",self.calibration)):
            selected=control.currentData();control.clear();control.addItem("Select..." if kind!="calibration" else "No calibration",None)
            for row in options[kind]:control.addItem(f"{row['data']['name']} / v{row['version']}",row["id"])
            control.setCurrentIndex(max(0,control.findData(selected)))
        self.saved_execution.clear();self.saved_execution.addItem("Select saved execution",None)
        for row in self.live.records():self.saved_execution.addItem(row["data"]["name"],row["id"])

    def open_saved(self):
        try:
            self.live.select_execution(self.saved_execution.currentData(),self.author.text());self.configure();self.refresh()
        except Exception as error:self.feedback.setText("NOT OPENED: "+str(error))

    def start(self):
        if QMessageBox.question(self,"Start attended test","Start recording this saved protocol and freeze the selected gauge/calibration setup? This does not operate equipment or approve the procedure.")!=QMessageBox.StandardButton.Yes:return
        try:
            self.live.start(self.protocol.currentData(),self.arrangement.currentData(),self.calibration.currentData(),self.author.text(),self.reduced.isChecked(),self.policy.text())
            self.configure();self.refresh();self.feedback.setText("Start event saved. Confirm physical target reached before hold deadlines begin.")
        except Exception as error:self.feedback.setText("NOT STARTED: "+str(error))

    def resume(self):
        try:
            self.live.resume(self.author.text(),self.recovery_note.text())
            self.configure();self.refresh();self.feedback.setText("Recovery acknowledgement saved. UTC elapsed/deadlines remain estimates until a trustworthy new target anchor.")
        except Exception as error:self.feedback.setText("NOT RESUMED: "+str(error))

    def configure(self):
        config=self.live.setup_view();enabled=config is not None
        self.capture_group.setEnabled(enabled);self.actions.setEnabled(enabled)
        self.start_group.setVisible(not enabled or not self.live.view().get("active"))
        if not config:return
        while self.gauge_grid.count():
            item=self.gauge_grid.takeAt(0)
            if item.widget():item.widget().deleteLater()
        self.gauges=[];self.excluded=[]
        capture=config.get("capture")
        if not capture:self.feedback.setText("Legacy execution lacks capture setup; preserve/abort it and configure a new test.");return
        for index,channel in enumerate(capture["gauges"]["data"]["channels"]):
            field=QLineEdit();field.setAccessibleName("Raw gauge "+channel["name"]);field.textEdited.connect(self.entry_begun)
            excluded=QCheckBox("Exclude "+channel["name"]);excluded.setAccessibleName("Exclude gauge "+channel["name"])
            label=QLabel(channel["name"]+" (input units below)")
            self.gauge_grid.addWidget(label,(index//2)*3,index%2);self.gauge_grid.addWidget(field,(index//2)*3+1,index%2);self.gauge_grid.addWidget(excluded,(index//2)*3+2,index%2)
            self.gauges.append(field);self.excluded.append(excluded)
        for index,field in enumerate(self.gauges):
            next_control=self.gauges[index+1] if index+1<len(self.gauges) else self.save_button
            field.returnPressed.connect(next_control.setFocus)
        self.read_stage.blockSignals(True);self.read_stage.clear()
        for index,stage in enumerate(config["stages"],1):self.read_stage.addItem(f"{index} / cycle {stage['cycle']} / {stage['branch']} / target {stage['target_kn']} kN",index)
        self.read_stage.blockSignals(False);self.new_entry();self.history.refresh()

    def entry_begun(self):
        if self.first_edit:
            entry=self.live.begin_entry();self.acquired.setDateTime(QDateTime.fromString(entry["acquired_at"],Qt.DateFormat.ISODateWithMs));self.first_edit=False

    def acquisition_edited(self):self.first_edit=False

    def new_entry(self):
        self.entry_editable(True)
        entry=self.live.begin_entry();self.token=entry["token"];self.supersedes=None;self.first_edit=True
        self.acquired.setDateTime(QDateTime.fromString(entry["acquired_at"],Qt.DateFormat.ISODateWithMs))
        self.first_edit=True
        for field in self.gauges:field.clear()
        for excluded in self.excluded:excluded.setChecked(False)
        self.notes.clear();self.load.clear();self.pressure.clear();self.exclusion_reason.clear();self.save_button.setEnabled(True)
        self.entered.setText("New observation draft - not saved")
        view=self.live.view();self.read_stage.setCurrentIndex(max(0,self.read_stage.findData(max(view.get("stage",1),1))))
        self.refresh_slots()
        if self.gauges:self.gauges[0].setFocus()

    def refresh_slots(self):
        self.slot.clear();self.slot.addItem("Additional observation (no scheduled slot)",None)
        for row in self.live.slot_options(self.read_stage.currentData()):self.slot.addItem(f"Slot {row['slot']} / {row['due_utc']}",row["slot"])

    def request(self):
        return dict(raw=[f.text() or None for f in self.gauges],excluded=[i for i,c in enumerate(self.excluded) if c.isChecked()],
            exclusion_reason=self.exclusion_reason.text(),gauge_unit=self.gauge_unit.currentText(),acquired_at=self.acquired.dateTime().toUTC().toString(Qt.DateFormat.ISODateWithMs),
            stage=self.read_stage.currentData(),slot=self.slot.currentData(),actual_load=self.load.text() or None,load_unit=self.load_unit.currentText(),
            pressure=self.pressure.text() or None,pressure_unit=self.pressure_unit.currentText(),notes=self.notes.text(),supersedes=self.supersedes)

    def save(self):
        if not self.save_button.isEnabled():return False
        self.save_button.setEnabled(False)
        try:
            row=self.live.capture(self.request(),self.token)
            self.entry_editable(False)
            self.entered.setText(f"SAVED {row['id']} / acquired {row['acquired_at']} / entered {row['entered_at']} / mean {row['mean_mm']} mm / spread {row['spread_mm']} mm")
            self.feedback.setText("Durable save confirmed. "+"; ".join(row["warnings"]));self.history.refresh();self.refresh()
            return True
        except Exception as error:
            self.save_button.setEnabled(True);self.feedback.setText("NOT SAVED - entered fields retained: "+str(error));self.entered.setText(self.feedback.text());return False

    def entry_editable(self,enabled):
        for field in [*self.gauges,self.load,self.pressure,self.notes,self.exclusion_reason]:field.setReadOnly(not enabled)
        self.acquired.setReadOnly(not enabled)
        for control in [*self.excluded,self.read_stage,self.slot,self.gauge_unit,self.load_unit,self.pressure_unit]:control.setEnabled(enabled)

    def mark_missed(self):
        try:
            self.live.mark_missed(self.read_stage.currentData(),self.slot.currentData(),self.notes.text())
            self.feedback.setText("Missed slot recorded; no reading or zero value invented.");self.refresh()
        except Exception as error:self.feedback.setText("MISSED EVENT NOT SAVED: "+str(error))

    def correct(self):
        index=self.history.table.currentRow()
        if index<0:self.feedback.setText("Select a saved observation first");return
        row=self.history.rows[index];self.new_entry();self.supersedes=row["id"];self.first_edit=False
        for field,value in zip(self.gauges,row["raw"]):field.setText(value or "")
        for i,check in enumerate(self.excluded):check.setChecked(i in row["excluded"])
        self.exclusion_reason.setText(row["exclusion_reason"]);self.gauge_unit.setCurrentText(row["gauge_unit"])
        self.read_stage.setCurrentIndex(self.read_stage.findData(row["stage"]));self.slot.setCurrentIndex(max(0,self.slot.findData(row["slot"])))
        self.acquired.setDateTime(QDateTime.fromString(row["acquired_at"],Qt.DateFormat.ISODateWithMs))
        self.load.setText(row["actual_load_raw"] or "");self.load_unit.setCurrentText(row["load_unit"])
        self.pressure.setText(row["pressure_raw"] or "");self.pressure_unit.setCurrentText(row["pressure_unit"])
        self.feedback.setText("Correction draft: enter a reason in Notes; original bytes and arithmetic will be preserved.")

    def action(self):
        if QMessageBox.question(self,"Confirm observed physical event","Record the selected action as actually observed? No equipment is operated. Enter a reason for early/missed-stage checks or recovery.")!=QMessageBox.StandardButton.Yes:return
        try:
            self.live.action(self.action_choice.currentData(),self.action_note.text(),self.acquired.dateTime().toUTC().toString(Qt.DateFormat.ISODateWithMs) if self.physical_time.isChecked() else None)
            self.refresh_slots();self.refresh();self.feedback.setText("Physical event saved durably. No automatic physical load change.")
        except Exception as error:self.feedback.setText("EVENT NOT SAVED: "+str(error)+". Use Record physical exception to document an out-of-plan occurrence without guessing state.")

    def refresh(self):
        view=self.live.view(self.prealert.value());self.status.setText(view["banner"])
        if not self.live.setup_view():self.recover_button.setEnabled(self.live.pending is not None);return view
        self.clock_labels["Stage elapsed"].setText("Stage elapsed: "+view["stage_elapsed"])
        self.clock_labels["Overall elapsed"].setText("Overall elapsed: "+view["overall_elapsed"])
        next_due=view["next_due"]
        self.clock_labels["Next reading"].setText("Next reading: "+view["countdown"]+(" | "+next_due["status"]+" | due "+next_due["due_utc"] if next_due else ""))
        self.clock_labels["Turnaround"].setText("Turnaround: "+view["turnaround_text"])
        self.warning.setText(view["uncertainty"] or ("Reminder pause: physical elapsed continues" if view["reminders_paused"] else "Stage reminders do not operate equipment. Observations remain available during warnings."))
        self.summary.setText(f"Maximum captured mean: {view['maximum_mm']} mm | Latest zero-recovery residual: {view['residual_mm']} mm | Recovered from maximum captured mean: {view['recovered_mm']} mm. No failure/acceptance interpretation.")
        if view["alert"] and self.sound.isChecked():QApplication.beep()
        if self.live.power:self.power_status.setText(self.live.power.status()+". Forced sleep/lid/shutdown and closed application can interrupt reminders.")
        return view

    def sleep_request(self):
        try:
            if not self.live.view().get("active"):raise ValueError("Start/resume an attended active test first")
            self.power_status.setText(self.live.power.acquire(self.lease_hours.value()*3600))
        except Exception as error:self.power_status.setText(str(error))
    def release_sleep(self):
        if self.live.power:self.live.power.release();self.refresh()
    def report(self):
        try:self.feedback.setText("Capture report queued / generated: "+str(self.live.create_report())+". Reports register shows completion or failure.")
        except Exception as error:self.feedback.setText("REPORT NOT QUEUED: "+str(error))
