"""Reproducible synthetic reference workload. Bulk seeding is NOT capture latency.

Run with the repository Python. Output stays ignored. Never use a field project.
"""
import argparse
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import sqlite3
import statistics
import time
from uuid import uuid4
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.synthetic import analysis_case
from pylemetrics.application.live import LiveService
from pylemetrics.domain.timing import FakeClock
from pylemetrics.infrastructure.project_store import ProjectBackend,encode,now,file_digest
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf

def timed(work):
    start=time.perf_counter();result=work();return result,(time.perf_counter()-start)*1000

def qualify(folder,tests=100,observations=10000,attachment_mib=1024,resume=False):
    folder=Path(folder).resolve()
    if not resume:folder.mkdir(parents=True,exist_ok=False)
    s=ProjectService(ProjectBackend(folder/'recent.json'),render_setup_pdf)
    if resume:
        s.open(folder/'Reference.pmetrics')
        candidates=[r for r in s.record_headers('execution') if r['data']['name'].startswith('Execution ')]
        prototype=s.record(candidates[0]['id'])
        assert s.records('project')[0]['data']['name']=='SYNTHETIC REFERENCE WORKLOAD'
    else:
        s.new(folder/'Reference.pmetrics',dict(name='SYNTHETIC REFERENCE WORKLOAD',timezone='Africa/Lagos'),'Synthetic qualifier')
        identity=analysis_case(s);prototype=s.record(identity)
    s.live=None
    base=deepcopy(prototype['data']);base.pop('_ended',None)
    anchor=deepcopy(next(e for e in base['events'] if e['kind']=='target_reached'))
    begin=deepcopy(base['events'][0]);observation=deepcopy(next(e for e in base['events'] if e['kind']=='observation'))
    db=s.store.db;start=time.perf_counter();active_id=None
    # Actual event/revision/activity rows, seeded in transactions of 1,000 rows.
    # Each generated reading has unique lineage, full four-channel source precision.
    for index in range(tests):
        stamp=now();zone='Africa/Lagos'
        name=f'SYNTHETIC WORKLOAD {index+1:03}'
        existing=next((r for r in s.record_headers('execution') if r['data']['name']==name),None)
        if existing:
            execution_id=existing['id'];active_id=execution_id
            if existing['data']['ended']:continue
            data=s.record(execution_id)['data'];count=sum(e['kind']=='observation' for e in data['events'])
        else:
            execution_id=str(uuid4());active_id=execution_id;count=0
            test=deepcopy(s.records('test')[0]['data']);test['name']=f'SYNTHETIC WORKLOAD T{index+1:03}'
            test_id=s.save('test',test,'Synthetic qualifier')
            data=deepcopy(base);data['name']=name;data['configuration']['capture']['test']=s.record(test_id['id'])
            data['events']=[deepcopy(begin),deepcopy(anchor)]
            for n,e in enumerate(data['events']):e['id']=f'{execution_id}-physical-{n}'
            with db:
                db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',(execution_id,1,'execution',encode(data),'Synthetic bulk seed','Synthetic fixture only',stamp,stamp,zone))
                s.store._activity('execution',execution_id,1,'Synthetic bulk seed','Seeded fixture, not measured capture',stamp,stamp,zone)
        for offset in range(count,observations,1000):
            with db:
                for n in range(offset,min(offset+1000,observations)):
                    e=deepcopy(observation);e['id']=f'{execution_id}-r{n+1}';e['stamp']=dict(anchor['stamp']);e['stamp']['monotonic']+=n*.01
                    e['stamp']['utc']=(datetime.fromisoformat(anchor['stamp']['utc'])+timedelta(seconds=n*.01)).isoformat()
                    r=e['observation'];r.update(id=e['id'],slot=None,consume_slot=False,due_utc=None,lateness_seconds=None,acquired_at=e['stamp']['utc'],entered_at=e['stamp']['utc'],notes='SYNTHETIC bulk-seeded workload; not a field reading')
                    version=n+2;count=n+3
                    descriptor=dict(name=data['name'],_execution_base_version=1,_event_count=count,_ended=False)
                    db.execute('INSERT INTO execution_events VALUES(?,?,?)',(execution_id,count,encode(e)))
                    db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',(execution_id,version,'execution',encode(descriptor),'Synthetic bulk seed','Synthetic fixture only',stamp,stamp,zone))
                    s.store._activity('execution',execution_id,version,'Synthetic bulk seed','Seeded fixture, not measured capture',stamp,stamp,zone)
            if offset==0 and index%10==0:print(f'Seeding test {index+1}/{tests}',flush=True)
        if index<tests-1:
            e=s.record(execution_id)['data']['events'][-1]
            e=deepcopy(e);e.update(kind='complete',observation=None,id=str(uuid4()),note='Synthetic workload ended')
            s.store.append_execution(data,e,'Synthetic qualifier',execution_id,observations+1,zone)
    seed_seconds=time.perf_counter()-start
    # 1 GiB of distinct content-addressed evidence, streamed and checksum-verified.
    start=time.perf_counter()
    for index in range((attachment_mib+255)//256):
        path=folder/f'synthetic-evidence-{index}.bin';mib=min(256,attachment_mib-index*256)
        with path.open('wb') as stream:
            for _ in range(mib):stream.write(bytes([index+1])*1024**2)
        checksum=file_digest(path);relative='objects/sha256/'+checksum;target=s.store.root/relative
        if target.exists():
            assert file_digest(target)==checksum;path.unlink()
        else:path.rename(target)
        if not db.execute('SELECT 1 FROM attachments WHERE sha256=?',(checksum,)).fetchone():
            with db:db.execute('INSERT INTO attachments VALUES(?,?,?,?,?,?)',(str(uuid4()),f'SYNTHETIC {mib} MiB {index}',checksum,relative,'Synthetic bulk seed',now()))
    evidence_seconds=time.perf_counter()-start
    _,headers_ms=timed(lambda:s.record_headers('execution'))
    record,load_ms=timed(lambda:s.record(active_id))
    e=record['data']['events'][-1]
    clock=FakeClock(datetime.fromisoformat(e['stamp']['utc']),e['stamp']['session']);clock.monotonic=e['stamp']['monotonic']
    live=LiveService(s,clock);s.live=live
    _,replay_ms=timed(lambda:live.discover())
    _,resume_ms=timed(lambda:live.resume('Synthetic qualifier','Synthetic recovery acknowledgement; no physical observations'))
    durations=[];measurement_id=uuid4().hex
    for n in range(20):
        clock.advance(.1)
        request=dict(raw=['.1234567890123456789']*4,stage=1,slot=None,acquired_at=clock.stamp().utc.isoformat(),actual_load='0',notes='SYNTHETIC timed durable capture')
        _,ms=timed(lambda:live.capture(request,f'{measurement_id}-measured-{n}'));durations.append(ms)
    _,page_ms=timed(lambda:live.readings(9800,200))
    _,view_ms=timed(lambda:[live.view() for _ in range(100)])
    # Representative 1,000-reading paired report from an explicit historical cutoff.
    cutoff=s.latest_activity(active_id,1001)
    _,report_ms=timed(lambda:s.generate_report(cutoff,False,'field'))
    # Actual consistent full-workload backup with individually committed capture
    # continuing on the owning thread. Worker timings are distinct from idle saves.
    from pylemetrics.infrastructure.jobs import Jobs
    s.jobs=Jobs();backup_start=time.perf_counter();job=s.begin_backup(folder/f'full-reference-{measurement_id}.zip');busy_saves=[]
    while s.jobs.busy():
        if len(busy_saves)<30:
            clock.advance(.1)
            request=dict(raw=['.1234567890123456789']*4,stage=1,slot=None,acquired_at=clock.stamp().utc.isoformat(),actual_load='0',notes='SYNTHETIC capture during actual backup')
            _,ms=timed(lambda:live.capture(request,f'{measurement_id}-backup-measured-{len(busy_saves)}'));busy_saves.append(ms)
        s.jobs.poll();time.sleep(.01)
    backup_ms=(time.perf_counter()-backup_start)*1000
    backup_result=s.jobs.finished[job];s.jobs.close();s.jobs=None
    if backup_result['status']!='saved':raise RuntimeError(backup_result)
    result=dict(reference_tests=tests,observations_per_test=observations,attachment_bytes=attachment_mib*1024**2,
        seed_seconds=seed_seconds,seed_resumed=resume,evidence_seconds=evidence_seconds,seed_method='bulk SQLite transactions, not per-reading capture; seed_seconds covers this invocation only',
        headers_ms=headers_ms,selected_record_load_ms=load_ms,discover_ms=replay_ms,resume_ms=resume_ms,
        save_ms=dict(median=statistics.median(durations),maximum=max(durations),samples=durations),
        page_200_ms=page_ms,display_view_mean_ms=view_ms/100,report_1000_readings_ms=report_ms,
        backup_ms=backup_ms,save_during_backup_ms=dict(median=statistics.median(busy_saves),maximum=max(busy_saves),samples=busy_saves),
        database_bytes=(s.store.root/'project.sqlite').stat().st_size,
        targets=dict(first_data_ms=2000,capture_ms=500,report_ms=30000),
        gates=dict(selected_record=load_ms<=2000,capture=max(durations)<=500,report=report_ms<=30000))
    (folder/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
    s.close()
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('folder');parser.add_argument('--tests',type=int,default=100);parser.add_argument('--observations',type=int,default=10000);parser.add_argument('--attachment-mib',type=int,default=1024)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args();result=qualify(args.folder,args.tests,args.observations,args.attachment_mib,args.resume)
    raise SystemExit(0 if all(result['gates'].values()) else 1)
