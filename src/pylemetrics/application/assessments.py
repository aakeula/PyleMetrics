"""Criteria, deterministic assessments and attributed review/issue workflows."""
from copy import deepcopy
from datetime import datetime,timezone
from pylemetrics.domain.criteria import validate,TYPES,FORMAT_VERSION,finite
from pylemetrics.domain.timing import Stamp,elapsed
from pylemetrics.application.protocols import Execution
from pylemetrics.engineering.assessment import assessment


class AssessmentService:
    def __init__(self,projects):self.projects=projects

    def analyses(self):return self.projects.records('analysis')
    def criteria(self):return self.projects.records('criteria')
    def records(self):return self.projects.records('assessment')
    def reviews(self):return self.projects.records('assessment_review')

    def types(self):return [dict(key=k,label=v[0],units=v[1],role=v[2]) for k,v in TYPES.items()]

    def selections(self,identity):
        data=self.get('analysis',identity)['data']
        return dict(groups=deepcopy(data['groups']),rows=[dict(id=r['id'],group=r['group'],mean_mm=r.get('mean_mm'),acquired_at=r.get('acquired_at')) for r in data['rows']])

    def get(self,kind,identity):
        record=next((r for r in self.projects.records(kind) if r['id']==identity),None)
        if record is None:raise ValueError('Select a saved '+kind.replace('_',' ')+' record')
        return record

    def context(self,analysis):
        data=analysis['data'];source=data['source'];captured=source['data']
        activity=self.projects.require().activity(self.projects.latest_activity(analysis['id'],analysis['version']),scoped=True)
        records=activity['snapshot']['records']
        test_id=(captured['configuration']['test_id'] if source['kind']=='execution' else captured['test_id'])
        test=next((r for r in records if r['kind']=='test' and r['id']==test_id),None)
        test=captured.get('configuration',{}).get('capture',{}).get('test') or test
        pile=next((r for r in records if test and r['id']==test['data']['pile_id']),None)
        deviations=[];adherence='unverified';state='incomplete';uncertain=False
        if source['kind']=='execution':
            config=captured['configuration'];engine=Execution(None,lambda event:None,config,captured['protocol_id'],captured['protocol_version'],captured['events'])
            state={'complete':'completed','aborted':'aborted','interrupted':'interrupted'}.get(engine.state.state,'incomplete')
            peaks={}
            def stamp(event):
                s=event.get('physical_stamp') or event['stamp'];return Stamp(datetime.fromisoformat(s['utc']),s['monotonic'],s['session'])
            for e in captured['events']:
                if e['kind']=='peak_observation_complete':peaks[e['cycle']]=e
                if e['kind'] in ('interrupt','reconcile'):uncertain=True
                if e['kind']=='unloading_begun':
                    peak=peaks.pop(e['cycle'],None)
                    if peak:
                        seconds,warning=elapsed(stamp(peak),stamp(e));limit=config['max_turnaround_seconds']
                        if warning or seconds is None:uncertain=True;deviations.append('Same-cycle turnaround is unverified: '+str(warning))
                        elif seconds>limit:deviations.append(f"Turnaround {seconds:g} s exceeded configured {limit:g} s in cycle {e['cycle']} (events {peak['id']} -> {e['id']}). Procedural deviation, not geotechnical failure.")
                    else:uncertain=True
            if peaks:uncertain=True
            for t in data['timing']:
                if t['status']!='recorded':deviations.append(f"Stage {t['group']} slot {t['slot']}: {t['status']}; due {t['due_utc']}.")
                for identity,late in zip(t['reading_ids'],t['lateness_seconds']):
                    if late is not None and late!=0:deviations.append(f"Reading {identity}: acquisition {abs(late):g} s {'after' if late>0 else 'before'} anchored deadline; no assumed grace window.")
            adherence='deviations_recorded' if deviations else 'meets_reviewed_plan' if config['status']=='reviewed_plan' and state=='completed' and all(g['complete'] for g in data['groups']) and not uncertain else 'unverified'
        if uncertain:deviations.append('Clock/restart or missing physical-event evidence leaves procedural timing partly unverified.')
        return dict(analysis_id=analysis['id'],analysis_version=analysis['version'],test_id=test_id,
            swl_kn=test['data'].get('swl_kn') if test else None,diameter_mm=pile['data'].get('diameter_mm') if pile else None,
            test_snapshot=deepcopy(test),pile_snapshot=deepcopy(pile),execution=state,adherence=adherence,deviations=deviations,
            adherence_scope='Recorded schedule, physical stage closure and same-cycle turnaround checks only; adopted-standard conformity is not certified.',
            stale=self.projects.analysis.freshness(data)['stale'])

    def save_criterion(self,analysis_id,data,author,reason='',entity_id=None,expected_version=0):
        analysis=self.get('analysis',analysis_id);data=deepcopy(data);context=self.context(analysis)
        for key in ('minimum_points','cycle'):
            value=data.get(key)
            if isinstance(value,str):
                try:data[key]=int(value) if value.strip() else None
                except ValueError:raise ValueError(key.replace('_',' ')+' must be a whole number') from None
        if data.get('cycle') is not None and (isinstance(data['cycle'],bool) or data['cycle']<1):raise ValueError('Cycle must be positive, or blank for all eligible cycles')
        data.update(format_version=FORMAT_VERSION,test_id=context['test_id'],analysis_id=analysis_id,analysis_version=analysis['version'])
        if data.get('type') in TYPES:data['units']=TYPES[data['type']][1]
        if data.get('type')=='rapid_movement':data['operator']='>='
        validate(data)
        return self.persist('criteria',data,author,reason,entity_id,expected_version)

    def persist(self,kind,data,author,reason='',identity=None,version=0):
        if not author.strip() or not data.get('name','').strip():raise ValueError('Name and author/reviewer are required')
        if identity and not reason.strip():raise ValueError('A correction/revision reason is required')
        if any(r['id']!=identity and r['data']['name'].strip().casefold()==data['name'].strip().casefold() for r in self.projects.records(kind)):
            raise ValueError('Name already exists; select its saved revision or enter a distinct name')
        if identity:
            current=self.get(kind,identity)
            if current['version']!=version:raise ValueError('Saved revision changed; reopen before editing')
        now=datetime.now(timezone.utc).isoformat();zone=self.projects.records('project')[0]['data']['timezone']
        return self.projects.require().save(kind,data,author.strip(),identity,version,reason,now,now,zone)

    def preview(self,analysis_id,criterion_ids):
        analysis=self.get('analysis',analysis_id);context=self.context(analysis)
        if len(criterion_ids)!=len(set(criterion_ids)):raise ValueError('Duplicate criterion selection')
        criteria=[self.get('criteria',identity) for identity in criterion_ids]
        if any(c['data']['test_id']!=context['test_id'] for c in criteria):raise ValueError('Selected criterion belongs to another test')
        result=assessment(analysis['data'],criteria,context)
        dependencies=dict(analysis['data']['dependencies']);dependencies[analysis['id']]=analysis['version']
        dependencies.update({c['id']:c['version'] for c in criteria})
        result.update(analysis=deepcopy(analysis),criteria=deepcopy(criteria),context=context,dependencies=dependencies,
            analyst_text='',qualitative_interpretation='',reference_classification=dict(source='',classification='',note=''),
            independent_validation_reference='')
        return result

    def save(self,analysis_id,criterion_ids,name,author,reason='',identity=None,version=0,annotations=None):
        if identity and self.review_status(identity,version)!='draft':raise ValueError('Checked/issued assessments are frozen; create a new named assessment to supersede them')
        data=self.preview(analysis_id,criterion_ids);data['name']=name.strip()
        self.annotate(data,annotations or {})
        return self.persist('assessment',data,author,reason,identity,version)

    def annotate(self,data,annotations):
        for field in ('analyst_text','qualitative_interpretation','independent_validation_reference'):
            data[field]=str(annotations.get(field,''))
        reference=annotations.get('reference_classification',{})
        if reference.get('classification') and not reference.get('source','').strip():raise ValueError('A reference classification requires its separate source citation')
        data['reference_classification']={k:str(reference.get(k,'')) for k in ('source','classification','note')}

    def edit(self,identity,version,annotations,author,reason):
        record=self.get('assessment',identity)
        if self.review_status(identity,version)!='draft':raise ValueError('Checked/issued assessment text is frozen; create a new named assessment')
        data=deepcopy(record['data']);self.annotate(data,annotations)
        return self.persist('assessment',data,author,reason,identity,version)

    def history(self,identity,version=None):
        rows=[r for r in self.reviews() if r['data']['assessment_id']==identity and (version is None or r['data']['assessment_version']==version)]
        ordered=[]
        allowed={'draft':('checked',),'checked':('issued','superseded'),'issued':('superseded',),'superseded':()}
        for revision in sorted({r['data']['assessment_version'] for r in rows}):
            pending=[r for r in rows if r['data']['assessment_version']==revision];parent=None;state='draft'
            while pending:
                children=[r for r in pending if r['data']['previous_review_id']==parent]
                if len(children)!=1:raise ValueError('Review history has a missing link or ambiguous branch; issue is unavailable')
                record=children[0]
                if record['data']['previous_status']!=state or record['data']['status'] not in allowed[state]:raise ValueError('Review history contains an invalid state transition')
                ordered.append(record);pending.remove(record);parent=record['id'];state=record['data']['status']
        return ordered

    def review_status(self,identity,version):
        rows=self.history(identity,version)
        return rows[-1]['data']['status'] if rows else 'draft'

    def freshness(self,data):return self.projects.analysis.freshness(data)

    def review(self,identity,version,status,author,role,note,acknowledged=False):
        record=self.get('assessment',identity)
        if record['version']!=version:raise ValueError('Assessment revision changed; reopen before review')
        previous=self.review_status(identity,version)
        if status not in {'draft':('checked',),'checked':('issued','superseded'),'issued':('superseded',),'superseded':()}[previous]:
            raise ValueError('Invalid review transition: '+previous+' -> '+status)
        if not acknowledged or not role.strip() or not note.strip():raise ValueError('Role, review/issue note and separate-outcomes acknowledgement are required')
        if status in ('checked','issued') and self.freshness(record['data'])['stale']:raise ValueError('Source/criteria/analysis changed; stale assessment cannot be checked or issued')
        prior=self.history(identity,version)
        from uuid import uuid4
        data=dict(name='Review '+str(uuid4()),assessment_id=identity,assessment_version=version,assessment=deepcopy(record),status=status,
                  previous_status=previous,previous_review_id=prior[-1]['id'] if prior else None,role=role.strip(),note=note.strip(),
                  acknowledgement=True,local_attribution='Local attribution only; not an authenticated professional signature',
                  dependencies=deepcopy(record['data']['dependencies']))
        return self.persist('assessment_review',data,author,note)

    def report(self,identity,kind='assessment'):
        record=self.get(kind,identity)
        return self.projects.begin_report(self.projects.latest_activity(record['id'],record['version']),kind=='assessment_review' and record['data']['status']=='issued')
