"""Synthetic chronological selection, durable analysis, lineage and export checks."""
from copy import deepcopy
from datetime import datetime,timezone
from decimal import Decimal
import csv
import io
import json
import sqlite3
import zipfile
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from pylemetrics.application.analysis import AnalysisService,normalize
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.synthetic import analysis_case
from pylemetrics.engineering.curves import build,geometry,level_key
from pylemetrics.infrastructure.analysis_exports import export_analysis
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf


@pytest.fixture
def analysis(tmp_path):
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    service.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC ANALYSIS',timezone='Africa/Lagos'),'Synthetic reviewer')
    identity=analysis_case(service);service.analysis=AnalysisService(service,export_analysis)
    yield service,service.analysis,identity
    service.close()


def request(**kwargs):return dict(direct=False,raw_overlay=True,target_fallback=False,include_incomplete=True,**kwargs)


def test_target_key_retains_source_precision():
    assert level_key('200.000')=='200'
    assert level_key('200.123456789012345678901234567890123456789')=='200.123456789012345678901234567890123456789'


def test_chronological_full_and_explicit_direct(analysis):
    service,a,identity=analysis;result=a.preview(identity,request())
    assert not any(v['key']=='direct' for v in result['views'])
    assert [Decimal(p['x']) for p in result['selected']]==list(map(Decimal,['0','200','100','0','200','300','200','0']))
    assert result['selected'][1]['y']=='.598' or Decimal(result['selected'][1]['y'])==Decimal('.598')
    assert Decimal(result['selected'][-1]['y'])==Decimal('.17')
    result=a.preview(identity,dict(request(),direct=True))
    d=[r for r in result['selected'] if r['view']=='direct']
    assert [Decimal(r['target_kn']) for r in d]==list(map(Decimal,['0','200','300']))
    assert d[1]['id']=='synthetic-s5-r2' and Decimal(d[1]['y'])==Decimal('.616')
    assert d[0]['id']=='synthetic-s1-r2'
    assert result['summary']['maximum_id']=='synthetic-s6-r1' and Decimal(result['summary']['maximum_mm'])==Decimal('.9')
    assert result['summary']['latest_id']=='synthetic-s8-r2' and Decimal(result['summary']['latest_mm'])==Decimal('.17')
    assert result['summary']['endpoint_ids'][5]=='synthetic-s6-r2'
    full=result['views'][0];assert full['x_top'] and full['y_down'] and 'actual' in full['x_label']
    assert datetime.fromisoformat(result['rows'][0]['acquired_at']).day==1 and datetime.fromisoformat(result['rows'][-1]['acquired_at']).day==2
    assert result['timing'] and all(t['status']=='recorded' for t in result['timing'])


def test_reviewed_overrides_exclusions_and_no_baseline_reset(analysis):
    _,a,identity=analysis
    req=dict(request(),direct=True,direct_overrides={'200':dict(id='synthetic-s2-r2',reason='Reviewed first-cycle comparison')})
    result=a.preview(identity,req);d=[r for r in result['selected'] if r['view']=='direct']
    assert d[1]['id']=='synthetic-s2-r2' and 'Reviewed first-cycle' in d[1]['policy']
    req['representatives']={'2':dict(id='synthetic-s2-r1',reason='Reviewed earlier observation')}
    with pytest.raises(ValueError,match='eligible loading endpoint'):a.preview(identity,req)
    req.pop('direct_overrides');result=a.preview(identity,req)
    assert result['selected'][1]['id']=='synthetic-s2-r1'
    result=a.preview(identity,dict(request(),exclusions={'synthetic-s5-r2':'Damaged channel evidence'}))
    assert next(r for r in result['selected'] if r['group']=='5')['id']=='synthetic-s5-r1'
    r=next(r for r in result['rows'] if r['id']=='synthetic-s5-r2');assert not r['eligible'] and r['source_record']['raw']==['.616']*4
    assert Decimal(result['selected'][-1]['y'])==Decimal('.17')
    for changes in ({'exclusions':{'synthetic-s1-r1':''}},{'representatives':{'1':dict(id='synthetic-s2-r1',reason='wrong stage')}},{'direct_overrides':{'200':dict(id='synthetic-s2-r2',reason='')}}):
        with pytest.raises(ValueError):a.preview(identity,dict(request(),**changes))


