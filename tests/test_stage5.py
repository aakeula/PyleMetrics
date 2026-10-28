"""Synthetic historical evidence, provenance, chronology and atomic failure checks."""
from copy import deepcopy
import csv
import io
import json
import sqlite3
import zipfile
from pathlib import Path
import pytest
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.imports import ImportService
from pylemetrics.application.synthetic import populate
from pylemetrics.domain.importing import calendar,chronology
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.import_files import ImportFiles,read_source,read_bytes
from pylemetrics.infrastructure.import_exports import template
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.infrastructure.synthetic_imports import write_layouts

@pytest.fixture
def imports(tmp_path):
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    service.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC IMPORT',timezone='Africa/Lagos'),'Synthetic operator');populate(service)
    service.imports=ImportService(service,ImportFiles())
    yield service,service.imports
    if service.jobs:service.jobs.close()
    service.close()

def options(**overrides):
    return dict(timezone='Africa/Lagos',date_format='iso',gauge_count=4,load_unit='kN',pressure_unit='bar',gauge_unit='mm',
        convention='zero_referenced',positive_direction='down',baselines_mm=[None]*4,allow_reduced=False,reduced_policy='',**overrides)

def generic(tmp_path,contents=None):
    path=tmp_path/'SYNTHETIC.csv';path.write_bytes(contents or template('csv'));return path

def prepare(importer,path,adapter='Generic',opts=None,**kwargs):
    source=importer.read(path);config=importer.default_mapping(source,adapter)
    return importer.prepare(source,adapter,config,opts or options(),**kwargs)

def commit(service,importer,path,preview,note=''):
    token=importer.remember(preview,path)
    return importer.commit(token,service.records('test')[0]['id'],'Synthetic operator','Synthetic discrepancies reviewed',note,True)

def test_template_source_lineage_and_no_live_execution(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);preview=prepare(imp,path)
    row=preview['rows'][0];assert row['mean_mm']=='0.025' and row['denominator']==4
    assert row['evidence']['g1']['cell']=='F2' and row['evidence']['g1']['raw']=='0.01'
    saved=commit(service,imp,path,preview)
    assert service.records('execution')==[] and service.live is None
    batch=service.records('historical_import')[0];assert batch['data']['physical_events']==[]
    assert batch['data']['rows'][0]['acquired_at']=='2026-01-02T13:41:00+00:00'
    attachment=next(a for a in service.attachments() if a['id']==batch['data']['attachment_id'])
    assert attachment['sha256']==preview['source']['sha256']
    assert (service.require().root/attachment['relative_path']).read_bytes()==path.read_bytes()
    service.close();service.open(tmp_path/'Synthetic.pmetrics');assert service.records('historical_import')[0]['id']==saved['id']

def test_layout_adapters_and_exact_evidence(imports,tmp_path):
    service,imp=imports;a,c=write_layouts(tmp_path)
    preview=prepare(imp,a,'Arowojobe');codes={f['code'] for f in preview['flags']}
    assert {'PILE_ID_CONFLICT','MAXIMUM_LABEL_REVIEW','FIELD_CHART_DATA_MISMATCH','PRESSURE_CALIBRATION_REVIEW'}<=codes
    row=next(r for r in preview['rows'] if r['source_row']==13)
    assert row['mean_mm']=='0.49925';assert row['evidence']['mean']['formula']=='=AVERAGE(G13:J13)' and row['evidence']['mean']['cached']=='0.49925'
    assert row['acquired_at'] is None and calendar('840','1900') is None
    assert any('EXCEL_TIME_ROLLOVER' in w for r in preview['rows'] for w in r['warnings'])
    with pytest.raises(ValueError,match='chronology'):commit(service,imp,a,preview)
    commit(service,imp,a,preview,'Synthetic dates unavailable; relative source order only')
    char_options=options();char_options.update(date_format='dmy',pressure_unit='MPa')
    char=prepare(imp,c,'CHARVET',char_options)
    byrow={r['source_row']:r for r in char['rows']}
    assert byrow[10]['mean_mm']=='0.0475' and byrow[56]['mean_mm']=='2.6025' and byrow[115]['mean_mm']=='1.6'
    assert byrow[10]['evidence']['mean']['value'] is None
    assert byrow[18]['source_mean']=='0.143' and byrow[18]['mean_mm']=='0.1425'
    assert byrow[24]['source_differential']=='0.022' and byrow[24]['adjacent_change_mm']=='0.0225'
    assert byrow[24]['contiguous_load_change_mm']=='0.0225' and byrow[24]['comparison_source_row']=='Sheet1!18'
    assert byrow[103]['original']['time']=='12:00am' and all(r['acquired_at'] is None for r in char['rows'])
    assert any('TIME_REVERSED' in w for w in byrow[103]['warnings'])
    fixed=prepare(imp,c,'CHARVET',char_options,amendments={'Sheet1!103':[dict(changes={'time':'12:00pm'},author='Synthetic reviewer',reason='Synthetic confirmed noon') ]})
    fixedrow=next(r for r in fixed['rows'] if r['source_row']==103)
    assert fixedrow['acquired_at']=='2024-10-23T11:00:00+00:00' and fixedrow['original']['time']=='12:00am'
    source=imp.read(a);source['sheets']['loadVsettlement']['N6']['value']='0.4992500'
    equivalent=imp.prepare(source,'Arowojobe',imp.default_mapping(source,'Arowojobe'),options())
    assert 'FIELD_CHART_DATA_MISMATCH' not in {flag['code'] for flag in equivalent['flags']}

