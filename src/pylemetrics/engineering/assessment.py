"""Pure configured comparisons and measured crossing evidence. No capacity model."""
from datetime import datetime
from decimal import Decimal,localcontext
from pylemetrics.domain.criteria import TYPES,finite

METHOD='assessment-1'
UNAVAILABLE='Tangent/disproportionate-response fitting is unavailable: point windows, fits and applicability have not been independently validated.'


def n(value):return finite(value,'Evidence')


def difference(a,b):
    with localcontext() as ctx:
        ctx.prec=50
        return n(a)-n(b)


def compare(value,operator,limit):
    return {'<=':value<=limit,'<':value<limit,'>=':value>=limit,'>':value>limit}[operator]


def eligible(data):return [r for r in data['rows'] if r['eligible']]


def endpoint(data,group):
    point=next((p for p in data['selected'] if p['view']=='full' and p['group']==group),None)
    return next((r for r in data['rows'] if point and r['id']==point['id']),None)


def stage_rows(data,group):return [r for r in eligible(data) if r['group']==group]


def channel_signature(row):
    return tuple(row.get('used', [i for i,v in enumerate(row.get('movements_mm',[])) if v is not None]))


def window(data,c):
    rows=data['rows'];start=next((i for i,r in enumerate(rows) if r['id']==c.get('first_id')),None)
    end=next((i for i,r in enumerate(rows) if r['id']==c.get('last_id')),None)
    if start is None or end is None or end<=start:raise ValueError('Select an ordered pair of distinct acquired readings')
    if not rows[start]['eligible'] or not rows[end]['eligible']:
        raise ValueError('Window boundaries must be eligible effective reading revisions; reselect corrected boundaries explicitly')
    selected=[r for r in rows[start:end+1] if not r.get('superseded')]
    if any(not r['eligible'] or r['group']!=c.get('group_id') or n(r.get('mean_mm')) is None or n(r.get('actual_load_kn')) is None or not r.get('acquired_at') for r in selected):
        raise ValueError('Window contains missing/excluded data, another stage, unknown time or unmeasured load')
    if any(channel_signature(r)!=channel_signature(selected[0]) for r in selected):raise ValueError('Window gauge channel sets differ')
    times=[datetime.fromisoformat(r['acquired_at']) for r in selected]
    if any(t.utcoffset() is None for t in times) or any(b<=a for a,b in zip(times,times[1:])):raise ValueError('Window times must be aware and strictly increasing')
    if any('clock/sleep/restart' in warning.lower() for warning in data.get('warnings',[])):
        raise ValueError('Clock/sleep/restart uncertainty prevents verified sustained-rate assessment')
    count=c.get('minimum_points');minimum=3 if c['type']=='rapid_movement' else 2
    if len(selected)<max(minimum,count):raise ValueError('Configured minimum observation count is not met')
    tolerance=n(c['load_tolerance_kn'])
    loads=[n(r['actual_load_kn']) for r in selected]
    if difference(max(loads),min(loads))>tolerance:raise ValueError('Measured load drift exceeds configured constancy tolerance')
    group=next((g for g in data['groups'] if g['id']==c['group_id']),None)
    if not group or any(difference(load,group['target_kn']).copy_abs()>tolerance for load in loads):raise ValueError('Window measured loads differ from the selected stage target beyond configured tolerance')
    with localcontext() as ctx:
        ctx.prec=50
        minutes=Decimal(str((times[-1]-times[0]).total_seconds()))/60
        if minutes<n(c['minimum_duration_minutes']):raise ValueError('Configured minimum acquired-time duration is not met')
        delta=n(selected[-1]['mean_mm'])-n(selected[0]['mean_mm'])
        rates=[(n(b['mean_mm'])-n(a['mean_mm']))*60/Decimal(str((tb-ta).total_seconds())) for a,b,ta,tb in zip(selected,selected[1:],times,times[1:])]
        return selected,dict(movement_mm=str(delta),duration_minutes=str(minutes),rate_mm_per_min=str(delta/minutes),interval_rates=[str(r) for r in rates],actual_load_min_kn=str(min(loads)),actual_load_max_kn=str(max(loads)),target_kn=group['target_kn'])


