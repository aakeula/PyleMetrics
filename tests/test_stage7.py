"""Synthetic numerical checks, evidence boundaries and immutable local review."""
from copy import deepcopy
from datetime import datetime,timezone,timedelta
from decimal import Decimal
import json
import pytest
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.analysis import AnalysisService
from pylemetrics.application.assessments import AssessmentService
from pylemetrics.application.synthetic import criteria_case,criterion_definition
from pylemetrics.domain.criteria import validate,TYPES
from pylemetrics.engineering.assessment import evaluate,diameter,assessment
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.infrastructure.analysis_exports import export_analysis


@pytest.fixture
def criteria(tmp_path):
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    service.analysis=AnalysisService(service,export_analysis);service.assessments=AssessmentService(service)
    service.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC STAGE 7',timezone='Africa/Lagos'),'Synthetic operator')
    analysis_id=criteria_case(service)
    yield service,service.assessments,analysis_id
    service.close()


def add(a,identity,kind='diameter_fraction',**kwargs):
    saved=a.save_criterion(identity,criterion_definition(kind,**kwargs),'Synthetic criteria author')
    return a.get('criteria',saved['id'])


def test_450_3810_no_automatic_pass_or_capacity_and_separate_reference(criteria):
    service,a,identity=criteria;c=add(a,identity,fraction='.10')
    result=a.preview(identity,[c['id']]);r=result['criteria_results'][0]
    assert r['status']=='not_reached' and Decimal(r['value'])==Decimal('38.10') and Decimal(r['limit'])==45
    assert r['evidence']['crossing'] is None and r['evidence']['ultimate_failure_load_kn'] is None
    assert r['reading_ids']==['synthetic-s6-r2']
    assert result['dimensions']==dict(execution='completed',data_quality='adequate',protocol_adherence='deviations_recorded',configured_performance='not_evaluated',failure_interpretation='not_reached',review_status='draft')
    assert Decimal(result['maximum_applied_load_kn'])==300 and result['ultimate_failure_load_kn'] is None
    assert any('181' in d and 'Procedural deviation, not geotechnical failure' in d for d in result['deviations'])
    assert 'Tangent/disproportionate-response fitting is unavailable' in result['generated_text']
    saved=a.save(identity,[c['id']],'Synthetic diameter finding','Synthetic analyst',annotations=dict(reference_classification=dict(source='Synthetic reference classification (not validation)',classification='unsatisfactory',note='Separate qualitative historical opinion')))
    record=a.get('assessment',saved['id']);assert record['data']['dimensions']['configured_performance']=='not_evaluated'
    assert record['data']['reference_classification']['classification']=='unsatisfactory'
    assert record['data']['independent_validation']=='Not independently engineering-validated'
    assert service.records('test')[0]['data']['interpreted_failure_kn'] is None


def measured_path(values,cycles=None,branches=None,loads=None):
    rows=[];groups=[]
    for i,value in enumerate(values):
        cycle=(cycles or [1]*len(values))[i];branch=(branches or ['loading']*len(values))[i];load=(loads or [i*100 for i in range(len(values))])[i]
        rows.append(dict(id=f'r{i}',group=str(i),cycle=cycle,branch=branch,eligible=True,superseded=False,mean_mm=value,actual_load_kn=str(load),source_ref=f'synthetic row {i}',acquired_at=f'2026-01-01T00:{i:02}:00+00:00',movements_mm=[value]*4))
        groups.append(dict(id=str(i),cycle=cycle,branch=branch,target_kn=str(load),complete=True))
    return dict(rows=rows,groups=groups,selected=[dict(view='full',group=r['group'],id=r['id']) for r in rows],warnings=[],timing=[])