def test_missing_actual_explicit_fallback_incomplete_and_superseded(analysis):
    _,a,identity=analysis;source=deepcopy(a.source(identity));obs=[e['observation'] for e in source['data']['events'] if e.get('observation')]
    obs[3]['actual_load_kn']=None;obs[2]['actual_load_kn']=None
    rows,groups,_=normalize(source)
    result=build(rows,groups,request());assert not any(p['group']=='2' for p in result['selected'])
    # Missing stage must not connect the stages on either side.
    g3=next(s for s in result['views'][0]['series'] if ' / 3' in s['label']);assert len(g3['points'])==1
    result=build(rows,groups,dict(request(),target_fallback=True))
    assert 'TARGET FALLBACK' in result['selected'][1]['load_source'] and any('TARGET FALLBACK' in w for w in result['warnings'])
    groups[-1]['complete']=False
    result=build(rows,groups,dict(request(),include_incomplete=False));assert not any(r['group']=='8' for r in result['selected'])
    assert any('Incomplete' in w for w in result['warnings'])
    obs[-1]['supersedes']=obs[-2]['id'];obs[-1]['mean_mm']=None;obs[-1]['movements_mm']=[None]*4
    rows,groups,_=normalize(source);result=build(rows,groups,request())
    assert not any(r['group']=='8' for r in result['selected'])
    assert result['summary']['latest_id']==obs[-1]['id'] and result['summary']['latest_mm'] is None
    assert next(r for r in result['rows'] if r['id']==obs[-2]['id'])['superseded']


def test_acquisition_order_and_duplicate_loads_never_averaged(analysis):
    _,a,identity=analysis;rows,groups,_=normalize(a.source(identity))
    # A late-entered earlier acquisition is not the stage endpoint.
    rows[3]['acquired_at']=rows[2]['acquired_at'];rows[3]['order']=99
    result=build(rows,groups,request());assert len(result['selected'])==8
    assert len([r for r in result['selected'] if Decimal(r['x'])==200])==3
    rows[3]['acquired_at']='2026-01-01T23:57:00+00:00'
    result=build(rows,groups,request());assert next(r for r in result['selected'] if r['group']=='2')['id']=='synthetic-s2-r1'


def test_entire_missing_stage_slots_and_gauge_gaps(analysis):
    _,a,identity=analysis;source=deepcopy(a.source(identity))
    source['data']['events']=[e for e in source['data']['events'] if not (e.get('observation') and e['observation']['stage']==2)]
    rows,groups,timing=normalize(source)
    assert not groups[1]['complete'] and groups[1]['physically_closed']
    assert all(t['status']=='unrecorded at snapshot cutoff' for t in timing if t['group']=='2')
    result=build(rows,groups,request());g3=next(s for s in result['views'][0]['series'] if ' / 3' in s['label']);assert len(g3['points'])==1
    rows[4]['movements_mm'][0]=None
    result=build(rows,groups,request());gauge=next(v for v in result['views'] if v['key']=='gauges')
    gauge1=[s for s in gauge['series'] if s['label']=='Gauge 1'];assert len(gauge1)==2
    assert all(not any(p['id']==rows[4]['id'] for p in s['points']) for s in gauge1)


def historical_source():
    rows=[]
    for i,(load,mean) in enumerate((('0','0'),('200','.598'),('0','.1'),('200','.616'))):
        rows.append(dict(key=f'Sheet!{i+2}',status='accepted',actual_load_kn=load,mean_mm=mean,movements_mm=[mean]*4,values={},acquired_at=None,warnings=[],errors=[],evidence={'g1':{'cell':f'F{i+2}','formula':'=A1','cached':mean,'raw':None}}))
    return dict(id='synthetic-import',kind='historical_import',version=1,data=dict(name='SYNTHETIC HISTORICAL',rows=rows,options=dict(gauge_count=4),source=dict(sha256='0'*64),entered_at='2026-01-01T00:00:00+00:00'))


def test_historical_requires_review_no_invented_time():
    source=historical_source()
    with pytest.raises(ValueError,match='reviewed'):normalize(source)
    annotations=dict(reason='Synthetic analytical grouping reviewed',rows={r['key']:dict(group=str(i+1),cycle=1 if i<3 else 2,branch='zero_recovery' if i==2 else 'initial' if i==0 else 'loading',target_kn=r['actual_load_kn'],complete=True) for i,r in enumerate(source['data']['rows'])})
    rows,groups,timing=normalize(source,annotations);result=build(rows,groups,dict(request(),direct=True))
    assert result['chronology']=='source order only' and timing==[]
    assert all(not v['series'] or not any(s['points'] for s in v['series']) for v in result['views'] if v['key']=='load_time' or v['key'].startswith('stage:'))
    assert [r['y'] for r in result['selected'] if r['view']=='direct']==['0','.616']
    assert result['rows'][1]['source_record']['evidence']['g1']['formula']=='=A1'
    assert all(r['acquired_at'] is None for r in result['rows'])


