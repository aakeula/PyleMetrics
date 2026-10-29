"""Immutable analytical use cases. Storage and export adapters are injected."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pylemetrics.engineering.curves import build, BRANCHES, number, geometry, level_key


def normalize(source, annotations=None):
    data=source['data']; rows=[];groups=[];timing=[]
    if source['kind']=='execution':
        events=data['events']; configuration=data['configuration']
        observations=[e['observation'] for e in events if e.get('observation')]
        observation_order={r['id']:index for index,r in enumerate(observations)}
        superseded={r.get('supersedes') for r in observations}
        targets={e['stage']:e for e in events if e['kind']=='target_reached'}
        completed={e['stage'] for e in events if e['kind'] in ('peak_observation_complete','load_change_begun','unloading_begun','inter_cycle_rest','complete')}
        if targets:completed.update(i for i in targets if i<max(targets))
        for i,s in enumerate(configuration['stages'],1):
            anchor=targets.get(i);stamp=(anchor.get('physical_stamp') or anchor['stamp']) if anchor else None
            members=[r for r in observations if r['stage']==i]
            effective=[r for r in members if r['id'] not in superseded]
            complete=bool(anchor) and i in completed and all(any(r.get('slot')==slot and r.get('mean_mm') is not None for r in effective) for slot in range(len(anchor.get('resolved_offsets') or [])))
            group=dict(id=str(i),cycle=s['cycle'],branch=s['branch'],target_kn=level_key(s['target_kn']),complete=complete,physically_closed=i in completed,
                       anchor_utc=stamp['utc'] if stamp else None,order_hint=min((observation_order[r['id']] for r in members),default=len(observations)+i))
            groups.append(group)
            if anchor:
                for slot,seconds in enumerate(anchor.get('resolved_offsets') or []):
                    captured=[r for r in members if r.get('slot')==slot and r['id'] not in superseded]
                    missed=any(e['kind']=='missed_reading' and e['stage']==i and e.get('slot')==slot for e in events)
                    timing.append(dict(group=str(i),slot=slot,due_utc=(datetime.fromisoformat(stamp['utc'])+timedelta(seconds=seconds)).isoformat(),
                        status='recorded after marked missed' if captured and missed else 'recorded' if captured else 'marked missed' if missed else 'unrecorded at snapshot cutoff',
                        reading_ids=[r['id'] for r in captured],acquired_at=[r['acquired_at'] for r in captured],lateness_seconds=[r.get('lateness_seconds') for r in captured]))
        for index,r in enumerate(observations):
            s=configuration['stages'][r['stage']-1]
            rows.append(dict(r,id=r['id'],group=str(r['stage']),cycle=s['cycle'],branch=s['branch'],target_kn=str(s['target_kn']),
                order=index,source_excluded=False,superseded=r['id'] in superseded,source_record=deepcopy(r),
                source_ref=f"execution {source['id']} v{source['version']} / reading {r['id']}"))
    elif source['kind']=='historical_import':
        if not annotations or not annotations.get('reason','').strip():
            raise ValueError('Historical rows require reviewed group/cycle/branch/target assignments and a review reason')
        assignments=annotations.get('rows',{})
        for index,r in enumerate(data['rows']):
            a=assignments.get(r['key'])
            if not a:raise ValueError('Assign every historical row to a reviewed group, including rejected/excluded rows')
            if a['branch'] not in BRANCHES or int(a['cycle'])<1 or number(a['target_kn']) is None or number(a['target_kn'])<0 or not a['group'].strip():
                raise ValueError('Group, positive cycle, branch and nonnegative target kN are required')
            g=next((g for g in groups if g['id']==a['group']),None)
            group=dict(id=a['group'],cycle=int(a['cycle']),branch=a['branch'],target_kn=level_key(a['target_kn']),complete=bool(a.get('complete')),anchor_utc=None,order_hint=index)
            if g and any(g[k]!=group[k] for k in ('cycle','branch','target_kn','complete')):
                raise ValueError('All rows of a reviewed group must share cycle, branch, target and completeness')
            if g and groups[-1]['id']!=g['id']:raise ValueError('Historical stage groups must be contiguous; repeated loads require distinct groups')
            if not g:groups.append(group)
            rows.append(dict(id=r['key'],group=a['group'],cycle=int(a['cycle']),branch=a['branch'],target_kn=group['target_kn'],order=index,
                acquired_at=r.get('acquired_at'),entered_at=data.get('entered_at'),actual_load_kn=r.get('actual_load_kn'),
                load_source='imported actual load / source evidence',mean_mm=r.get('mean_mm'),movements_mm=r.get('movements_mm',[]),
                raw=[r.get('values',{}).get(f'g{i+1}') for i in range(data['options']['gauge_count'])],
                source_excluded=r['status']!='accepted',superseded=False,warnings=r.get('warnings',[])+r.get('errors',[]),
                source_record=deepcopy(r),source_ref=f"import {source['id']} v{source['version']} / {r['key']} / SHA256 {data['source']['sha256']}",
                due_utc=None,lateness_seconds=None))
    else:raise ValueError('Select a persisted execution or historical import')
    return rows,groups,timing


class AnalysisService:
    def __init__(self,projects,exporter):
        self.projects=projects;self.exporter=exporter

    def sources(self):
        return [r for r in self.projects.record_headers() if r['kind'] in ('execution','historical_import')]

    def records(self):return self.projects.records('analysis')

    def source(self,identity):
        record=self.projects.record(identity)
        if record['kind'] not in ('execution','historical_import'):raise ValueError('Select an execution or historical import')
        return record

    def assignments(self,identity):
        """Unconfirmed one-row groups; no inferred physical cycles or dates."""
        source=self.source(identity)
        if source['kind']!='historical_import':return []
        return [dict(id=r['key'],group=f'row-{i+1}',cycle=1,branch='loading',target_kn=r.get('actual_load_kn') or '',complete=False)
                for i,r in enumerate(source['data']['rows'])]

    def dependencies(self,source):
        # Conservative setup cutoff: any setup amendment invalidates review freshness.
        deps={r['id']:r['version'] for r in self.projects.record_headers() if r['kind'] in ('project','pile','test','protocol','gauges','calibration','equipment')}
        deps[source['id']]=source['version']
        return deps

    def preview(self,source_id,request):
        source=self.source(source_id)
        rows,groups,timing=normalize(source,request.get('historical_groups'))
        result=build(rows,groups,request)
        result.update(source=deepcopy(source),request=deepcopy(request),dependencies=self.dependencies(source),timing=timing)
        if source['kind']=='historical_import':
            result['warnings'].append('Historical group assignments are reviewed analytical annotations; no physical stage events inferred')
        if any(e['kind'] in ('interrupt','reconcile') for e in source['data'].get('events',[])):
            result['warnings'].append('Source contains clock/sleep/restart uncertainty; time charts show UTC estimates, not verified physical elapsed time')
        return result

    def save(self,source_id,request,name,author,reason='',entity_id=None,expected_version=0):
        if not name.strip() or not author.strip():raise ValueError('Analysis name and reviewer are required')
        if entity_id and not reason.strip():raise ValueError('A new analysis revision requires a review reason')
        if any(r['id']!=entity_id and r['data']['name'].casefold()==name.strip().casefold() for r in self.records()):
            raise ValueError('Analysis name already exists; select its revision or choose a distinct name')
        result=self.preview(source_id,request)
        now=datetime.now(timezone.utc).isoformat()
        result.update(name=name.strip(),reviewer=author.strip(),review_reason=reason,created_at=now)
        project=self.projects.records('project')[0]
        return self.projects.require().save('analysis',result,author.strip(),entity_id,expected_version,reason,now,now,project['data']['timezone'])

    def freshness(self,data):
        current={r['id']:r['version'] for r in self.projects.record_headers()}
        changed=[f'{identity}: saved v{version}, current v{current.get(identity,"missing")}' for identity,version in data['dependencies'].items() if current.get(identity)!=version]
        return dict(stale=bool(changed),changes=changed,policy='Any source or saved setup amendment requires a new reviewed analysis revision')

    def chart(self,data,key):
        view=next(v for v in data['views'] if v['key']==key)
        return dict(view=view,geometry=geometry(view))

    def export(self,report_id,destination,format,key='full'):
        report=next(r for r in self.projects.reports() if r['id']==report_id)
        snapshot=json.loads(report['snapshot'])
        if snapshot.get('report_type')!='analysis':raise ValueError('Select a registered analysis PDF snapshot first')
        data=self.exporter(snapshot,format,key)
        self.projects.require().export_bytes(data,destination)

    def report_options(self):
        return [r for r in self.projects.report_headers() if r['report_type']=='analysis']