def test_diameter_measured_crossing_bracket_and_no_interpolation():
    data=measured_path(['0','44.999999999999999999','45','48'],loads=[0,200,250,300]);c=criterion_definition(fraction='.1',path='raw_loading')
    result=diameter(data,c,'450')
    assert result['crossing']['id']=='r2' and result['crossing']['actual_load_kn']=='250'
    assert [r['id'] for r in result['bracket']]==['r1','r2'] and result['ultimate_failure_load_kn'] is None
    result=diameter(measured_path(['46','48']),c,'450');assert result['crossing']['id']=='r0' and result['bracket']==[]
    for modification in ('cycle','unloading','missing','load_reversal'):
        changed=deepcopy(data)
        if modification=='cycle':changed['rows'][2]['cycle']=2;changed['groups'][2]['cycle']=2
        if modification=='unloading':changed['rows'][1]['branch']='unloading';changed['groups'][1]['branch']='unloading'
        if modification=='missing':changed['rows'][1]['eligible']=False
        if modification=='load_reversal':changed['rows'][1]['actual_load_kn']='260'
        assert diameter(changed,c,'450')['bracket']==[]
    changed=deepcopy(data);changed['rows'][2]['branch']='unloading';changed['rows'][3]['branch']='zero_recovery'
    assert diameter(changed,c,'450')['crossing'] is None


def test_load_tolerance_comparison_does_not_round_to_default_decimal_context():
    data=measured_path(['0','1']);data['groups']=[dict(id='0',cycle=1,branch='loading',target_kn='0',complete=True)]
    for row in data['rows']:row.update(group='0',actual_load_kn='1.00000000000000000000000000001')
    c=criterion_definition('creep_rate',group_id='0',first_id='r0',last_id='r1',limit='2',minimum_duration_minutes='1',load_tolerance_kn='1.000000000000000000000000000005')
    c.update(analysis_id='synthetic',analysis_version=1)
    context=dict(analysis_id='synthetic',analysis_version=1,execution='completed',adherence='unverified')
    r=evaluate(data,dict(id='synthetic-criterion',version=1,data=c),context)
    assert r['status']=='inconclusive' and 'beyond configured tolerance' in r['reason']


def test_superseded_window_boundary_is_not_silently_substituted():
    data=measured_path(['0','1','2'],loads=[100,100,100]);data['groups']=[dict(id='0',cycle=1,branch='loading',target_kn='100',complete=True)]
    for row in data['rows']:row['group']='0'
    data['rows'][0].update(eligible=False,superseded=True)
    c=criterion_definition('creep_rate',group_id='0',first_id='r0',last_id='r2',limit='2',minimum_duration_minutes='1')
    c.update(analysis_id='synthetic',analysis_version=1)
    result=evaluate(data,dict(id='synthetic',version=1,data=c),dict(analysis_id='synthetic',analysis_version=1))
    assert result['status']=='inconclusive' and 'reselect corrected boundaries' in result['reason']


@pytest.mark.parametrize('kind,settings,value,status',[
    ('swl_settlement',dict(group_id='2',limit='20'),'19.38','satisfactory'),
    ('stage_settlement',dict(group_id='5',limit='21'),'22','unsatisfactory'),
    ('max_load_movement',dict(limit='38.1',value_rule='maximum'),'38.10','satisfactory'),
    ('residual',dict(group_id='8',limit='30'),'35.47','unsatisfactory'),
    ('recovery',dict(group_id='8',limit='2',operator='>='),'2.63','satisfactory'),
    ('creep_movement',dict(limit='.5',minimum_duration_minutes='1'),'.60','unsatisfactory'),
    ('creep_rate',dict(limit='.6',minimum_duration_minutes='1'),'.60','satisfactory'),
])
def test_configured_quantities(criteria,kind,settings,value,status):
    _,a,identity=criteria;c=add(a,identity,kind,**settings)
    r=a.preview(identity,[c['id']])['criteria_results'][0]
    assert r['status']==status and Decimal(r['value'])==Decimal(value)
    assert c['id'] in r['narrative'] and 'v1' in r['narrative'] and 'SYNTHETIC project requirement' in r['narrative']
    assert r['reading_ids'] and 'Selection' in r['narrative'] and r['ultimate_failure_load_kn'] is None


