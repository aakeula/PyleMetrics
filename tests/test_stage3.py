"""Synthetic protocols, physical events and accelerated clocks only."""
import csv
from copy import deepcopy
from datetime import datetime, timezone
import json
import sqlite3
import pytest
from pypdf import PdfReader
from pylemetrics.domain.protocol import starter, resolve, offsets, validate_protocol
from pylemetrics.domain.timing import FakeClock, Scheduler
from pylemetrics.application.protocols import Execution
from pylemetrics.application.projects import ProjectService
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf

def confirmed(name="Arowojobe"):
    data=starter(name)
    data.update(maximum_hold_confirmed=True,confirmed_maximum_minutes=max(s["hold_minutes"] for s in data["stages"]),
                confirmed_peak_holds=[dict(cycle=s["cycle"],target_kn=s["target_kn"],hold_minutes=s["hold_minutes"]) for s in data["stages"] if s["branch"]=="peak"],
                confirmation_note="Synthetic reviewed timing basis; no standards approval")
    return data

@pytest.fixture
def service(tmp_path):
    value=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    value.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC PROJECT',timezone='Africa/Lagos'),'Synthetic operator')
    pile=value.save('pile',dict(name='SYNTHETIC P01',diameter_mm=450,length_m=12),'Synthetic operator')
    test=value.save('test',dict(name='SYNTHETIC T01',pile_id=pile['id'],swl_kn=200,planned_max_kn=300),'Synthetic operator')
    data=confirmed();data['test_id']=test['id']
    value.save('protocol',data,'Synthetic operator')
    yield value
    value.close()

def execution_config():
    data=confirmed()
    data['stages']=[dict(data['stages'][4],cycle=1),dict(data['stages'][5],cycle=1)]
    data['confirmed_peak_holds']=data['confirmed_peak_holds'][:1]
    return data

def ready(clock=None,persist=None):
    clock=clock or FakeClock()
    events=[]
    engine=Execution(clock,persist or events.append,execution_config(),'synthetic-protocol',1)
    engine.record('begin_cycle',1,1,'Synthetic operator confirms cycle')
    engine.record('target_reached',1,1,'Synthetic operator confirms target')
    return engine,clock,events

def test_arowojobe_source_exact_and_separate_rest():
    data=confirmed()
    assert data['stages'][0]['hold_minutes']==10
    assert {s['hold_minutes'] for s in data['stages'] if s['branch']=='loading'}=={30}
    assert {s['hold_minutes'] for s in data['stages'] if s['branch']=='peak'}=={360}
    assert {s['hold_minutes'] for s in data['stages'] if s['branch']=='unloading'}=={10}
    assert {s['hold_minutes'] for s in data['stages'] if s['branch']=='zero_recovery'}=={60}
    assert [(s['branch'],s['target_kn']) for s in data['stages'] if s['cycle']==2][:3]==[('loading',200),('loading',250),('peak',300)]
    assert offsets(data['stages'][4],datetime.now(timezone.utc))==[0,300,900,1800,3600,7200,10800,14400,18000,21600]
    before=resolve(data);data['inter_cycle_rest_minutes']=46;after=resolve(data)
    for old,new in zip(before,after):
        assert new['elapsed_seconds']-old['elapsed_seconds']==(2760 if old['cycle']==2 else 0)
    assert offsets(data['stages'][1],datetime.now(timezone.utc))==[0,300,900,1800]
    assert offsets(data['stages'][8],datetime.now(timezone.utc))==[0,300,900,1800,3600]

def test_gaps_checkpoints_clock_alignment_midnight():
    data=confirmed();stage=deepcopy(data['stages'][1]);anchor=datetime.fromisoformat('2026-01-01T23:56:00+01:00')
    assert offsets(stage,anchor)==[0,300,900,1800]
    stage['pattern']='checkpoints';assert offsets(stage,anchor)==[0,300,600,900]
    data.update(stages=[stage],confirmed_maximum_minutes=30,confirmed_peak_holds=[],preview_start=anchor.isoformat())
    rows=resolve(data);assert rows[1]['wall_time'].startswith('2026-01-02T00:01')
    charvet=confirmed('CHARVET');charvet['preview_start']='2026-01-01T14:41:00+01:00'
    first=[r for r in resolve(charvet) if r['stage']==2]
    assert [r['stage_elapsed_seconds']/60 for r in first]==[0,9,19,29,39,49,59]
    assert charvet['stages'][1]['hold_minutes']==60
    assert 'provisional' in charvet['stages'][1]['pattern_note']
    variant=confirmed('CHARVET five-minute unloading user variant')
    assert all(s['intervals_minutes']==[5,5] and s['hold_minutes']==10 and s['pattern']=='gaps' for s in variant['stages'] if s['branch']=='unloading')
    assert variant['stages'][-1]['intervals_minutes']==[5,10,15,30] and variant['stages'][-1]['hold_minutes']==60
    assert offsets(variant['stages'][-1],anchor)==[0,300,900,1800,3600]
    assert all(s['intervals_minutes']==[10] for s in charvet['stages'] if s['branch']!='initial')

