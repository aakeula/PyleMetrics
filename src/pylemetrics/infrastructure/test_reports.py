"""Paired printable exports. All inputs are one serialized, immutable report snapshot."""
import io
import json
import math
import textwrap
from datetime import datetime
from xml.sax.saxutils import escape
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer
from pylemetrics.infrastructure.analysis_exports import drawing

NAVY='#17334D'; TEAL='#087F83'


def identity(s):
    return f"Report {s['report_id']} / revision {s['report_revision']} / {s['status']} / {s['report_template']}"


def details(s):
    c=s['content'];a=c.get('analysis');assessment=c.get('assessment')
    values=[('Issue identity',identity(s)),('Generated UTC',s['generated_at']),('Activity cutoff',s['activity']['id']),
            ('Acquisition cutoff (latest known UTC)',c['acquisition_cutoff'] or 'UNKNOWN'),
            ('Unknown acquisition dates',c['unknown_acquisition_count']),('Timezone',c['project']['data']['timezone']),
            ('Coverage','PARTIAL - active test continues' if c['partial'] else 'Saved source cutoff only'),
            ('Review status at selected cutoff',c['review_status']),('Current review status at generation',s.get('current_review_status','not evaluated')),
            ('Reporting method',c['method_version']),('Source identity/version',f"{c['source']['id']} v{c['source']['version']}"),
            ('Analysis identity/version',f"{a['id']} v{a['version']} / {a['data']['method_version']}" if a else 'Unavailable - no saved analysis selected'),
            ('Precision','Frozen exact values retained in Source Records. Excel numeric precision is 15 significant digits.'),
            ('Formula policy','Cached arithmetic on exported normalized channels only; original source formulas are evidence text, never executed. Workbook edits do not change the app.'),
            ('Charts','Straight chronological segments; full path preserves unloading/reloading. Missing data break paths. Direct loading is a selected composite. Pale teal field cells mark saved full-curve endpoints.'),
            ('Engineering scope','Maximum applied load is not ultimate capacity. No automatic standards approval or acceptance.')]
    for key in ('project','pile','test'):
        record=c.get(key)
        if record:
            values.append((key.title()+' record',f"{record['id']} v{record['version']}"))
            values += [(f'{key.title()} / {k}',v) for k,v in record['data'].items()]
    values += [('Warning',w) for w in c['warnings']]
    if c.get('review'):
        review=c['review'];values.append(('Issue / review attribution',dict(id=review['id'],version=review['version'],author=review['author'],entered_at=review['entered_at'],role=review['data']['role'],note=review['data']['note'])))
    if assessment:
        d=assessment['data']
        values += [('Assessment identity/version/method',f"{assessment['id']} v{assessment['version']} / {d['method_version']}"),('Numerical checks',d.get('numeric_validation'))]
        values += [('Outcome / '+k,v) for k,v in d['dimensions'].items() if k!='review_status']
        for key in ('maximum_applied_load_kn','maximum_applied_load_reading_id','ultimate_failure_load_kn','generated_text','analyst_text','qualitative_interpretation','independent_validation','independent_validation_reference','reference_classification'):
            values.append((key,d.get(key)))
        values += [('Criterion',r) for r in d['criteria_results']]
        values += [('Deviation',r) for r in d['deviations']]
        if not d['criteria_results']:values.append(('Missing criteria','No criteria selected. Performance and failure interpretation are not evaluated.'))
    else:values.append(('Missing criteria / review','No saved assessment selected. Criteria, performance and failure interpretation are not evaluated.'))
    source=c['source']['data']
    values.append(('Execution protocol identity/version',f"{source['protocol_id']} v{source['protocol_version']}" if source.get('protocol_id') else 'Historical source; physical protocol not inferred'))
    return values