def test_missing_draft_inapplicable_and_partial_aggregation(criteria):
    _,a,identity=criteria
    assert a.preview(identity,[])['dimensions']['configured_performance']=='not_evaluated'
    ok=add(a,identity,'stage_settlement',name='Synthetic valid limit',limit='40')
    missing=add(a,identity,'stage_settlement',name='Synthetic missing limit',limit=None)
    draft=add(a,identity,'stage_settlement',name='Synthetic draft',approval='draft',limit='1')
    no=add(a,identity,'stage_settlement',name='Synthetic inapplicable',applicable=False,limit='1')
    result=a.preview(identity,[ok['id'],missing['id'],draft['id'],no['id']])
    assert [r['status'] for r in result['criteria_results']]==['satisfactory','not_evaluated','not_evaluated','not_evaluated']
    assert result['dimensions']['configured_performance']=='inconclusive'
    raw=a.get('analysis',identity)['data'];context=a.context(a.get('analysis',identity))
    for change in ('incomplete','target_fallback','wrong_swl','wrong_max','initial_residual'):
        d=deepcopy(raw);c=deepcopy(ok)
        if change=='incomplete':d['groups'][5]['complete']=False
        if change=='target_fallback':next(r for r in d['rows'] if r['id']=='synthetic-s6-r2')['actual_load_kn']=None
        if change=='wrong_swl':c['data']['type']='swl_settlement'
        if change=='wrong_max':c['data']['type']='max_load_movement';c['data']['group_id']='2'
        if change=='initial_residual':c['data']['type']='residual';c['data']['group_id']='1'
        assert evaluate(d,c,context)['status']=='inconclusive'


def test_creep_windows_and_sustained_alert_require_evidence(criteria):
    _,a,identity=criteria;creep=add(a,identity,'creep_rate',limit='.5',minimum_duration_minutes='1')
    data=a.get('analysis',identity)['data'];context=a.context(a.get('analysis',identity))
    for mutation in ('zero_time','missing_date','wrong_stage','load_drift','channels','too_short','excluded','clock'):
        d=deepcopy(data);c=deepcopy(creep);row=next(r for r in d['rows'] if r['id']=='synthetic-s6-r2');first=next(r for r in d['rows'] if r['id']=='synthetic-s6-r1')
        if mutation=='zero_time':row['acquired_at']=first['acquired_at']
        if mutation=='missing_date':row['acquired_at']=None
        if mutation=='wrong_stage':row['group']='7'
        if mutation=='load_drift':row['actual_load_kn']='301'
        if mutation=='channels':row['used']=[0,1,2]
        if mutation=='too_short':c['data']['minimum_duration_minutes']='2'
        if mutation=='excluded':row['eligible']=False
        if mutation=='clock':d['warnings'].append('Source contains clock/sleep/restart uncertainty')
        assert evaluate(d,c,context)['status']=='inconclusive'
    alert=add(a,identity,'rapid_movement',limit='.5',minimum_duration_minutes='1',minimum_points=3)
    assert evaluate(data,alert,context)['status']=='inconclusive' # two points do not establish sustained movement
    d=deepcopy(data);first=next(r for r in d['rows'] if r['id']=='synthetic-s6-r1');index=d['rows'].index(first)
    middle=deepcopy(first);middle.update(id='synthetic-middle',mean_mm='37.8',acquired_at=(datetime.fromisoformat(first['acquired_at'])+timedelta(seconds=30)).isoformat());d['rows'].insert(index+1,middle)
    result=evaluate(d,alert,context);assert result['status']=='alert' and result['ultimate_failure_load_kn'] is None
    middle['mean_mm']='38.0';result=evaluate(d,alert,context)
    assert result['status']=='alert_not_observed' and Decimal(result['value'])==Decimal('.2')
    assessment_result=assessment(d,[alert],context);assert assessment_result['dimensions']['configured_performance']=='not_evaluated' and assessment_result['dimensions']['failure_interpretation']=='not_evaluated'


