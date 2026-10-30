"""Short awake SystemClock observation with real Qt refresh and sound dispatch."""
import json
from pathlib import Path
import time
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from pylemetrics.application.protocols import profile
from pylemetrics.application.synthetic import populate

def alarm_smoke(app, window, service, folder):
    folder = Path(folder)
    if folder.exists(): raise ValueError('Choose a NEW alarm diagnostic directory')
    folder.mkdir(parents=True)
    author='SYNTHETIC awake clock observer'
    service.new(folder/'Synthetic.pmetrics',dict(name='SYNTHETIC REAL CLOCK',timezone='Africa/Lagos'),author)
    populate(service)
    plan=profile('Custom',200)
    plan['stages'][0].update(hold_minutes=.05,pattern='checkpoints',intervals_minutes=[.05])
    plan.update(test_id=service.records('test')[0]['id'],maximum_hold_confirmed=True,
                confirmed_maximum_minutes=.05,confirmed_peak_holds=[],confirmation_note='SYNTHETIC three-second awake diagnostic')
    protocol=service.save('protocol',plan,author)
    live=service.live
    live.start(protocol['id'],service.records('gauges')[0]['id'],None,author)
    live.action('target_reached','SYNTHETIC zero target')
    live.capture(dict(raw=['0']*4,actual_load='0',load_unit='kN',acquired_at=service.clock.stamp().utc.isoformat(),stage=1,slot=0,notes='SYNTHETIC initial observation'),'awake-initial')
    window.show_project();window.nav.setCurrentRow(5)
    workspace=window.live_workspace
    workspace.prealert.setValue(1);workspace.sound.setChecked(True)
    calls=[];original=QApplication.beep
    def beep():
        calls.append(service.clock.stamp().monotonic)
        original()
    QApplication.beep=staticmethod(beep)
    anchor=live.engine.state.anchor
    overdue=None;start=time.monotonic()
    try:
        window.resize(1280,720);window.show();app.processEvents()
        while time.monotonic()-start<5:
            QTest.qWait(20)
            view=live.view()
            if view['next_due'] and view['next_due']['status']=='overdue' and overdue is None:
                overdue=-view['next_due']['remaining_seconds']
        assert window.grab().save(str(folder/'awake-overdue.png'))
    finally: QApplication.beep=original
    assert overdue is not None and overdue<1
    assert len(calls)==2, calls
    result=dict(clock='SystemClock (real awake time)',duration_seconds=time.monotonic()-start,
                overdue_detection_lateness_seconds=overdue,qt_beep_dispatch_seconds_from_anchor=[t-anchor.monotonic for t in calls],
                physical_sound_audibility='unperformed',multi_hour_attendance='unperformed',sleep_resume='unperformed')
    live.action('complete','SYNTHETIC diagnostic ended');service.close();window.close()
    (folder/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
