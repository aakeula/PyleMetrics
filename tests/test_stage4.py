"""Synthetic durable field capture; long times advance through FakeClock only."""
from copy import deepcopy
from datetime import datetime,timezone,timedelta
from decimal import Decimal
import json
import sqlite3
from threading import Event
import time
import pytest
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.live import LiveService
from pylemetrics.application.synthetic import populate
from pylemetrics.domain.protocol import starter
from pylemetrics.domain.timing import FakeClock
from pylemetrics.engineering.measurements import convert,calibrated,movement,summary,change,rate,residual_and_recovery
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf

@pytest.fixture
def capture(tmp_path):
    clock=FakeClock(datetime(2026,1,1,23,56,tzinfo=timezone.utc))
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf,clock)
    service.new(tmp_path/'Synthetic.pmetrics',dict(name='SYNTHETIC CAPTURE',timezone='Africa/Lagos'),'Synthetic operator')
    populate(service)
    gauges=service.records('gauges')[0];data=deepcopy(gauges['data'])
    for channel in data['channels']:channel['baseline_mm']='10'
    service.save('gauges',data,'Synthetic operator',gauges['id'],1,'Synthetic baselines')
    protocol=starter('Arowojobe');protocol.update(name='SYNTHETIC PROTOCOL',test_id=service.records('test')[0]['id'],maximum_hold_confirmed=True,
        confirmed_maximum_minutes=360,confirmed_peak_holds=[dict(cycle=s['cycle'],target_kn=s['target_kn'],hold_minutes=s['hold_minutes']) for s in protocol['stages'] if s['branch']=='peak'],confirmation_note='Synthetic confirmed holds')
    identity=service.save('protocol',protocol,'Synthetic operator')
    live=LiveService(service,clock);service.live=live
    live.start(identity['id'],gauges['id'],service.records('calibration')[0]['id'],'Synthetic operator')
    live.action('target_reached','Synthetic actual zero target')
    yield service,live,clock
    if service.jobs:
        while service.jobs.busy():service.jobs.poll();time.sleep(.01)
        service.jobs.close()
    service.close()

def request(clock,**kwargs):
    return dict(raw=['10.1','10.2','10.3','10.4'],acquired_at=clock.stamp().utc.isoformat(),actual_load='0',pressure=None,
        stage=1,slot=None,notes='SYNTHETIC observation',**kwargs)

def test_pure_units_calibration_direction_and_precision():
    assert convert('1','MPa','bar')==10
    assert convert('1','bar','kPa')==100
    assert convert('2500','N','kN')==Decimal('2.5')
    assert convert('0.0001','m','mm')==Decimal('.1')
    calibration=dict(direction='load_to_pressure',input_unit='kN',output_unit='bar',coefficient='0.2165',offset='0',range_min='0',range_max='500')
    load,unit,outside=calibrated('43.3','bar',calibration)
    assert load==200 and unit=='kN' and not outside
    pressure,unit,outside=calibrated('600','kN',calibration)
    assert pressure==Decimal('129.9000') and unit=='bar' and outside
    assert movement('10.1234567890123456789','10','absolute')==Decimal('.1234567890123456789')
    assert movement('0.2','100','zero_referenced')==Decimal('.2')
    assert movement('9.8','10','absolute','up')==Decimal('.2')
    assert movement('1',None,'absolute') is None
    assert summary([Decimal(1),None])['mean'] is None
    assert summary([Decimal(1),None],True,'') ['mean'] is None
    assert summary([Decimal(1),None],True,'Synthetic allow single valid gauge')['mean']==1
    assert change('1.2','1.5')==Decimal('-.3')
    assert rate('2','1',120)==Decimal('.5')
    assert rate('2','1',0) is None and rate('2','1',60,same_stage=False) is None
    assert residual_and_recovery('3','1')==dict(residual=Decimal(1),recovered=Decimal(2))
    with pytest.raises(ValueError):convert('1','bar','mm')

def test_durable_reading_midnight_double_save_and_failure(capture):
    service,live,clock=capture
    token='synthetic-once';first=live.capture(dict(request(clock),slot=0),token)
    assert first['mean_mm']=='0.25' and first['raw'][0]=='10.1'
    with pytest.raises(ValueError,match='already saved'):live.capture(request(clock),token)
    assert len(live.readings())==1 and live.engine.state.completed=={0}
    clock.advance(601)
    acquired=clock.stamp().utc-timedelta(seconds=1)
    pending=dict(request(clock),slot=1,acquired_at=acquired.isoformat())
    service.store.db.execute('PRAGMA query_only=ON')
    with pytest.raises(sqlite3.OperationalError):live.capture(pending,'synthetic-retry')
    assert live.engine.state.completed=={0} and len(live.readings())==1
    service.store.db.execute('PRAGMA query_only=OFF')
    saved=live.capture(pending,'synthetic-retry')
    assert saved['acquired_at'].startswith('2026-01-02') and saved['entered_at']!=saved['acquired_at']
    assert live.engine.state.completed=={0,1}
    assert len(service.records('execution')[0]['data']['events'])==4

