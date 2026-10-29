"""Ordinary historical import forms. Displays application previews; no parsing/math/SQL."""
import json
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QLineEdit,
    QSpinBox,QCheckBox,QTableWidget,QTableWidgetItem,QHeaderView,QFileDialog,QMessageBox,QGroupBox,QLayout,QSizePolicy)

class ImportWorkspace(QWidget):
    def __init__(self,service):
        super().__init__();self.service=service;self.imports=service.imports;self.source=None;self.path=None;self.preview=None;self.token=None;self.busy=False
        self.amendments={};self.decisions={};self.job=None;self.signature=None
        layout=QVBoxLayout(self);layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        title=QLabel('Historical import - preview and review');title.setObjectName('title');layout.addWidget(title)
        note=QLabel('Historical files never start live clocks or create physical events. Originals remain unchanged. Map source columns, validate, resolve duplicates and confirm the saved target identity.');note.setWordWrap(True);layout.addWidget(note)
        buttons=QHBoxLayout()
        for text,callback in [('Open CSV / XLSX',self.open_source),('Save CSV template',lambda:self.template('csv')),('Save XLSX template',lambda:self.template('xlsx'))]:
            button=QPushButton(text);button.clicked.connect(callback);buttons.addWidget(button)
        layout.addLayout(buttons);self.source_label=QLabel('No source loaded');self.source_label.setWordWrap(True);layout.addWidget(self.source_label)
        form=QFormLayout();self.adapter=QComboBox();self.adapter.addItems(['Generic','Arowojobe','CHARVET']);self.sheet=QComboBox()
        self.start=QSpinBox();self.end=QSpinBox()
        for control in (self.start,self.end):control.setRange(1,10000)
        self.start.setValue(2);self.end.setValue(100)
        for label,control in [('Layout adapter',self.adapter),('Source sheet',self.sheet),('First data row',self.start),('Last data row',self.end)]:form.addRow(label,control)
        reset=QPushButton('Apply adapter / sheet mapping');reset.setMinimumHeight(40);reset.clicked.connect(self.defaults);form.addRow(reset)
        self.test=QComboBox()
        for row in service.records('test'):self.test.addItem(row['data']['name']+' / '+row['id'],row['id'])
        form.addRow('Saved target test (review identity)',self.test)
        self.count=QSpinBox();self.count.setRange(1,16);self.count.setValue(4);form.addRow('Expected gauge channels',self.count)
        self.load_unit=QComboBox();self.load_unit.addItems(['kN','N']);form.addRow('Declared source load units',self.load_unit)
        self.pressure_unit=QComboBox();self.pressure_unit.addItems(['bar','MPa','kPa']);form.addRow('Declared source pressure units',self.pressure_unit)
        self.gauge_unit=QComboBox();self.gauge_unit.addItems(['mm','cm','m']);form.addRow('Declared source gauge units',self.gauge_unit)
        self.date_format=QComboBox();self.date_format.addItems(['iso','dmy','mdy']);form.addRow('Source calendar date order',self.date_format)
        self.convention=QComboBox();self.convention.addItems(['zero_referenced','absolute']);form.addRow('Original gauge convention',self.convention)
        self.direction=QComboBox();self.direction.addItems(['down','up']);form.addRow('Positive movement direction',self.direction)
        self.baselines=QLineEdit(',,,');self.baselines.setPlaceholderText('One comma-separated baseline in mm per channel; empty means missing');form.addRow('Baselines (mm)',self.baselines)
        self.calibration=QComboBox();self.calibration.addItem('No calibration - retain pressure only',None)
        for row in service.records('calibration'):self.calibration.addItem(row['data']['name']+' / v'+str(row['version']),row)
        form.addRow('Frozen calibration / direction',self.calibration)
        self.reduced=QCheckBox('Allow a documented reduced-channel mean');form.addRow(self.reduced)
        self.policy=QLineEdit();form.addRow('Reduced-channel policy / reason',self.policy)
        self.author=QLineEdit();form.addRow('Import / amendment operator',self.author)
        form.setVerticalSpacing(8)
        form_widget=QWidget();form_widget.setLayout(form);form.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.settings_form=form;self.settings_widget=form_widget
        form_widget.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Minimum)
        layout.addWidget(form_widget)
        self.mapping=QTableWidget(0,2);self.mapping.setHorizontalHeaderLabels(['Field','Source column letter (blank = unmapped)'])
        self.mapping.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.mapping.setMinimumHeight(200);layout.addWidget(self.mapping)
        self.validate_button=QPushButton('Validate mapped rows / refresh preview');self.validate_button.clicked.connect(self.validate);layout.addWidget(self.validate_button)
        self.summary=QLabel();self.summary.setWordWrap(True);layout.addWidget(self.summary)
        self.first_row=QSpinBox();self.first_row.setRange(1,1);self.first_row.setPrefix('First displayed preview row: ');self.first_row.valueChanged.connect(lambda:self.show_preview() if self.preview else None);layout.addWidget(self.first_row)
        self.rows=QTableWidget(0,6);self.rows.setHorizontalHeaderLabels(['Source row','Status','Acquired UTC / uncertainty','Mean mm / n','Raw gauges / source mean','Issues / duplicate references'])
        self.rows.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.rows.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.rows.setSelectionMode(QTableWidget.SelectionMode.SingleSelection);self.rows.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.rows.setMinimumHeight(230);layout.addWidget(self.rows)
        self.details=QLabel('Select a row to inspect original cells, formulas and caches.');self.details.setWordWrap(True);self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);layout.addWidget(self.details)
        self.rows.itemSelectionChanged.connect(self.show_details)
        resolution=QGroupBox('Selected preview row - source remains immutable');resolve=QFormLayout(resolution)
        self.reason=QLineEdit();resolve.addRow('Decision / amendment reason',self.reason)
        self.change_field=QComboBox();self.change_field.addItems(['date','time','load','pressure','mean','differential','load_unit','pressure_unit','gauge_unit',*(f'g{i}' for i in range(1,17))])
        self.change_value=QLineEdit();resolve.addRow('Amendment field',self.change_field);resolve.addRow('Authorized corrected value (blank = missing)',self.change_value)
        actions=QHBoxLayout()
        for text,callback in [('Exclude row',lambda:self.decide('exclude')),('Keep duplicate separately',lambda:self.decide('keep')),('Add authorized amendment',self.amend_preview)]:
            button=QPushButton(text);button.clicked.connect(callback);actions.addWidget(button)
        resolve.addRow(actions);layout.addWidget(resolution)
        self.review=QLineEdit();self.uncertainty=QLineEdit();self.confirm=QCheckBox('I reviewed source discrepancies and all mapped source settings')
        layout.addWidget(QLabel('Discrepancy review acknowledgement'));layout.addWidget(self.review)
        layout.addWidget(QLabel('Historical chronology uncertainty (required when dates/times are unresolved)'));layout.addWidget(self.uncertainty);layout.addWidget(self.confirm)
        self.commit_button=QPushButton('Import reviewed rows durably');self.commit_button.clicked.connect(self.commit);layout.addWidget(self.commit_button)
        exports=QHBoxLayout()
        for format in ('csv','xlsx'):
            button=QPushButton('Export rejected / excluded '+format.upper());button.clicked.connect(lambda checked=False,f=format:self.export(f));exports.addWidget(button)
        layout.addLayout(exports)
        saved=QGroupBox('Saved imports - corrections append a new immutable revision');saved_form=QFormLayout(saved)
        self.saved=QComboBox();self.saved_key=QComboBox();self.saved.currentIndexChanged.connect(self.saved_rows);saved_form.addRow('Saved import',self.saved);saved_form.addRow('Saved source row',self.saved_key)
        view=QPushButton('View saved source review');view.clicked.connect(self.view_saved);saved_form.addRow(view)
        button=QPushButton('Amend saved row using field, value, operator and reason above');button.clicked.connect(self.amend_saved);saved_form.addRow(button)
        report=QPushButton('Generate saved import summary PDF');report.clicked.connect(self.report);saved_form.addRow(report);layout.addWidget(saved)
        for format in ('csv','xlsx'):
            button=QPushButton('Export saved rejected / excluded '+format.upper());button.clicked.connect(lambda checked=False,f=format:self.export_saved(f));saved_form.addRow(button)
        self.feedback=QLabel();self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(200);self.refresh_saved()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        # Stylesheet padding is resolved after construction; never compress this long form.
        for child in self.settings_widget.findChildren(QWidget):child.ensurePolished()
        self.settings_widget.setMinimumHeight(self.settings_form.sizeHint().height()+20)

    def run(self,work,publish):
        if self.busy:raise ValueError('An import task is still running')
        self.busy=True
        def done(result):
            try:publish(result)
            finally:self.busy=False
            return 'Historical import preview ready'
        if self.service.jobs:self.job=self.service.jobs.submit(work,done)
        else:
            try:done(work())
            except Exception:self.busy=False;raise

    def poll(self):
        if self.job and self.job in self.service.jobs.finished:
            result=self.service.jobs.finished[self.job];self.job=None;self.busy=False
            if result['status']=='failed':self.feedback.setText('IMPORT TASK FAILED: '+result['error'])

    def open_source(self):
        path,_=QFileDialog.getOpenFileName(self,'Historical source (max 32 MiB)','','Source (*.csv *.xlsx)')
        if path:self.load(path)

    def load(self,path):
        try:
            def ready(source):
                self.source=source;self.path=path;self.preview=None;self.token=None;self.amendments={};self.decisions={};self.sheet.clear();self.sheet.addItems(list(source['sheets']))
                self.source_label.setText(source['name']+' / SHA256 '+source['sha256']);self.defaults()
            self.run(lambda:self.imports.read(path),ready);self.feedback.setText('Reading source in background; source formulas are not executed')
        except Exception as error:self.fail(error)

    def defaults(self):
        try:
            if not self.source:raise ValueError('Load a source file')
            config=self.imports.default_mapping(self.source,self.adapter.currentText(),self.sheet.currentText());self.sheet.setCurrentText(config['sheet'])
            if self.adapter.currentText()=='CHARVET':self.date_format.setCurrentText('dmy');self.pressure_unit.setCurrentText('MPa')
            if self.adapter.currentText()=='Arowojobe':self.pressure_unit.setCurrentText('bar')
            self.start.setValue(config['start']);self.end.setValue(config['end']);self.mapping.setRowCount(0)
            for field in ['observation_id','date','time','load','pressure','mean','differential','load_unit','pressure_unit','gauge_unit',*(f'g{i}' for i in range(1,17))]:
                r=self.mapping.rowCount();self.mapping.insertRow(r);item=QTableWidgetItem(field);item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable);self.mapping.setItem(r,0,item);self.mapping.setItem(r,1,QTableWidgetItem(config['columns'].get(field,'')))
        except Exception as error:self.fail(error)

    def inputs(self):
        if not self.source:raise ValueError('Load a source file')
        zone=self.service.records('project')[0]['data']['timezone']
        config=dict(sheet=self.sheet.currentText(),start=self.start.value(),end=self.end.value(),columns={self.mapping.item(r,0).text():self.mapping.item(r,1).text().strip().upper() for r in range(self.mapping.rowCount()) if self.mapping.item(r,1).text().strip()})
        options=dict(timezone=zone,date_format=self.date_format.currentText(),gauge_count=self.count.value(),load_unit=self.load_unit.currentText(),pressure_unit=self.pressure_unit.currentText(),gauge_unit=self.gauge_unit.currentText(),
            convention=self.convention.currentText(),positive_direction=self.direction.currentText(),baselines_mm=[v.strip() or None for v in self.baselines.text().split(',')],calibration=self.calibration.currentData(),allow_reduced=self.reduced.isChecked(),reduced_policy=self.policy.text())
        return config,options

    def input_signature(self):return json.dumps([self.adapter.currentText(),self.inputs(),self.amendments,self.decisions],sort_keys=True)

    def validate(self):
        try:
            config,options=self.inputs();options['_existing']=self.imports.duplicate_context();versions=[(r['id'],r['version']) for r in options['_existing']]
            signature=self.input_signature();source=self.source;adapter=self.adapter.currentText();amendments=json.loads(json.dumps(self.amendments));decisions=json.loads(json.dumps(self.decisions))
            def ready(preview):
                preview['existing_versions']=versions;self.preview=preview;self.signature=signature;self.token=self.imports.remember(preview,self.path);self.first_row.setMaximum(len(preview['rows']));self.show_preview()
            self.run(lambda:self.imports.preview(source,adapter,config,options,amendments,decisions),ready)
        except Exception as error:self.fail(error)

    def show_preview(self):
        preview=self.preview;rows=preview['rows'];offset=self.first_row.value()-1;self.display_rows=rows[offset:offset+200];self.rows.setRowCount(len(self.display_rows))
        self.summary.setText(f'{len(rows)} validated rows (up to 200 displayed; use row selector for others). '+ '; '.join(f['code']+': '+f['message'] for f in preview['flags']))
        for i,row in enumerate(self.display_rows):
            texts=[row['key'],row['status'],row.get('acquired_at') or row.get('chronology','unavailable'),str(row.get('mean_mm'))+' / '+str(row.get('denominator')),
                str([row['values'].get(f'g{n}') for n in range(1,preview['options']['gauge_count']+1)])+' / source '+str(row.get('source_mean')),
                '; '.join(row['errors']+row['warnings'])+' / duplicates '+str(row['duplicates'])]
            for c,text in enumerate(texts):self.rows.setItem(i,c,QTableWidgetItem(text))
        self.feedback.setText('Validated. Rejected rows are retained in the import review; duplicate rows need Keep or Exclude. Review chronology before committing.')

    def selected_key(self):
        if not self.preview or self.rows.currentRow()<0:raise ValueError('Select a preview row')
        return self.display_rows[self.rows.currentRow()]['key']

    def show_details(self):
        if not self.preview or self.rows.currentRow()<0 or self.rows.currentRow()>=len(getattr(self,'display_rows',[])):return
        row=self.display_rows[self.rows.currentRow()]
        lines=[row['key']+' / '+row['status'],*row['errors'],*row['warnings']]
        for field,cell in row['evidence'].items():
            lines.append(f"{field} / {row['sheet']}!{cell['cell']}: original {cell.get('value')} / XML raw {cell.get('raw')} / formula {cell.get('formula')} / cached {cell.get('cached')}")
        self.details.setText('\n'.join(lines))

    def decide(self,action):
        try:
            if not self.reason.text().strip():raise ValueError('Document a row decision reason')
            self.decisions[self.selected_key()]=dict(action=action,reason=self.reason.text());self.validate()
        except Exception as error:self.fail(error)

    def amend_preview(self):
        try:
            key=self.selected_key();self.amendments.setdefault(key,[]).append(dict(changes={self.change_field.currentText():self.change_value.text() or None},author=self.author.text(),reason=self.reason.text()))
            self.validate()
        except Exception as error:self.fail(error)

    def commit(self):
        try:
            if self.busy or self.signature!=self.input_signature():raise ValueError('Validate the current mapping/settings before importing')
            work,publish=self.imports.commit_tasks(self.token,self.test.currentData(),self.author.text(),self.review.text(),self.uncertainty.text(),self.confirm.isChecked())
            def ready(prepared):
                saved=publish(prepared)
                self.token=None;self.refresh_saved();self.feedback.setText('SAVED historical import '+saved['id']+'. No live clocks or physical events created. Summary PDF is available below and in Reports.')
            self.run(work,ready)
        except Exception as error:self.fail(error)

    def refresh_saved(self):
        self.saved.clear()
        for row in self.imports.headers():self.saved.addItem(row['data']['name']+' / v'+str(row['version']),row['id'])

    def saved_rows(self):
        self.saved_key.clear()
        record=self.service.record(self.saved.currentData()) if self.saved.currentData() else None
        if record:
            for row in record['data']['rows']:self.saved_key.addItem(row['key']+' / '+row['status'],row['key'])

    def view_saved(self):
        try:
            if self.busy:raise ValueError('Wait for the import task to finish')
            record=self.service.record(self.saved.currentData())
            self.preview=record['data'];self.token=None;self.signature=None;self.first_row.setMaximum(len(self.preview['rows']));self.show_preview()
            self.feedback.setText('Saved source review v'+str(record['version'])+' loaded. Select a row for original cells; use saved-row amendment controls for corrections.')
        except Exception as error:self.fail(error)

    def amend_saved(self):
        try:
            self.imports.amend(self.saved.currentData(),self.saved_key.currentData(),{self.change_field.currentText():self.change_value.text() or None},self.author.text(),self.reason.text())
            self.refresh_saved();self.feedback.setText('Amendment saved as a new revision. Earlier rows and issued summaries remain unchanged.')
        except Exception as error:self.fail(error)

    def report(self):
        try:
            record=next(r for r in self.imports.existing() if r['id']==self.saved.currentData())
            self.service.begin_report(self.service.latest_activity(record['id'],record['version']));self.feedback.setText('Summary PDF requested; open Reports for status, preview, issue and native Save As.')
        except Exception as error:self.fail(error)

    def template(self,format):
        path,_=QFileDialog.getSaveFileName(self,'Save import template','PyleMetrics-template.'+format,format.upper()+' (*.'+format+')')
        if not path:return
        try:self.imports.save_template(format,path);self.feedback.setText('Template saved. Delete the labelled synthetic example before entering observations.')
        except Exception as error:self.fail(error)

    def export(self,format):
        try:
            if not self.preview:raise ValueError('Validate a source first')
            path,_=QFileDialog.getSaveFileName(self,'Save rejected / excluded source rows','PyleMetrics-excluded.'+format,format.upper()+' (*.'+format+')')
            if path:self.imports.export(self.preview,format,path);self.feedback.setText('Review copy saved; original values remain in project evidence. CSV dangerous text is apostrophe escaped.')
        except Exception as error:self.fail(error)

    def export_saved(self,format):
        try:
            record=next(r for r in self.imports.existing() if r['id']==self.saved.currentData())
            path,_=QFileDialog.getSaveFileName(self,'Save persisted review rows','PyleMetrics-saved-excluded.'+format,format.upper()+' (*.'+format+')')
            if path:self.imports.export(record['data'],format,path);self.feedback.setText('Saved review rows exported from the selected immutable import revision')
        except Exception as error:self.fail(error)

    def fail(self,error):self.feedback.setText('NOT SAVED: '+str(error))
