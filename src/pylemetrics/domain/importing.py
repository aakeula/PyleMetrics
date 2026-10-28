"""Historical mappings and chronology rules. No physical events or live clocks."""
from datetime import date,datetime,time,timedelta,timezone
from decimal import Decimal
import re
from zoneinfo import ZoneInfo

FIELDS=('observation_id','date','time','load','pressure','mean','differential','load_unit','pressure_unit','gauge_unit')
METHOD='historical-import-1'

def cell(source,sheet,ref):
    return source['sheets'][sheet].get(ref,dict(cell=ref,raw=None,value=None,formula=None,cached=None,type='blank',number_format=None))

def value(record):
    if record.get('type')=='e':raise ValueError('Source Excel error: '+str(record['value']))
    if record.get('formula') and any(c in record['formula'] for c in ('[',']','|')):raise ValueError('External/structured formula is quarantined; amend numeric value explicitly')
    return record.get('value')

def mapping(source,adapter,sheet=None):
    if adapter=='Arowojobe':
        sheet=next((s for s in source['sheets'] if 'AROWOJOBE' in s.upper()),None)
        if sheet is None:raise ValueError('Arowojobe field sheet is missing')
        return dict(sheet=sheet,start=12,end=89,columns=dict(date='B',time='C',load='D',pressure='E',mean='K',**{f'g{i}':c for i,c in enumerate('GHIJ',1)}))
    if adapter=='CHARVET':
        if 'Sheet1' not in source['sheets']:raise ValueError('CHARVET Sheet1 is missing')
        return dict(sheet='Sheet1',start=9,end=115,columns=dict(date='A',time='B',load='C',pressure='D',mean='J',differential='K',**{f'g{i}':c for i,c in enumerate('FGHI',1)}))
    sheet=sheet or next(iter(source['sheets']))
    headers={str(c.get('value')).strip():re.sub(r'[0-9]+$','',ref) for ref,c in source['sheets'][sheet].items() if re.search(r'1$',ref) and re.sub(r'[A-Z]+','',ref)=='1'}
    return dict(sheet=sheet,start=2,end=max([int(re.sub('[A-Z]','',r)) for r in source['sheets'][sheet]] or [1]),
        columns={k:headers.get(k,'') for k in (*FIELDS,*(f'g{i}' for i in range(1,17))) if headers.get(k)})

def validate_mapping(source,config,count):
    if config['sheet'] not in source['sheets']:raise ValueError('Select a source sheet')
    if not 1<=int(count)<=16:raise ValueError('Gauge count must be 1..16')
    if not 1<=int(config['start'])<=int(config['end'])<=10000:raise ValueError('Select a source row range within 1..10000')
    columns=[c for c in config['columns'].values() if c]
    if any(not re.fullmatch('[A-Z]{1,3}',c) for c in columns) or len(columns)!=len(set(columns)):raise ValueError('Mappings must use unique Excel column letters')
    if not config['columns'].get('load') or not any(config['columns'].get(f'g{i}') for i in range(1,count+1)):
        raise ValueError('Map load and at least one raw gauge column')
    if any(config['columns'].get(f'g{i}') for i in range(count+1,17)):raise ValueError('Mapped gauges exceed declared channel count; review count or mapping')

