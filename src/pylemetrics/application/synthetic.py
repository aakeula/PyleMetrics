"""Explicit synthetic setup fixture, never used as a real project default."""
def capture_clock():
    from datetime import datetime,timezone
    from pylemetrics.domain.timing import FakeClock
    return FakeClock(datetime(2026,1,1,23,59,50,tzinfo=timezone.utc))

def populate(service):
    author="Synthetic verification operator"
    pile=service.save("pile",{"name":"SYNTHETIC P01","diameter_mm":"450","length_m":"12","pile_type":"Synthetic bored pile"},author)
    equipment=service.save("equipment",{"name":"SYNTHETIC JACK","equipment_type":"Hydraulic jack","serial":"DEMO-001","capacity_kn":"500","inspection":"Synthetic reference only"},author)
    test=service.save("test",{"name":"SYNTHETIC T01","pile_id":pile["id"],"swl_kn":"200","planned_max_kn":"300","actual_load_kn":None,"interpreted_failure_kn":None,"procedure":"Not adopted - synthetic setup"},author)
    service.save("calibration",{"name":"SYNTHETIC CAL-01","equipment_id":equipment["id"],"direction":"pressure_to_load","pressure_unit":"bar","input_unit":"bar","output_unit":"kN","coefficient":"2.5","offset":"0","range_min":"0","range_max":"150","date":"Synthetic only; not valid for field use"},author)
    service.save("gauges",{"name":"SYNTHETIC FOUR GAUGES","test_id":test["id"],"convention":"absolute","positive_direction":"down","channels":[{"name":f"SYN-G{i+1}","resolution_mm":"0.001","baseline_mm":None} for i in range(4)]},author)
    return pile


def analysis_case(service,movements=None,turnaround_seconds=15):
    """SYNTHETIC two-cycle regression; no source client observations are imported."""
    from copy import deepcopy
    from pylemetrics.application.protocols import profile
    from pylemetrics.application.live import LiveService
    from pylemetrics.domain.timing import FakeClock
    from datetime import datetime,timezone
    populate(service);author='Synthetic analysis reviewer'
    gauges=service.records('gauges')[0];settings=deepcopy(gauges['data'])
    for c in settings['channels']:c['baseline_mm']='0'
    service.save('gauges',settings,author,gauges['id'],gauges['version'],'Synthetic zero baselines')
    data=profile('Arowojobe',200);data['test_id']=service.records('test')[0]['id']
    definitions=[(1,'initial','0','0'),(1,'peak','200','.598'),(1,'unloading','100','.31'),(1,'zero_recovery','0','.12'),
                 (2,'loading','200','.616'),(2,'peak','300','.8'),(2,'unloading','200','.4'),(2,'zero_recovery','0','.17')]
    stages=[]
    for cycle,branch,load,mean in definitions:
        stage=deepcopy(data['stages'][0]);stage.update(cycle=cycle,branch=branch,target_kn=float(load),hold_minutes=1,pattern='checkpoints',intervals_minutes=[1],pattern_note='SYNTHETIC one-minute verification only');stages.append(stage)
    data.update(name='SYNTHETIC ANALYSIS PROTOCOL',stages=stages,maximum_hold_confirmed=True,confirmed_maximum_minutes=1,
                confirmed_peak_holds=[dict(cycle=s['cycle'],target_kn=s['target_kn'],hold_minutes=s['hold_minutes']) for s in stages if s['branch']=='peak'],confirmation_note='SYNTHETIC settings confirmed; no field use')
    protocol=service.save('protocol',data,author);clock=FakeClock(datetime(2026,1,1,23,58,0,tzinfo=timezone.utc));live=LiveService(service,clock)
    identity=live.start(protocol['id'],gauges['id'],None,author)
    for index,(cycle,branch,load,mean) in enumerate(definitions,1):
        live.action('target_reached','SYNTHETIC physical anchor')
        first,last=movements[index-1] if movements else (('.9' if index==6 else mean),mean)
        for n,value in enumerate((first,last)):
            if n:clock.advance(60)
            live.capture(dict(raw=[value]*4,actual_load=load,load_unit='kN',acquired_at=clock.stamp().utc.isoformat(),stage=index,slot=n,notes='SYNTHETIC chronological observation'),f'synthetic-s{index}-r{n+1}')
        if index==len(definitions):live.action('complete','SYNTHETIC completed')
        elif branch=='peak':
            live.action('peak_observation_complete','SYNTHETIC peak endpoint');clock.advance(turnaround_seconds);live.action('unloading_begun','SYNTHETIC unloading begins')
        elif branch=='zero_recovery':live.action('inter_cycle_rest','SYNTHETIC rest');live.action('begin_cycle','SYNTHETIC next cycle')
        else:live.action('load_change_begun','SYNTHETIC physical change')
        clock.advance(10)
    return identity


def criteria_case(service):
    """450 mm / 38.10 mm synthetic arithmetic case; no client originals."""
    identity=analysis_case(service,[('0','0'),('19','19.38'),('10','8'),('6','5'),('21','22'),('37.5','38.10'),('37','36'),('35.8','35.47')],181)
    saved=service.analysis.save(identity,dict(direct=True,raw_overlay=True,target_fallback=False,include_incomplete=True),
                                'SYNTHETIC 450 mm CRITERIA CASE','Synthetic analyst')
    return saved['id']


def criterion_definition(kind='diameter_fraction',**changes):
    """Only diagnostic fixtures call this; no numeric limit is a product default."""
    data=dict(name='SYNTHETIC '+kind,type=kind,applicable=True,source='SYNTHETIC project requirement; no real adoption',
              applicability='SYNTHETIC selected test only',approval='approved',approval_note='SYNTHETIC approval for regression only',
              group_id='6',peak_group_id='6',operator='<=',limit=None,fraction=None,minimum_points=2,
              load_tolerance_kn='0',minimum_duration_minutes=None,value_rule='endpoint',path='raw_loading',cycle=None,
              first_id='synthetic-s6-r1',last_id='synthetic-s6-r2')
    data.update(changes)
    return data
