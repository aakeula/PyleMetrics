"""Native setup forms. All persistence/report work goes through application service."""
from datetime import datetime, timezone
from PySide6.QtCore import Qt, QUrl, QDateTime, QTimeZone
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLineEdit,
    QComboBox,QPushButton,QLabel,QTabWidget,QSpinBox,QTableWidget,QTableWidgetItem,
    QMessageBox,QFileDialog,QDialog,QHeaderView,QDateTimeEdit,QCheckBox)
from pylemetrics.application.projects import ProjectService

FIELDS = {
 "project": (("name","Project name"),("code","Project code"),("location","Site / location"),("client","Client"),("team","Responsible team"),("timezone","IANA timezone")),
 "pile": (("name","Pile identifier"),("diameter_mm","Diameter (mm)"),("length_m","Length (m)"),("pile_type","Pile type")),
 "test": (("name","Test identifier"),("pile_id","Pile"),("swl_kn","SWL / reference load (kN)"),("planned_max_kn","Planned maximum test load (kN)"),("procedure","Adopted procedure / edition (if known)")),
 "equipment": (("name","Equipment identifier"),("equipment_type","Equipment type"),("serial","Serial number"),("capacity_kn","Capacity (kN), optional"),("inspection","Inspection / calibration reference")),
 "calibration": (("name","Calibration reference"),("equipment_id","Equipment"),("direction","Calibration direction"),("pressure_unit","Pressure unit"),("coefficient","Coefficient (output units per input unit)"),("offset","Offset (output units)"),("range_min","Valid input minimum"),("range_max","Valid input maximum"),("date","Calibration date / validity")),
 "gauges": (("name","Gauge arrangement identifier"),("test_id","Test"),("convention","Reading convention"),("positive_direction","Positive movement direction")),
}
CHOICES = {"direction": [("Pressure to load","pressure_to_load"),("Load to pressure","load_to_pressure")],
           "pressure_unit": [(v,v) for v in ("bar","MPa","kPa")],
           "convention": [("Absolute instrument readings","absolute"),("Already zero-referenced movement","zero_referenced")],
           "positive_direction": [("Downward","down"),("Upward","up")]}