@pytest.mark.parametrize('mutation',[
    lambda d:d.update(maximum_hold_confirmed=False),lambda d:d.update(confirmed_maximum_minutes=30),
    lambda d:d.update(max_turnaround_seconds=0),lambda d:d.update(inter_cycle_rest_minutes=-1),
    lambda d:d['stages'][0].update(target_kn=float('nan')),
    lambda d:d['stages'][0].update(intervals_minutes=[20]),
    lambda d:d['stages'][0].update(pattern='clock_aligned',pattern_note='',intervals_minutes=[10]),
    lambda d:d['stages'][0].update(pattern='checkpoints',intervals_minutes=[5,5]),
])
def test_invalid_protocol_refused(mutation):
    data=confirmed();mutation(data)
    with pytest.raises(ValueError):validate_protocol(data)

@pytest.mark.parametrize('seconds,exceeded',[(180,False),(181,True)])
def test_turnaround_exact_boundary_and_separate_physical_events(seconds,exceeded):
    engine,clock,events=ready()
    engine.record('peak_observation_complete',1,1,'Synthetic last peak observation complete')
    assert engine.turnaround()['unloading_begun'] is False
    clock.advance(seconds)
    engine.record('unloading_begun',1,1,'Synthetic physical unloading starts')
    clock.advance(60)
    assert engine.turnaround()['exceeded'] is exceeded
    engine.record('target_reached',1,2,'Synthetic next target reached')
    assert engine.state.turnaround_result['seconds']==seconds
    assert engine.state.turnaround_result['exceeded'] is exceeded
    assert engine.state.turnaround_result['next_target_reached_seconds']==seconds+60
    assert [e['kind'] for e in events][-3:]==['peak_observation_complete','unloading_begun','target_reached']

def test_deadlines_late_additional_missed_pause_do_not_move_anchors():
    data=confirmed();data['stages']=data['stages'][1:2];data['confirmed_maximum_minutes']=30;data['confirmed_peak_holds']=[]
    clock=FakeClock(datetime.fromisoformat('2026-01-01T23:56:00+00:00'))
    engine=Execution(clock,lambda event:None,data,'synthetic',1)
    engine.record('begin_cycle',1,1,'Synthetic start');engine.record('target_reached',1,1,'Synthetic target')
    deadlines=[r['due_utc'] for r in engine.schedule()['rows']]
    engine.record('reading',1,1,'Synthetic immediate reading',0)
    clock.advance(601)
    assert engine.schedule()['rows'][1]['status']=='overdue'
    engine.record('pause_reminders',1,1,'Synthetic silence reminders')
    assert not any(r['remind'] for r in engine.schedule()['rows'])
    engine.record('additional_reading',1,1,'Synthetic extra observation')
    engine.record('reading',1,1,'Synthetic late reading',1)
    clock.advance(400);engine.record('missed_reading',1,1,'Synthetic explicit missed checkpoint',2)
    assert [r['due_utc'] for r in engine.schedule()['rows']]==deadlines
    assert engine.schedule()['elapsed_seconds']==1001
    engine.record('resume_reminders',1,1,'Synthetic resume')
    clock.advance(800);assert engine.schedule()['rows'][-1]['remind']
    assert engine.schedule()['rows'][2]['status']=='missed'

def test_clock_jump_and_restart_uncertainty_require_explicit_reconciliation():
    engine,clock,events=ready()
    clock.advance(30);clock.change_wall(3600)
    assert engine.schedule()['uncertainty']
    with pytest.raises(ValueError,match='uncertainty'):engine.record('additional_reading',1,1,'Synthetic reading')
    engine.record('interrupt',1,1,'Synthetic clock discontinuity')
    engine.record('reconcile',1,1,'Synthetic operator will establish a new physical target; elapsed unknown')
    assert engine.state.anchor is not None and engine.schedule()['uncertainty']
    engine2,clock2,events2=ready()
    restarted=Execution(FakeClock(clock2.utc,session='new-process'),lambda e:None,execution_config(),'synthetic',1,events2)
    assert restarted.schedule()['elapsed_seconds'] is None
    with pytest.raises(ValueError,match='Restart uncertainty'):restarted.record('additional_reading',1,1,'Synthetic reading')
    restarted.record('interrupt',1,1,'Synthetic restart acknowledged')