def diameter(data,c,diameter_mm):
    """First observed crossing; bracket only along a contiguous compatible loading path."""
    with localcontext() as ctx:
        ctx.prec=50;threshold=n(diameter_mm)*n(c['fraction'])
    selected_ids={p['id'] for p in data['selected'] if p['view']=='full'}
    groups={g['id']:g for g in data['groups']};order={g['id']:i for i,g in enumerate(data['groups'])}
    active_cycle=c.get('cycle');previous=None;crossing=None;bracket=None;observed=[];gaps=False
    loading=('initial','baseline','loading','reloading','peak')
    represented={r['group'] for r in data['rows'] if r['eligible'] and r.get('actual_load_kn') is not None and r.get('mean_mm') is not None and (c['path']=='raw_loading' or r['id'] in selected_ids)}
    for row in data['rows']:
        if active_cycle and int(row['cycle'])!=int(active_cycle):previous=None;continue
        if row['branch'] not in loading:previous=None;continue
        if row.get('superseded'):continue
        if c['path']=='representative_loading' and row['id'] not in selected_ids:continue
        if not row['eligible'] or n(row.get('mean_mm')) is None or n(row.get('actual_load_kn')) is None:
            gaps=True;previous=None;continue
        observed.append(row)
        if n(row['mean_mm'])>=threshold and crossing is None:
            crossing=row
            if previous and previous['cycle']==row['cycle'] and n(previous['mean_mm'])<threshold and n(previous['actual_load_kn'])<=n(row['actual_load_kn']):
                low,high=sorted((order[previous['group']],order[row['group']]))
                between=data['groups'][low:high+1]
                if all(g['branch'] in loading and g['id'] in represented for g in between):bracket=[previous,row]
        previous=row
    selected_groups=[g for g in groups.values() if g['branch'] in loading and (not active_cycle or int(g['cycle'])==int(active_cycle))]
    if active_cycle and not selected_groups:raise ValueError('Selected loading cycle does not exist')
    coverage=bool(observed) and not gaps and all(g['complete'] and g['id'] in represented for g in selected_groups)
    def ref(row):return {key:row.get(key) for key in ('id','group','cycle','branch','mean_mm','actual_load_kn','acquired_at')}
    maximum=max(observed,key=lambda r:n(r['mean_mm']),default=None)
    return dict(threshold_mm=str(threshold),observed_max_mm=str(max(n(r['mean_mm']) for r in observed)) if observed else None,
                observed_max=ref(maximum) if maximum else None,
                crossing=ref(crossing) if crossing else None,bracket=[ref(r) for r in bracket] if bracket else [],
                coverage_complete=coverage,path=c['path'],chronology=data.get('chronology','source observation order'),eligible_count=len(observed),ultimate_failure_load_kn=None,
                status='criterion_reached' if crossing else 'not_reached' if coverage else 'inconclusive')