def audit(s):
    c=s['content'];values=[]
    values += [('Prior registered revision',r) for r in c['issue_history']]
    values += [('Configuration / '+k,v) for k,v in c['configuration'].items() if k!='capture']
    values += [('Capture configuration / '+k,v) for k,v in c['capture'].items()]
    if c['analysis']:
        values += [('Selection policy',c['analysis']['data']['policy']),('Selection / overrides',c['analysis']['data']['request']),('Dependencies',c['analysis']['data']['dependencies'])]
    values += [('Timing / slot',v) for v in c['timing']]
    values += [('Resolved protocol plan (nominal start)',v) for v in c.get('schedule',[])]
    if c['assessment']:values += [('Criterion configuration / version',v) for v in c['assessment']['data']['criteria']]
    if c['source']['kind']=='historical_import':
        d=c['source']['data']
        values += [('Historical import / '+k,v) for k,v in d.items() if k in ('options','mapping','adapter','amendments','decisions','review_reason')]
        values.append(('Original source identity', {k:v for k,v in d['source'].items() if k!='sheets'}))
    for e in c['source']['data'].get('events',[]):
        if e['kind']!='observation':values.append(('Physical / activity event',e))
    values += [('Attachment',a) for a in c['attachments']]
    values += [('Setup / criterion revision history',r) for r in c.get('setup_history',[])]
    values += [('Correction / source revision',dict(id=r['id'],version=r['version'],kind=r['kind'],reason=r['reason'],author=r['author'],acquired_at=r['acquired_at'],entered_at=r['entered_at'])) for r in c['records']]
    return values


def display(value):
    return 'Not recorded / not established' if value is None else json.dumps(value,ensure_ascii=False,sort_keys=True) if isinstance(value,(list,dict)) else str(value)


def recorded(value,missing='UNKNOWN'):
    return missing if value is None or value=='' else str(value)


def render_bundle(serialized):
    s=json.loads(serialized)
    return {'pdf':pdf(s),'xlsx':xlsx(s)}


