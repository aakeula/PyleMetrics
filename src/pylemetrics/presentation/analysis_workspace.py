"""Native analysis forms and a DTO-only, clickable chart canvas."""
import json
from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,QLineEdit,
    QPushButton,QCheckBox,QTableWidget,QTableWidgetItem,QHeaderView,QFileDialog,QTabWidget,QScrollArea,QSpinBox)


class AnalysisCanvas(QWidget):
    selected=Signal(str)

    def __init__(self):
        super().__init__();self.chart=None;self.hit=[];self.setMinimumSize(480,320);self.setMaximumHeight(440)
        self.setMouseTracking(True);self.setAccessibleName('Analysis chart; source rows also accessible in the table below')

    def set_chart(self,chart):self.chart=chart;self.update()

    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor('white'));self.hit=[]
        if not self.chart:return
        view=self.chart['view'];g=self.chart['geometry'];scale=min(self.width()/760,self.height()/440)
        painter.scale(scale,scale);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor('#17334d'))
        painter.drawText(QRectF(20,0,720,38),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,view['title'])
        painter.drawText(QRectF(86,40 if view['x_top'] else 385,644,23),Qt.AlignmentFlag.AlignCenter,view['x_label'])
        painter.save();painter.translate(18,240);painter.rotate(-90)
        painter.drawText(QRectF(-150,-12,300,24),Qt.AlignmentFlag.AlignCenter,view['y_label']);painter.restore()
        for t in g['xticks']:
            painter.setPen(QColor('#dce5eb'));painter.drawLine(QPointF(t['position'],90),QPointF(t['position'],360))
            painter.setPen(QColor('#17334d'));painter.drawText(QRectF(t['position']-30,66 if view['x_top'] else 363,60,22),Qt.AlignmentFlag.AlignCenter,t['value'])
        for t in g['yticks']:
            painter.setPen(QColor('#dce5eb'));painter.drawLine(QPointF(86,t['position']),QPointF(730,t['position']))
            painter.setPen(QColor('#17334d'));painter.drawText(QRectF(30,t['position']-10,48,20),Qt.AlignmentFlag.AlignRight,t['value'])
        painter.setPen(QColor('#537085'));painter.drawRect(QRectF(86,90,644,270))
        for s in g['series']:
            pen=QPen(QColor(s['color']),1.6,Qt.PenStyle.DashLine if s['dash'] else Qt.PenStyle.SolidLine);painter.setPen(pen)
            if s['line']:
                for a,b in zip(s['points'],s['points'][1:]):painter.drawLine(QPointF(*a['position']),QPointF(*b['position']))
            painter.setBrush(QColor(s['color']))
            for point in s['points']:
                x,y=point['position'];painter.drawEllipse(QPointF(x,y),3.5,3.5)
                self.hit.append((x*scale,y*scale,point['id'],f"{point['id']} | {point['x']} / {point['y']} | {point['load_source']} | {s['label']}"))
        if not self.hit:
            painter.setPen(QColor('#17334d'));painter.drawText(QRectF(90,190,630,55),Qt.AlignmentFlag.AlignCenter,'No eligible observations / time evidence unavailable')
        painter.setPen(QColor('#17334d'));painter.drawText(QRectF(86,415,644,22),Qt.AlignmentFlag.AlignLeft,'Select a point to open its source row. Straight segments; no smoothing.')

    def nearest(self,pos):
        return min(self.hit,key=lambda p:(p[0]-pos.x())**2+(p[1]-pos.y())**2,default=None)

    def mouseMoveEvent(self,event):
        p=self.nearest(event.position());self.setToolTip(p[3] if p and (p[0]-event.position().x())**2+(p[1]-event.position().y())**2<100 else '')

    def mousePressEvent(self,event):
        p=self.nearest(event.position())
        if p and (p[0]-event.position().x())**2+(p[1]-event.position().y())**2<144:self.selected.emit(p[2])


def table(headers,height=220):
    widget=QTableWidget(0,len(headers));widget.setHorizontalHeaderLabels(headers);widget.setMinimumHeight(height)
    widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    return widget