def evaluate(data,record,context):
    c=record['data'];kind=c['type'];label,units,role=TYPES[kind]
    result=dict(criterion_id=record['id'],criterion_version=record['version'],name=c['name'],type=kind,role=role,
                units=units,source=c.get('source',''),applicability=c.get('applicability',''),status='not_evaluated',
                value=None,limit=c.get('fraction') if kind=='diameter_fraction' else c.get('limit'),operator=c['operator'],
                selection=dict(group=c.get('group_id'),peak_group=c.get('peak_group_id'),rule=c.get('value_rule'),path=c.get('path'),cycle=c.get('cycle')),
                reading_ids=[],reason='',evidence={},ultimate_failure_load_kn=None)
    def finish(status,reason):
        result.update(status=status,reason=reason)
        result['narrative']=(f"Criterion {record['id']} v{record['version']} ({c['name']}; {label}): {status}. "
            f"Measured value {result['value'] if result['value'] is not None else 'unavailable'} {result['units']}; configured {result['operator']} {result['limit'] if result['limit'] is not None else 'missing'} {result['units']}. "
            f"Selection {result['selection']}; readings {', '.join(result['reading_ids']) or 'none'}. {reason} Source: {c.get('source') or 'missing'}. Applicability: {c.get('applicability') or 'missing'}.")
        return result
    if not c.get('applicable'):return finish('not_evaluated','Criterion is explicitly marked not applicable')
    if c.get('approval')!='approved':return finish('not_evaluated','Criterion remains draft; no approved project limit is inferred')
    if context.get('stale'):return finish('inconclusive','Analysis or criterion dependency revision changed; review and rebuild required')
    if c.get('analysis_id')!=context['analysis_id'] or c.get('analysis_version')!=context['analysis_version']:
        return finish('inconclusive','Selection belongs to another analysis revision; reselect and approve the criterion')
    required=['minimum_points','fraction'] if kind=='diameter_fraction' else ['minimum_points','limit','load_tolerance_kn']
    if kind in ('creep_movement','creep_rate','rapid_movement'):required.append('minimum_duration_minutes')
    missing=[key for key in required if c.get(key) is None or c.get(key)=='']
    if missing:return finish('not_evaluated','Missing configured inputs: '+', '.join(missing))
    try:
        if kind=='diameter_fraction':
            if n(context.get('diameter_mm')) is None or n(context['diameter_mm'])<=0:return finish('not_evaluated','Measured pile diameter is missing or invalid')
            evidence=diameter(data,c,context['diameter_mm']);result['evidence']=evidence
            if evidence['eligible_count']<c['minimum_points']:raise ValueError('Configured minimum measured loading evidence count is not met')
            result['value']=evidence['observed_max_mm'];result['units']='mm';result['limit']=evidence['threshold_mm'];result['operator']='measured crossing of'
            result['reading_ids']=[r['id'] for r in evidence['bracket']] or ([evidence['crossing']['id']] if evidence['crossing'] else [evidence['observed_max']['id']] if evidence['observed_max'] else [])
            reason=(f"Explicit fraction {c['fraction']} x diameter {context['diameter_mm']} mm = {evidence['threshold_mm']} mm. ")
            reason+=('First measured crossing retained; '+('compatible measured bracket retained. ' if evidence['bracket'] else 'no compatible lower bracket is available. ')) if evidence['crossing'] else 'Criterion not reached in available measured loading data. '
            return finish(evidence['status'],reason+'Path order: '+evidence['chronology']+'. No absolute chronology is asserted for uncertain source order. No interpolation or exact ultimate failure load is established. This finding does not establish test acceptance.')
        if kind in ('creep_movement','creep_rate','rapid_movement'):
            rows,evidence=window(data,c);result['evidence']=evidence;result['reading_ids']=[r['id'] for r in rows]
            value=n(evidence['movement_mm'] if kind=='creep_movement' else evidence['rate_mm_per_min'])
            if kind=='rapid_movement':
                result['value']=str(min(n(rate) for rate in evidence['interval_rates']))
                triggered=all(n(rate)>=n(c['limit']) for rate in evidence['interval_rates'])
                return finish('alert' if triggered else 'alert_not_observed','Displayed value is the minimum consecutive signed interval rate. Every interval must meet the entered positive alert rate within the configured constant-load window. Engineering review is required; finite rate alone is not proof of plunging or exact capacity.')
        else:
            group=next((g for g in data['groups'] if g['id']==c.get('group_id')),None)
            if group is None:raise ValueError('Select a saved analysis stage')
            members=stage_rows(data,group['id'])
            if len([r for r in members if n(r.get('mean_mm')) is not None])<c['minimum_points']:raise ValueError('Configured minimum stage observation count is not met')
            if not group['complete']:raise ValueError('Selected stage is incomplete/provisional')
            if kind=='swl_settlement' and (n(context.get('swl_kn')) is None or n(group['target_kn'])!=n(context['swl_kn']) or group['branch'] not in ('loading','reloading','peak')):
                raise ValueError('Select the explicit loading stage/cycle at the frozen SWL')
            if kind=='max_load_movement' and (group['branch'] not in ('loading','reloading','peak') or n(group['target_kn'])!=max(n(g['target_kn']) for g in data['groups'])):
                raise ValueError('Select the maximum-target loading stage; maximum applied load is a separate fact')
            if kind in ('residual','recovery') and (group['branch']!='zero_recovery' or n(group['target_kn'])!=0):raise ValueError('Residual/recovery requires the selected final zero-recovery stage, not initial zero')
            row=endpoint(data,group['id'])
            if kind not in ('residual','recovery') and c['value_rule']=='maximum':row=max((r for r in members if n(r.get('mean_mm')) is not None),key=lambda r:n(r['mean_mm']),default=None)
            if row is None or n(row.get('mean_mm')) is None or n(row.get('actual_load_kn')) is None:raise ValueError('Selected observation needs a valid mean and measured actual load; target fallback is insufficient')
            if difference(row['actual_load_kn'],group['target_kn']).copy_abs()>n(c['load_tolerance_kn']):raise ValueError('Selected measured load differs from the stage target beyond the entered tolerance')
            result['reading_ids']=[row['id']];value=n(row['mean_mm'])
            if kind=='recovery':
                peak_group=next((g for g in data['groups'] if g['id']==c.get('peak_group_id')),None)
                if not peak_group or peak_group['cycle']!=group['cycle'] or peak_group['branch']!='peak' or not peak_group['complete']:raise ValueError('Recovery needs a complete peak stage in the same cycle')
                if data['groups'].index(peak_group)>=data['groups'].index(group):raise ValueError('Selected recovery must follow its peak stage')
                if len([r for r in stage_rows(data,peak_group['id']) if n(r.get('mean_mm')) is not None])<c['minimum_points']:raise ValueError('Peak stage does not meet configured minimum observation count')
                peak=endpoint(data,peak_group['id'])
                if c['value_rule']=='maximum':peak=max((r for r in stage_rows(data,peak_group['id']) if n(r.get('mean_mm')) is not None),key=lambda r:n(r['mean_mm']),default=None)
                if not peak or n(peak.get('actual_load_kn')) is None or difference(peak['actual_load_kn'],peak_group['target_kn']).copy_abs()>n(c['load_tolerance_kn']):raise ValueError('Peak actual-load evidence is missing or outside configured tolerance')
                if channel_signature(peak)!=channel_signature(row):raise ValueError('Peak and recovery gauge channel sets differ')
                result['reading_ids'].insert(0,peak['id'])
                with localcontext() as ctx:ctx.prec=50;value=n(peak['mean_mm'])-value
            selected_policy=next((p['policy'] for p in data['selected'] if p['view']=='full' and p['id']==row['id']),'maximum observed stage mean')
            result['evidence']=dict(actual_load_kn=row['actual_load_kn'],target_kn=group['target_kn'],group=group['id'],cycle=group['cycle'],raw_row=row['source_ref'],analysis_selection_policy=selected_policy)
        result['value']=str(value)
        outcome='satisfactory' if compare(value,c['operator'],n(c['limit'])) else 'unsatisfactory'
        return finish(outcome,'Comparison applies only to this configured applicable criterion; it is not an overall test approval or ultimate capacity.')
    except (ValueError,TypeError,KeyError) as error:return finish('inconclusive',str(error))


