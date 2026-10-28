"""Pure representative selection and traceable, unsmoothed chart datasets."""
from copy import deepcopy
from datetime import datetime
from decimal import Decimal

METHOD = 'curves-1'
POLICY = 'Latest loading/reloading endpoint at each increasing target level; initial zero only'
BRANCHES = ('initial', 'loading', 'reloading', 'peak', 'unloading', 'zero_recovery', 'baseline')


def number(value):
    if value is None or value == '':
        return None
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError('Chart values must be finite')
    return result


def level_key(value):
    """Canonical target key without Decimal.normalize's context rounding."""
    value=number(value)
    if value==0:return '0'
    result=format(value,'f')
    return result.rstrip('0').rstrip('.') if '.' in result else result


def chronological(rows):
    """UTC acquisition order when complete, otherwise explicit source order."""
    known = all(r.get('acquired_at') for r in rows)
    return sorted(rows, key=lambda r: (datetime.fromisoformat(r['acquired_at']), r['order'])
                  if known else (r['order'],)), known


def build(rows, groups, request):
    rows = deepcopy(rows)
    ids = {r['id'] for r in rows}
    excluded = request.get('exclusions', {})
    representatives = request.get('representatives', {})
    overrides = request.get('direct_overrides', {})
    if set(excluded) - ids:
        raise ValueError('An exclusion references an unknown source reading')
    if any(not str(reason).strip() for reason in excluded.values()):
        raise ValueError('Analytical exclusions require a reason')
    group_ids = {g['id'] for g in groups}
    if set(representatives) - group_ids:
        raise ValueError('Representative override references an unknown stage')
    if overrides and not request.get('direct'):
        raise ValueError('Select the direct loading composite before overriding its points')
    warnings = []
    for r in rows:
        r['analytical_exclusion'] = excluded.get(r['id'], '')
        actual = number(r.get('actual_load_kn'))
        fallback = actual is None and request.get('target_fallback') and number(r.get('target_kn')) is not None
        r['x_load_kn'] = str(actual) if actual is not None else str(r['target_kn']) if fallback else None
        r['x_source'] = 'TARGET FALLBACK (not measured)' if fallback else r.get('load_source', 'actual load')
        r['eligible'] = not (r.get('source_excluded') or r.get('superseded') or r['analytical_exclusion'])
        if fallback:
            warnings.append('TARGET FALLBACK: ' + r['id'])
    ordered, known = chronological(rows)
    if not known:
        warnings.append('Acquisition chronology incomplete: source order only; elapsed-time charts unavailable')
    if any(r.get('warnings') for r in rows):
        warnings.append('Source warnings retained; inspect source rows and immutable source evidence')
    eligible = [r for r in ordered if r['eligible']]
    endpoints = []
    for group in groups:
        members = [r for r in eligible if r['group'] == group['id'] and number(r.get('mean_mm')) is not None and r['x_load_kn'] is not None]
        selected = members[-1] if members else None
        override = representatives.get(group['id'])
        if override:
            if not override.get('reason', '').strip():
                raise ValueError('Representative override requires a review reason')
            selected = next((r for r in members if r['id'] == override['id']), None)
            if selected is None:
                raise ValueError('Representative override must be an eligible reading in the same stage')
        if not group['complete']:
            warnings.append('Incomplete/provisional stage: ' + group['id'])
            if not request.get('include_incomplete', True):
                selected = None
        endpoints.append(dict(group=group, reading=selected, selection='reviewed override: ' + override['reason'] if override else 'latest valid stage endpoint'))
    chosen = [e['reading'] for e in endpoints if e['reading']]
    # Full path follows acquisition/source order, NEVER load order. Missing stages break it.
    rank = {r['id']: i for i, r in enumerate(ordered)}
    endpoints.sort(key=lambda e: rank[e['reading']['id']] if e['reading'] else e['group']['order_hint'])
    direct = []
    if request.get('direct'):
        candidates = [e for e in endpoints if e['reading'] and e['group']['branch'] in ('initial', 'loading', 'reloading', 'peak', 'baseline')]
        levels = sorted({number(e['group']['target_kn']) for e in candidates if number(e['group']['target_kn']) is not None})
        for level in levels:
            options = [e for e in candidates if number(e['group']['target_kn']) == level]
            # A final recovery zero can never replace the initial baseline.
            if level == 0:
                options = [e for e in options if rank[e['reading']['id']] <= min((rank[c['id']] for c in chosen if number(c['target_kn']) and number(c['target_kn']) > 0), default=len(rows))]
            if not options:
                continue
            selected = options[0] if level == 0 else options[-1]
            override = overrides.get(level_key(level))
            if override:
                if not override.get('reason', '').strip():
                    raise ValueError('Direct loading override requires a review reason')
                selected = next((e for e in options if e['reading']['id'] == override['id']), None)
                if selected is None:
                    raise ValueError('Direct override must reference an eligible loading endpoint at that target')
            direct.append(dict(selected, selection='reviewed direct override: ' + override['reason'] if override else POLICY))
        if set(overrides) - {level_key(e['group']['target_kn']) for e in direct}:
            raise ValueError('Direct override target is unavailable')
    def point(r, x, y):
        return dict(id=r['id'], x=str(x), y=str(y), load_source=r['x_source'])
    def series(label, points, color='#087f83', line=True, dash=False):
        return dict(label=label, points=points, color=color, line=line, dash=dash)
    def view(key, title, x, y, down=False, top=False):
        return dict(key=key, title=title, x_label=x, y_label=y, y_down=down, x_top=top, series=[])
    load_label = 'Load (kN) - actual' + (' / labelled TARGET FALLBACK' if request.get('target_fallback') else '')
    full = view('full', 'Full chronological load-settlement', load_label, 'Mean movement (mm)', True, True)
    previous = None
    previous_group = None
    group_order={g['id']:index for index,g in enumerate(groups)}
    omitted={e['group']['id'] for e in endpoints if e['reading'] is None}
    selected_table = []
    colors = ('#087f83', '#234b78', '#965c1b', '#805199')
    for e in endpoints:
        r, g = e['reading'], e['group']
        if r is None:
            previous = None
            continue
        if previous_group is not None:
            low,high=sorted((group_order[previous_group],group_order[g['id']]))
            if any(low<group_order[identity]<high for identity in omitted):previous=None
        p = point(r, r['x_load_kn'], r['mean_mm'])
        full['series'].append(series(f"C{g['cycle']} {g['branch']} / {g['id']}", [previous, p] if previous else [p], colors[(int(g['cycle'])-1)%len(colors)], dash=g['branch'] in ('unloading', 'zero_recovery')))
        previous = p
        previous_group = g['id']
        selected_table.append(dict(view='full', group=g['id'], cycle=g['cycle'], branch=g['branch'], target_kn=g['target_kn'], id=r['id'], x=p['x'], y=p['y'], x_label=full['x_label'], y_label=full['y_label'], load_source=r['x_source'], complete=g['complete'], policy=e['selection']))
    if request.get('raw_overlay', True):
        full['series'].append(series('Raw observation means (no smoothing)', [point(r, r['x_load_kn'], r['mean_mm']) for r in eligible if r['x_load_kn'] is not None and number(r.get('mean_mm')) is not None], '#a7b5be', False))
    views = [full]
    if request.get('direct'):
        d = view('direct', 'Direct loading - selected loading-only composite', load_label, 'Mean movement (mm)', True, True)
        points = []
        for e in direct:
            r, g = e['reading'], e['group']
            points.append(point(r, r['x_load_kn'], r['mean_mm']))
            selected_table.append(dict(view='direct', group=g['id'], cycle=g['cycle'], branch=g['branch'], target_kn=g['target_kn'], id=r['id'], x=r['x_load_kn'], y=r['mean_mm'], x_label=d['x_label'], y_label=d['y_label'], load_source=r['x_source'], complete=g['complete'], policy=e['selection']))
        d['series'].append(series('Across-cycle composite; not uninterrupted virgin loading', points))
        if any(number(b['x'])<number(a['x']) for a,b in zip(points,points[1:])):
            warnings.append('Composite targets increase but observed actual loads are not monotonic; measured X values retained')
        views.append(d)
    # Time is acquisition UTC difference only. This does not reconstruct physical timers.
    start = datetime.fromisoformat(ordered[0]['acquired_at']) if known and ordered else None
    def minutes(r, anchor=start):
        return str(Decimal(str((datetime.fromisoformat(r['acquired_at'])-anchor).total_seconds())) / Decimal(60))
    gauges = view('gauges', 'Gauge movement (original baselines retained)', 'Acquisition elapsed (min; UTC estimate)' if known else 'Source observation ordinal (chronology uncertain)', 'Movement (mm)', True)
    for channel in range(max((len(r.get('movements_mm', [])) for r in rows), default=0)):
        parts = []; part = []
        for r in ordered:
            value = r.get('movements_mm', [])[channel] if channel < len(r.get('movements_mm', [])) else None
            if not r['eligible'] or value is None:
                if part:parts.append(part);part=[]
                continue
            part.append(point(r, minutes(r) if known else r['order']+1, value))
        if part:parts.append(part)
        for part in parts:gauges['series'].append(series(f'Gauge {channel+1}', part, colors[channel%len(colors)]))
    views.append(gauges)
    loads = view('load_time', 'Load versus acquisition time', 'Acquisition elapsed (min; UTC estimate)', load_label)
    if known:
        part=[]
        for r in ordered:
            if not r['eligible'] or r['x_load_kn'] is None:
                if part:loads['series'].append(series('Actual acquisition order',part));part=[]
            else:part.append(point(r, minutes(r), r['x_load_kn']))
        if part:loads['series'].append(series('Actual acquisition order',part))
    views.append(loads)
    for g in groups:
        stage = view('stage:' + g['id'], f"Stage {g['id']} / cycle {g['cycle']} / {g['branch']}", 'Stage acquisition elapsed (min; UTC estimate)', 'Mean movement (mm)', True)
        members=[r for r in ordered if r['group']==g['id']]
        if known and members:
            anchor = datetime.fromisoformat(g['anchor_utc'] or members[0]['acquired_at'])
            stage['title'] += ' / ' + ('physical target anchor' if g['anchor_utc'] else 'first observed time; physical anchor unavailable')
            part=[]
            for r in members:
                if not r['eligible'] or r.get('mean_mm') is None:
                    if part:stage['series'].append(series('Observed stage means',part));part=[]
                else:part.append(point(r,minutes(r,anchor),r['mean_mm']))
            if part:stage['series'].append(series('Observed stage means',part))
        views.append(stage)
    timing = view('timing', 'Timing adherence - observed acquisition minus due time', 'Source observation ordinal', 'Acquisition minus due (s)')
    timing['series'].append(series('Signed deviation; missing slots are not zero', [point(r,r['order']+1,r['lateness_seconds']) for r in eligible if r.get('lateness_seconds') is not None], line=False))
    views.append(timing)
    maximum = max((r for r in eligible if r.get('mean_mm') is not None), key=lambda r:number(r['mean_mm']), default=None)
    return dict(method_version=METHOD, policy=POLICY, rows=ordered, groups=groups, selected=selected_table, views=views,
                warnings=list(dict.fromkeys(warnings)), chronology='acquisition UTC' if known else 'source order only',
                summary=dict(endpoint_ids=[e['reading']['id'] for e in endpoints if e['reading']],
                             maximum_id=maximum['id'] if maximum else None,
                             maximum_mm=maximum['mean_mm'] if maximum else None,
                             latest_id=eligible[-1]['id'] if eligible else None,
                             latest_mm=eligible[-1].get('mean_mm') if eligible else None))