class AnalysisWorkspace(QWidget):
    def __init__(self,projects):
        super().__init__();self.projects=projects;self.service=projects.analysis;self.data=None;self.record=None;self.request=None
        self.exclusions={};self.representatives={};self.overrides={}
        layout=QVBoxLayout(self);title=QLabel('Analysis - traceable observation snapshots');title.setObjectName('title');layout.addWidget(title)
        self.fresh=QLabel();self.fresh.setWordWrap(True);layout.addWidget(self.fresh)
        tabs=QTabWidget();tabs.setMinimumHeight(500);layout.addWidget(tabs)
        def tab(name):
            body=QWidget();box=QVBoxLayout(body);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(body);tabs.addTab(scroll,name);return box
        configure=tab('Selection and review');plots=tab('Charts and source rows');exports=tab('Snapshot exports')
        self.tabs=tabs
        form=QFormLayout();configure.addLayout(form)
        self.saved=QComboBox();self.source=QComboBox();self.name=QLineEdit();self.author=QLineEdit();self.reason=QLineEdit()
        for label,control in [('Saved analysis',self.saved),('Execution / import source',self.source),('Analysis name',self.name),('Reviewer',self.author),('Revision / review reason',self.reason)]:form.addRow(label,control);control.setAccessibleName(label)
        self.direct=QCheckBox('Direct loading composite (explicit selection)')
        self.raw=QCheckBox('Raw observation mean overlay');self.raw.setChecked(True)
        self.fallback=QCheckBox('Allow TARGET FALLBACK for missing actual load')
        self.incomplete=QCheckBox('Include provisional endpoints');self.incomplete.setChecked(True)
        for control in (self.direct,self.raw,self.fallback,self.incomplete):configure.addWidget(control)
        explanation=QLabel('Default: latest valid stage endpoint; full path follows acquisition chronology. Direct selects latest loading/reloading endpoint per increasing target, with initial zero only. Missing data breaks paths. No baseline reset or interpretation.');explanation.setWordWrap(True);configure.addWidget(explanation)
        configure.addWidget(QLabel('Historical imports only: review every group assignment (no physical events inferred). Completeness: yes / no.'))
        self.groups=table(['Source row','Group','Cycle','Branch','Target (kN)','Complete'],170);configure.addWidget(self.groups)
        self.group_reason=QLineEdit();self.group_reason.setPlaceholderText('Historical grouping review reason (required for imports)');configure.addWidget(self.group_reason)
        self.source.currentIndexChanged.connect(self.source_changed)
        actions=QHBoxLayout();configure.addLayout(actions)
        for label,callback in [('New analysis',self.new),('Preview selection',self.preview),('Save immutable revision',self.save)]:
            button=QPushButton(label);button.clicked.connect(callback);actions.addWidget(button)
        self.saved.activated.connect(self.load)
        configure.addWidget(QLabel('Analytical review: source evidence is preserved. Overrides require a reason and reviewer when saved.'))
        self.reading=QComboBox();self.group=QComboBox();self.review_reason=QLineEdit();self.review_reason.setPlaceholderText('Reason for exclusion / reviewed endpoint override')
        configure.addWidget(self.reading);configure.addWidget(self.group);configure.addWidget(self.review_reason)
        for label,callback in [('Exclude selected reading',self.exclude),('Restore analytical inclusion',self.include),('Override stage representative',self.override_stage),('Override direct endpoint at its target level',self.override_direct),('Clear all analytical overrides',self.clear_overrides)]:
            button=QPushButton(label);button.clicked.connect(callback);configure.addWidget(button)
        self.view=QComboBox();self.view.currentIndexChanged.connect(self.change_view);plots.addWidget(self.view)
        self.canvas=AnalysisCanvas();self.canvas.selected.connect(self.select_source);plots.addWidget(self.canvas)
        self.legend=QLabel();self.legend.setWordWrap(True);plots.addWidget(self.legend)
        self.summary=QLabel();self.summary.setWordWrap(True);plots.addWidget(self.summary)
        self.points=table(['View','Cycle','Branch','Stage','Reading ID','Load (kN)','Movement (mm)','Load provenance','Selection'],200)
        self.points.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.points.cellClicked.connect(self.select_point_row);plots.addWidget(self.points)
        self.points.itemSelectionChanged.connect(lambda:self.select_point_row(self.points.currentRow(),0) if self.points.currentRow()>=0 else None)
        self.rows=table(['Reading ID','Cycle','Branch','Stage','Actual (kN)','Mean (mm)','Acquired','Eligibility'],200)
        self.rows.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.rows.itemSelectionChanged.connect(self.source_details);plots.addWidget(self.rows)
        self.details=QLabel('Select a chart point or source observation');self.details.setWordWrap(True);self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);self.details.setAccessibleName('Selected source observation');plots.addWidget(self.details)
        self.row_page=QSpinBox();self.row_page.setMinimum(1);self.row_page.setAccessibleName('Analysis source page, 200 observations per page');self.row_page.valueChanged.connect(self.display_rows);plots.addWidget(self.row_page)
        self.warning=QLabel();self.warning.setWordWrap(True);plots.addWidget(self.warning)
        instructions=QLabel('Generate PDF from a saved analysis activity. Preview / Issue / Save As are available in Reports. Select its registered immutable report before exporting companion files.');instructions.setWordWrap(True);exports.addWidget(instructions)
        self.reports=QComboBox();exports.addWidget(self.reports)
        button=QPushButton('Generate draft analysis PDF');button.clicked.connect(self.report);exports.addWidget(button)
        button=QPushButton('Refresh registered analysis reports');button.clicked.connect(self.refresh_reports);exports.addWidget(button)
        for label,fmt in [('Save selected points CSV','csv'),('Save native XY workbook','xlsx'),('Save selected figure SVG','svg')]:
            button=QPushButton(label);button.clicked.connect(lambda checked=False,f=fmt:self.export(f));exports.addWidget(button)
        self.feedback=QLabel();self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        for combo in self.findChildren(QComboBox):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);combo.setMinimumContentsLength(12)
        for label in self.findChildren(QLabel):label.setWordWrap(True)
        self.refresh()

    def refresh(self):
        identity=self.source.currentData();self.source.blockSignals(True);self.source.clear()
        for r in self.service.sources():self.source.addItem(f"{r['data']['name']} / {r['kind']} / v{r['version']}",r['id'])
        if identity:self.source.setCurrentIndex(self.source.findData(identity))
        self.source.blockSignals(False)
        selected=self.record['id'] if self.record else None;self.saved.clear();self.saved.addItem('New analysis',None)
        for r in self.service.records():self.saved.addItem(f"{r['data']['name']} / v{r['version']}",r['id'])
        if selected:self.saved.setCurrentIndex(self.saved.findData(selected))
        if self.record:
            fresh=self.service.freshness(self.record['data']);self.fresh.setText(('STALE: '+ '; '.join(fresh['changes']) if fresh['stale'] else 'Saved dependency versions current')+' | Saved datasets never update automatically. Rebuild and save a revision after review.')
        else:self.fresh.setText('Unsaved selection preview. Save before generating immutable report exports.')
        self.refresh_reports()
        if self.groups.rowCount()==0:self.source_changed()

    def source_changed(self):
        self.groups.setRowCount(0)
        if not self.source.currentData():return
        for row,a in enumerate(self.service.assignments(self.source.currentData())):
            self.groups.insertRow(row)
            for col,key in enumerate(('id','group','cycle','branch','target_kn','complete')):
                item=QTableWidgetItem(str(a[key]) if key!='complete' else 'no');self.groups.setItem(row,col,item)
                if col==0:item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

    def new(self):
        self.record=None;self.name.clear();self.reason.clear();self.clear_overrides();self.refresh()

    def controls(self):
        request=dict(direct=self.direct.isChecked(),raw_overlay=self.raw.isChecked(),target_fallback=self.fallback.isChecked(),include_incomplete=self.incomplete.isChecked(),
                     exclusions=self.exclusions,representatives=self.representatives,direct_overrides=self.overrides)
        if self.groups.rowCount():
            rows={}
            for row in range(self.groups.rowCount()):
                values=[self.groups.item(row,col).text().strip() for col in range(6)]
                if values[5].lower() not in ('yes','no'):raise ValueError('Historical completeness must be yes or no')
                rows[values[0]]=dict(group=values[1],cycle=int(values[2]),branch=values[3],target_kn=values[4],complete=values[5].lower()=='yes')
            request['historical_groups']=dict(rows=rows,reason=self.group_reason.text())
        return request

    def preview(self):
        try:
            self.request=self.controls();data=self.service.preview(self.source.currentData(),self.request);self.display(data)
            self.feedback.setText('Selection preview only. Save an immutable revision to report this dataset.')
            return True
        except Exception as error:self.feedback.setText('PREVIEW FAILED: '+str(error));return False

    def save(self):
        try:
            request=self.controls();r=self.record
            result=self.service.save(self.source.currentData(),request,self.name.text(),self.author.text(),self.reason.text(),r['id'] if r else None,r['version'] if r else 0)
            self.record=next(r for r in self.service.records() if r['id']==result['id']);self.display(self.record['data']);self.refresh()
            self.feedback.setText(f"Saved analysis {result['id']} v{result['version']} durably")
        except Exception as error:self.feedback.setText('ANALYSIS NOT SAVED: '+str(error))

    def load(self):
        if not self.saved.currentData():self.new();return
        self.record=next(r for r in self.service.records() if r['id']==self.saved.currentData());data=self.record['data'];request=data['request']
        self.name.setText(data['name']);self.author.setText(data['reviewer']);self.reason.clear()
        self.source.setCurrentIndex(self.source.findData(data['source']['id']))
        for key,control in [('direct',self.direct),('raw_overlay',self.raw),('target_fallback',self.fallback),('include_incomplete',self.incomplete)]:control.setChecked(bool(request.get(key)))
        self.exclusions=dict(request.get('exclusions',{}));self.representatives=dict(request.get('representatives',{}));self.overrides=dict(request.get('direct_overrides',{}))
        historical=request.get('historical_groups',{});self.group_reason.setText(historical.get('reason',''))
        for row in range(self.groups.rowCount()):
            a=historical.get('rows',{}).get(self.groups.item(row,0).text())
            if a:
                for col,key in enumerate(('group','cycle','branch','target_kn','complete'),1):self.groups.item(row,col).setText(('yes' if a[key] else 'no') if key=='complete' else str(a[key]))
        self.display(data);self.refresh()

    def display(self,data):
        self.data=data;self.view.blockSignals(True);self.view.clear()
        for v in data['views']:self.view.addItem(v['title'],v['key'])
        self.view.blockSignals(False);self.change_view();self.reading.clear();self.group.clear()
        for r in data['rows']:self.reading.addItem(f"{r['id']} / C{r['cycle']} / {r['branch']} / {r.get('mean_mm')} mm",r['id'])
        for g in data['groups']:self.group.addItem(f"{g['id']} / C{g['cycle']} / {g['branch']} / {g['target_kn']} kN",g['id'])
        self.row_page.blockSignals(True);self.row_page.setMaximum(max(1,(len(data['rows'])+199)//200));self.row_page.setValue(1);self.row_page.blockSignals(False)
        self.display_rows()
        self.points.setRowCount(len(data['selected']))
        for row,r in enumerate(data['selected']):
            for col,key in enumerate(('view','cycle','branch','group','id','x','y','load_source','policy')):self.points.setItem(row,col,QTableWidgetItem(str(r[key])))
        self.summary.setText('Endpoint IDs: '+', '.join(data['summary']['endpoint_ids'])+' | Maximum observed mean: '+str(data['summary']['maximum_mm'])+' mm / '+str(data['summary']['maximum_id'])+' | Latest observation: '+str(data['summary']['latest_mm'])+' mm / '+str(data['summary']['latest_id']))
        timing=data['timing'];self.warning.setText('\n'.join(data['warnings'])+f'\nTiming evidence: {len(timing)} scheduled slots; '+str(sum('unrecorded' in r['status'] for r in timing))+' unrecorded at this cutoff. Detailed timing is available in the timing adherence view and report.')

    def display_rows(self,*unused):
        if not self.data:return
        self.rows.setRowCount(0)
        for row,r in enumerate(self.data['rows'][(self.row_page.value()-1)*200:self.row_page.value()*200]):
            self.rows.insertRow(row)
            values=[r['id'],r['cycle'],r['branch'],r['group'],r.get('actual_load_kn'),r.get('mean_mm'),r.get('acquired_at'), 'eligible' if r['eligible'] else r.get('analytical_exclusion') or 'source excluded / superseded']
            for col,value in enumerate(values):self.rows.setItem(row,col,QTableWidgetItem(str(value)))

    def change_view(self):
        if self.data and self.view.currentData():
            chart=self.service.chart(self.data,self.view.currentData());self.canvas.set_chart(chart)
            self.legend.setText('Series: '+'; '.join(dict.fromkeys(s['label'] for s in chart['view']['series'])))

    def select_source(self,identity):
        if not self.data:return
        index=next((i for i,r in enumerate(self.data['rows']) if r['id']==identity),None)
        if index is None:return
        self.row_page.setValue(index//200+1)
        for row in range(self.rows.rowCount()):
            if self.rows.item(row,0).text()==identity:self.rows.selectRow(row);self.rows.scrollToItem(self.rows.item(row,0));self.source_details();return

    def select_point_row(self,row,col):self.select_source(self.data['selected'][row]['id'])

    def source_details(self):
        row=self.rows.currentRow()+(self.row_page.value()-1)*200
        if self.rows.currentRow()<0:return
        if self.data and 0<=row<len(self.data['rows']):
            r=self.data['rows'][row]
            fields=[('Reading',r['id']),('Cycle / branch',f"{r['cycle']} / {r['branch']}"),('Actual load (kN)',r.get('actual_load_kn')),('Mean movement (mm)',r.get('mean_mm')),('Acquired',r.get('acquired_at') or 'Uncertain / not supplied'),('Raw gauges',', '.join(str(v) if v is not None else 'missing' for v in r.get('raw',[]))),('Source reference',r.get('source_ref')),('Notes',r.get('notes') or 'None'),('Warnings','; '.join(r.get('warnings',[])) or 'None')]
            self.details.setText('\n'.join(label+': '+str(value) for label,value in fields))

    def reviewed(self):
        if not self.review_reason.text().strip():raise ValueError('Enter a review reason')
        return self.review_reason.text().strip()

    def exclude(self):
        try:self.exclusions[self.reading.currentData()]=self.reviewed();self.preview()
        except Exception as error:self.feedback.setText(str(error))

    def include(self):self.exclusions.pop(self.reading.currentData(),None);self.preview()

    def override_stage(self):
        try:self.representatives[self.group.currentData()]=dict(id=self.reading.currentData(),reason=self.reviewed());self.preview()
        except Exception as error:self.feedback.setText(str(error))

    def override_direct(self):
        try:
            g=next(g for g in self.data['groups'] if g['id']==self.group.currentData())
            self.overrides[str(g['target_kn'])]=dict(id=self.reading.currentData(),reason=self.reviewed());self.preview()
        except Exception as error:self.feedback.setText(str(error))

    def clear_overrides(self):self.exclusions={};self.representatives={};self.overrides={};self.feedback.setText('Analytical overrides cleared; preview and save to persist')

    def refresh_reports(self):
        selected=self.reports.currentData();self.reports.clear()
        for r in self.service.report_options():self.reports.addItem(f"{r['id']} / revision {r['revision']} / {r['status']}",r['id'])
        if selected:self.reports.setCurrentIndex(self.reports.findData(selected))

    def report(self):
        try:
            if not self.record:raise ValueError('Save the analysis first')
            activity=self.projects.latest_activity(self.record['id'],self.record['version'])
            self.projects.begin_report(activity);self.feedback.setText('Saved analysis PDF requested; completion / failure appears in the status bar. Refresh reports on completion.')
        except Exception as error:self.feedback.setText('REPORT NOT GENERATED: '+str(error))

    def export(self,fmt):
        try:
            report=self.reports.currentData()
            if not report:raise ValueError('Generate and select a registered analysis report')
            path,_=QFileDialog.getSaveFileName(self,'Save immutable analysis companion','PyleMetrics-analysis.'+fmt,f'{fmt.upper()} (*.{fmt})')
            if not path:return
            self.service.export(report,path,fmt,self.view.currentData() or 'full');self.feedback.setText('Saved immutable analysis companion to '+path)
        except Exception as error:self.feedback.setText('EXPORT NOT SAVED: '+str(error))