def assessment(data,criteria,context):
    results=[evaluate(data,c,context) for c in criteria]
    performance=[r['status'] for r,c in zip(results,criteria) if r['role']=='performance' and c['data'].get('applicable')]
    outcome=('not_evaluated' if not performance or all(s=='not_evaluated' for s in performance) else
             'unsatisfactory' if 'unsatisfactory' in performance else
             'satisfactory' if all(s=='satisfactory' for s in performance) else 'inconclusive')
    failure=[r['status'] for r in results if r['role']=='failure']
    failure_status=('criterion_reached' if 'criterion_reached' in failure else 'inconclusive' if 'inconclusive' in failure else
                    'not_reached' if failure and all(s=='not_reached' for s in failure) else 'not_evaluated')
    rows=eligible(data);valid=[r for r in rows if n(r.get('mean_mm')) is not None and n(r.get('actual_load_kn')) is not None]
    quality='insufficient' if not valid else 'exceptions' if data.get('warnings') or any(not r['eligible'] or r.get('warnings') or r.get('mean_mm') is None or r.get('actual_load_kn') is None or any(v is None for v in r.get('movements_mm',[])) for r in data['rows']) else 'adequate'
    maximum_row=max((r for r in rows if n(r.get('actual_load_kn')) is not None),key=lambda r:n(r['actual_load_kn']),default=None)
    maximum=n(maximum_row['actual_load_kn']) if maximum_row else None
    dimensions=dict(execution=context['execution'],data_quality=quality,protocol_adherence=context['adherence'],configured_performance=outcome,failure_interpretation=failure_status,review_status='draft')
    generated=[f"{key.replace('_',' ').title()}: {value}." for key,value in dimensions.items() if key!='review_status']
    generated += [r['narrative'] for r in results]+context.get('deviations',[])+[context.get('adherence_scope','Procedural conformity unverified')]
    generated += [f"Maximum observed applied load: {maximum if maximum is not None else 'unavailable'} kN; reading {maximum_row['id'] if maximum_row else 'unavailable'}. Maximum applied load is not ultimate capacity; ultimate failure load is not established.",UNAVAILABLE]
    return dict(method_version=METHOD,dimensions=dimensions,criteria_results=results,generated_text='\n\n'.join(generated),
                maximum_applied_load_kn=str(maximum) if maximum is not None else None,ultimate_failure_load_kn=None,
                maximum_applied_load_reading_id=maximum_row['id'] if maximum_row else None,
                rapid_movement_alerts=[r for r in results if r['role']=='alert'],deviations=context.get('deviations',[]),
                numerical_validation='Automated synthetic arithmetic/evidence regression only',
                independent_validation='Not independently engineering-validated',unavailable_methods=[UNAVAILABLE])
