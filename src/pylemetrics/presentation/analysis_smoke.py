"""Native synthetic selection, point navigation, report and recovery diagnostic."""
import json
import time
from copy import deepcopy
from pathlib import Path
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest
from pylemetrics.application.synthetic import analysis_case
from pylemetrics.presentation.setup_workspace import PdfPreview


def analysis_smoke(app,window,service,folder):
    folder=Path(folder)
    if folder.exists():raise ValueError('Choose a NEW analysis diagnostic directory')
    ui=folder/'ui';ui.mkdir(parents=True)
    service.new(folder/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 6 ANALYSIS',timezone='Africa/Lagos'),'Synthetic reviewer')
    identity=analysis_case(service);window.show_project();window.nav.setCurrentRow(7);workspace=window.analysis_workspace
    workspace.name.setText('SYNTHETIC CHRONOLOGICAL CURVES');workspace.author.setText('Synthetic reviewer');workspace.direct.setChecked(True)
    assert workspace.preview();workspace.save();assert workspace.record
    assert len(service.analysis.records())==1
    workspace.tabs.setCurrentIndex(1);app.processEvents()
    point=next(p for p in workspace.canvas.hit if p[2]=='synthetic-s5-r2')
    QTest.mouseClick(workspace.canvas,Qt.MouseButton.LeftButton,pos=QPoint(round(point[0]),round(point[1])));app.processEvents()
    assert workspace.rows.item(workspace.rows.currentRow(),0).text()=='synthetic-s5-r2'
    assert 'source_record' in workspace.details.toPlainText() and '0.616' in workspace.details.toPlainText()
    # Reviewed direct override is an explicit new analysis revision.
    workspace.tabs.setCurrentIndex(0);workspace.reading.setCurrentIndex(workspace.reading.findData('synthetic-s2-r2'))
    workspace.group.setCurrentIndex(workspace.group.findData('2'));workspace.review_reason.setText('SYNTHETIC reviewed first-cycle comparison');workspace.override_direct()
    workspace.reason.setText('SYNTHETIC manual selection review');workspace.save();assert workspace.record['version']==2
    assert next(p for p in workspace.data['selected'] if p['view']=='direct' and p['target_kn']=='200')['id']=='synthetic-s2-r2'
    # Restore the default policy in a third immutable analysis revision.
    workspace.clear_overrides();workspace.reason.setText('SYNTHETIC restored later-reload policy');workspace.save();assert workspace.record['version']==3
    activity=service.latest_activity(workspace.record['id'],3);job=service.begin_report(activity,True)
    deadline=time.monotonic()+30
    while service.jobs.busy():
        app.processEvents();service.jobs.poll()
        if time.monotonic()>deadline:raise TimeoutError('Analysis PDF did not complete')
        time.sleep(.01)
    assert service.jobs.finished[job]['status']=='saved',service.jobs.finished[job]
    report=service.jobs.finished[job]['result'];service.save_report_as(report,folder/'analysis-issued.pdf')
    for fmt in ('csv','xlsx','svg'):service.analysis.export(report,folder/('analysis.'+fmt),fmt)
    for view in workspace.data['views']:
        service.analysis.export(report,folder/(view['key'].replace(':','-')+'.svg'),'svg',view['key'])
    dialog=PdfPreview(service.report_path(report),window);dialog.show();app.processEvents();pages=dialog.document.pageCount()
    assert dialog.grab().save(str(ui/'analysis-pdf-preview.png'));dialog.close()
    count=1
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents()
        for tab,name in ((0,'selection'),(1,'full'),(2,'exports')):
            workspace.tabs.setCurrentIndex(tab);workspace.tabs.widget(tab).verticalScrollBar().setValue(0)
            window.stack.widget(7).verticalScrollBar().setValue(0);app.processEvents()
            assert window.grab().save(str(ui/f'{name}-{width}x{height}.png'));count+=1
        workspace.tabs.setCurrentIndex(1)
        for key in ('direct','gauges','load_time','stage:6','timing'):
            workspace.view.setCurrentIndex(workspace.view.findData(key));app.processEvents()
            workspace.tabs.widget(1).ensureWidgetVisible(workspace.canvas)
            assert window.grab().save(str(ui/f'{key.replace(":","-")}-{width}x{height}.png'));count+=1
        workspace.tabs.widget(1).ensureWidgetVisible(workspace.details);app.processEvents()
        assert window.grab().save(str(ui/f'source-row-{width}x{height}.png'));count+=1
    original=service.require().report_path(report).read_bytes()
    test=service.records('test')[0];data=deepcopy(test['data']);data['procedure']='SYNTHETIC setup amendment'
    service.save('test',data,'Synthetic reviewer',test['id'],test['version'],'SYNTHETIC stale-state verification');workspace.refresh()
    assert 'STALE' in workspace.fresh.text() and service.require().report_path(report).read_bytes()==original
    service.close();service.open(folder/'Synthetic.pmetrics');assert service.analysis.freshness(service.analysis.records()[0]['data'])['stale']
    service.backup(folder/'synthetic-backup.zip');service.close();service.restore(folder/'synthetic-backup.zip',folder/'Restored.pmetrics');service.open(folder/'Restored.pmetrics')
    assert service.require().report_path(report).read_bytes()==original;assert len(service.analysis.records())==1
    service.close();(folder/'result.json').write_text(json.dumps(dict(analyses=1,revisions=3,reports=1,captures=count,preview_pages=pages,point_navigation='passed',later_200_endpoint='synthetic-s5-r2',stale_state='passed',backup_restore='passed')),encoding='utf-8')
    window.close()