def geometry(view):
    """Common display/export geometry on a fixed 760 x 440 logical canvas."""
    points=[p for s in view['series'] for p in s['points']]
    xs=[float(p['x']) for p in points];ys=[float(p['y']) for p in points]
    xmin=min([0,*xs]);xmax=max([0,*xs]);ymin=min([0,*ys]);ymax=max([0,*ys])
    if xmax==xmin:xmax=xmin+1
    if ymax==ymin:ymax=ymin+1
    xmax+=(xmax-xmin)*.06;ymax+=(ymax-ymin)*.06
    left,right,top,bottom=86,730,90,360
    def xy(x,y):
        return [left+(float(x)-xmin)/(xmax-xmin)*(right-left),
                top+(float(y)-ymin)/(ymax-ymin)*(bottom-top) if view['y_down'] else bottom-(float(y)-ymin)/(ymax-ymin)*(bottom-top)]
    return dict(width=760,height=440,left=left,right=right,top=top,bottom=bottom,
                xticks=[dict(value=f'{xmin+(xmax-xmin)*i/5:.4g}',position=xy(xmin+(xmax-xmin)*i/5,ymin)[0]) for i in range(6)],
                yticks=[dict(value=f'{ymin+(ymax-ymin)*i/5:.4g}',position=xy(xmin,ymin+(ymax-ymin)*i/5)[1]) for i in range(6)],
                series=[dict(s,points=[dict(p,position=xy(p['x'],p['y'])) for p in s['points']]) for s in view['series']])