def test_missing_excluded_and_zero_referenced_not_rebased(capture):
    service,live,clock=capture
    row=live.capture(dict(request(clock),raw=['10.1',None,'10.3','10.4']),'missing')
    assert row['mean_mm'] is None and row['movements_mm'][1] is None
    with pytest.raises(ValueError,match='exclusions'):live.capture(dict(request(clock),excluded=[1]),'bad-exclusion')
    # New test freezes an explicitly reviewed reduced-channel policy and convention.
    live.action('abort','Synthetic first execution aborted')
    gauges=service.records('gauges')[0];data=deepcopy(gauges['data']);data['convention']='zero_referenced'
    service.save('gauges',data,'Synthetic operator',gauges['id'],2,'Synthetic zero-referenced test')
    live.start(service.records('protocol')[0]['id'],gauges['id'],None,'Synthetic operator',True,'Synthetic allow 3 channels with documented exclusion')
    live.action('target_reached','Synthetic target')
    row=live.capture(dict(request(clock),raw=['.1','.2','.3','.4'],excluded=[1],exclusion_reason='Synthetic channel fault'),'reduced')
    assert row['denominator']==3 and row['movements_mm'][0]=='0.1' and row['movements_mm'][1] is None
    assert Decimal(row['mean_mm'])==Decimal('0.26666666666666666666666666666666666666666666666667')

def test_warned_capture_during_transition_and_correction_lineage(capture):
    service,live,clock=capture
    original=live.capture(request(clock),'original')
    live.action('load_change_begun','Synthetic early change; endpoints missing acknowledged')
    clock.advance(5)
    additional=live.capture(request(clock),'transition-reading')
    assert any('outside holding' in w for w in additional['warnings'])
    correction=live.capture(dict(request(clock),raw=['10.2']*4,supersedes='original',notes='Synthetic transcription correction'),'amendment')
    assert len(live.readings())==3 and live.readings()[0]==original and correction['supersedes']=='original'
    with pytest.raises(ValueError,match='current reading'):live.capture(dict(request(clock),supersedes='original'),'stale-amendment')
    assert not any(e.kind=='target_reached' and e.stage==2 for e in live.engine.state.events)

def test_pause_alert_dedup_late_reading_no_shift(capture):
    service,live,clock=capture
    assert live.view(30)['alert']=='due'
    assert live.view(30)['alert'] is None
    live.capture(dict(request(clock),slot=0),'immediate')
    due=live.view()['next_due']['due_utc'];clock.advance(580)
    assert live.view(30)['alert']=='prealert'
    live.action('pause_reminders','Synthetic pause only');clock.advance(30)
    assert live.view(30)['alert'] is None and live.view()['stage_elapsed']=='00:10:10'
    live.action('resume_reminders','Synthetic resume')
    assert live.view(30)['alert']=='due' and live.view()['next_due']['due_utc']==due
    row=live.capture(dict(request(clock),slot=1),'late')
    assert row['lateness_seconds']==10 and any('Late' in w for w in row['warnings'])

def test_explicit_missed_remains_missed_and_additional_does_not_consume(capture):
    service,live,clock=capture
    with pytest.raises(ValueError,match='future'):live.mark_missed(1,1,'Synthetic future skip refused')
    clock.advance(601);live.mark_missed(1,1,'Synthetic checkpoint missed')
    saved=live.capture(dict(request(clock),slot=1),'late-missed-slot')
    assert not saved['consume_slot'] and 1 in live.engine.state.missed
    assert live.view()['rows'][1]['status']=='missed'

def test_schema2_upgrade_backup_and_capture_format_gate(capture):
    from pathlib import Path
    service,live,clock=capture;path=Path(service.path);live.capture(request(clock),'preserved')
    service.close()
    db=sqlite3.connect(path/'project.sqlite');db.execute('DROP INDEX revision_kind');db.execute('DELETE FROM schema_migrations WHERE version>=3');db.execute('PRAGMA user_version=2');db.commit();db.close()
    manifest=json.loads((path/'manifest.json').read_text());manifest['schema_version']=2;(path/'manifest.json').write_text(json.dumps(manifest))
    service.open(path)
    from pylemetrics.infrastructure.project_store import SCHEMA_VERSION
    assert service.store.db.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION
    assert list((path/'backups').glob('pre-migration-*.zip'))
    assert any(e.get('observation',{}).get('id')=='preserved' for e in service.records('execution')[0]['data']['events'] if e.get('observation'))