def test_persist_reopen_stale_and_issued_snapshot_preserved(analysis,tmp_path):
    service,a,identity=analysis
    saved=a.save(identity,dict(request(),direct=True),'SYNTHETIC selected curves','Synthetic reviewer')
    record=a.records()[0];assert not a.freshness(record['data'])['stale']
    report=service.generate_report(service.latest_activity(saved['id'],1),True)
    frozen=next(r for r in service.reports() if r['id']==report);pdf=service.require().report_path(report).read_bytes()
    for format in ('svg','xlsx','csv'):a.export(report,tmp_path/('analysis.'+format),format)
    service.close();service.open(tmp_path/'Synthetic.pmetrics');assert a.records()[0]['data']==record['data']
    test=service.records('test')[0];changed=deepcopy(test['data']);changed['procedure']='Synthetic amended setup'
    service.save('test',changed,'Synthetic reviewer',test['id'],test['version'],'Synthetic amendment')
    assert a.freshness(record['data'])['stale']
    source=a.source(identity);service.require().save('execution',source['data'],'Synthetic reviewer',identity,source['version'],'Synthetic source amendment',source['acquired_at'],datetime.now(timezone.utc).isoformat(),'Africa/Lagos')
    assert len(a.freshness(record['data'])['changes'])==2
    assert service.require().report_path(report).read_bytes()==pdf
    assert next(r for r in service.reports() if r['id']==report)['snapshot']==frozen['snapshot']
    service.analysis.save(identity,dict(request(),direct=True),'SYNTHETIC selected curves','Synthetic reviewer','Reviewed amended evidence',saved['id'],1)
    assert not a.freshness(a.records()[0]['data'])['stale']
    assert len(service.require().db.execute("SELECT * FROM revisions WHERE kind='analysis'").fetchall())==2
    for format in ('svg','xlsx','csv'):
        a.export(report,tmp_path/('old.'+format),format)
        # XLSX ZIP timestamps can vary; the cells below establish deterministic content.
        if format!='xlsx':assert (tmp_path/('old.'+format)).read_bytes()==(tmp_path/('analysis.'+format)).read_bytes()


def test_analysis_failed_save_is_not_success(analysis,monkeypatch):
    service,a,identity=analysis;before=len(service.activities())
    def fail(*args,**kwargs):raise OSError('Synthetic disk full')
    monkeypatch.setattr(service.require(),'save',fail)
    with pytest.raises(OSError,match='disk full'):a.save(identity,request(),'Unsaved','Synthetic reviewer')
    assert a.records()==[] and len(service.activities())==before


def test_export_consistency_native_xy_and_exact_text(analysis,tmp_path):
    service,a,identity=analysis;saved=a.save(identity,dict(request(),direct=True),'SYNTHETIC exports','Synthetic reviewer')
    report=service.generate_report(service.latest_activity(saved['id'],1),True)
    snapshot=json.loads(next(r for r in service.reports() if r['id']==report)['snapshot']);data=snapshot['analysis']['data']
    text=' '.join(p.extract_text() for p in PdfReader(service.report_path(report)).pages)
    assert 'Analysis snapshot' in text and 'synthetic-s5-r2' in text and '0.616' in text
    for view in data['views']:
        assert view['title'] in text
        svg=export_analysis(snapshot,'svg',view['key']).decode();assert view['x_label'] in svg and view['y_label'] in svg
    csv_rows=list(csv.DictReader(io.StringIO(export_analysis(snapshot,'csv').decode('utf-8-sig'))))
    assert csv_rows[0]['report_id']==report and len(csv_rows)==len(data['selected'])
    raw=export_analysis(snapshot,'xlsx');book=load_workbook(io.BytesIO(raw),data_only=True)
    assert book['Selected Points'].max_row==len(data['selected'])+1
    assert list(book['Selected Points'].values)[1][5]==data['selected'][0]['id']
    for i,view in enumerate(data['views'],1):
        sheet=book[f'View {i}'];points=[p for s in view['series'] for p in s['points']]
        for row,p in zip(list(sheet.values)[4:],points):
            assert row[1]==p['id'] and row[4]==p['x'] and row[5]==p['y']
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        chart=archive.read('xl/charts/chart1.xml').decode()
        assert 'scatterChart' in chart and 'maxMin' in chart and '<c:axPos val="t"' in chart
        assert 'smooth val="1"' not in chart
    g=geometry(data['views'][0]);zero=g['series'][0]['points'][0]['position'];peak=next(s for s in g['series'] if ' / 6' in s['label'])['points'][-1]['position']
    assert zero[0]<peak[0] and zero[1]<peak[1]
