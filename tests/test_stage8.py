"""Paired immutable artifacts, arithmetic caches, paths, recovery and native actions."""
from copy import deepcopy
import io
import json
from pathlib import Path
import threading
import time
import zipfile
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.analysis import AnalysisService
from pylemetrics.application.assessments import AssessmentService
from pylemetrics.application.synthetic import criteria_case,criterion_definition
from pylemetrics.infrastructure.analysis_exports import export_analysis
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.infrastructure.project_store import ProjectBackend,digest


@pytest.fixture
def reports(tmp_path):
    s=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    s.analysis=AnalysisService(s,export_analysis);s.assessments=AssessmentService(s)
    s.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 8',timezone='Africa/Lagos'),'Synthetic operator')
    analysis=criteria_case(s)
    criterion=s.assessments.save_criterion(analysis,criterion_definition(fraction='.1'),'Synthetic reviewer')
    saved=s.assessments.save(analysis,[criterion['id']],'SYNTHETIC REPORT ASSESSMENT','Synthetic analyst')
    yield s,s.latest_activity(saved['id'],1),tmp_path
    s.close()


def test_paired_exports_agree_caches_dates_charts_and_print(reports):
    s,activity,folder=reports;identity=s.generate_report(activity,template='complete')
    report=s.reports()[0];snapshot=json.loads(report['snapshot']);c=snapshot['content']
    assert s.report_formats(identity)==['pdf','xlsx']
    text='\n'.join(p.extract_text() for p in PdfReader(s.report_path(identity)).pages)
    assert identity in text and '38.10' in text and '45.0' in text and 'not_evaluated' in text and '181' in text and 'assessment-1' in text
    assert 'Protocol & Audit' in text and 'synthetic-s5-r2' in text and 'Load-Settlement' in text
    wb=load_workbook(s.report_path(identity,'xlsx'));cache=load_workbook(s.report_path(identity,'xlsx'),data_only=True)
    assert {'Field Record','Load-Settlement','Direct Loading','Results','Protocol & Audit','Source Records'}<=set(wb.sheetnames)
    field=wb['Field Record'];cached=cache['Field Record'];observations=[(i,r) for i,r in enumerate(field.iter_rows(),1) if r[0].value and hasattr(r[0].value,'year')]
    assert len(observations)==16
    assert len(field.merged_cells.ranges)==11  # three metadata headings, eight distinct stage sections
    for (i,_),row in zip(observations,c['rows']):
        assert cached.cell(i,11).value==pytest.approx(float(row['mean_mm']))
        assert field.cell(i,11).value==f'=AVERAGE(G{i}:J{i})'
        assert str(cached.cell(i,1).value.date())==row['local_acquired'][:10]
    assert wb.calculation.calcMode=='manual'
    for ws in wb:
        assert ws.print_area and ws.print_title_rows=='$1:$4'
    for name in ('Load-Settlement','Direct Loading'):
        ws=wb[name];chart=ws._charts[0];assert chart.scatterStyle=='lineMarker'
        assert chart.y_axis.scaling.orientation=='maxMin'
        assert chart.x_axis.tickLblPos=='low'
        for series in chart.series:
            for ref in (series.xVal.numRef,series.yVal.numRef):
                assert name in ref.f and ref.numCache.ptCount>0
        key='full' if name=='Load-Settlement' else 'direct'
        for i,point in enumerate((p for p in c['analysis']['data']['selected'] if p['view']==key),32):
            assert cache[name].cell(i,2).value==point['id']
            assert cache[name].cell(i,3).value==float(point['x']) and cache[name].cell(i,4).value==float(point['y'])
    direct=cache['Direct Loading'];assert any(r[1].value=='synthetic-s5-r2' and r[2].value==200 and r[3].value==22 for r in direct.iter_rows())
    artifacts=s.require().artifact_rows();assert len(artifacts)==3
    manifest=json.loads(s.require().local_path(next(a['relative_path'] for a in artifacts if a['format']=='json')).read_text())
    assert manifest['snapshot_sha256']==digest(report['snapshot'].encode())