def test_units_missing_channels_and_conflicting_calibration(imports,tmp_path):
    service,imp=imports;source=read_bytes(template('csv'),'.csv');source.update(name='SYNTHETIC.csv',sha256='synthetic',size=0)
    source['sheets']['CSV']['I2']['value']=None
    config=imp.default_mapping(source,'Generic');preview=imp.prepare(source,'Generic',config,options())
    assert preview['rows'][0]['mean_mm'] is None and preview['rows'][0]['denominator']==3
    opts=options();opts.update(allow_reduced=True,reduced_policy='Synthetic three valid channels with missing-channel reason')
    preview=imp.prepare(source,'Generic',config,opts);assert preview['rows'][0]['mean_mm']=='0.02'
    source['sheets']['CSV']['L2']['value']='pounds';preview=imp.prepare(source,'Generic',config,opts)
    assert preview['rows'][0]['status']=='rejected'
    with pytest.raises(ValueError):imp.prepare(source,'Generic',config,dict(opts,pressure_unit='psi'))
    source['sheets']['CSV']['L2']['value']='kN';opts['calibration']=service.records('calibration')[0]
    preview=imp.prepare(source,'Generic',config,opts)
    assert any('PRESSURE_LOAD_CONFLICT' in w for w in preview['rows'][0]['warnings'])

def test_duplicate_decisions_ids_and_stale_preview(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);first=prepare(imp,path);commit(service,imp,path,first)
    preview=prepare(imp,path);assert preview['rows'][0]['status']=='duplicate unresolved'
    with pytest.raises(ValueError,match='duplicate'):commit(service,imp,path,preview)
    rowkey=preview['rows'][0]['key'];kept=prepare(imp,path,decisions={rowkey:dict(action='keep',reason='Synthetic independently repeated reading')})
    commit(service,imp,path,kept)
    with pytest.raises(ValueError,match='changed'):commit(service,imp,path,kept)
    path.write_bytes(path.read_bytes().replace(b'125',b'250'));changed=prepare(imp,path)
    assert changed['rows'][0]['status']=='duplicate unresolved' # stable source ID, even when values differ

def test_rollback_and_retry_no_partial_metadata(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);preview=prepare(imp,path);store=service.require()
    before=(len(store.records()),len(store.activities()),len(store.attachments()))
    store.db.execute("CREATE TRIGGER synthetic_failure BEFORE INSERT ON revisions WHEN NEW.kind='historical_import' BEGIN SELECT RAISE(ABORT,'Synthetic write failure'); END")
    token=imp.remember(preview,path)
    with pytest.raises(sqlite3.IntegrityError,match='Synthetic'):imp.commit(token,service.records('test')[0]['id'],'Operator','Reviewed','',True)
    assert before==(len(store.records()),len(store.activities()),len(store.attachments()))
    store.db.execute('DROP TRIGGER synthetic_failure')
    assert imp.commit(token,service.records('test')[0]['id'],'Operator','Reviewed','',True)['version']==1
    with pytest.raises(ValueError,match='expired'):imp.commit(token,service.records('test')[0]['id'],'Operator','Reviewed','',True)