def pdf(s):
    c=s['content'];styles=getSampleStyleSheet()
    styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
    styles.add(styles['BodyText'].clone('Small',fontSize=8,leading=10.5))
    def p(v,style='BodyText'):return Paragraph(escape(display(v)).replace('\n','<br/>'),styles[style])
    def table(data,widths):
        expanded=[];ranges={}
        for index,row in enumerate(data):
            chunks=[textwrap.wrap(display(v),max(80,int(width/4*20)),replace_whitespace=False,drop_whitespace=False) or [''] for v,width in zip(row,widths)]
            first=len(expanded)
            for part in range(max(map(len,chunks))):expanded.append([p(parts[part] if part<len(parts) else '', 'Small') for parts in chunks])
            ranges[index]=(first,len(expanded)-1)
        t=Table(expanded,colWidths=widths,repeatRows=1,hAlign='LEFT');t.report_row_ranges=ranges
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#deebef')),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#bdcbd3')),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4)]));return t
    def pair_table(values):
        rows=[['Item','Frozen value']]
        for k,v in values:
            for i,chunk in enumerate(textwrap.wrap(display(v),1400,replace_whitespace=False,drop_whitespace=False) or ['']):rows.append([k+(' (continued)' if i else ''),chunk])
        return table(rows,[190,580])
    story=[p('PyleMetrics - '+('Field sheet' if s['report_template']=='field' else 'Complete test report'),'Title'),p(identity(s)),p('SYNTHETIC DATA' if 'SYNTHETIC' in c['project']['data']['name'].upper() else c['project']['data']['name'],'Heading2')]
    if s['report_template']=='complete':
        story += [pair_table(details(s)[:18]),Spacer(1,12),p('Setup and review','Heading2'),pair_table(details(s)[18:])]
    else:
        metadata=details(s)[:12]
        for key in ('project','pile','test'):
            record=c.get(key)
            if record:metadata.append((key.title(),f"{record['data']['name']} / {record['id']} v{record['version']}"))
        t=(c.get('test') or {}).get('data',{})
        metadata += [('SWL / planned maximum (kN)',f"{t.get('swl_kn')} / {t.get('planned_max_kn')}"),('Methods / configuration',f"{c['method_version']} / {c['capture'].get('method_version','historical import')} / source {c['source']['id']} v{c['source']['version']}"),('Warnings',c['warnings']),('Assessment scope','See paired Results sheet for configured criteria, deviations and review attribution. Maximum load is not ultimate capacity.')]
        metadata += [('Gauge configuration',c['capture'].get('gauges',{}).get('data',{}).get('name','Historical source configuration')),
                     ('Equipment / calibration',(c['capture'].get('calibration') or {}).get('data',{}).get('name','Not selected; pressure-derived load unavailable'))]
        for label,key in (('Gauge revision','gauges'),('Calibration revision','calibration')):
            record=c['capture'].get(key)
            if record and record.get('id'):metadata.append((label,f"{record['id']} v{record['version']}"))
        metadata.append(details(s)[-1])
        story.append(pair_table(metadata))
    story += [PageBreak(),p('Field Record','Heading1'),p('Actual local acquisition date/time. Gauge columns are normalized movements; raw entries are retained in the paired workbook. Mean/change are frozen gross movement in mm. Highlighted endpoints refer to the selected saved analysis.')]
    n=max((len(r.get('movements_mm',[])) for r in c['rows']),default=4)
    # Bounded gauge groups keep large configurable channel counts readable on A4.
    for start in range(0,max(1,n),4):
        if start:story.extend([PageBreak(),p(f'Field Record - gauge channels {start+1} to {min(start+4,n)}','Heading1')])
        count=min(4,n-start);headers=['Date / time','Stage / load kN','Pressure / unit']+[f'G{i+1}\nmm' for i in range(start,start+count)]+['Mean\nmm','Change\nmm','Note / endpoint']
        widths=[100,95,65]+[45]*count+[55,55,120];widths[-1]+=770-sum(widths)
        data=[headers];last=None;highlight=[]
        for r in c['rows']:
            section=(r.get('cycle'),r.get('branch'),r.get('group'))
            if section!=last:data.append([f"Cycle {section[0]}",f"{section[1]} / {section[2]}"]+['']*(len(headers)-2));last=section
            means=r.get('movements_mm',[])
            data.append([r['local_acquired'].replace('T','\n',1) if r.get('local_acquired') else 'DATE UNKNOWN',f"Target {r.get('target_kn','?')} / actual {recorded(r.get('actual_load_kn'))}",f"{recorded(r.get('pressure_raw'),'-')} {r.get('pressure_unit') or ''}",*[means[i] if i<len(means) else None for i in range(start,start+count)],r.get('mean_mm'),r.get('change_mm'),('ENDPOINT / ' if r['endpoint'] else '')+r.get('notes','')+' '+r['flags']])
            if r['endpoint']:highlight.append(len(data)-1)
        t=table(data,widths)
        for row in highlight:
            first,last=t.report_row_ranges[row];t.setStyle(TableStyle([('BACKGROUND',(0,first),(-1,last),colors.HexColor('#e2f2ed'))]))
        story.append(t)
    story += [PageBreak(),p('Timing and provenance','Heading1')]
    story.append(p('Elapsed/interval values are derived from recorded UTC timestamps; clock/sleep uncertainty remains. Stage elapsed uses the recorded target anchor. Unknown chronology is not filled.'))
    timing=[['Reading / source','Acquired UTC / entered UTC','UTC elapsed / interval / stage / late (s) / due UTC']]
    for r in c['rows']:
        timing.append([r['id']+' / '+r.get('source_ref',''),f"{r.get('acquired_at')} / {r.get('entered_at')}",f"{r.get('elapsed_seconds')} / {r.get('interval_seconds')} / {r.get('stage_elapsed_seconds')} / {r.get('lateness_seconds')} / {r.get('due_utc')}"])
    story.append(table(timing,[275,240,255]))
    if s['report_template']=='complete':
        analysis=c['analysis']
        for key in ('full','direct'):
            story += [PageBreak(),p('Load-Settlement' if key=='full' else 'Direct Loading','Heading1')]
            view=next((v for v in analysis['data']['views'] if v['key']==key),None) if analysis else None
            if view:
                story += [drawing(view),p(analysis['data']['chronology']),p(analysis['data']['policy'] if key=='direct' else 'Chronological endpoints; separate cycles, unloading/reloading and residuals preserved.')]
                selected=[r for r in analysis['data']['selected'] if r['view']==key]
                story += [table([['Cycle / stage / branch','Reading ID / policy','Load kN / mean mm / source'],*[[f"{r['cycle']} / {r['group']} / {r['branch']}",r['id']+' / '+r['policy'],f"{r['x']} / {r['y']} / {r['load_source']}"] for r in selected]],[170,360,240])]
            else:story.append(p('Unavailable: no saved analysis / direct loading composite selected. No curve has been inferred.'))
        story += [PageBreak(),p('Original gauge entries','Heading1'),p('Raw values retain their acquisition convention and unit. Normalized movements use the frozen calibration/baselines; no baseline reset between cycles. Exact source values and formulas/caches remain in the paired Source Records sheet.')]
        raw=[['Reading ID','Raw unit / channel group','Original raw values','Convention / exclusion / policy']]
        settings=(c['capture'].get('gauges') or {}).get('data',{})
        for r in c['rows']:
            values=r.get('raw',[])
            for first in range(0,len(values),4):
                raw.append([r['id'],f"{r.get('gauge_unit','mm')} / {first+1}-{min(first+4,len(values))}",values[first:first+4],settings.get('convention','source convention')+' / '+r.get('exclusion_reason','')+' / '+r.get('policy','')])
        story.append(table(raw,[220,120,210,220]))
    if s['report_template']=='field':
        output=io.BytesIO()
        def footer(canvas,doc):
            canvas.setFont('Helvetica',8);canvas.drawString(35,20,f"PyleMetrics | {s['status']} | {s['report_id']} | r{s['report_revision']} | Page {doc.page}")
        SimpleDocTemplate(output,pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=30,bottomMargin=35).build(story,onFirstPage=footer,onLaterPages=footer)
        return output.getvalue()
    story += [PageBreak(),p('Protocol & Audit','Heading1')]
    # Split long evidence paragraphs into bounded rows so no row exceeds a page.
    data=[['Evidence / configuration','Frozen value']]
    for k,v in audit(s):
        text=display(v)
        for i,chunk in enumerate(textwrap.wrap(text,1400,replace_whitespace=False,drop_whitespace=False) or ['']):data.append([k+(' (continued)' if i else ''),chunk])
    story.append(table(data,[190,580]))
    output=io.BytesIO()
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(35,20,f"PyleMetrics | {s['status']} | {s['report_id']} | r{s['report_revision']} | Page {doc.page}")
    SimpleDocTemplate(output,pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=30,bottomMargin=35).build(story,onFirstPage=footer,onLaterPages=footer)
    return output.getvalue()


