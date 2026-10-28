"""Ordinary criteria/review forms; all engineering and persistence via use cases."""
import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,QLineEdit,QCheckBox,
    QPushButton,QTabWidget,QScrollArea,QPlainTextEdit,QListWidget,QListWidgetItem,QTableWidget,QTableWidgetItem,QHeaderView)


class ResultsWorkspace(QWidget):
    def __init__(self,projects):
        super().__init__();self.projects=projects;self.service=projects.assessments;self.criterion=None;self.record=None;self.result=None
        layout=QVBoxLayout(self);title=QLabel('Results & Review - configured criteria');title.setObjectName('title');layout.addWidget(title)
        self.fresh=QLabel('Save criteria and an assessment before review. No numeric project limits are supplied.');layout.addWidget(self.fresh)
        self.tabs=QTabWidget();self.tabs.setMinimumHeight(320);layout.addWidget(self.tabs)
        def page(name):
            body=QWidget();box=QVBoxLayout(body);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(body);self.tabs.addTab(scroll,name);return box
        criteria=page('Criteria registry');results=page('Assessment and comments');review=page('Review and issue')
        self.analysis=QComboBox();self.saved_c=QComboBox();self.kind=QComboBox();self.groups=QComboBox();self.peaks=QComboBox();self.first=QComboBox();self.last=QComboBox()
        for option in self.service.types():self.kind.addItem(option['label'],option['key'])
        self.units=QLabel();self.cfields={key:QLineEdit() for key in ('name','source','applicability','approval_note','limit','fraction','minimum_points','load_tolerance_kn','minimum_duration_minutes','cycle')}
        self.applicable=QCheckBox('Applicable to the selected test and analysis');self.applicable.setChecked(True)
        self.approval=QComboBox();self.approval.addItems(['draft','approved'])
        self.operator=QComboBox();self.operator.addItems(['<=','<','>=','>'])
        self.rule=QComboBox();self.rule.addItems(['endpoint','maximum'])
        self.path=QComboBox();self.path.addItem('Raw measured loading observations','raw_loading');self.path.addItem('Selected measured loading representatives','representative_loading')
        form=QFormLayout();self.criteria_form=form;criteria.addLayout(form)
        controls=[('Saved criterion',self.saved_c),('Saved analysis / selection revision',self.analysis),('Criterion name',self.cfields['name']),('Quantity',self.kind),('Units / role',self.units),
            ('Source / adoption reference',self.cfields['source']),('Applicability and reason',self.cfields['applicability']),('Approval',self.approval),('Approval basis',self.cfields['approval_note']),
            ('Selected stage / cycle',self.groups),('Peak stage for recovery',self.peaks),('Selected point rule',self.rule),('Comparison operator',self.operator),('Entered limit (quantity units)',self.cfields['limit']),
            ('Explicit diameter fraction (dimensionless)',self.cfields['fraction']),('Diameter loading path',self.path),('Diameter cycle (blank = all)',self.cfields['cycle']),
            ('Minimum valid observations',self.cfields['minimum_points']),('Load / constancy tolerance (kN)',self.cfields['load_tolerance_kn']),('Minimum creep/alert window (min)',self.cfields['minimum_duration_minutes']),
            ('Window first acquired reading',self.first),('Window last acquired reading',self.last)]
        for label,widget in controls:form.addRow(label,widget);widget.setAccessibleName(label)
        criteria.addWidget(self.applicable)
        criteria.addWidget(QLabel('Limits, fractions, evidence counts, load tolerances and durations start blank. Approval is local configuration attribution, not independent engineering validation.'))
        self.author_c=QLineEdit();self.reason_c=QLineEdit();form.addRow('Criterion author',self.author_c);form.addRow('Revision reason',self.reason_c)
        row=QHBoxLayout();criteria.addLayout(row)
        for text,fn in [('New criterion',self.new_criterion),('Save criterion revision',self.save_criterion),('Generate criterion PDF',self.criterion_report)]:
            button=QPushButton(text);button.clicked.connect(fn);row.addWidget(button)
        self.analysis.currentIndexChanged.connect(self.selection_changed);self.kind.currentIndexChanged.connect(self.type_changed);self.saved_c.activated.connect(self.load_criterion)
        af=QFormLayout();results.addLayout(af);self.saved_a=QComboBox();self.name_a=QLineEdit();self.author_a=QLineEdit();self.reason_a=QLineEdit()
        for label,widget in [('Saved assessment',self.saved_a),('Assessment name',self.name_a),('Analyst / author',self.author_a),('Revision reason',self.reason_a)]:af.addRow(label,widget);widget.setAccessibleName(label)
        results.addWidget(QLabel('Select criterion revisions below. The analysis is selected on Criteria registry. No selected criteria means not evaluated.'))
        self.checklist=QListWidget();self.checklist.setMinimumHeight(160);results.addWidget(self.checklist)
        buttons=QHBoxLayout();results.addLayout(buttons)
        for text,fn in [('New assessment',self.new_assessment),('Preview outcomes',self.preview),('Save / rebuild assessment',self.save)]:
            button=QPushButton(text);button.clicked.connect(fn);buttons.addWidget(button)
        self.dimensions=QLabel();results.addWidget(self.dimensions)
        self.table=QTableWidget(0,6);self.table.setHorizontalHeaderLabels(['Criterion','Role','Outcome','Measured','Limit / units','Reading IDs'])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setMinimumHeight(180);results.addWidget(self.table)
        self.generated=QPlainTextEdit();self.generated.setReadOnly(True);self.generated.setMinimumHeight(220);results.addWidget(self.generated)
        self.analyst=QPlainTextEdit();self.analyst.setMinimumHeight(120);self.qualitative=QPlainTextEdit();self.qualitative.setMinimumHeight(100)
        results.addWidget(QLabel('Analyst text (preserved separately from generated comments)'));results.addWidget(self.analyst)
        results.addWidget(QLabel('Qualitative failure interpretation / evidence (does not set exact capacity)'));results.addWidget(self.qualitative)
        self.reference=QLineEdit();self.classification=QLineEdit();self.reference_note=QLineEdit();self.independent=QLineEdit()
        rf=QFormLayout();results.addLayout(rf)
        for label,widget in [('Reference-report source (comparison only)',self.reference),('Reference classification (does not set outcomes)',self.classification),('Comparison note',self.reference_note),('Independent validation evidence reference (unverified by app)',self.independent)]:rf.addRow(label,widget);widget.setAccessibleName(label)
        button=QPushButton('Save analyst edits without regenerating comments');button.clicked.connect(self.edit);results.addWidget(button)
        self.saved_a.activated.connect(self.load)
        self.review_info=QLabel();review.addWidget(self.review_info)
        self.review_history=QListWidget();self.review_history.setMinimumHeight(170);review.addWidget(self.review_history)
        vf=QFormLayout();review.addLayout(vf);self.status=QComboBox();self.status.addItems(['checked','issued','superseded']);self.actor=QLineEdit();self.role=QLineEdit();self.note=QLineEdit()
        for label,widget in [('Next review state',self.status),('Reviewer / issuer',self.actor),('Local role',self.role),('Review / issue reason and restrictions',self.note)]:vf.addRow(label,widget);widget.setAccessibleName(label)
        self.ack=QCheckBox('I reviewed the separate outcomes and restrictions; local attribution only');review.addWidget(self.ack)
        for text,fn in [('Record review / issue',self.review),('Generate saved assessment/review PDF',self.report)]:
            button=QPushButton(text);button.clicked.connect(fn);review.addWidget(button)
        review.addWidget(QLabel('Draft -> checked -> issued -> superseded. Stale dependencies prevent check/issue. Issuing an inconclusive or unsatisfactory result preserves that result. Preview / native Save As are in Reports.'))
        self.feedback=QLabel();layout.addWidget(self.feedback)
        for label in self.findChildren(QLabel):label.setWordWrap(True)
        for combo in self.findChildren(QComboBox):combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);combo.setMinimumContentsLength(12)
        self.refresh();self.type_changed()

    def refresh(self):
        analysis_id=self.analysis.currentData();self.analysis.blockSignals(True);self.analysis.clear()
        for r in self.service.analyses():self.analysis.addItem(f"{r['data']['name']} / v{r['version']}",r['id'])
        if analysis_id:self.analysis.setCurrentIndex(self.analysis.findData(analysis_id))
        self.analysis.blockSignals(False)
        self.saved_c.clear();self.saved_c.addItem('New criterion',None)
        for r in self.service.criteria():self.saved_c.addItem(f"{r['data']['name']} / v{r['version']} / {r['data']['approval']}",r['id'])
        if self.criterion:self.saved_c.setCurrentIndex(self.saved_c.findData(self.criterion['id']))
        self.saved_a.clear();self.saved_a.addItem('New assessment',None)
        for r in self.service.records():self.saved_a.addItem(f"{r['data']['name']} / v{r['version']}",r['id'])
        if self.record:self.saved_a.setCurrentIndex(self.saved_a.findData(self.record['id']))
        self.selection_changed();self.review_details()

    def selection_changed(self):
        previous={widget:widget.currentData() for widget in (self.groups,self.peaks,self.first,self.last)}
        for widget in previous:widget.clear();widget.addItem('Select explicitly',None)
        if self.analysis.currentData():
            selections=self.service.selections(self.analysis.currentData())
            for g in selections['groups']:
                for combo in (self.groups,self.peaks):combo.addItem(f"{g['id']} / C{g['cycle']} / {g['branch']} / {g['target_kn']} kN",g['id'])
            for r in selections['rows']:
                for combo in (self.first,self.last):combo.addItem(f"{r['id']} / stage {r['group']} / {r['mean_mm']} mm / {r['acquired_at']}",r['id'])
        for widget,identity in previous.items():widget.setCurrentIndex(max(0,widget.findData(identity)))
        selected={self.checklist.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.checklist.count()) if self.checklist.item(i).checkState()==Qt.CheckState.Checked}
        self.checklist.clear()
        for r in self.service.criteria():
            item=QListWidgetItem(f"{r['data']['name']} / v{r['version']} / {r['data']['approval']} / analysis v{r['data']['analysis_version']}")
            item.setData(Qt.ItemDataRole.UserRole,r['id']);item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Checked if r['id'] in selected else Qt.CheckState.Unchecked);self.checklist.addItem(item)

    def type_changed(self):
        key=self.kind.currentData();option=next(o for o in self.service.types() if o['key']==key);self.units.setText(option['units']+' / '+option['role'])
        diameter=key=='diameter_fraction';window=key in ('creep_movement','creep_rate','rapid_movement')
        for widget in (self.path,self.cfields['fraction'],self.cfields['cycle']):widget.setEnabled(diameter)
        for widget in (self.first,self.last,self.cfields['minimum_duration_minutes']):widget.setEnabled(window)
        self.peaks.setEnabled(key=='recovery');self.groups.setEnabled(not diameter);self.rule.setEnabled(not diameter and not window)
        self.cfields['load_tolerance_kn'].setEnabled(not diameter);self.cfields['limit'].setEnabled(not diameter);self.operator.setEnabled(not diameter and key!='rapid_movement')
        if key=='rapid_movement':self.operator.setCurrentText('>=')
        relevant={self.path:diameter,self.cfields['fraction']:diameter,self.cfields['cycle']:diameter,
                  self.first:window,self.last:window,self.cfields['minimum_duration_minutes']:window,
                  self.peaks:key=='recovery',self.groups:not diameter,self.rule:not diameter and not window,
                  self.operator:not diameter,self.cfields['limit']:not diameter,self.cfields['load_tolerance_kn']:not diameter}
        for control,visible in relevant.items():
            control.setVisible(visible);label=self.criteria_form.labelForField(control)
            if label:label.setVisible(visible)

    def criterion_data(self):
        d={key:widget.text().strip() or None for key,widget in self.cfields.items()}
        for key in ('name','source','applicability','approval_note'):d[key]=d[key] or ''
        d.update(type=self.kind.currentData(),applicable=self.applicable.isChecked(),approval=self.approval.currentText(),operator=self.operator.currentText(),value_rule=self.rule.currentText(),path=self.path.currentData(),
                 group_id=self.groups.currentData(),peak_group_id=self.peaks.currentData(),first_id=self.first.currentData(),last_id=self.last.currentData())
        return d

    def new_criterion(self):
        self.criterion=None
        for field in self.cfields.values():field.clear()
        self.approval.setCurrentText('draft');self.refresh()

    def save_criterion(self):
        try:
            c=self.criterion;r=self.service.save_criterion(self.analysis.currentData(),self.criterion_data(),self.author_c.text(),self.reason_c.text(),c['id'] if c else None,c['version'] if c else 0)
            self.criterion=self.service.get('criteria',r['id']);self.refresh();self.feedback.setText('Criterion saved durably: '+str(r))
        except Exception as error:self.feedback.setText('CRITERION NOT SAVED: '+str(error))

    def load_criterion(self):
        if not self.saved_c.currentData():self.new_criterion();return
        self.criterion=self.service.get('criteria',self.saved_c.currentData());d=self.criterion['data']
        self.analysis.setCurrentIndex(self.analysis.findData(d['analysis_id']));self.kind.setCurrentIndex(self.kind.findData(d['type']))
        for key,widget in self.cfields.items():widget.setText('' if d.get(key) is None else str(d[key]))
        self.approval.setCurrentText(d['approval']);self.applicable.setChecked(d['applicable']);self.operator.setCurrentText(d['operator']);self.rule.setCurrentText(d['value_rule']);self.path.setCurrentIndex(self.path.findData(d['path']))
        for key,widget in [('group_id',self.groups),('peak_group_id',self.peaks),('first_id',self.first),('last_id',self.last)]:widget.setCurrentIndex(max(0,widget.findData(d.get(key))))
        self.author_c.setText(self.criterion['author']);self.reason_c.clear()

    def chosen(self):return [self.checklist.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.checklist.count()) if self.checklist.item(i).checkState()==Qt.CheckState.Checked]

    def annotations(self):return dict(analyst_text=self.analyst.toPlainText(),qualitative_interpretation=self.qualitative.toPlainText(),independent_validation_reference=self.independent.text(),reference_classification=dict(source=self.reference.text(),classification=self.classification.text(),note=self.reference_note.text()))

    def preview(self):
        try:self.display(self.service.preview(self.analysis.currentData(),self.chosen()));self.feedback.setText('Preview only. Save to create an immutable assessment.');return True
        except Exception as error:self.feedback.setText('ASSESSMENT PREVIEW FAILED: '+str(error));return False

    def save(self):
        try:
            r=self.record;saved=self.service.save(self.analysis.currentData(),self.chosen(),self.name_a.text(),self.author_a.text(),self.reason_a.text(),r['id'] if r else None,r['version'] if r else 0,self.annotations())
            self.record=self.service.get('assessment',saved['id']);self.display(self.record['data']);self.refresh();self.feedback.setText('Assessment saved durably: '+str(saved))
        except Exception as error:self.feedback.setText('ASSESSMENT NOT SAVED: '+str(error))

    def new_assessment(self):
        self.record=None;self.result=None;self.name_a.clear();self.reason_a.clear();self.generated.clear();self.dimensions.clear();self.table.setRowCount(0)
        for widget in (self.analyst,self.qualitative,self.reference,self.classification,self.reference_note,self.independent):widget.clear()
        self.refresh()

    def load(self):
        if not self.saved_a.currentData():self.new_assessment();return
        self.record=self.service.get('assessment',self.saved_a.currentData());d=self.record['data'];self.name_a.setText(d['name']);self.author_a.setText(self.record['author']);self.reason_a.clear()
        self.analysis.setCurrentIndex(self.analysis.findData(d['analysis']['id']));selected={c['id'] for c in d['criteria']}
        for i in range(self.checklist.count()):self.checklist.item(i).setCheckState(Qt.CheckState.Checked if self.checklist.item(i).data(Qt.ItemDataRole.UserRole) in selected else Qt.CheckState.Unchecked)
        self.analyst.setPlainText(d['analyst_text']);self.qualitative.setPlainText(d['qualitative_interpretation']);self.reference.setText(d['reference_classification']['source']);self.classification.setText(d['reference_classification']['classification']);self.reference_note.setText(d['reference_classification']['note']);self.independent.setText(d['independent_validation_reference'])
        self.display(d);self.review_details()

    def display(self,data):
        self.result=data;self.dimensions.setText('\n'.join(k.replace('_',' ').title()+': '+v for k,v in data['dimensions'].items()))
        self.generated.setPlainText(data['generated_text']);self.table.setRowCount(len(data['criteria_results']))
        for row,r in enumerate(data['criteria_results']):
            for col,value in enumerate((r['name'],r['role'],r['status'],r['value'],str(r['operator'])+' '+str(r['limit'])+' '+r['units'],', '.join(r['reading_ids']))):self.table.setItem(row,col,QTableWidgetItem(str(value)))

    def edit(self):
        try:
            if not self.record:raise ValueError('Select a saved assessment')
            r=self.service.edit(self.record['id'],self.record['version'],self.annotations(),self.author_a.text(),self.reason_a.text());self.record=self.service.get('assessment',r['id']);self.refresh();self.display(self.record['data']);self.feedback.setText('Analyst revision saved; generated comments preserved verbatim')
        except Exception as error:self.feedback.setText('ANALYST EDIT NOT SAVED: '+str(error))

    def review_details(self):
        self.review_history.clear()
        if not self.record:
            self.fresh.setText('Unsaved assessment. Numeric limits and review/issue state are never inferred.');self.review_info.setText('Select a saved assessment before review or issue.');return
        d=self.record['data'];fresh=self.service.freshness(d);state=self.service.review_status(self.record['id'],self.record['version'])
        self.fresh.setText(('STALE: '+'; '.join(fresh['changes']) if fresh['stale'] else 'Saved dependencies current')+' | Local review state: '+state)
        self.review_info.setText(f"Assessment {d['name']} / {self.record['id']} v{self.record['version']} / {state}. Numerical checks, reference classifications and independent engineering validation remain separate.")
        for r in self.service.history(self.record['id']):
            if r['data']['assessment_id']==self.record['id']:
                item=QListWidgetItem(f"v{r['data']['assessment_version']} / {r['data']['status']} / {r['author']} / {r['data']['role']} / {r['data']['note']}");item.setData(Qt.ItemDataRole.UserRole,r['id']);self.review_history.addItem(item)
        if self.review_history.count():self.review_history.setCurrentRow(self.review_history.count()-1)
        if self.result:self.dimensions.setText('\n'.join(k.replace('_',' ').title()+': '+(state if k=='review_status' else v) for k,v in self.result['dimensions'].items()))

    def review(self):
        try:
            if not self.record:raise ValueError('Select a saved assessment')
            r=self.service.review(self.record['id'],self.record['version'],self.status.currentText(),self.actor.text(),self.role.text(),self.note.text(),self.ack.isChecked());self.review_details();self.feedback.setText('Immutable review saved: '+str(r));self.ack.setChecked(False)
        except Exception as error:self.feedback.setText('REVIEW NOT SAVED: '+str(error))

    def criterion_report(self):
        try:
            if not self.criterion:raise ValueError('Save/select a criterion first')
            self.service.report(self.criterion['id'],'criteria');self.feedback.setText('Saved criterion PDF requested; completion/failure appears in status bar')
        except Exception as error:self.feedback.setText('REPORT NOT GENERATED: '+str(error))

    def report(self):
        try:
            if not self.record:raise ValueError('Save/select an assessment first')
            item=self.review_history.currentItem()
            self.service.report(item.data(Qt.ItemDataRole.UserRole),'assessment_review') if item else self.service.report(self.record['id'])
            self.feedback.setText('Saved assessment/review PDF requested; completion/failure appears in status bar. Preview / Save As in Reports.')
        except Exception as error:self.feedback.setText('REPORT NOT GENERATED: '+str(error))