def test_revision_text_review_issue_reports_and_reopen(criteria,tmp_path):
    service,a,identity=criteria;c=add(a,identity,fraction='.1');saved=a.save(identity,[c['id']],'SYNTHETIC REVIEW','Synthetic analyst')
    original=a.get('assessment',saved['id'])['data']['generated_text']
    edited=a.edit(saved['id'],1,dict(analyst_text='Synthetic analyst interpretation',reference_classification=dict(source='Synthetic source',classification='unsatisfactory')),'Synthetic analyst','Separate analyst edit')
    assert edited['version']==2 and a.get('assessment',saved['id'])['data']['generated_text']==original
    with pytest.raises(ValueError,match='Invalid review transition'):a.review(saved['id'],2,'issued','Synthetic issuer','checker','No check yet',True)
    with pytest.raises(ValueError,match='acknowledgement'):a.review(saved['id'],2,'checked','Synthetic checker','checker','Review',False)
    checked=a.review(saved['id'],2,'checked','Synthetic checker','checker','Outcome dimensions reviewed',True)
    with pytest.raises(ValueError,match='frozen'):a.edit(saved['id'],2,{},'Synthetic analyst','Cannot overwrite checked')
    issued=a.review(saved['id'],2,'issued','Synthetic issuer','issuer','Issue restricted finding; no acceptance inferred',True)
    assert a.review_status(saved['id'],2)=='issued'
    with pytest.raises(ValueError,match='Issue the reviewed assessment'):service.generate_report(service.latest_activity(saved['id'],2),True)
    report=service.generate_report(service.latest_activity(issued['id'],1),True);pdf=service.require().report_path(report).read_bytes()
    text=' '.join(p.extract_text() for p in PdfReader(io_bytes(pdf)).pages)
    assert '38.10' in text and '45.0' in text and 'not_reached' in text and 'not_evaluated' in text and 'Synthetic analyst interpretation' in text
    assert 'Not independently engineering-validated' in text and 'unsatisfactory' in text and 'Ultimate failure load' in text
    criterion_report=service.generate_report(service.latest_activity(c['id'],1));assert 'Criteria registry activity' in PdfReader(service.report_path(criterion_report)).pages[0].extract_text()
    service.close();service.open(tmp_path/'Synthetic.pmetrics');assert a.review_status(saved['id'],2)=='issued' and service.require().report_path(report).read_bytes()==pdf
    a.review(saved['id'],2,'superseded','Synthetic issuer','issuer','Superseded by separate future assessment',True)
    assert a.review_status(saved['id'],2)=='superseded' and service.require().report_path(report).read_bytes()==pdf
    with pytest.raises(ValueError,match='not currently issued'):service.generate_report(service.latest_activity(issued['id'],1),True)
    draft=json.loads(service.prepare_report(service.latest_activity(issued['id'],1),False));assert draft['current_review_status']=='superseded'


def io_bytes(data):
    import io
    return io.BytesIO(data)


def test_stale_registry_source_selection_and_failed_save(criteria,monkeypatch):
    service,a,identity=criteria;c=add(a,identity,fraction='.1');saved=a.save(identity,[c['id']],'Synthetic stale','Synthetic analyst')
    data=deepcopy(c['data']);data['fraction']='.09';a.save_criterion(identity,data,'Synthetic criteria author','Reviewed changed criterion',c['id'],1)
    record=a.get('assessment',saved['id']);assert a.freshness(record['data'])['stale']
    with pytest.raises(ValueError,match='stale assessment'):a.review(saved['id'],1,'checked','Synthetic checker','checker','Reviewed stale',True)
    analysis=service.analysis.records()[0];request=analysis['data']['request'];service.analysis.save(analysis['data']['source']['id'],request,analysis['data']['name'],'Synthetic analyst','Rebuilt selection',identity,1)
    r=a.preview(identity,[c['id']])['criteria_results'][0];assert r['status']=='inconclusive' and 'another analysis revision' in r['reason']
    before=len(a.records())
    def fail(*args,**kwargs):raise OSError('Synthetic disk failure')
    monkeypatch.setattr(service.require(),'save',fail)
    with pytest.raises(OSError,match='disk failure'):a.save(identity,[],'Not saved','Synthetic analyst')
    assert len(a.records())==before


