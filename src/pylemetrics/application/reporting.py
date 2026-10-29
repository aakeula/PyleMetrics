"""Resolve report content from the selected immutable activity, never current records."""
from copy import deepcopy
from datetime import datetime
from zoneinfo import ZoneInfo
from pylemetrics.application.analysis import normalize

METHOD = 'reporting-1'


def freeze_content(snapshot, template):
    if template not in ('field', 'complete'):
        raise ValueError('Select field or complete template')
    records = snapshot.get('setup_records',snapshot['activity']['snapshot']['records'])
    assessment = snapshot.get('assessment')
    analysis = assessment['data']['analysis'] if assessment else snapshot.get('analysis')
    source = analysis['data']['source'] if analysis else snapshot.get('execution') or snapshot.get('batch')
    if source is None:
        raise ValueError('Field/complete templates require a captured test, historical import, analysis or assessment activity')
    data = source['data']
    if analysis:
        rows = deepcopy(analysis['data']['rows']); groups = analysis['data']['groups']; timing = analysis['data']['timing']
    elif source['kind'] == 'execution':
        rows, groups, timing = normalize(source)
    else:
        rows = [dict(r, id=r['key'], raw=[r.get('values', {}).get(f'g{i+1}') for i in range(data['options']['gauge_count'])],
                     source_record=deepcopy(r), source_ref=f"{r['key']} / SHA256 {data['source']['sha256']}",
                     group='unassigned', cycle=None, branch='unassigned', entered_at=data.get('entered_at'),
                     source_excluded=r['status'] != 'accepted') for r in data['rows']]
        groups = []; timing = []
    capture = data.get('configuration', {}).get('capture', {})
    if source['kind']=='historical_import':
        options=data['options'];count=options['gauge_count']
        capture=dict(method_version='historical-import-1',calibration=deepcopy(options.get('calibration')),gauges=dict(data=dict(convention=options.get('convention','unconfirmed'),positive_direction=options.get('positive_direction','unconfirmed'),channels=[dict(baseline_mm=v) for v in options.get('baselines_mm',[None]*count)])))
        for row in rows:
            original=row.get('source_record',row);values=original.get('values',{})
            row.update(gauge_unit=values.get('gauge_unit') or options.get('gauge_unit','unconfirmed'),
                       pressure_raw=values.get('pressure'),pressure_unit=values.get('pressure_unit') or options.get('pressure_unit','unconfirmed'),
                       change_mm=original.get('adjacent_change_mm'),change_definition=original.get('differential_definition','Not evaluated'),
                       policy=options.get('reduced_policy',''))
    test = capture.get('test')
    test_id = data.get('test_id') or data.get('configuration',{}).get('test_id') or (test or {}).get('id')
    if not test:
        test = next((r for r in records if r['kind'] == 'test' and r['id'] == test_id), None)
    pile = next((r for r in records if r['kind'] == 'pile' and test and r['id'] == test['data']['pile_id']), None)
    project = next(r for r in records if r['kind'] == 'project')
    warnings = list(analysis['data']['warnings']) if analysis else ['No saved analysis selected: reviewed curve endpoints and direct composite unavailable.']
    events = data.get('events', [])
    partial = source['kind'] == 'execution' and not any(e['kind'] in ('complete', 'abort') for e in events)
    if partial: warnings.append('PARTIAL ACTIVE-TEST SNAPSHOT. Capture continues; later observations are outside this cutoff.')
    if source['kind'] == 'historical_import': warnings.append('Historical import: physical events are not inferred. Unknown dates remain uncertain.')
    if any(e['kind'] in ('interrupt','reconcile') for e in events):warnings.append('Clock/sleep/restart uncertainty: exported UTC-derived elapsed/interval values are estimates, not verified physical elapsed time.')
    if snapshot.get('freshness', {}).get('stale'): warnings += ['STALE dependencies: ' + '; '.join(snapshot['freshness']['changes'])]
    endpoint_ids = {r['id'] for r in analysis['data']['selected'] if r['view'] == 'full'} if analysis else set()
    for row in rows:
        row['endpoint'] = row['id'] in endpoint_ids
        row['flags'] = '; '.join(str(v) for v in row.get('warnings', [])+row.get('errors',[]))
        for flag in ('superseded', 'source_excluded', 'analytical_exclusion'):
            if row.get(flag): row['flags'] += f'; {flag}: {row[flag]}'
    known_times=[datetime.fromisoformat(r['acquired_at']) for r in rows if r.get('acquired_at')]
    start=min(known_times) if known_times and len(known_times)==len(rows) else None
    if source['kind']=='execution' and events:
        start=datetime.fromisoformat(events[0]['stamp']['utc'])
    previous=None
    anchors={str(g['id']):g.get('anchor_utc') for g in groups}
    for row in rows:
        stamp=datetime.fromisoformat(row['acquired_at']) if row.get('acquired_at') else None
        row['local_acquired']=stamp.astimezone(ZoneInfo(project['data']['timezone'])).isoformat() if stamp else None
        row['elapsed_seconds']=(stamp-start).total_seconds() if stamp and start else None
        row['interval_seconds']=(stamp-previous).total_seconds() if stamp and previous else None
        anchor=anchors.get(str(row.get('group')))
        row['stage_elapsed_seconds']=(stamp-datetime.fromisoformat(anchor)).total_seconds() if stamp and anchor else None
        previous=stamp
    known = [r['acquired_at'] for r in rows if r.get('acquired_at')]
    cutoff = max(known, key=datetime.fromisoformat) if known else None
    from pylemetrics.domain.protocol import resolve
    configuration=data.get('configuration', {})
    schedule=resolve(configuration) if configuration.get('stages') else []
    relevant={r['id'] for r in (project,test,pile,source,analysis,assessment,capture.get('gauges'),capture.get('calibration')) if r and r.get('id')}
    if data.get('protocol_id'):relevant.add(data['protocol_id'])
    calibration=capture.get('calibration')
    if calibration:relevant.add(calibration['data']['equipment_id'])
    scoped_records=[r for r in records if r['id'] in relevant]
    return dict(method_version=METHOD, template=template, project=project, test=test, pile=pile,
                source=deepcopy(source), analysis=deepcopy(analysis), assessment=deepcopy(assessment),
                rows=rows, groups=deepcopy(groups), timing=deepcopy(timing), capture=deepcopy(capture),
                configuration=deepcopy(configuration), schedule=schedule, warnings=warnings, partial=partial,
                acquisition_cutoff=cutoff, unknown_acquisition_count=sum(not r.get('acquired_at') for r in rows),
                review_status=(snapshot.get('review') or {}).get('data', {}).get('status', 'draft / not reviewed'),
                review=deepcopy(snapshot.get('review')),
                records=deepcopy(scoped_records), attachments=deepcopy(snapshot['activity']['snapshot']['attachments']),
                issue_history=deepcopy(snapshot.get('issue_history', [])))
