"""Versioned criterion contracts; no built-in project acceptance limits."""
from decimal import Decimal,InvalidOperation

FORMAT_VERSION=1
TYPES={
    'swl_settlement':('Selected SWL settlement','mm','performance'),
    'stage_settlement':('Selected stage settlement','mm','performance'),
    'max_load_movement':('Maximum-load stage movement','mm','performance'),
    'residual':('Zero-recovery residual movement','mm','performance'),
    'recovery':('Recovered movement (peak minus residual)','mm','performance'),
    'creep_movement':('Within-stage signed movement','mm','performance'),
    'creep_rate':('Within-stage signed mean rate','mm/min','performance'),
    'diameter_fraction':('Diameter-fraction measured crossing','fraction of D','failure'),
    'rapid_movement':('Sustained rapid-movement alert','mm/min','alert'),
}
OPERATORS=('<=','<','>=','>')


def finite(value,label,minimum=None):
    if value is None or value=='':return None
    if isinstance(value,bool):raise ValueError(label+' must be numeric')
    try:result=Decimal(str(value))
    except (InvalidOperation,ValueError):raise ValueError(label+' must be a finite decimal') from None
    if not result.is_finite() or (minimum is not None and result<minimum):raise ValueError(label+' is outside its permitted range')
    return result


def validate(data):
    if data.get('format_version')!=FORMAT_VERSION or data.get('type') not in TYPES:raise ValueError('Select a supported criterion type/version')
    if not data.get('name','').strip() or not data.get('test_id'):raise ValueError('Criterion name and saved test are required')
    if data.get('approval') not in ('draft','approved'):raise ValueError('Select draft or approved criterion')
    if data.get('units')!=TYPES[data['type']][1]:raise ValueError('Criterion units differ from its quantity')
    if not isinstance(data.get('applicable'),bool):raise ValueError('Explicit applicable / not applicable selection is required')
    if data.get('operator') not in OPERATORS:raise ValueError('Select an explicit comparison operator')
    if data.get('value_rule') not in ('endpoint','maximum'):raise ValueError('Select endpoint or maximum observation')
    if data.get('path') not in ('raw_loading','representative_loading'):raise ValueError('Select a measured loading path')
    finite(data.get('limit'),'Limit',Decimal(0));fraction=finite(data.get('fraction'),'Diameter fraction',Decimal(0))
    if fraction is not None and not 0<fraction<=1:raise ValueError('Diameter fraction must be greater than zero and at most one')
    finite(data.get('load_tolerance_kn'),'Load tolerance (kN)',Decimal(0))
    finite(data.get('minimum_duration_minutes'),'Minimum duration (min)',Decimal(0))
    count=data.get('minimum_points')
    if count is not None:
        if isinstance(count,bool) or not isinstance(count,int) or not 1<=count<=10000:raise ValueError('Minimum evidence count must be an integer from 1 to 10000')
    if data['approval']=='approved' and (not data.get('source','').strip() or not data.get('applicability','').strip() or not data.get('approval_note','').strip()):
        raise ValueError('Approval requires source, applicability and a recorded approval basis')
    if data['type']=='rapid_movement' and finite(data.get('limit'),'Alert rate') is not None and finite(data['limit'],'Alert rate')<=0:
        raise ValueError('A sustained rapid-movement alert requires a positive entered rate')
    if data['type']=='rapid_movement' and data['operator']!='>=':raise ValueError('Rapid-movement alerts use consecutive rates >= the entered threshold')
