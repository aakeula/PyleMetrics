"""Native synthetic registry, separate outcomes, analyst edits and issue diagnostic."""
import json
import time
from pathlib import Path
from copy import deepcopy
from decimal import Decimal
from PySide6.QtCore import Qt
from pylemetrics.application.synthetic import criteria_case
from pylemetrics.presentation.setup_workspace import PdfPreview


def assessment_smoke(app,window,service,folder):
    folder=Path(folder)
    if folder.exists():raise ValueError('Choose a NEW assessment diagnostic directory')
    ui=folder/'ui';ui.mkdir(parents=True)
    service.new(folder/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 7 CRITERIA',timezone='Africa/Lagos'),'Synthetic operator')
    analysis_id=criteria_case(service);window.show_project();window.nav.setCurrentRow(8);w=window.results_workspace
    w.kind.setCurrentIndex(w.kind.findData('diameter_fraction'))
    for key,value in dict(name='SYNTHETIC 0.10D ONLY',source='SYNTHETIC explicit project adoption for regression only',applicability='SYNTHETIC 450 mm pile and measured loading path',approval_note='SYNTHETIC local criteria approval',fraction='.10',minimum_points='2').items():w.cfields[key].setText(value)
    w.approval.setCurrentText('approved');w.author_c.setText('Synthetic criteria reviewer');w.save_criterion()
    assert w.criterion and w.criterion['version']==1,w.feedback.text()
    def wait():
        deadline=time.monotonic()+30
        while service.jobs.busy():
            app.processEvents();service.jobs.poll()
            if time.monotonic()>deadline:raise TimeoutError('Assessment PDF did not complete')
            time.sleep(.01)
        app.processEvents()
        assert all(r['status']=='saved' for r in service.jobs.finished.values()),service.jobs.finished
    w.criterion_report();wait();criterion_report=service.reports()[0]['id'];service.save_report_as(criterion_report,folder/'criterion.pdf')
    w.tabs.setCurrentIndex(1);w.checklist.item(0).setCheckState(Qt.CheckState.Checked);w.name_a.setText('SYNTHETIC 38.10 versus 45');w.author_a.setText('Synthetic analyst')
    assert w.preview();assert w.result['dimensions']['configured_performance']=='not_evaluated'
    assert w.result['dimensions']['failure_interpretation']=='not_reached'
    assert Decimal(w.result['criteria_results'][0]['limit'])==45 and Decimal(w.result['criteria_results'][0]['value'])==Decimal('38.10')
    w.save();assert w.record and w.record['version']==1,w.feedback.text()
    generated=w.record['data']['generated_text'];w.analyst.setPlainText('SYNTHETIC analyst note: non-crossing does not establish acceptance.')
    w.qualitative.setPlainText('SYNTHETIC residual movement warrants engineering review; no exact capacity inferred.')
    w.reference.setText('SYNTHETIC comparison source - not independent validation');w.classification.setText('unsatisfactory');w.reference_note.setText('Separate historical opinion; no numeric project limit is inferred')
    w.reason_a.setText('SYNTHETIC separate analyst commentary');w.edit();assert w.record['version']==2 and w.record['data']['generated_text']==generated
    w.tabs.setCurrentIndex(2);w.actor.setText('Synthetic checker');w.role.setText('Checker');w.note.setText('Separate outcome dimensions reviewed; non-crossing is not acceptance');w.ack.setChecked(True);w.review()
    assert service.assessments.review_status(w.record['id'],2)=='checked',w.feedback.text()
    w.status.setCurrentText('issued');w.actor.setText('Synthetic issuer');w.role.setText('Issuer');w.note.setText('SYNTHETIC restricted issue; no universal acceptance or ultimate failure load');w.ack.setChecked(True);w.review()
    assert service.assessments.review_status(w.record['id'],2)=='issued',w.feedback.text()
    w.report();wait();report=service.reports()[0]['id'];service.save_report_as(report,folder/'assessment-issued.pdf')
    dialog=PdfPreview(service.report_path(report),window);dialog.show();app.processEvents();pages=dialog.document.pageCount();assert dialog.grab().save(str(ui/'assessment-pdf-preview.png'));dialog.close()
    count=1
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents()
        for tab,name,widget in [(0,'criterion',w.cfields['fraction']),(1,'outcomes',w.dimensions),(1,'generated',w.generated),(1,'analyst',w.analyst),(2,'review',w.review_info)]:
            w.tabs.setCurrentIndex(tab);outer=window.stack.widget(8);outer.verticalScrollBar().setValue(0);outer.horizontalScrollBar().setValue(0)
            w.tabs.widget(tab).ensureWidgetVisible(widget);app.processEvents()
            assert window.grab().save(str(ui/f'{name}-{width}x{height}.png'));count+=1
    original=service.require().report_path(report).read_bytes();criterion=w.criterion;data=deepcopy(criterion['data']);data['fraction']='.09'
    service.assessments.save_criterion(analysis_id,data,'Synthetic reviewer','SYNTHETIC changed criterion',criterion['id'],1);w.refresh()
    assert 'STALE' in w.fresh.text() and service.require().report_path(report).read_bytes()==original
    service.close();service.open(folder/'Synthetic.pmetrics');assert service.assessments.review_status(w.record['id'],2)=='issued'
    service.backup(folder/'synthetic-backup.zip');service.close();service.restore(folder/'synthetic-backup.zip',folder/'Restored.pmetrics');service.open(folder/'Restored.pmetrics')
    assert service.require().report_path(report).read_bytes()==original and len(service.assessments.reviews())==2;service.close()
    (folder/'result.json').write_text(json.dumps(dict(criteria=1,criterion_revisions=2,assessments=1,assessment_revisions=2,reviews=2,reports=2,captures=count,preview_pages=pages,threshold_mm='45',observed_max_mm='38.10',configured_performance='not_evaluated',failure_interpretation='not_reached',ultimate_failure_load_kn=None,stale_state='passed',backup_restore='passed')),encoding='utf-8')
    window.close()