def test_source_change_refused(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);preview=prepare(imp,path);path.write_bytes(path.read_bytes()+b'\n')
    with pytest.raises(ValueError,match='changed'):commit(service,imp,path,preview)
    assert not imp.existing()

def test_amendment_pdf_and_issued_cutoff_unchanged(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);saved=commit(service,imp,path,prepare(imp,path))
    report=service.generate_report(saved['activity_id'],issue=True);old=service.require().report_path(report).read_bytes()
    with pytest.raises(ValueError,match='author'):imp.amend(saved['id'],'CSV!2',{'g1':'.05'},'','reason')
    identity=imp.amend(saved['id'],'CSV!2',{'g1':'.05'},'Synthetic reviewer','Synthetic confirmed correction')
    batch=imp.existing()[0];assert identity['version']==2
    row=batch['data']['rows'][0];assert row['original']['g1']=='0.01' and row['values']['g1']=='.05' and row['mean_mm']=='0.035'
    assert service.require().report_path(report).read_bytes()==old
    latest=service.generate_report(service.latest_activity(identity['id'],2))
    extracted=' '.join(p.extract_text() for p in PdfReader(service.report_path(latest)).pages)
    assert 'Historical import summary' in extracted and 'AMENDMENT' in extracted and '0.035' in extracted

def test_export_excluded_csv_xlsx_formula_text_is_inert(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);preview=prepare(imp,path,decisions={'CSV!2':dict(action='exclude',reason='Synthetic exclusion =not a formula')})
    preview['rows'][0]['evidence']['mean']['formula']='=HYPERLINK("bad")'
    for format in ('csv','xlsx'):
        out=tmp_path/('excluded.'+format);imp.export(preview,format,out)
        parsed=read_source(out);cells=next(iter(parsed['sheets'].values()))
        assert any('CSV!2' in str(c['value']) for c in cells.values())
        assert not any(c['formula'] for c in cells.values())
        assert preview['source']['sha256'] in str(cells)
    imp.save_template('xlsx',tmp_path/'template.xlsx');parsed=read_source(tmp_path/'template.xlsx')
    assert parsed['sheets']['Readings']['A2']['value']=='SYNTHETIC-DELETE-EXAMPLE'

def test_chronology_requires_real_dates_and_explicit_date_order():
    assert chronology(None,'0.75','1900','Africa/Lagos')[0] is None
    assert chronology('01/02/26','12:00','1900','Africa/Lagos')[0] is None
    assert chronology('01/02/26','12:00','1900','Africa/Lagos',date_format='dmy')[0].startswith('2026-02-01')
    assert chronology('2026-11-01','01:30','1900','America/New_York')[0] is None
    assert chronology('2026-03-08','02:30','1900','America/New_York')[0] is None
    assert calendar('1900-01-01','1900') is None
    assert chronology('2026-01-02','2026-01-02T14:41:00+00:00','1900','Africa/Lagos')[0] is None

def test_archive_limits_macros_and_formula_cache_missing(imports,tmp_path):
    _,imp=imports;path=tmp_path/'bad.xlsx'
    with zipfile.ZipFile(path,'w') as z:z.writestr('xl/vbaProject.bin',b'not executable')
    with pytest.raises(ValueError,match='Macros'):read_source(path)
    with zipfile.ZipFile(path,'w') as z:z.writestr('../escape',b'bad')
    with pytest.raises(ValueError,match='paths'):read_source(path)
    a,_=write_layouts(tmp_path);source=read_source(a);sheet=source['sheets']['P110 AROWOJOBE'];sheet['G13'].update(formula='=unknown()',cached=None,value=None)
    preview=imp.prepare(source,'Arowojobe',imp.default_mapping(source,'Arowojobe'),options())
    row=next(r for r in preview['rows'] if r['source_row']==13)
    assert row['mean_mm'] is None and any('cache missing' in w for w in row['warnings'])

def test_original_mean_error_does_not_erase_valid_raw_channels(imports,tmp_path):
    _,imp=imports;a,_=write_layouts(tmp_path);source=read_source(a)
    source['sheets']['P110 AROWOJOBE']['K13'].update(type='e',value='#VALUE!',cached='#VALUE!')
    preview=imp.prepare(source,'Arowojobe',imp.default_mapping(source,'Arowojobe'),options())
    row=next(r for r in preview['rows'] if r['source_row']==13)
    assert row['status']=='accepted' and row['mean_mm']=='0.49925' and row['source_mean']=='#VALUE!'