class RecordForm(QWidget):
    def __init__(self,kind,service,on_saved):
        super().__init__()
        self.kind,self.service,self.on_saved=kind,service,on_saved
        self.current=None
        self.controls={}
        layout=QVBoxLayout(self)
        self.selector=QComboBox()
        self.selector.setAccessibleName(f"Select {kind} record to edit")
        self.selector.currentIndexChanged.connect(self.load_selected)
        layout.addWidget(self.selector)
        form=QFormLayout()
        for key,label in FIELDS[kind]:
            control=QComboBox() if key in CHOICES or key.endswith("_id") else QLineEdit()
            if key in CHOICES:
                control.addItem("Select...",None)
                for title,value in CHOICES[key]: control.addItem(title,value)
            control.setAccessibleName(label)
            self.controls[key]=control
            form.addRow(label,control)
        self.author=QLineEdit()
        self.author.setAccessibleName("Operator / author")
        self.reason=QLineEdit()
        self.reason.setAccessibleName("Correction reason")
        self.specify_acquired=QCheckBox("Specify acquisition time; otherwise use save time")
        self.acquired=QDateTimeEdit(QDateTime.currentDateTimeUtc())
        self.acquired.setTimeZone(QTimeZone.utc())
        self.acquired.setDisplayFormat("yyyy-MM-dd HH:mm:ss 'UTC'")
        self.acquired.setCalendarPopup(True)
        self.acquired.setEnabled(False)
        self.specify_acquired.toggled.connect(self.acquired.setEnabled)
        self.acquired.setAccessibleName("Acquired time in UTC")
        form.addRow("Operator / author *",self.author)
        form.addRow("Correction reason (required for revisions)",self.reason)
        form.addRow(self.specify_acquired)
        form.addRow("Acquired time (UTC)",self.acquired)
        layout.addLayout(form)
        if kind == "test":
            layout.addWidget(QLabel("Actual applied load: not captured | Interpreted failure load: not evaluated"))
        if kind == "calibration":
            self.unit_label=QLabel("Select direction and pressure units. No default coefficient is supplied.")
            layout.addWidget(self.unit_label)
            self.controls["direction"].currentIndexChanged.connect(self.update_units)
            self.controls["pressure_unit"].currentIndexChanged.connect(self.update_units)
        if kind == "gauges":
            self.count=QSpinBox();self.count.setRange(1,16);self.count.setValue(4)
            self.count.setAccessibleName("Gauge channel count")
            layout.addWidget(QLabel("Channel count (1-16), default four; blank baseline remains missing"))
            layout.addWidget(self.count)
            self.channels=QTableWidget(4,3)
            self.channels.setHorizontalHeaderLabels(["Gauge ID","Resolution (mm)","Baseline (mm), optional"])
            self.channels.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            self.channels.setMinimumHeight(190)
            layout.addWidget(self.channels)
            self.count.valueChanged.connect(self.resize_channels)
            self.resize_channels(4)
        save=QPushButton("Save setup revision")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.feedback=QLabel("No changes saved")
        self.feedback.setWordWrap(True)
        layout.addWidget(self.feedback)
        layout.addStretch()

    def update_units(self):
        direction=self.controls["direction"].currentData()
        pressure=self.controls["pressure_unit"].currentData()
        if not direction or not pressure:
            return
        a,b=(pressure,"kN") if direction=="pressure_to_load" else ("kN",pressure)
        self.unit_label.setText(f"Load = coefficient x pressure + offset" if direction=="pressure_to_load" else "Pressure = coefficient x load + offset")
        self.unit_label.setText(self.unit_label.text()+f" | Input {a}; output {b}. No conversion is applied in Stage 2.")

    def resize_channels(self,count):
        self.channels.setRowCount(count)
        for row in range(count):
            for col in range(3):
                if self.channels.item(row,col) is None:
                    self.channels.setItem(row,col,QTableWidgetItem(f"G{row+1}" if col==0 else ""))

    def refresh(self):
        self.selector.blockSignals(True)
        self.selector.clear()
        self.selector.addItem("New record",None)
        for record in self.service.records(self.kind):
            self.selector.addItem(f"{record['data']['name']} / v{record['version']}",record)
        self.selector.blockSignals(False)
        self.refresh_links()
        if self.kind == "project" and self.selector.count() > 1:
            self.selector.setCurrentIndex(1)
        self.load_selected()

    def refresh_links(self):
        for key,control in self.controls.items():
            if key.endswith("_id"):
                selected=control.currentData()
                control.clear();control.addItem("Select...",None)
                target={"pile_id":"pile","test_id":"test","equipment_id":"equipment"}[key]
                for record in self.service.records(target):
                    control.addItem(record["data"]["name"],record["id"])
                control.setCurrentIndex(max(0,control.findData(selected)))

    def load_selected(self):
        self.current=self.selector.currentData()
        data=self.current["data"] if self.current else {}
        for key,control in self.controls.items():
            value=data.get(key, "Africa/Lagos" if key=="timezone" else "")
            if isinstance(control,QComboBox):
                control.setCurrentIndex(max(0,control.findData(value)))
            else:
                control.setText(str(value))
        self.reason.clear();self.specify_acquired.setChecked(False)
        self.acquired.setDateTime(QDateTime.currentDateTimeUtc())
        if self.kind=="gauges":
            channels=data.get("channels",[{} for _ in range(4)])
            self.count.setValue(len(channels))
            self.resize_channels(len(channels))
            for row,channel in enumerate(channels):
                for col,key in enumerate(("name","resolution_mm","baseline_mm")):
                    value=channel.get(key,f"G{row+1}" if col==0 else "")
                    self.channels.item(row,col).setText("" if value is None else str(value))
        self.feedback.setText("Editing saved record: correction reason required" if self.current else "New record; nothing saved")

    def values(self):
        data={key:(control.currentData() if isinstance(control,QComboBox) else control.text().strip()) for key,control in self.controls.items()}
        if self.kind=="test":
            data.update(actual_load_kn=None,interpreted_failure_kn=None)
        if self.kind=="calibration":
            pressure=data["pressure_unit"]
            a,b=(pressure,"kN") if data["direction"]=="pressure_to_load" else ("kN",pressure)
            data.update(input_unit=a,output_unit=b)
        if self.kind=="gauges":
            data["channels"]=[]
            for row in range(self.count.value()):
                values=[self.channels.item(row,col).text().strip() for col in range(3)]
                data["channels"].append({"name":values[0],"resolution_mm":values[1],"baseline_mm":values[2] or None})
        return data

    def save(self):
        try:
            result=self.service.save(self.kind,self.values(),self.author.text(),
                self.current["id"] if self.current else None,
                self.current["version"] if self.current else 0,
                self.reason.text(),self.acquired.dateTime().toUTC().toString(Qt.DateFormat.ISODateWithMs) if self.specify_acquired.isChecked() else None)
        except Exception as error:
            self.feedback.setText("NOT SAVED - entered fields retained: "+str(error))
            return False
        self.on_saved(self.kind)
        for index in range(self.selector.count()):
            item=self.selector.itemData(index)
            if item and item["id"]==result["id"]:
                self.selector.setCurrentIndex(index)
                break
        self.feedback.setText(f"Saved revision {result['version']} durably")
        return True

