"""Synthetic native callbacks and durable historical imports, never a live execution."""
import json
from pathlib import Path
import time
from pylemetrics.application.synthetic import populate
from pylemetrics.presentation.setup_workspace import PdfPreview

def import_smoke(app,window,service,folder,paths):
    folder=Path(folder);ui=folder/'ui';ui.mkdir()
    service.new(folder/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 5 IMPORT',timezone='Africa/Lagos'),'Synthetic operator');populate(service)
    window.show_project();window.nav.setCurrentRow(6)
    tabs=window.stack.widget(6).widget();tabs.setCurrentIndex(1);workspace=window.import_workspace
    def wait():
        until=time.monotonic()+15
        while workspace.busy or service.jobs.busy():
            app.processEvents();service.jobs.poll();workspace.poll()
            if time.monotonic()>until:raise TimeoutError('Synthetic import worker did not complete')
            time.sleep(.01)
        app.processEvents()
    workspace.adapter.setCurrentText('Arowojobe');workspace.load(str(paths[0]));wait()
    workspace.author.setText('Synthetic operator');workspace.validate();wait()
    assert workspace.preview and len(workspace.preview['rows'])==3
    workspace.rows.selectRow(2);workspace.reason.setText('Synthetic excluded incomplete observation');workspace.decide('exclude');wait()
    service.imports.export(workspace.preview,'xlsx',folder/'excluded.xlsx');service.imports.export(workspace.preview,'csv',folder/'excluded.csv')
    for format in ('csv','xlsx'):service.imports.save_template(format,folder/('template.'+format))
    workspace.review.setText('Synthetic identity, ULT labels, field/chart discrepancy and pressure direction reviewed; target is saved synthetic test')
    workspace.uncertainty.setText('Synthetic real dates unavailable; no absolute chronology asserted');workspace.confirm.setChecked(True);workspace.commit();wait()
    assert len(service.records('historical_import'))==1 and not service.records('execution')
    workspace.view_saved();assert workspace.preview and workspace.token is None
    assert service.live.engine is None and service.live.pending is None
    batch=service.records('historical_import')[0];activity=service.latest_activity(batch['id'],1)
    job=service.begin_report(activity,True);wait();assert service.jobs.finished[job]['status']=='saved'
    report_id=service.jobs.finished[job]['result'];service.save_report_as(report_id,folder/'import-summary.pdf')
    dialog=PdfPreview(service.report_path(report_id),window);dialog.show();app.processEvents();pages=dialog.document.pageCount()
    assert dialog.grab().save(str(ui/'import-pdf-preview.png'));dialog.close()
    count=1
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents();scroll=tabs.widget(1)
        for name,widget in [('settings',workspace.source_label),('mapping',workspace.mapping),('preview',workspace.rows),('actions',workspace.commit_button),('saved',workspace.saved)]:
            scroll.ensureWidgetVisible(widget);app.processEvents()
            assert window.grab().save(str(ui/f'import-{name}-{width}x{height}.png'));count+=1
    service.close();service.open(folder/'Synthetic.pmetrics');assert len(service.records('historical_import'))==1 and not service.records('execution')
    service.backup(folder/'synthetic-backup.zip');service.close();service.restore(folder/'synthetic-backup.zip',folder/'Restored.pmetrics');service.open(folder/'Restored.pmetrics')
    assert len(service.records('historical_import'))==1 and service.reports()[0]['id']==report_id;service.close()
    (folder/'result.json').write_text(json.dumps(dict(imports=1,included=2,excluded=1,reports=1,captures=count,preview_pages=pages,live_executions=0,backup_restore='passed')),encoding='utf-8')
    window.close()