def xlsx(s):
    c=s['content'];stream=io.BytesIO()
    with xlsxwriter.Workbook(stream,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False,'remove_timezone':True}) as wb:
        wb.set_calc_mode('manual')
        head=wb.add_format({'bold':True,'font_color':'white','bg_color':NAVY,'text_wrap':True,'font_size':10})
        body=wb.add_format({'font_size':10,'text_wrap':True,'valign':'top'})
        num=wb.add_format({'font_size':10,'num_format':'0.000000','valign':'top'})
        endpoint=wb.add_format({'font_size':10,'num_format':'0.000000','bg_color':'#e2f2ed','valign':'top'})
        date=wb.add_format({'font_size':10,'num_format':'yyyy-mm-dd hh:mm:ss','valign':'top'})
        def sheet(name):
            ws=wb.add_worksheet(name);ws.hide_gridlines(2);ws.set_landscape();ws.set_paper(9);ws.fit_to_pages(1,0);ws.set_margins(.3,.3,.4,.4)
            ws.set_header('&L&9PyleMetrics&R&9'+s['status'],{'margin':.1});ws.set_footer('&L'+s['report_id'][:8]+f" / r{s['report_revision']}"+'&RPage &P of &N',{'margin':.15})
            ws.merge_range(0,0,0,7,name,head);ws.merge_range(1,0,1,7,identity(s),body);ws.set_row(1,32)
            ws.merge_range(2,0,2,7,'Cutoff: '+str(c['acquisition_cutoff'])+' / '+c['project']['data']['timezone']+(' / PARTIAL ACTIVE TEST' if c['partial'] else ''),body)
            ws.set_row(2,30);ws.repeat_rows(0,3);ws.freeze_panes(4,0)
            return ws
        def numeric(ws,r,col,v,fmt=num):
            if v is not None and v!='':
                try:value=float(v)
                except (ValueError,TypeError):ws.write_string(r,col,str(v),body);return
                if not math.isfinite(value):ws.write_string(r,col,str(v),body);return
                ws.write_number(r,col,value,fmt)
        def pairs(name,values):
            ws=sheet(name);ws.set_column(0,0,32);ws.set_column(1,7,12)
            ws.write(3,0,'Item',head);ws.merge_range(3,1,3,7,'Frozen value',head);row=4
            for k,v in values:
                chunks=textwrap.wrap(display(v),600,replace_whitespace=False,drop_whitespace=False) or ['']
                for i,chunk in enumerate(chunks):
                    ws.write_string(row,0,k+(' (continued)' if i else ''),body);ws.merge_range(row,1,row,7,chunk,body)
                    ws.set_row(row,max(30,15*math.ceil(len(chunk)/95)));row+=1
            ws.print_area(0,0,max(4,row-1),7);return ws
        gauge_count=max((len(r.get('movements_mm',[])) for r in c['rows']),default=4)
        n=min(4,max(1,gauge_count))
        ws=sheet('Field Record')
        gauge=sheet('Gauge Record');gauge.set_column(0,0,28);gauge.set_column(1,1,10);gauge.set_column(2,7,16)
        gauge.write_row(3,0,['Reading ID','Channel','Raw value','Raw unit','Baseline mm','Convention / sign','Policy / exclusion','Movement mm'],head);gauge.set_row(3,38)
        gauge_ranges={};gline=4;settings=(c['capture'].get('gauges') or {}).get('data',{})
        for r in c['rows']:
            first=gline
            for i,v in enumerate(r.get('movements_mm',[])):
                channel=(settings.get('channels') or [{}]*gauge_count)[i]
                gauge.write_row(gline,0,[r['id'],i+1],body)
                raw=r.get('raw',[]);numeric(gauge,gline,2,raw[i] if i<len(raw) else None)
                gauge.write_string(gline,3,r.get('gauge_unit','mm'),body);numeric(gauge,gline,4,channel.get('baseline_mm'))
                gauge.write_string(gline,5,settings.get('convention','source convention')+' / '+settings.get('positive_direction','source sign'),body)
                gauge.write_string(gline,6,r.get('policy','')+' / '+r.get('exclusion_reason',''),body);numeric(gauge,gline,7,v);gauge.set_row(gline,48);gline+=1
            gauge_ranges[r['id']]=(first+1,gline)
        gauge.print_area(0,0,max(4,gline-1),7)
        ws.set_column(0,0,22);ws.set_column(1,2,10);ws.set_column(3,4,10);ws.set_column(5,5,16);ws.set_column(6,6+n-1,10);ws.set_column(6+n,8+n,12)
        headers=['Acquired local','Cycle / stage','Branch','Target kN','Actual kN','Pressure / unit']+[f'G{i+1} movement mm' for i in range(n)]+['Mean all valid mm','Change mm','% SWL']
        ws.write_row(3,0,headers,head);ws.set_row(3,34);ws.freeze_panes(4,3)
        test=(c.get('test') or {}).get('data',{});row=4;last=None
        source_rows=[]
        for r in c['rows']:
            section=(r.get('cycle'),r.get('branch'),r.get('group'))
            if section!=last:
                ws.merge_range(row,0,row,len(headers)-1,f"Cycle {section[0]} / {section[1]} / stage {section[2]}",head);row+=1;last=section
            fmt=endpoint if r['endpoint'] else num
            if r.get('local_acquired'):ws.write_datetime(row,0,datetime.fromisoformat(r['local_acquired']).replace(tzinfo=None),date)
            else:ws.write_string(row,0,'DATE UNKNOWN',body)
            ws.write_row(row,1,[f"{r.get('cycle')} / {r.get('group')}",r.get('branch','')],body)
            numeric(ws,row,3,r.get('target_kn'),fmt);numeric(ws,row,4,r.get('actual_load_kn'),fmt)
            ws.write_string(row,5,f"{recorded(r.get('pressure_raw'),'-')} {r.get('pressure_unit') or ''}",body)
            movements=r.get('movements_mm',[])
            for i,v in enumerate(movements[:n]):numeric(ws,row,6+i,v,fmt)
            mean=r.get('mean_mm');end=xl_col_to_name(5+n);line=row+1
            if mean is not None:
                gauge_first,gauge_last=gauge_ranges[r['id']]
                formula=f'=AVERAGE(G{line}:{end}{line})' if gauge_count<=4 else f"=AVERAGE('Gauge Record'!H{gauge_first}:H{gauge_last})"
                ws.write_formula(row,6+n,formula,fmt,float(mean))
            numeric(ws,row,7+n,r.get('change_mm'),fmt)
            if r.get('actual_load_kn') is not None and test.get('swl_kn') and float(test['swl_kn'])>0:
                ws.write_formula(row,8+n,f'=E{line}/{test["swl_kn"]}*100',fmt,float(r['actual_load_kn'])/float(test['swl_kn'])*100)
            ws.set_row(row,32)
            source_rows.append((row,r));row+=1
        ws.print_area(0,0,max(4,row-1),len(headers)-1)
        timing=sheet('Timing & Lineage');timing.set_column(0,0,26);timing.set_column(1,2,23);timing.set_column(3,7,13)
        timing.write_row(3,0,['Reading ID','Acquired UTC','Entered UTC','UTC elapsed s','UTC interval s','UTC stage elapsed s','Lateness s','Due UTC (text)'],head);timing.set_row(3,36)
        for row,r in enumerate(c['rows'],4):
            timing.write_string(row,0,r['id'],body)
            for col,key in ((1,'acquired_at'),(2,'entered_at')):
                if r.get(key):
                    from datetime import timezone
                    timing.write_datetime(row,col,datetime.fromisoformat(r[key]).astimezone(timezone.utc).replace(tzinfo=None),date)
                else:timing.write_string(row,col,'UNKNOWN',body)
            for col,key in enumerate(('elapsed_seconds','interval_seconds','stage_elapsed_seconds','lateness_seconds'),3):numeric(timing,row,col,r.get(key))
            timing.write_string(row,7,r.get('due_utc') or 'not recorded',body);timing.set_row(row,42)
        timing.print_area(0,0,max(4,len(c['rows'])+3),7)
        pairs('Results',details(s))
        pairs('Protocol & Audit',audit(s))
        evidence=[]
        for _,r in source_rows:
            evidence.append(('Reading '+r['id'],dict(source_ref=r.get('source_ref'),endpoint=r['endpoint'],acquired_at=r.get('acquired_at'),entered_at=r.get('entered_at'),elapsed_seconds=r.get('elapsed_seconds'),interval_seconds=r.get('interval_seconds'),stage_elapsed_seconds=r.get('stage_elapsed_seconds'),due_utc=r.get('due_utc'),lateness_seconds=r.get('lateness_seconds'),notes=r.get('notes'),flags=r['flags'],raw=r.get('raw'),movements_mm=r.get('movements_mm'),mean_mm=r.get('mean_mm'),change_mm=r.get('change_mm'),load_source=r.get('load_source'),source_record=r.get('source_record'))))
        if c['analysis']:evidence += [('Point selection / reviewed policy',r) for r in c['analysis']['data']['selected']]
        pairs('Source Records',evidence)
        analysis=c['analysis']
        for key,name in (('full','Load-Settlement'),('direct','Direct Loading')):
            ws=sheet(name);ws.set_column(0,1,24);ws.set_column(2,3,16);ws.set_column(4,7,16)
            view=next((v for v in analysis['data']['views'] if v['key']==key),None) if analysis else None
            if not view:
                ws.merge_range(4,0,5,7,'Unavailable - no saved analysis / direct composite selected. No curve inferred.',body);ws.print_area(0,0,6,7);continue
            selected=[r for r in analysis['data']['selected'] if r['view']==key]
            ws.merge_range(28,0,29,7,analysis['data']['policy'] if key=='direct' else 'Latest valid stage endpoints unless reviewed overrides are marked. Chronological loading / unloading / reloading; repeated loads and residual movement retained.',body)
            ws.write_row(30,0,['Cycle / stage','Reading ID','Load kN','Mean mm','Branch / override','Load source','Exact X','Exact Y'],head)
            row=31
            for r in selected:
                ws.write_row(row,0,[f"{r['cycle']} / {r['group']}",r['id']],body);numeric(ws,row,2,r['x']);numeric(ws,row,3,r['y'])
                branch=r['branch']+(' / REVIEWED OVERRIDE; full policy in Source Records' if 'override' in r['policy'] else '')
                ws.write_row(row,4,[branch,r['load_source'],r['x'],r['y']],body);ws.set_row(row,max(42,15*math.ceil(len(branch)/16)));row+=1
            row+=2;ws.write_row(row,0,['Series','Reading ID',view['x_label'],view['y_label'],'Exact X','Exact Y','Load source'],head);ws.set_row(row,34);row+=1
            chart=wb.add_chart({'type':'scatter','subtype':'straight_with_markers'});count=0
            if sum(bool(v['points']) for v in view['series'])>255:raise ValueError('Excel chart exceeds 255 series; no report bundle published')
            for series in view['series']:
                first=row
                for point in series['points']:
                    ws.write_row(row,0,[series['label'],point['id']],body);numeric(ws,row,2,point['x']);numeric(ws,row,3,point['y']);ws.write_row(row,4,[point['x'],point['y'],point['load_source']],body);ws.set_row(row,30);row+=1
                if row>first:
                    chart.add_series(dict(name=series['label'],categories=[name,first,2,row-1,2],values=[name,first,3,row-1,3],line={'color':series['color'],'width':1.5} if series['line'] else {'none':True},marker={'type':'circle','size':5},smooth=False));count+=1
            # With reversed settlement, low-value-side labels are physically at the top.
            chart.set_title({'name':view['title']});chart.set_x_axis({'name':view['x_label'],'label_position':'low','crossing':'min','num_format':'General'});chart.set_y_axis({'name':view['y_label'],'reverse':True,'crossing':'min','num_format':'General'});chart.set_legend({'none':True});chart.set_size({'width':940,'height':465})
            if count:ws.insert_chart('A5',chart)
            else:ws.write_string(4,0,'No eligible selected observations',body)
            ws.set_h_pagebreaks([30]);ws.print_area(0,0,max(row-1,30),7)
    return stream.getvalue()
