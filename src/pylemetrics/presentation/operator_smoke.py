"""Native Qt operator audit with synthetic input and simulated physical time.

Not evidence of an attended field test, physical keypad, OS scaling change or sleep.
"""
from copy import deepcopy
import json
from pathlib import Path
import time
from PySide6.QtCore import Qt,QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QMessageBox,QLineEdit,QComboBox,QDateTimeEdit,QSpinBox
from PySide6.QtGui import QAccessible
from pylemetrics.application.synthetic import populate,capture_clock
from pylemetrics.application.protocols import profile
from pylemetrics.presentation.accessibility import contrast,label_forms

def operator_smoke(app,window,s,folder):
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=False);ui=folder/'ui';ui.mkdir()
    s.new(folder/'Àrọ́wọ́jọ̀bọ̀-測試.pmetrics',dict(name='SYNTHETIC OPERATOR AUDIT',timezone='Africa/Lagos'),'Synthetic operator')
    populate(s);gauges=s.records('gauges')[0];data=deepcopy(gauges['data'])
    for c in data['channels']:c['baseline_mm']='10'
    s.save('gauges',data,'Synthetic operator',gauges['id'],1,'Synthetic baselines')
    config=profile('Arowojobe');config.update(name='SYNTHETIC OPERATOR PLAN',profile='Custom synthetic diagnostic',test_id=s.records('test')[0]['id'],
        stages=[dict(cycle=1,branch='peak',target_kn=300,hold_minutes=1,pattern='gaps',intervals_minutes=[.1,.9],pattern_note='SYNTHETIC only'),dict(cycle=1,branch='zero_recovery',target_kn=0,hold_minutes=1,pattern='gaps',intervals_minutes=[.1,.9],pattern_note='SYNTHETIC only')],
        maximum_hold_confirmed=True,confirmed_maximum_minutes=1,confirmed_peak_holds=[dict(cycle=1,target_kn=300,hold_minutes=1)],confirmation_note='SYNTHETIC diagnostic holds confirmed')
    protocol=s.save('protocol',config,'Synthetic operator');clock=capture_clock();s.clock=clock;s.live.clock=clock
    window.show_project();window.resize(1280,720);app.processEvents()
    pile=window.setup_workspace.forms['pile'];pile.selector.setCurrentIndex(1);pile.controls['length_m'].setText('12.1');pile.author.setText('Synthetic operator');pile.reason.setText('Synthetic setup correction audit')
    assert pile.save() and s.records('pile')[0]['version']==2
    window.nav.setCurrentRow(4);planner=window.protocol_workspace;planner.load_data(config);assert planner.resolve();app.processEvents();window.grab().save(str(ui/'schedule.png'))
    live=s.live;live.start(protocol['id'],gauges['id'],None,'Synthetic operator');live.action('target_reached','SYNTHETIC observed peak target')
    window.nav.setCurrentRow(5);w=window.live_workspace;w.configure();app.processEvents()
    def confirm(callback):
        def accept():
            dialog=QApplication.activeModalWidget()
            assert isinstance(dialog,QMessageBox)
            QTest.mouseClick(dialog.button(QMessageBox.StandardButton.Yes),Qt.MouseButton.LeftButton)
        QTimer.singleShot(30,accept);callback()
    w.gauges[0].setFocus();app.processEvents()
    for index,field in enumerate(w.gauges):
        assert app.focusWidget() is field
        for key in (Qt.Key.Key_1,Qt.Key.Key_0,Qt.Key.Key_Period,Qt.Key.Key_2):QTest.keyClick(field,key,Qt.KeyboardModifier.KeypadModifier)
        assert field.text()=='10.2'
        QTest.keyClick(field,Qt.Key.Key_Enter,Qt.KeyboardModifier.KeypadModifier)
        # Numeric-pad Enter must advance to the next gauge / explicit save button.
        app.processEvents()
    assert app.focusWidget() is w.save_button
    w.load.setText('300');w.slot.setCurrentIndex(w.slot.findData(0));w.notes.setText('SYNTHETIC keypad observation')
    QTest.keyClick(w.save_button,Qt.Key.Key_Enter,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.KeypadModifier);app.processEvents()
    assert live.reading_count()==1,w.feedback.text()
    QTest.keyClick(w.save_button,Qt.Key.Key_Enter,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.KeypadModifier);app.processEvents();assert live.reading_count()==1
    w.history.table.selectRow(0);w.correct();w.gauges[0].setText('10.3');w.notes.setText('SYNTHETIC transcribed gauge corrected');assert w.save();assert live.reading_count()==2 and live.readings()[-1]['supersedes']
    clock.advance(7);w.refresh();assert w.live.view()['next_due']['status']=='overdue'
    w.new_entry()
    for f in w.gauges:f.setText('10.4')
    w.notes.setText('SYNTHETIC overdue acquisition');w.slot.setCurrentIndex(w.slot.findData(1));assert w.save()
    w.action_note.setText('SYNTHETIC observed peak endpoint; short-stage exception acknowledged');w.action_choice.setCurrentIndex(w.action_choice.findData('peak_observation_complete'));confirm(w.action)
    clock.advance(181);live.last_pulse=clock.stamp();w.action_choice.setCurrentIndex(w.action_choice.findData('unloading_begun'));confirm(w.action)
    w.action_choice.setCurrentIndex(w.action_choice.findData('target_reached'));confirm(w.action);assert live.view()['stage']==2
    w.new_entry();live.last_pulse=clock.stamp()
    measured_sizes=[]
    for size in ((1280,720),(900,600)):
        window.resize(*size);app.processEvents();scroll=window.stack.currentWidget();scroll.verticalScrollBar().setValue(0);app.processEvents()
        measured_sizes.append(dict(requested=size,actual=[window.width(),window.height()]))
        assert window.width()>=800 and window.height()>=540
        if window.devicePixelRatioF()==1:assert window.width()==size[0] and window.height()==size[1]
        window.grab().save(str(ui/f'live-{size[0]}x{size[1]}.png'))
        scroll.ensureWidgetVisible(w.save_button,0,0);app.processEvents();window.grab().save(str(ui/f'capture-{size[0]}x{size[1]}.png'))
    contrast(True);window.resize(1280,720);app.processEvents();window.grab().save(str(ui/'high-contrast.png'));contrast(False)
    label_forms(window)
    names=[]
    for control in [*w.gauges,w.acquired,w.gauge_unit,w.load,w.load_unit,w.pressure,w.pressure_unit,w.notes,w.read_stage,w.slot,w.action_choice]:
        interface=QAccessible.queryAccessibleInterface(control);assert interface and interface.text(QAccessible.Text.Name)
        names.append(interface.text(QAccessible.Text.Name))
    # Report, backup and import work executes off the capture thread. A bounded
    # synthetic worker lets native timer responsiveness be measured reproducibly.
    intervals=[];last=[time.perf_counter()]
    timer=QTimer();timer.setInterval(20)
    def beat():
        current=time.perf_counter();intervals.append(current-last[0]);last[0]=current
    timer.timeout.connect(beat);timer.start()
    activity=s.latest_activity(live.engine.identity['id'],live.engine.identity['version'])
    job=s.begin_report(activity);w.new_entry()
    for f in w.gauges:f.setText('10.1')
    w.notes.setText('SYNTHETIC capture while report renders');assert w.save()
    deadline=time.monotonic()+30
    while s.jobs.busy() and time.monotonic()<deadline:app.processEvents();QTest.qWait(5);s.jobs.poll()
    assert s.jobs.finished[job]['status']=='saved',s.jobs.finished[job]
    report=s.jobs.finished[job]['result'];s.save_report_as(report,folder/'activity.pdf')
    job=s.begin_backup(folder/'backup.zip')
    while s.jobs.busy() and time.monotonic()<deadline:app.processEvents();QTest.qWait(5);s.jobs.poll()
    assert s.jobs.finished[job]['status']=='saved';timer.stop()
    count=live.reading_count();path=s.path;s.close();s.open(path);clock.session='synthetic-restart';clock.advance(61);live.discover();live.resume('Synthetic operator','SYNTHETIC physical status acknowledged; elapsed remains uncertain')
    assert live.reading_count()==count and live.view()['uncertainty']
    window.show_project();window.nav.setCurrentRow(5);app.processEvents();window.grab().save(str(ui/'restart.png'))
    # Use an actual persisted analysis for Results review, independent of capture.
    analysis=s.analysis.save(live.engine.identity['id'],dict(direct=False,raw_overlay=True,target_fallback=False,include_incomplete=True),'SYNTHETIC OPERATOR RESULTS','Synthetic reviewer')
    window.nav.setCurrentRow(7);a=window.analysis_workspace;a.refresh();a.saved.setCurrentIndex(a.saved.findData(analysis['id']));a.load();a.tabs.setCurrentIndex(1);app.processEvents();window.grab().save(str(ui/'results.png'))
    result=dict(tasks=['setup correction','schedule review','keypad entry','duplicate save','reading amendment','overdue capture','confirmed physical actions','report/export','backup during capture','restart with uncertainty','analysis review'],
        input='QTest native Qt events, KeypadModifier; not a physical keyboard',time='FakeClock; not field time',scale=window.devicePixelRatioF(),accessible_names=names,
        heartbeat_max_ms=max(intervals,default=0)*1000,window_sizes=measured_sizes,readings=count,captures=len(list(ui.glob('*.png'))),os_settings_changed=False)
    (folder/'result.json').write_text(json.dumps(result,indent=2));s.close();window.close()