def test_import_during_active_capture_does_not_touch_engine(tmp_path):
    from pylemetrics.application.live import LiveService
    from pylemetrics.application.synthetic import capture_clock
    from pylemetrics.domain.protocol import starter
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    service.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC ACTIVE IMPORT',timezone='Africa/Lagos'),'Synthetic operator');populate(service)
    config=starter('Arowojobe');config.update(name='Synthetic timing',test_id=service.records('test')[0]['id'],maximum_hold_confirmed=True,
        confirmed_maximum_minutes=360,confirmed_peak_holds=[dict(cycle=s['cycle'],target_kn=s['target_kn'],hold_minutes=s['hold_minutes']) for s in config['stages'] if s['branch']=='peak'],confirmation_note='Synthetic reviewed')
    protocol=service.save('protocol',config,'Synthetic operator');clock=capture_clock();live=LiveService(service,clock);service.live=live
    live.start(protocol['id'],service.records('gauges')[0]['id'],None,'Synthetic operator');live.action('target_reached','Synthetic actual target')
    events=deepcopy(live.engine.state.events);identity=deepcopy(live.engine.identity);stamp=clock.stamp()
    imp=ImportService(service,ImportFiles());path=generic(tmp_path);commit(service,imp,path,prepare(imp,path))
    assert live.engine.state.events==events and live.engine.identity==identity and clock.stamp()==stamp
    service.close()

def test_native_import_form_does_not_overlap_at_small_size(imports):
    from PySide6.QtWidgets import QApplication,QScrollArea,QPushButton
    from pylemetrics.presentation.import_workspace import ImportWorkspace
    from importlib.resources import files
    service,_=imports;app=QApplication.instance() or QApplication([])
    path=generic(service.require().root.parent);imp=service.imports;commit(service,imp,path,prepare(imp,path))
    app.setStyleSheet(files('pylemetrics.resources').joinpath('theme.qss').read_text())
    widget=ImportWorkspace(service);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(widget);scroll.resize(660,500);scroll.show();app.processEvents()
    form=widget.settings_widget;last=widget.author.mapTo(widget,widget.author.rect().bottomRight()).y()
    assert widget.mapping.y()>last
    reset=next(b for b in form.findChildren(QPushButton) if b.text().startswith('Apply adapter'))
    assert reset.geometry().bottom()<widget.test.geometry().top()
    widget.view_saved();assert widget.preview['rows'][0]['original']['g1']=='0.01' and widget.token is None
    scroll.close();app.processEvents()

def test_import_scroll_inside_real_readings_tab(imports):
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.shell import MainWindow
    from pylemetrics.application.live import LiveService
    from pylemetrics.application.synthetic import capture_clock
    service,_=imports;app=QApplication.instance() or QApplication([])
    service.live=LiveService(service,capture_clock());window=MainWindow(service);window.show_project();window.show();window.resize(900,600)
    window.nav.setCurrentRow(6);tabs=window.stack.widget(6).widget();tabs.setCurrentIndex(1);app.processEvents()
    workspace=window.import_workspace;inner=tabs.widget(1)
    assert inner.widget() is workspace and inner.verticalScrollBar().maximum()>0
    assert workspace.mapping.y()>workspace.author.mapTo(workspace,workspace.author.rect().bottomRight()).y()
    inner.ensureWidgetVisible(workspace.commit_button);app.processEvents();assert inner.verticalScrollBar().value()>0
    service.close();window.close();app.processEvents()

def test_setup_report_after_import_references_batch_without_dumping_rows(imports,tmp_path):
    service,imp=imports;path=generic(tmp_path);commit(service,imp,path,prepare(imp,path))
    equipment=service.records('equipment')[0];data=deepcopy(equipment['data']);data['name']='Synthetic equipment corrected after import'
    identity=service.save('equipment',data,'Synthetic operator',equipment['id'],equipment['version'],'Synthetic setup correction')
    report=service.generate_report(service.latest_activity(identity['id'],identity['version']))
    extracted=' '.join(p.extract_text() for p in PdfReader(service.report_path(report)).pages)
    assert 'Historical source:' in extracted and 'Detailed cells' in extracted and 'Synthetic equipment corrected' in extracted