def test_immutable_regeneration_backup_restore_and_overwrite(reports):
    s,activity,folder=reports;assessment=s.records('assessment')[0]
    s.assessments.review(assessment['id'],1,'checked','Synthetic checker','Checker','Synthetic evidence review',True)
    review=s.assessments.review(assessment['id'],1,'issued','Synthetic issuer','Issuer','Synthetic local issue',True)
    activity=s.latest_activity(review['id'],1)
    first=s.generate_report(activity,True,'complete');original=Path(s.report_path(first)).read_bytes()
    second=s.generate_report(activity,False,'field');assert first!=second and s.reports()[0]['revision']==2
    assert Path(s.report_path(first)).read_bytes()==original
    path=folder/'copy.xlsx';s.save_report_as(first,path,'xlsx')
    with pytest.raises(FileExistsError):s.save_report_as(second,path,'xlsx')
    s.save_report_as(second,path,'xlsx',True)
    assert path.read_bytes()==Path(s.report_path(second,'xlsx')).read_bytes()
    s.backup(folder/'backup.zip');s.close();s.restore(folder/'backup.zip',folder/'Restored.pmetrics');s.open(folder/'Restored.pmetrics')
    assert Path(s.report_path(first)).read_bytes()==original and len(s.require().artifact_rows())==6


def test_publication_failure_recovery_and_corruption(reports,monkeypatch):
    import pylemetrics.infrastructure.project_store as module
    s,activity,folder=reports;serialized=s.prepare_report(activity,template='field');data=s.renderer(serialized);real=module.atomic_write
    def fail(path,content):
        if Path(path).name=='report.xlsx':raise OSError('SYNTHETIC disk full')
        return real(path,content)
    with monkeypatch.context() as m:
        m.setattr(module,'atomic_write',fail)
        with pytest.raises(OSError,match='disk full'):s.publish_report(serialized,data)
        assert not s.reports()
        from pylemetrics.application.live import LiveService
        from pylemetrics.application.synthetic import capture_clock
        live=LiveService(s,capture_clock());execution=live.start(s.records('protocol')[0]['id'],s.records('gauges')[0]['id'],None,'Synthetic operator')
        live.action('target_reached','Synthetic physical anchor while report output is denied')
        live.capture(dict(raw=['1']*4,actual_load='0',load_unit='kN',stage=1,slot=0,acquired_at=live.clock.stamp().utc.isoformat()),'synthetic-save-during-report-failure')
        assert any((e.get('observation') or {}).get('id')=='synthetic-save-during-report-failure' for e in next(r for r in s.records('execution') if r['id']==execution)['data']['events'])
        live.close()
    s.require().recover();assert len(s.reports())==1
    target=Path(s.report_path(s.reports()[0]['id'],'xlsx'));target.write_bytes(b'SYNTHETIC corrupt')
    with pytest.raises(ValueError,match='checksum'):s.report_path(s.reports()[0]['id'],'xlsx')


def test_report_worker_does_not_block_durable_capture(reports):
    from pylemetrics.infrastructure.jobs import Jobs
    from pylemetrics.application.live import LiveService
    from pylemetrics.application.synthetic import capture_clock
    s,_,folder=reports;s.jobs=Jobs();gate=threading.Event();started=threading.Event();renderer=s.renderer
    live=LiveService(s,capture_clock());protocol=s.records('protocol')[0];gauges=s.records('gauges')[0]
    execution=live.start(protocol['id'],gauges['id'],None,'Synthetic operator');live.action('target_reached','Synthetic physical target')
    activity=s.latest_activity(execution,live.engine.identity['version'])
    def slow(text):started.set();gate.wait(10);return renderer(text)
    s.renderer=slow;key=s.begin_report(activity,template='field');assert started.wait(2)
    try:
        live.capture(dict(raw=['1']*4,actual_load='0',load_unit='kN',stage=1,slot=0,acquired_at=live.clock.stamp().utc.isoformat()),'synthetic-concurrent-reading')
        assert any((e.get('observation') or {}).get('id')=='synthetic-concurrent-reading' for e in s.records('execution')[-1]['data']['events'])
    finally:gate.set()
    deadline=time.monotonic()+20
    while s.jobs.busy() and time.monotonic()<deadline:s.jobs.poll();time.sleep(.01)
    assert s.jobs.finished[key]['status']=='saved',s.jobs.finished
    snapshot=json.loads(s.reports()[0]['snapshot']);assert snapshot['content']['partial'] and not snapshot['content']['rows']
    live.close();s.jobs.close()


