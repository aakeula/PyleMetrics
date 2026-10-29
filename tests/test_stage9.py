"""Synthetic hardening regressions: real SQLite/OS behavior vs explicit injection."""
from copy import deepcopy
import errno
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import zipfile
import pytest
from test_stage4 import capture,request
from pylemetrics.infrastructure.project_store import ProjectBackend,atomic_write,encode,MAX_ARCHIVE_BYTES
from pylemetrics.infrastructure.jobs import Jobs

def test_append_only_journal_cutoff_and_atomic_failure(capture):
    s,live,clock=capture
    first=live.capture(request(clock),'stage9-first');identity=live.engine.identity['id'];version=live.engine.identity['version']
    activity=s.latest_activity(identity,version)
    db=s.store.db
    db.execute("CREATE TEMP TRIGGER fail_event BEFORE INSERT ON execution_events BEGIN SELECT RAISE(ABORT,'Injected journal write failure'); END")
    with pytest.raises(sqlite3.IntegrityError,match='Injected'):live.capture(request(clock),'stage9-retry')
    assert live.engine.identity['version']==version and len(live.readings())==1
    assert s.record(identity)['version']==version
    db.execute('DROP TRIGGER fail_event');clock.advance(1)
    live.capture(request(clock),'stage9-retry')
    assert s.record(identity,version)['data']['events'][-1]['observation']==first
    frozen=s.store.activity(activity)['snapshot']['records']
    assert next(r for r in frozen if r['id']==identity)['version']==version
    assert max(len(r[0]) for r in db.execute('SELECT snapshot FROM activities'))<4000
    assert len(db.execute('SELECT data FROM revisions WHERE id=? ORDER BY version DESC LIMIT 1',(identity,)).fetchone()[0])<600
    with pytest.raises(sqlite3.IntegrityError,match='Immutable'),db:db.execute('DELETE FROM execution_events')

def test_injected_disk_full_does_not_advance_or_discard_draft(capture,monkeypatch):
    s,live,clock=capture;before=s.record(live.engine.identity['id']);write=s.store.append_execution
    def fail(*args,**kwargs):raise OSError(errno.ENOSPC,'Injected disk full')
    monkeypatch.setattr(s.store,'append_execution',fail)
    with pytest.raises(OSError,match='disk full'):live.capture(request(clock),'retry-disk-full')
    assert s.record(before['id'])==before and not live.readings()
    monkeypatch.setattr(s.store,'append_execution',write)
    live.capture(request(clock),'retry-disk-full');assert len(live.readings())==1

def test_abrupt_process_exit_before_and_after_commit(capture):
    s,live,clock=capture;path=Path(s.path);s.close()
    program="""
import os,sqlite3,sys,json
db=sqlite3.connect(sys.argv[1]);db.execute('PRAGMA synchronous=FULL')
row=db.execute("SELECT * FROM revisions WHERE kind='project' ORDER BY version DESC LIMIT 1").fetchone()
data=json.loads(row[3]);data['name']='SYNTHETIC process interruption'
db.execute('BEGIN IMMEDIATE');db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',(row[0],row[1]+1,row[2],json.dumps(data),*row[4:]))
if sys.argv[2]=='commit':db.commit()
os._exit(17)
"""
    for mode,version in [('rollback',1),('commit',2)]:
        result=subprocess.run([sys.executable,'-c',program,str(path/'project.sqlite'),mode],timeout=15)
        assert result.returncode==17
        s.open(path);assert s.records('project')[0]['version']==version
        assert s.store.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        s.close()

def test_unicode_long_path_and_actual_denied_replace(tmp_path):
    root=tmp_path/('Synthetic-Àrọ́wọ́jọ̀bọ̀-'+'x'*70)/('測試-'+'y'*70)/('z'*50)
    if os.name=='nt':root=Path('\\\\?\\'+str(root.resolve()))
    root.mkdir(parents=True)
    target=root/'preserve.txt';atomic_write(target,b'previous committed bytes')
    assert len(str(target))>260
    if os.name!='nt':pytest.skip('Windows share-lock qualification')
    import ctypes
    from ctypes import wintypes
    api=ctypes.WinDLL('kernel32',use_last_error=True)
    api.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    api.CreateFileW.restype=wintypes.HANDLE;api.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=api.CreateFileW(str(target),0x80000000,0,None,3,0,None)
    assert handle not in (None,ctypes.c_void_p(-1).value)
    try:
        with pytest.raises(PermissionError):atomic_write(target,b'new bytes')
    finally:api.CloseHandle(handle)
    assert target.read_bytes()==b'previous committed bytes' and not list(root.glob('*.tmp'))
    atomic_write(target,b'retry committed');assert target.read_bytes()==b'retry committed'