def test_early_readings_are_procedural_and_configured_pass_is_scoped(criteria):
    _,a,identity=criteria;c=add(a,identity,'swl_settlement',group_id='2',limit='20')
    result=a.preview(identity,[c['id']]);assert result['dimensions']['configured_performance']=='satisfactory'
    assert result['dimensions']['protocol_adherence']=='deviations_recorded' and result['ultimate_failure_load_kn'] is None
    assert 'not an overall test approval' in result['generated_text']
    analysis=deepcopy(a.get('analysis',identity));analysis['data']['timing'][0]['lateness_seconds']=[-10]
    assert any('before anchored deadline' in d for d in a.context(analysis)['deviations'])


def test_stale_issued_review_cannot_bypass_new_pdf_issue_guard(criteria,tmp_path):
    service,a,identity=criteria;c=add(a,identity,fraction='.1');saved=a.save(identity,[c['id']],'Synthetic guarded issue','Synthetic analyst')
    a.review(saved['id'],1,'checked','Synthetic checker','checker','Reviewed separate findings',True)
    issued=a.review(saved['id'],1,'issued','Synthetic issuer','issuer','Restricted issue',True)
    activity=service.latest_activity(issued['id'],1);report=service.generate_report(activity,True);original=service.require().report_path(report).read_bytes()
    changed=deepcopy(c['data']);changed['fraction']='.09';a.save_criterion(identity,changed,'Synthetic reviewer','Revised criterion',c['id'],1)
    with pytest.raises(ValueError,match='Stale assessment cannot create'):service.generate_report(activity,True)
    service.save_report_as(report,tmp_path/'archived-issued.pdf');assert (tmp_path/'archived-issued.pdf').read_bytes()==original


def test_review_order_follows_links_after_entered_clock_moves_backwards(criteria,monkeypatch):
    _,a,identity=criteria;saved=a.save(identity,[],'Synthetic clock-order review','Synthetic analyst')
    checked=a.review(saved['id'],1,'checked','Synthetic checker','checker','Reviewed incomplete finding',True)
    import pylemetrics.application.assessments as module
    class Backdated(datetime):
        @classmethod
        def now(cls,tz=None):return datetime(2025,1,1,tzinfo=timezone.utc)
    monkeypatch.setattr(module,'datetime',Backdated)
    issued=a.review(saved['id'],1,'issued','Synthetic issuer','issuer','Restricted issue after injected clock rollback',True)
    assert a.review_status(saved['id'],1)=='issued'
    assert [r['id'] for r in a.history(saved['id'])]==[checked['id'],issued['id']]
    with pytest.raises(ValueError,match='Invalid review transition'):a.review(saved['id'],1,'issued','Synthetic issuer','issuer','Duplicate',True)


@pytest.mark.parametrize('changes',[{'limit':'NaN'},{'limit':'-1'},{'fraction':'0'},{'fraction':'1.1'},{'minimum_points':0},{'minimum_points':True},{'units':'bar'},{'approval':'approved','source':''},{'load_tolerance_kn':'-1'}])
def test_invalid_registry_configuration(changes):
    d=criterion_definition();d.update(format_version=1,test_id='synthetic',units=TYPES[d['type']][1]);d.update(changes)
    with pytest.raises(ValueError):validate(d)