def test_persistence_failure_never_advances_and_duplicate_event_refused():
    engine,clock,events=ready()
    def fail(event):raise OSError('Synthetic disk failure')
    engine.persist=fail
    with pytest.raises(OSError):engine.record('peak_observation_complete',1,1,'Synthetic peak')
    assert engine.state.state=='holding' and len(engine.state.events)==2
    engine.persist=events.append
    engine.record('peak_observation_complete',1,1,'Synthetic peak',event_id='synthetic-once')
    with pytest.raises(ValueError,match='Duplicate'):engine.record('unloading_begun',1,1,'Synthetic start',event_id='synthetic-once')
    assert len(events)==3

def test_protocol_persistence_revision_report_csv_restore(service,tmp_path):
    record=service.records('protocol')[0]
    activity=service.activities()[0]
    report_id=service.generate_report(activity['id'],True)
    report=service.reports()[0];original=service.report_path(report_id)
    text=' '.join(page.extract_text() for page in PdfReader(original).pages)
    assert 'Protocol plan' in text and '360' in text and 'ISSUED' in text and 'not verified' in text
    csv_path=tmp_path/'synthetic-protocol.csv';service.export_protocol_table(report_id,csv_path)
    with csv_path.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
    assert len(rows)==len(resolve(record['data']))
    assert rows[0]['protocol_version']=='1' and rows[0]['status']=='issued'
    revised=deepcopy(record['data']);revised['inter_cycle_rest_minutes']=46
    service.save('protocol',revised,'Synthetic operator',record['id'],1,'Synthetic planned rest correction')
    assert json.loads(service.reports()[0]['snapshot'])['protocol']['data']['inter_cycle_rest_minutes']==0
    path=service.path;service.close();service.open(path)
    assert service.records('protocol')[0]['version']==2
    service.backup(tmp_path/'synthetic.zip');service.close()
    service.restore(tmp_path/'synthetic.zip',tmp_path/'Restored.pmetrics');service.open(tmp_path/'Restored.pmetrics')
    assert service.reports()[0]['sha256']==report['sha256']
    with pytest.raises(ValueError):service.export_protocol_table(report_id,service.path+'/bad.csv')

def test_durable_execution_freezes_protocol_and_reopens(service):
    record=service.records('protocol')[0];clock=FakeClock()
    engine=service.execution(record['id'],clock,'Synthetic operator')
    engine.record('begin_cycle',1,1,'Synthetic start')
    engine.record('target_reached',1,1,'Synthetic initial zero target')
    assert engine.state.events[-1].resolved_offsets==(0,600)
    identity=engine.identity.copy()
    service.store.db.execute('PRAGMA query_only=ON')
    with pytest.raises(sqlite3.OperationalError):engine.record('reading',1,1,'Synthetic immediate reading',0)
    assert not engine.state.completed
    service.store.db.execute('PRAGMA query_only=OFF')
    engine.record('reading',1,1,'Synthetic immediate reading',0)
    revised=deepcopy(record['data']);revised['max_turnaround_seconds']=240
    service.save('protocol',revised,'Synthetic operator',record['id'],1,'Synthetic turnaround plan revision')
    path=service.path;service.close();service.open(path)
    reopened=service.execution(record['id'],FakeClock(session='restart'),'Synthetic operator',identity['id'])
    assert reopened.protocol_version==1 and reopened.state.maximum==180
    assert reopened.state.completed=={0} and reopened.schedule()['uncertainty']
    assert reopened.state.resolved_offsets==(0,600)

def test_state_rejects_cross_cycle_unloading_without_peak_and_slot_errors():
    engine,clock,events=ready()
    with pytest.raises(ValueError):engine.record('unloading_begun',1,1,'Synthetic premature unload')
    with pytest.raises(ValueError):engine.record('reading',2,1,'Synthetic wrong cycle',0)
    with pytest.raises(ValueError):engine.record('reading',1,1,'Synthetic invalid slot',999)
    with pytest.raises(ValueError):engine.record('load_change_begun',1,1,'Synthetic bypass peak')
    assert len(events)==2

