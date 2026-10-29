"""Measure a real full-workload backup/capture overlap and safe restore."""
from datetime import datetime
import json
from pathlib import Path
import sys
import statistics
import time
from uuid import uuid4
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.live import LiveService
from pylemetrics.domain.timing import FakeClock
from pylemetrics.infrastructure.jobs import Jobs
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from qualify_stage9 import timed

def run(folder):
    folder=Path(folder).resolve();assert (folder/'result.json').is_file(),'Finish primary qualification first'
    s=ProjectService(ProjectBackend(folder/'recent.json'),render_setup_pdf);s.open(folder/'Reference.pmetrics')
    assert s.records('project')[0]['data']['name']=='SYNTHETIC REFERENCE WORKLOAD'
    header=next(r for r in reversed(s.record_headers('execution')) if not r['data']['ended'])
    record=s.record(header['id']);stamp=record['data']['events'][-1]['stamp']
    clock=FakeClock(datetime.fromisoformat(stamp['utc']),stamp['session']);clock.monotonic=stamp['monotonic']
    live=LiveService(s,clock);s.live=live;live.discover();live.resume('Synthetic qualifier','SYNTHETIC recovery before backup qualification')
    s.jobs=Jobs();prefix=uuid4().hex;archive=folder/f'full-reference-{prefix}.zip'
    start=time.perf_counter();job=s.begin_backup(archive);samples=[]
    while s.jobs.busy():
        if len(samples)<30:
            clock.advance(.1)
            request=dict(raw=['.1234567890123456789']*4,stage=1,slot=None,acquired_at=clock.stamp().utc.isoformat(),actual_load='0',notes='SYNTHETIC capture during actual full backup')
            _,ms=timed(lambda:live.capture(request,f'{prefix}-{len(samples)}'));samples.append(ms)
        s.jobs.poll();time.sleep(.01)
    elapsed=(time.perf_counter()-start)*1000;result=s.jobs.finished[job];assert result['status']=='saved',result
    s.jobs.close();s.jobs=None
    source=s.record(header['id']);evidence=s.attachments();reports=[(r['id'],r['sha256']) for r in s.reports()];s.close()
    restored=folder/f'Restored-{prefix}.pmetrics';_,restore_ms=timed(lambda:s.restore(archive,restored));s.open(restored)
    recovered=s.record(header['id']);assert recovered['version']<=source['version']
    assert recovered['data']['events']==source['data']['events'][:len(recovered['data']['events'])]
    assert s.attachments()==evidence and [(r['id'],r['sha256']) for r in s.reports()]==reports
    output=dict(backup_ms=elapsed,backup_bytes=archive.stat().st_size,restore_ms=restore_ms,
        save_during_backup_ms=dict(median=statistics.median(samples),maximum=max(samples),samples=samples),
        restored_execution_version=recovered['version'],source_execution_version=source['version'],evidence_bytes=1024**3,
        restored_prefix_matches=True,evidence_metadata_and_report_hashes_match=True,archive=str(archive),restored=str(restored))
    (folder/'background-result.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));s.close()

if __name__=='__main__':run(sys.argv[1])