class SetupWorkspace(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        layout=QVBoxLayout(self)
        title=QLabel("Project setup - durable local records")
        title.setObjectName("title");layout.addWidget(title)
        layout.addWidget(QLabel("Save creates an immutable revision and activity. No physical test is running."))
        self.tabs=QTabWidget()
        self.forms={kind:RecordForm(kind,service,self.saved) for kind in FIELDS}
        for kind,form in self.forms.items(): self.tabs.addTab(form,kind.title())
        layout.addWidget(self.tabs)

    def refresh(self):
        for form in self.forms.values():form.refresh()

    def saved(self,kind):
        self.forms[kind].refresh()
        for other,form in self.forms.items():
            if other != kind:
                form.refresh_links()

class PdfPreview(QDialog):
    def __init__(self,path,parent=None):
        super().__init__(parent)
        from PySide6.QtPdf import QPdfDocument
        from PySide6.QtPdfWidgets import QPdfView
        self.setWindowTitle("PyleMetrics - report preview")
        self.resize(900,700)
        layout=QVBoxLayout(self)
        self.document=QPdfDocument(self)
        error=self.document.load(path)
        if error != QPdfDocument.Error.None_:
            raise ValueError("PDF preview failed: "+str(error))
        view=QPdfView(self)
        view.setDocument(self.document)
        view.setPageMode(QPdfView.PageMode.MultiPage)
        view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        layout.addWidget(view)
        close=QPushButton("Close preview");close.clicked.connect(self.accept);layout.addWidget(close)

class ReportWorkspace(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        layout=QVBoxLayout(self)
        self.activities=QComboBox();self.activities.setAccessibleName("Persisted activity cutoff")
        layout.addWidget(QLabel("Generate a report from a saved activity cutoff"));layout.addWidget(self.activities)
        self.activity_page=QSpinBox();self.activity_page.setMinimum(1);self.activity_page.setAccessibleName('Activity page, latest first, 200 cutoffs per page')
        self.activity_page.valueChanged.connect(self.refresh);layout.addWidget(self.activity_page)
        self.template=QComboBox();self.template.setAccessibleName('Report template and available formats')
        for label,value in [('Activity report (PDF)','activity'),('Field sheet (PDF + XLSX)','field'),('Complete test report (PDF + XLSX)','complete')]:self.template.addItem(label,value)
        layout.addWidget(self.template)
        row=QHBoxLayout()
        for text,issue in (("Generate draft",False),("Issue new revision",True)):
            button=QPushButton(text);button.clicked.connect(lambda checked=False,issued=issue:self.generate(issued));row.addWidget(button)
        layout.addLayout(row)
        self.search=QLineEdit();self.search.setPlaceholderText('Search reports: project, pile, test, identity, status or template');self.search.setAccessibleName('Search report register');self.search.textChanged.connect(self.filter_rows);layout.addWidget(self.search)
        self.register=QTableWidget(0,7)
        self.register.setHorizontalHeaderLabels(["Created (UTC)","Activity","Revision","Status","Report ID","Template","Formats"])
        self.register.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.register.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.register.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.register.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.register)
        self.format=QComboBox();self.format.setAccessibleName('Registered artifact format');layout.addWidget(self.format)
        self.register.itemSelectionChanged.connect(self.update_formats)
        actions=QHBoxLayout()
        for text,callback in (("Preview PDF",self.preview),("Save As",self.save_as),("Open selected format",self.open_file),("Show in folder",self.show_folder)):
            button=QPushButton(text);button.clicked.connect(callback);actions.addWidget(button)
        layout.addLayout(actions)
        csv_button=QPushButton("Save protocol table as CSV")
        csv_button.clicked.connect(self.save_table)
        layout.addWidget(csv_button)
        self.feedback=QLabel();self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        self.rows=[]

    def refresh(self,*unused):
        selected=self.activities.currentData()
        self.activities.clear()
        self.activity_page.blockSignals(True);self.activity_page.setMaximum(max(1,(self.service.activity_count()+199)//200));self.activity_page.blockSignals(False)
        for activity in self.service.activity_options(200,(self.activity_page.value()-1)*200):
            self.activities.addItem(f"{activity['seq']} / {activity['kind']} / {activity['entered_at']}",activity["id"])
        index=self.activities.findData(selected)
        if index>=0:self.activities.setCurrentIndex(index)
        self.rows=self.service.report_headers()
        self.filter_rows()

    def filter_rows(self):
        import json
        query=self.search.text().strip().casefold()
        def matches(r):
            terms=[str(r[k]) for k in ('id','activity_id','revision','status','created_at')]
            terms += [r['template'],r['report_type'],*r['names']]
            return query in ' '.join(terms).casefold()
        self.filtered=[r for r in getattr(self,'rows',[]) if matches(r)]
        self.register.setRowCount(len(self.filtered))
        for row,record in enumerate(self.filtered):
            for col,key in enumerate(("created_at","activity_id","revision","status","id")):
                self.register.setItem(row,col,QTableWidgetItem(str(record[key])))
            self.register.setItem(row,5,QTableWidgetItem(record['template']))
            self.register.setItem(row,6,QTableWidgetItem(' / '.join(self.service.report_formats(record['id']))))
        if self.filtered:self.register.selectRow(0)
        self.update_formats()

    def update_formats(self):
        selected=self.format.currentText();self.format.clear()
        row=self.register.currentRow()
        if 0<=row<len(getattr(self,'filtered',[])):
            self.format.addItems(self.service.report_formats(self.filtered[row]['id']))
            index=self.format.findText(selected)
            if index>=0:self.format.setCurrentIndex(index)

    def selected(self):
        row=self.register.currentRow()
        if row<0:raise ValueError("Select a report in the register")
        return self.filtered[row]["id"]

    def generate(self,issued=False):
        if issued and QMessageBox.question(self,"Issue report", "Issue a new immutable report revision of the selected saved activity? This is local attribution, not engineering approval.") != QMessageBox.StandardButton.Yes:
            return
        try:
            if self.service.jobs:
                job=self.service.begin_report(self.activities.currentData(),issued,self.template.currentData())
                self.feedback.setText("Report queued: "+job+". Capture remains available; completion/failure appears in the status bar.")
                return
            report_id=self.service.generate_report(self.activities.currentData(),issued,self.template.currentData())
            self.refresh()
            self.feedback.setText("Generated "+report_id+". Saved snapshots and earlier revisions are preserved.")
        except Exception as error:self.feedback.setText("REPORT NOT GENERATED: "+str(error))

    def preview(self):
        try:
            dialog=PdfPreview(self.service.report_path(self.selected()),self)
            dialog.exec()
        except Exception as error:self.feedback.setText("PREVIEW FAILED: "+str(error))

    def save_as(self):
        try:
            report=self.selected()
            format=self.format.currentText()
            path,_=QFileDialog.getSaveFileName(self,"Save registered report copy",self.service.report_filename(report,format),f'{format.upper()} (*.{format})',options=QFileDialog.Option.DontConfirmOverwrite)
            if not path:
                self.feedback.setText('Save As cancelled. Registered artifacts preserved.');return
            from pathlib import Path
            if Path(path).suffix.lower()!='.'+format:raise ValueError('Use the selected format extension: .'+format)
            overwrite=Path(path).exists()
            if overwrite and QMessageBox.question(self,'Replace external copy?',path+' already exists. Replace this external copy?')!=QMessageBox.StandardButton.Yes:
                self.feedback.setText('Overwrite cancelled. Existing file preserved.');return
            self.service.save_report_as(report,path,format,overwrite)
            self.feedback.setText("Saved "+format.upper()+" copy to "+path)
        except Exception as error:self.feedback.setText("COPY NOT SAVED: "+str(error))

    def open_file(self):
        try:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.service.report_path(self.selected(),self.format.currentText()))):
                raise ValueError("No application accepted the selected format")
        except Exception as error:self.feedback.setText("OPEN FAILED: "+str(error))

    def save_table(self):
        try:
            report=self.selected()
            path,_=QFileDialog.getSaveFileName(self,"Save protocol table copy","PyleMetrics-protocol.csv","CSV (*.csv)")
            if not path:return
            self.service.export_protocol_table(report,path)
            self.feedback.setText("Saved immutable protocol snapshot table to "+path)
        except Exception as error:self.feedback.setText("TABLE NOT SAVED: "+str(error))

    def show_folder(self):
        try:
            path=QUrl.fromLocalFile(self.service.report_path(self.selected()))
            path.setPath(path.path().rsplit("/",1)[0])
            if not QDesktopServices.openUrl(path):raise ValueError("Could not open report folder")
        except Exception as error:self.feedback.setText("OPEN FOLDER FAILED: "+str(error))