def test_reopen_overdue_reconciliation_and_clock_sleep_gap(capture):
    service,live,clock=capture
    live.capture(dict(request(clock),slot=0),'before-restart')
    path=service.path;service.close();service.open(path)
    restarted_clock=FakeClock(clock.stamp().utc+timedelta(seconds=601),session='new-process')
    reopened=LiveService(service,restarted_clock);service.live=reopened
    assert reopened.discover()
    reopened.resume('Synthetic recovery operator','Synthetic verified physical target unchanged')
    view=reopened.view(30)
    assert view['uncertainty'] and 'overdue' in view['next_due']['status'] and view['alert'] is None
    row=reopened.capture(request(restarted_clock),'after-restart')
    assert row['warnings'] and len(reopened.readings())==2
    reopened.last_pulse=restarted_clock.stamp();restarted_clock.advance(30);reopened.pulse()
    assert reopened.engine.state.state=='interrupted'
    reopened.action('reconcile','Synthetic pulse gap acknowledged')
    restarted_clock.change_wall(-3600)
    reopened.pulse();assert reopened.view()['uncertainty']

def test_pressure_range_exception_does_not_block_capture(capture):
    service,live,clock=capture
    row=live.capture(dict(request(clock),actual_load=None,pressure='200',pressure_unit='bar'),'pressure')
    assert row['actual_load_kn']=='500.0' and row['calculated_load_kn']=='500.0'
    assert any('outside frozen calibration' in w for w in row['warnings'])
    assert row['actual_load_raw'] is None and row['pressure_raw']=='200'

def test_physical_acquisition_separate_entry_and_saved_report(capture,tmp_path):
    service,live,clock=capture
    live.capture(request(clock),'synthetic-report-reading')
    clock.advance(60)
    live.action('load_change_begun','Synthetic physical change observed 20 seconds earlier',(clock.stamp().utc-timedelta(seconds=20)).isoformat())
    event=live.engine.state.events[-1]
    assert (event.stamp.utc-event.physical_stamp.utc).total_seconds()==20
    activity=service.activities()[0]
    identity=service.generate_report(activity['id'],True)
    text=' '.join(p.extract_text() for p in PdfReader(service.report_path(identity)).pages)
    assert 'Capture activity' in text and 'synthetic-report-reading' in text and 'Acquired' in text and 'entered' in text
    original=service.reports()[0]['snapshot'];live.capture(request(clock),'later')
    assert service.reports()[0]['snapshot']==original

def test_async_render_and_consistent_backup_while_capturing(capture,tmp_path):
    from pylemetrics.infrastructure.jobs import Jobs
    service,live,clock=capture;service.jobs=Jobs();gate=Event();started=Event()
    renderer=service.renderer
    def slow(text):started.set();gate.wait(5);return renderer(text)
    service.renderer=slow
    job=service.begin_report(service.activities()[0]['id'])
    assert started.wait(2)
    live.capture(request(clock),'during-render')
    assert len(live.readings())==1 and service.jobs.busy()
    with pytest.raises(ValueError,match='running'):service.close()
    gate.set()
    deadline=time.monotonic()+10
    while job not in service.jobs.poll() and time.monotonic()<deadline:time.sleep(.01)
    assert service.jobs.finished[job]['status']=='saved'
    backup=service.begin_backup(tmp_path/'synthetic-live.zip')
    live.capture(request(clock),'during-backup')
    while backup not in service.jobs.poll() and time.monotonic()<deadline:time.sleep(.01)
    assert service.jobs.finished[backup]['status']=='saved'
    service.restore(tmp_path/'synthetic-live.zip',tmp_path/'Snapshot.pmetrics')
    reopened=ProjectService(ProjectBackend(tmp_path/'other-recent.json'),renderer,clock);reopened.open(tmp_path/'Snapshot.pmetrics')
    assert reopened.records('execution');reopened.close()

def test_bounded_power_release_and_failure():
    from pylemetrics.infrastructure.power import SleepLease
    calls=[]
    lease=SleepLease(lambda flags:calls.append(flags) or 1)
    assert 'active' in lease.acquire(1)
    lease.release();assert calls==[0x80000001,0x80000000]
    lease=SleepLease(lambda flags:0)
    assert 'unavailable' in lease.acquire(1);lease.release()
    with pytest.raises(ValueError):lease.acquire(100000)