def test_worker_failure_and_corrupt_oversized_restores(capture,tmp_path,monkeypatch):
    s,live,clock=capture;jobs=Jobs()
    def failure():raise RuntimeError('Injected worker failure')
    key=jobs.submit(failure)
    live.capture(request(clock),'during-worker-failure')
    deadline=time.monotonic()+5
    while jobs.busy() and time.monotonic()<deadline:jobs.poll();time.sleep(.001)
    assert jobs.finished[key]['status']=='failed' and len(live.readings())==1;jobs.close()
    archive=tmp_path/'corrupt.zip';archive.write_bytes(b'not a zip')
    with pytest.raises(zipfile.BadZipFile):s.restore(archive,tmp_path/'Corrupt.pmetrics')
    # Forge oversized central-directory metadata: rejection occurs before extraction.
    with zipfile.ZipFile(archive,'w') as z:z.writestr('project.sqlite',b'0')
    import pylemetrics.infrastructure.project_store as storage
    monkeypatch.setattr(storage,'MAX_ARCHIVE_BYTES',1024**2)
    content=bytearray(archive.read_bytes());central=content.index(b'PK\x01\x02');content[central+24:central+28]=(1024**2+1).to_bytes(4,'little');archive.write_bytes(content)
    with pytest.raises(ValueError,match='expanded limit'):s.restore(archive,tmp_path/'Oversized.pmetrics')
    assert not (tmp_path/'Corrupt.pmetrics').exists() and not (tmp_path/'Oversized.pmetrics').exists()
    assert len(live.readings())==1

def test_readings_pagination_and_high_contrast(capture):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QPalette
    from pylemetrics.presentation.live_workspace import ReadingsWorkspace
    from pylemetrics.presentation.accessibility import contrast
    app=QApplication.instance() or QApplication([]);s,live,clock=capture
    for index in range(205):clock.advance(.1);live.capture(request(clock),f'paged-{index}')
    w=ReadingsWorkspace(live);w.refresh();assert w.table.rowCount()==200 and w.page.maximum()==2
    w.page.setValue(2);assert w.table.rowCount()==5 and w.rows[0]['id']=='paged-200'
    contrast(True);assert app.palette().color(QPalette.ColorRole.Text).name()=='#ffffff'
    contrast(False);w.close()

def test_import_preparation_worker_does_not_hold_capture_writer(capture,tmp_path,monkeypatch):
    from threading import Event
    from test_stage5 import generic,prepare
    from pylemetrics.application.imports import ImportService
    from pylemetrics.infrastructure.import_files import ImportFiles
    s,live,clock=capture;imp=ImportService(s,ImportFiles());s.imports=imp
    path=generic(tmp_path);token=imp.remember(prepare(imp,path),path)
    work,publish=imp.commit_tasks(token,s.records('test')[0]['id'],'Synthetic importer','Synthetic review','',True)
    entered=Event();release=Event();original=s.store.prepare_import
    def slow(*args):
        entered.set();assert release.wait(5);return original(*args)
    monkeypatch.setattr(s.store,'prepare_import',slow);jobs=Jobs()
    key=jobs.submit(work,publish)
    try:
        assert entered.wait(2)
        live.capture(request(clock),'during-import-prepare')
        assert len(live.readings())==1 and not s.records('historical_import')
    finally:release.set()
    deadline=time.monotonic()+5
    while jobs.busy() and time.monotonic()<deadline:jobs.poll();time.sleep(.001)
    assert jobs.finished[key]['status']=='saved' and len(s.records('historical_import'))==1
    assert token not in imp.previews;jobs.close()

def test_awake_real_clock_deadline_is_observed_within_one_second():
    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from pylemetrics.infrastructure.clock import SystemClock
    from pylemetrics.domain.timing import Scheduler
    app=QApplication.instance() or QApplication([]);clock=SystemClock();scheduler=Scheduler(clock.stamp(),(0,.15));observed=[]
    timer=QTimer();timer.setInterval(20)
    def refresh():
        row=scheduler.view(clock.stamp(),completed={0})['rows'][1]
        if row['status']=='overdue' and not observed:observed.append(-row['remaining_seconds'])
    timer.timeout.connect(refresh);timer.start();QTest.qWait(400);timer.stop()
    assert observed and 0<=observed[0]<=1

def test_lazy_workspaces_keep_active_timing_banner(capture):
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.shell import MainWindow
    s,live,clock=capture;app=QApplication.instance() or QApplication([])
    w=MainWindow(s);w.show_project();w.show();app.processEvents()
    assert w.live_workspace is None and w.report_workspace is None and w.protocol_workspace is None
    w.refresh_live();assert 'Stage' in w.active_banner.text()
    clock.advance(1);w.refresh_live();assert 'overdue' in w.active_banner.text()
    w.nav.setCurrentRow(5);assert w.live_workspace is not None and w.report_workspace is None
    w.nav.setCurrentRow(9);assert w.report_workspace is not None
    s.close();w.close()