def test_native_register_cancel_overwrite_failure_and_formats(reports,monkeypatch):
    from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
    from pylemetrics.presentation.setup_workspace import ReportWorkspace,PdfPreview,QDesktopServices
    s,activity,folder=reports;s.generate_report(activity,template='complete')
    app=QApplication.instance() or QApplication([]);w=ReportWorkspace(s);w.refresh()
    w.search.setText('does not exist');assert w.register.rowCount()==0
    w.search.clear();assert w.register.rowCount()==1 and w.format.count()==2
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:('',''));w.save_as();assert 'cancelled' in w.feedback.text()
    destination=folder/'external.pdf';destination.write_bytes(b'old')
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:(str(destination),''))
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.StandardButton.No)
    w.save_as();assert destination.read_bytes()==b'old'
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.StandardButton.Yes)
    w.save_as();assert destination.read_bytes().startswith(b'%PDF')
    monkeypatch.setattr(s,'save_report_as',lambda *a,**k:(_ for _ in ()).throw(PermissionError('SYNTHETIC denied')))
    w.save_as();assert 'COPY NOT SAVED' in w.feedback.text()
    monkeypatch.setattr(QDesktopServices,'openUrl',lambda *a:False)
    w.open_file();assert 'OPEN FAILED' in w.feedback.text()
    w.show_folder();assert 'OPEN FOLDER FAILED' in w.feedback.text()
    preview=PdfPreview(s.report_path(s.reports()[0]['id']));assert preview.document.pageCount()>0;preview.close();w.close()


def test_frozen_setup_not_current_amendment_and_stale_status(reports):
    s,activity,_=reports;pile=s.records('pile')[0];data=deepcopy(pile['data']);data['diameter_mm']='600'
    s.save('pile',data,'Synthetic corrector',pile['id'],1,'Synthetic later correction')
    snapshot=json.loads(s.prepare_report(activity,template='complete'))
    assert snapshot['freshness']['stale'] and snapshot['content']['pile']['data']['diameter_mm']=='450'
    assert snapshot['content']['assessment']['data']['criteria_results'][0]['limit']=='45.0'


def test_sixteen_channels_print_without_shrinking_and_reduced_mean(reports):
    from pylemetrics.infrastructure.test_reports import xlsx
    s,activity,_=reports;snapshot=json.loads(s.prepare_report(activity,template='complete'));c=snapshot['content']
    c['capture']['gauges']['data']['channels']*=4
    for row in c['rows']:
        row['movements_mm']=[None]+[row['mean_mm']]*15;row['raw']=['bad source text']+[row['mean_mm']]*15
    data=xlsx(snapshot);wb=load_workbook(io.BytesIO(data));cache=load_workbook(io.BytesIO(data),data_only=True)
    assert wb['Field Record'].max_column==13 and wb['Gauge Record'].max_row==16*16+4
    assert "'Gauge Record'!H5:H20" in wb['Field Record']['K6'].value
    assert cache['Field Record']['K6'].value==0 and wb['Gauge Record']['C5'].value=='bad source text'


