"""Native synthetic paired-report and responsive register diagnostic."""
import json
import time
from pathlib import Path
from pylemetrics.application.synthetic import criteria_case,criterion_definition
from pylemetrics.presentation.setup_workspace import PdfPreview


def report_smoke(app,window,service,folder):
    folder=Path(folder)
    if folder.exists():raise ValueError('Choose a NEW report diagnostic directory')
    ui=folder/'ui';ui.mkdir(parents=True)
    service.new(folder/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 8 REPORTS',timezone='Africa/Lagos'),'Synthetic operator')
    analysis=criteria_case(service)
    criterion=service.assessments.save_criterion(analysis,criterion_definition(fraction='.1'),'Synthetic reviewer')
    saved=service.assessments.save(analysis,[criterion['id']],'SYNTHETIC paired report','Synthetic analyst')
    for status in ('checked','issued'):
        review=service.assessments.review(saved['id'],1,status,'Synthetic '+status,'Reviewer','SYNTHETIC restricted local issue; no automatic pass or capacity',True)
    activity=service.latest_activity(review['id'],1)
    window.show_project();window.nav.setCurrentRow(9);w=window.report_workspace
    w.activities.setCurrentIndex(w.activities.findData(activity))
    for template in ('complete','field'):
        key=service.begin_report(activity,True,template);deadline=time.monotonic()+30
        while service.jobs.busy():
            app.processEvents();service.jobs.poll()
            if time.monotonic()>deadline:raise TimeoutError('Paired report diagnostic timed out')
            time.sleep(.01)
        outcome=service.jobs.finished[key];assert outcome['status']=='saved',outcome
        identity=outcome['result']
        for format in ('pdf','xlsx'):service.save_report_as(identity,folder/f'{template}.{format}',format)
    w.refresh();assert w.register.rowCount()==2
    w.search.setText('complete');assert w.register.rowCount()==1;w.search.clear()
    w.template.setCurrentIndex(w.template.findData('complete'))
    captures=0
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents()
        for name,bottom in (('top',False),('actions',True)):
            scroll=window.stack.widget(9);scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum() if bottom else 0);app.processEvents()
            assert window.grab().save(str(ui/f'register-{name}-{width}x{height}.png'));captures+=1
    complete=next(r for r in service.reports() if json.loads(r['snapshot']).get('report_template')=='complete')
    dialog=PdfPreview(service.report_path(complete['id']),window);dialog.show();app.processEvents();pages=dialog.document.pageCount()
    assert dialog.grab().save(str(ui/'preview.png'));dialog.close();captures+=1
    snapshot=json.loads(complete['snapshot']);(folder/'snapshot.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
    service.backup(folder/'synthetic-backup.zip');service.close();service.restore(folder/'synthetic-backup.zip',folder/'Restored.pmetrics');service.open(folder/'Restored.pmetrics')
    assert len(service.require().artifact_rows())==6
    service.close();window.close()
    (folder/'result.json').write_text(json.dumps(dict(reports=2,artifacts=6,captures=captures,preview_pages=pages,backup_restore='passed',paired_snapshot=complete['id'])),encoding='utf-8')