def test_full_two_cycle_state_sequence_separate_rest_and_long_holds():
    data=confirmed();clock=FakeClock(datetime.fromisoformat('2026-01-01T23:56:00+00:00'))
    events=[];engine=Execution(clock,events.append,data,'synthetic',1)
    for index,stage in enumerate(data['stages'],1):
        if engine.state.cycle!=stage['cycle']:
            engine.record('begin_cycle',stage['cycle'],index,'Synthetic cycle starts')
        engine.record('target_reached',stage['cycle'],index,'Synthetic target reached')
        clock.advance(stage['hold_minutes']*60)
        assert engine.schedule()['rows'][-1]['remaining_seconds']==0
        engine.record('reading',stage['cycle'],index,'Synthetic final slot observed',len(engine.schedule()['rows'])-1)
        if index==len(data['stages']):engine.record('complete',stage['cycle'],index,'Synthetic complete')
        elif stage['branch']=='peak':
            engine.record('peak_observation_complete',stage['cycle'],index,'Synthetic peak observation complete')
            clock.advance(180)
            engine.record('unloading_begun',stage['cycle'],index,'Synthetic physical unloading began')
            assert engine.turnaround()['exceeded'] is False
        elif data['stages'][index]['cycle']!=stage['cycle']:
            engine.record('inter_cycle_rest',stage['cycle'],index,'Synthetic separate rest begins')
            clock.advance(46*60)
        else:engine.record('load_change_begun',stage['cycle'],index,'Synthetic physical load change begins')
    assert engine.state.state=='complete'
    assert clock.stamp().utc.day==2
    assert len([e for e in events if e['kind']=='unloading_begun'])==2
    assert len([e for e in events if e['kind']=='inter_cycle_rest'])==1

def test_editable_turnaround_and_system_clock_contract():
    from pylemetrics.infrastructure.clock import SystemClock
    system=SystemClock();first=system.stamp();second=system.stamp()
    assert first.utc.utcoffset().total_seconds()==0
    assert second.monotonic>=first.monotonic and first.session==second.session
    data=execution_config();data['max_turnaround_seconds']=240
    clock=FakeClock();engine=Execution(clock,lambda e:None,data,'synthetic',1)
    engine.record('begin_cycle',1,1,'Synthetic begin');engine.record('target_reached',1,1,'Synthetic target')
    engine.record('peak_observation_complete',1,1,'Synthetic peak complete')
    clock.advance(241);engine.record('unloading_begun',1,1,'Synthetic unloading')
    assert engine.turnaround()['exceeded']

def test_elapsed_checkpoint_schedule_rejects_out_of_order_and_resource_exhaustion():
    data=confirmed();stage=data['stages'][1]
    stage.update(pattern='checkpoints',intervals_minutes=[15,5])
    with pytest.raises(ValueError,match='increasing'):resolve(data)
    stage.update(pattern='clock_aligned',intervals_minutes=[1],hold_minutes=999999999,pattern_note='Synthetic oversized plan')
    with pytest.raises(ValueError,match='resource limit'):resolve(data)

def test_protocol_native_editor_failure_confirmation_revision(service,monkeypatch):
    from PySide6.QtWidgets import QApplication,QMessageBox
    from pylemetrics.presentation.protocol_workspace import ProtocolWorkspace
    app=QApplication.instance() or QApplication([])
    widget=ProtocolWorkspace(service)
    widget.test.setCurrentIndex(1);widget.controls['author'].setText('Synthetic operator')
    widget.controls['name'].setText('SYNTHETIC NEW PLAN')
    assert widget.resolve()
    assert not widget.save()
    widget.controls['confirmation_note'].setText('Synthetic maximum hold reviewed')
    assert widget.resolve()
    widget.confirm.setChecked(True)
    assert widget.save()
    assert widget.current['version']==1
    widget.stages.item(1,3).setText('31')
    assert not widget.confirm.isChecked()
    widget.controls['reason'].setText('Synthetic custom hold')
    assert widget.resolve()
    widget.confirm.setChecked(True)
    original=service.save
    def fail(*a,**kw):raise OSError('Synthetic write failure')
    monkeypatch.setattr(service,'save',fail)
    assert not widget.save() and widget.stages.item(1,3).text()=='31'
    monkeypatch.setattr(service,'save',original)
    assert widget.save() and widget.current['version']==2
    widget.close();app.processEvents()
