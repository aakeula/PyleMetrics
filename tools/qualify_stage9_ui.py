"""Native first-visible data and timer responsiveness on the seeded workload."""
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.live import LiveService
from pylemetrics.application.imports import ImportService
from pylemetrics.application.analysis import AnalysisService
from pylemetrics.application.assessments import AssessmentService
from pylemetrics.domain.timing import FakeClock
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.infrastructure.jobs import Jobs
from pylemetrics.infrastructure.import_files import ImportFiles
from pylemetrics.infrastructure.analysis_exports import export_analysis
from pylemetrics.presentation.shell import MainWindow
from pylemetrics.presentation.accessibility import contrast

def run(folder):
    folder=Path(folder).resolve();app=QApplication([]);app.setStyle('Fusion');contrast(False)
    s=ProjectService(ProjectBackend(folder/'recent.json'),render_setup_pdf);start=time.perf_counter();s.open(folder/'Reference.pmetrics');open_ms=(time.perf_counter()-start)*1000
    assert s.records('project')[0]['data']['name']=='SYNTHETIC REFERENCE WORKLOAD'
    mark=time.perf_counter();header=next(r for r in reversed(s.record_headers('execution')) if not r['data']['ended']);headers_ms=(time.perf_counter()-mark)*1000
    mark=time.perf_counter();record=s.record(header['id']);selected_load_ms=(time.perf_counter()-mark)*1000;stamp=record['data']['events'][-1]['stamp']
    clock=FakeClock(datetime.fromisoformat(stamp['utc']),stamp['session']);clock.monotonic=stamp['monotonic'];s.clock=clock
    s.live=LiveService(s,clock);s.jobs=Jobs();s.imports=ImportService(s,ImportFiles());s.analysis=AnalysisService(s,export_analysis);s.assessments=AssessmentService(s)
    window=MainWindow(s);window.resize(1280,720);window.show();start=time.perf_counter()
    spans={};mark=time.perf_counter();s.live.discover();spans['discover_ms']=(time.perf_counter()-mark)*1000
    mark=time.perf_counter();s.live.resume('Synthetic qualifier','SYNTHETIC reference UI recovery acknowledgement');spans['resume_ms']=(time.perf_counter()-mark)*1000
    mark=time.perf_counter()
    if len(sys.argv)>2:
        import cProfile,pstats
        profile=cProfile.Profile();profile.enable();window.show_project();profile.disable()
        with (folder/'ui-profile.txt').open('w') as output:pstats.Stats(profile,stream=output).sort_stats('cumulative').print_stats(35)
    else:window.show_project()
    spans['workspace_construction_ms']=(time.perf_counter()-mark)*1000
    mark=time.perf_counter();window.nav.setCurrentRow(6);app.processEvents();spans['show_readings_ms']=(time.perf_counter()-mark)*1000
    visible_ms=(time.perf_counter()-start)*1000
    assert window.readings_workspace.table.rowCount()==200
    window.grab().save(str(folder/'native-readings.png'))
    gaps=[];previous=[time.perf_counter()];timer=QTimer();timer.setInterval(20)
    def beat():
        current=time.perf_counter();gaps.append(current-previous[0]);previous[0]=current
    timer.timeout.connect(beat);timer.start();start=time.perf_counter()
    key=s.begin_report(s.latest_activity(header['id'],1001),False,'field')
    enqueue_ms=(time.perf_counter()-start)*1000
    future,publish=s.jobs.pending[key];publication=[]
    def measured_publish(data):
        mark=time.perf_counter();value=publish(data);publication.append((time.perf_counter()-mark)*1000);return value
    s.jobs.pending[key]=(future,measured_publish)
    deadline=time.monotonic()+120
    while s.jobs.busy() and time.monotonic()<deadline:app.processEvents();s.jobs.poll();QTest.qWait(5)
    assert s.jobs.finished[key]['status']=='saved',s.jobs.finished.get(key)
    report_ms=(time.perf_counter()-start)*1000;timer.stop()
    result=dict(project_open_verify_1gib_ms=open_ms,headers_ms=headers_ms,selected_load_ms=selected_load_ms,first_visible_200_with_discovery_resume_and_window_ms=visible_ms,spans=spans,
        report_1000_with_ui_ms=report_ms,report_enqueue_ms=enqueue_ms,report_publish_ms=publication,ui_timer_max_gap_ms=max(gaps)*1000,ratio=window.devicePixelRatioF(),
        gates=dict(first_visible=visible_ms<=2000,report=report_ms<=30000,awake_ui_gap=max(gaps)<=1))
    (folder/'ui-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));s.close();s.jobs.close();window.close();return result

if __name__=='__main__':raise SystemExit(0 if all(run(sys.argv[1])['gates'].values()) else 1)