def clock_text(raw):
    if raw in (None,''):return None,False
    text=str(raw).strip()
    try:
        number=Decimal(text)
        if not number.is_finite() or number<0:raise ValueError('Invalid Excel time')
        seconds=int(((number%1)*86400).to_integral_value())%86400
        return time(seconds//3600,seconds//60%60,seconds%60),number>=1
    except ArithmeticError:pass
    for fmt in ('%H:%M:%S.%f','%H:%M:%S','%H:%M','%I:%M%p','%I:%M %p','%I:%M:%S %p'):
        try:return datetime.strptime(text.upper(),fmt).time(),False
        except ValueError:pass
    try:
        parsed=datetime.fromisoformat(text)
        if parsed.utcoffset() is not None:raise ValueError('Offset-bearing timestamp needs explicit local date/time mapping; chronology uncertain')
        return parsed.time(),False
    except ValueError:raise ValueError('Ambiguous/unreadable time; amend explicitly') from None

def calendar(raw,epoch,date_format='iso'):
    if raw in (None,''):return None
    text=str(raw)
    try:
        result=date.fromisoformat(text[:10])
        return result if result.year>=1970 else None
    except ValueError:pass
    if date_format in ('dmy','mdy'):
        for pattern in (('%d/%m/%Y','%d/%m/%y') if date_format=='dmy' else ('%m/%d/%Y','%m/%d/%y')):
            try:return datetime.strptime(text,pattern).date()
            except ValueError:pass
    try:
        number=Decimal(text)
        if not number.is_finite() or number<25569:return None # intervals / Excel pseudo-dates are not real test dates
        return (date(1904,1,1) if epoch=='1904' else date(1899,12,30))+timedelta(days=int(number))
    except (ArithmeticError,ValueError,OverflowError):return None

def chronology(day,clock,epoch,zone,previous=None,date_format='iso'):
    warnings=[];stamp=None;local=None
    try:
        observed,rollover=clock_text(clock);actual=calendar(day,epoch,date_format)
        if rollover:warnings.append('EXCEL_TIME_ROLLOVER: serial day is retained; no automatic test-date rollover')
        if not observed or not actual:warnings.append('MISSING_DATE_TIME: real calendar date/time required for absolute chronology')
        else:
            local=datetime.combine(actual,observed);tz=ZoneInfo(zone)
            first=local.replace(tzinfo=tz,fold=0);second=local.replace(tzinfo=tz,fold=1)
            if first.utcoffset()!=second.utcoffset() or first.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)!=local:
                warnings.append('AMBIGUOUS_LOCAL_TIME: offset/date amendment required')
            else:stamp=first.astimezone(timezone.utc).isoformat()
        if previous and local and local<previous:
            warnings.append('TIME_REVERSED: possible missing midnight date or AM/PM inconsistency; no automatic repair');stamp=None
    except ValueError as error:warnings.append('AMBIGUOUS_TIME: '+str(error))
    return stamp,local,warnings

def source_flags(source,adapter,config):
    sheet=config['sheet'];flags=[]
    def add(code,refs,message):flags.append(dict(code=code,references=refs,message=message))
    if source.get('blocked_external_relationships'):add('EXTERNAL_LINKS_BLOCKED',source['blocked_external_relationships'],'External relationships retained as evidence only; never resolved, fetched or executed')
    if adapter=='Arowojobe':
        header=str(cell(source,sheet,'G5')['value'])
        sheet_id=re.search(r'P\d+',sheet.upper());header_id=re.search(r'P\d+',header.upper())
        if sheet_id and header_id and sheet_id.group()!=header_id.group():add('PILE_ID_CONFLICT',[sheet+'!G5'],f'Sheet {sheet_id.group()} versus header {header_id.group()}; target identity requires review')
        helper=cell(source,sheet,'F1');maximum=cell(source,sheet,'G6')
        if helper['value'] is not None:add('MAXIMUM_LABEL_REVIEW',[sheet+'!F1',sheet+'!G6'],f'ULT helper {helper["value"]} versus header {maximum["value"]}; neither establishes ultimate failure load')
        if any('loadvsettlement' in s.replace(' ','').lower() for s in source['sheets']):
            add('FIELD_CHART_SEPARATE',[sheet+'!G:J','loadVsettlement!M6:N23'],'Field readings and chart tables are separate evidence; values/identity may differ. Chart tables are not imported as raw gauges or attached automatically')
        add('PRESSURE_CALIBRATION_REVIEW',[sheet+'!D2',sheet+'!E10',sheet+'!E36'],'Source coefficient is used load-to-pressure; workbook bar and report MPa labels conflict. Confirm units/direction explicitly; no global coefficient')
        add('DATE_COLUMN_CONTEXT',[sheet+'!B10:B89'],'DATE contains interval-like values; no forward filling or interval-to-calendar conversion')
    if adapter=='CHARVET':
        b103=cell(source,sheet,'B103')
        if b103['value'] is not None:add('B103_AM_PM_REVIEW',[sheet+'!B102:B104'],f'B103 source value {b103["value"]}: reviewed source has 12:00am between 11:50am and 12:10pm; preserve original and require a decision')
        add('ROUNDED_DIFFERENTIAL_REVIEW',[sheet+'!J18',sheet+'!K24',sheet+'!K91'],'Source displayed/rounded differential and unloading sign can differ from exact raw-channel arithmetic; source values are retained separately')
    return flags