def test_historical_unknown_dates_invalid_raw_and_missing_criteria(reports):
    from pylemetrics.application.reporting import freeze_content
    from pylemetrics.infrastructure.test_reports import render_bundle
    s,activity,_=reports;original=json.loads(s.prepare_report(activity))
    snapshot={k:v for k,v in original.items() if k not in ('assessment','analysis','review','execution','batch')}
    snapshot.update(report_template='complete',batch=dict(id='synthetic-import',version=1,kind='historical_import',data=dict(test_id=s.records('test')[0]['id'],source=dict(sha256='a'*64),options=dict(gauge_count=4),rows=[dict(key='Sheet1!15',status='rejected',values=dict(g1='invalid',g2=None,g3='2',g4='3'),movements_mm=[None,None,'2','3'],mean_mm=None,acquired_at=None,warnings=['Missing real date'],errors=['Invalid gauge'])])))
    batch=snapshot['batch']['data'];batch['options'].update(calibration=s.records('calibration')[0],gauge_unit='mm',pressure_unit='bar')
    batch['rows'][0]['values'].update(gauge_unit='cm',pressure=0,pressure_unit='MPa')
    snapshot['content']=freeze_content(snapshot,'complete');artifacts=render_bundle(json.dumps(snapshot))
    wb=load_workbook(io.BytesIO(artifacts['xlsx']),data_only=True)
    assert wb['Field Record']['A6'].value=='DATE UNKNOWN' and wb['Field Record']['K6'].value is None
    assert wb['Gauge Record']['D5'].value=='cm' and wb['Field Record']['F6'].value=='0 MPa'
    assert snapshot['content']['capture']['calibration']['id']==s.records('calibration')[0]['id']
    text=' '.join(p.extract_text() for p in PdfReader(io.BytesIO(artifacts['pdf'])).pages)
    text=' '.join(text.split())
    assert 'DATE UNKNOWN' in text and 'No saved assessment selected' in text and 'No curve has been inferred' in text


def test_schema3_migration_keeps_legacy_reports(reports):
    import sqlite3
    from pylemetrics.infrastructure.project_store import atomic_write
    s,activity,folder=reports;identity=s.generate_report(activity);before=Path(s.report_path(identity)).read_bytes();path=Path(s.path);s.close()
    db=sqlite3.connect(path/'project.sqlite');db.execute('DROP TABLE report_artifacts');db.execute('DELETE FROM schema_migrations WHERE version>=4');db.execute('PRAGMA user_version=3');db.commit();db.close()
    manifest=json.loads((path/'manifest.json').read_text());manifest['schema_version']=3;atomic_write(path/'manifest.json',json.dumps(manifest).encode())
    from pylemetrics.infrastructure.project_store import SCHEMA_VERSION
    s.open(path);assert s.require().db.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION
    assert list((path/'backups').glob('pre-migration-*.zip')) and Path(s.report_path(identity)).read_bytes()==before
    assert s.report_formats(identity)==['pdf']


def test_long_notes_paginate_and_zero_load_is_not_missing(reports):
    from pylemetrics.infrastructure.test_reports import pdf
    s,activity,_=reports;snapshot=json.loads(s.prepare_report(activity,template='field'))
    snapshot['content']['rows'][0].update(notes='SYNTHETIC LONG NOTE '*500,actual_load_kn=0,pressure_raw=0)
    text=' '.join(p.extract_text() for p in PdfReader(io.BytesIO(pdf(snapshot))).pages)
    assert 'actual 0' in text and text.count('SYNTHETIC LONG NOTE')==500


def test_export_marks_reviewed_point_policy(reports):
    from pylemetrics.infrastructure.test_reports import xlsx
    s,activity,_=reports;snapshot=json.loads(s.prepare_report(activity,template='complete'))
    points=snapshot['content']['analysis']['data']['selected'];point=next(p for p in points if p['view']=='direct' and p['target_kn']=='200')
    point['policy']='reviewed direct override: SYNTHETIC documented selection reason'
    wb=load_workbook(io.BytesIO(xlsx(snapshot)),data_only=True)
    assert 'REVIEWED OVERRIDE' in wb['Direct Loading']['E33'].value
    assert any('SYNTHETIC documented selection reason' in str(cell.value) for row in wb['Source Records'] for cell in row)