def test_sleep_request_expires_without_ui_tick():
    from pylemetrics.infrastructure.power import SleepLease
    calls=[];cleared=Event()
    def call(flags):
        calls.append(flags)
        if flags==0x80000000:cleared.set()
        return 1
    lease=SleepLease(call);lease.acquire(1)
    assert cleared.wait(2) and 'expired' in lease.status()
    assert calls==[0x80000001,0x80000000];lease.release()

def test_native_recovery_controls_and_persistent_banner(capture):
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.shell import MainWindow
    service,live,clock=capture;path=service.path;service.close();service.open(path)
    clock.session='synthetic-restarted'
    app=QApplication.instance() or QApplication([])
    window=MainWindow(service);window.show_project();window.show();app.processEvents()
    window.nav.setCurrentRow(5);widget=window.live_workspace
    assert widget.recovery_note.isEnabled() and widget.recover_button.isEnabled()
    widget.author.setText('Synthetic recovery operator');widget.recovery_note.setText('Synthetic unchanged physical target; timing uncertain')
    widget.resume();window.refresh_live()
    assert service.live.engine and 'Uncertainty' not in widget.feedback.text()
    window.nav.setCurrentRow(1);window.refresh_live()
    assert 'Stage' in window.active_banner.text() and 'Restart' in window.active_banner.text()
    window.resize(900,600);app.processEvents()
    assert window.active_banner.height()<=56 and window.active_banner.width()>800
    service.close();window.close();app.processEvents()

def test_native_entry_keyboard_explicit_save_failure(capture,monkeypatch):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    from pylemetrics.presentation.live_workspace import LiveWorkspace
    service,live,clock=capture;app=QApplication.instance() or QApplication([])
    widget=LiveWorkspace(live);widget.show();app.processEvents()
    for field,value in zip(widget.gauges,['10.1','10.2','10.3','10.4']):field.setText(value)
    widget.gauges[0].setFocus();QTest.keyClick(widget.gauges[0],Qt.Key.Key_Return);app.processEvents()
    assert widget.gauges[1].hasFocus() and not live.readings()
    service.store.db.execute('PRAGMA query_only=ON')
    assert not widget.save() and widget.gauges[0].text()=='10.1'
    service.store.db.execute('PRAGMA query_only=OFF')
    assert widget.save() and not widget.save_button.isEnabled()
    assert len(live.readings())==1
    assert not widget.save() and len(live.readings())==1
    widget.close();app.processEvents()

def test_post_abort_corrections_open_saved_and_no_second_active_test(capture):
    service,live,clock=capture
    live.capture(request(clock),'synthetic-before-abort')
    with pytest.raises(ValueError,match='existing'):live.start(service.records('protocol')[0]['id'],service.records('gauges')[0]['id'],None,'Synthetic operator')
    identity=live.engine.identity['id'];live.action('abort','Synthetic stopped test')
    path=service.path;service.close();service.open(path)
    live.select_execution(identity,'Synthetic correction operator')
    corrected=live.capture(dict(request(clock),supersedes='synthetic-before-abort',notes='Synthetic documented correction after abort'),'after-abort')
    assert corrected['supersedes']=='synthetic-before-abort' and live.engine.state.state=='aborted'

def test_sound_dispatch_is_optional_and_deduplicated(capture,monkeypatch):
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.live_workspace import LiveWorkspace
    service,live,clock=capture;app=QApplication.instance() or QApplication([])
    calls=[];monkeypatch.setattr(QApplication,'beep',lambda:calls.append('beep'))
    widget=LiveWorkspace(live);live.alerted.clear();widget.sound.setChecked(True)
    widget.refresh();widget.refresh();assert calls==['beep']
    widget.sound.setChecked(False);live.alerted.clear();widget.refresh();assert calls==['beep']
    widget.close();app.processEvents()

def test_background_failure_retains_capture_and_empty_token_refused(capture):
    from pylemetrics.infrastructure.jobs import Jobs
    service,live,clock=capture;service.jobs=Jobs()
    def broken(snapshot):raise OSError('Synthetic report output failure')
    service.renderer=broken
    job=service.begin_report(service.activities()[0]['id'])
    deadline=time.monotonic()+5
    while job not in service.jobs.poll() and time.monotonic()<deadline:time.sleep(.01)
    assert service.jobs.finished[job]['status']=='failed' and not service.reports()
    live.capture(request(clock),'saved-despite-report-failure')
    assert len(live.readings())==1
    with pytest.raises(ValueError,match='stable'):live.capture(request(clock),'')
