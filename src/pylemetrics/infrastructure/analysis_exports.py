"""Figures and native XY tables from a registered immutable analysis snapshot."""
import csv
import io
import json
import textwrap
from xml.sax.saxutils import escape
import xlsxwriter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer
from reportlab.graphics.shapes import Drawing, Line, Circle, String, Group
from pylemetrics.engineering.curves import geometry

FIELDS=('view','group','cycle','branch','target_kn','id','x','y','load_source','complete','policy','x_label','y_label')


def svg(view,identity):
    g=geometry(view)
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="480" viewBox="0 0 760 480">', '<rect width="760" height="480" fill="white"/>']
    def text(x,y,value,size=11,anchor='middle'):
        parts.append(f'<text x="{x}" y="{y}" font-family="Arial" font-size="{size}" text-anchor="{anchor}" fill="#17334d">{escape(str(value))}</text>')
    for i,line in enumerate(textwrap.wrap(view['title'],100)):text(380,18+i*13,line,12)
    text(390,58 if view['x_top'] else 402,view['x_label'])
    parts.append(f'<text transform="translate(17 250) rotate(-90)" font-family="Arial" font-size="11" text-anchor="middle">{escape(view["y_label"])}</text>')
    for t in g['xticks']:
        parts.append(f'<path d="M{t["position"]} 90 V360" stroke="#dde5eb"/>')
        text(t['position'],82 if view['x_top'] else 378,t['value'])
    for t in g['yticks']:
        parts.append(f'<path d="M86 {t["position"]} H730" stroke="#dde5eb"/>')
        text(78,t['position']+4,t['value'],anchor='end')
    parts.append('<path d="M86 90 H730 V360 H86 Z" fill="none" stroke="#537085"/>')
    for s in g['series']:
        if s['line'] and len(s['points'])>1:
            coords=' '.join(f'{p["position"][0]},{p["position"][1]}' for p in s['points'])
            parts.append(f'<polyline points="{coords}" fill="none" stroke="{s["color"]}" stroke-width="1.6"'+(' stroke-dasharray="5 3"' if s['dash'] else '')+'/>')
        for p in s['points']:
            parts.append(f'<circle cx="{p["position"][0]}" cy="{p["position"][1]}" r="3" fill="{s["color"]}"><title>{escape(p["id"]+" / "+p["load_source"]+" / "+s["label"])}</title></circle>')
    if not any(s['points'] for s in g['series']):text(400,220,'No eligible observations / time evidence unavailable')
    for i,line in enumerate(textwrap.wrap(identity,115)):text(12,426+i*12,line,9,'start')
    text(12,468,'Straight segments only. Source IDs, selection policies and exact values are in the companion tables.',9,'start')
    return ('\n'.join(parts)+'</svg>').encode('utf-8')


def drawing(view):
    g=geometry(view); d=Drawing(760,440)
    def line(x1,y1,x2,y2,color='#dce5eb',dash=None):
        d.add(Line(x1,440-y1,x2,440-y2,strokeColor=colors.HexColor(color),strokeWidth=1,strokeDashArray=dash))
    def text(x,y,value,size=11,anchor='middle'):
        d.add(String(x,440-y,str(value),fontName='Helvetica',fontSize=size,textAnchor=anchor,fillColor=colors.HexColor('#17334d')))
    for i,title in enumerate(textwrap.wrap(view['title'],100)):text(380,18+i*13,title,12)
    text(390,58 if view['x_top'] else 402,view['x_label'])
    d.add(Group(String(0,0,view['y_label'],fontName='Helvetica',fontSize=11,textAnchor='middle'),transform=(0,1,-1,0,18,220)))
    for t in g['xticks']:
        line(t['position'],90,t['position'],360);text(t['position'],82 if view['x_top'] else 378,t['value'])
    for t in g['yticks']:
        line(86,t['position'],730,t['position']);text(78,t['position']+4,t['value'],anchor='end')
    for s in g['series']:
        points=s['points']
        if s['line']:
            for a,b in zip(points,points[1:]):line(*a['position'],*b['position'],s['color'],[5,3] if s['dash'] else None)
        for p in points:d.add(Circle(p['position'][0],440-p['position'][1],3,fillColor=colors.HexColor(s['color']),strokeColor=None))
    if not any(s['points'] for s in g['series']):text(400,220,'No eligible observations / time evidence unavailable')
    d.scale(.69,.69);d.width=524.4;d.height=303.6
    return d


def render_analysis_pdf(serialized):
    snapshot=json.loads(serialized);record=snapshot['analysis'];data=record['data']
    styles=getSampleStyleSheet();styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
    def p(value,style='BodyText'):return Paragraph(escape(str(value)),styles[style])
    identity=f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / {snapshot['status']}"
    story=[p('PyleMetrics - Analysis snapshot','Title'),p(identity),p(f"Analysis {record['id']} v{record['version']} / {data['name']}"),
           p(f"Reviewer {data['reviewer']} / {data['created_at']} / method {data['method_version']}"),p(data['review_reason']),
           p(f"Source {data['source']['id']} v{data['source']['version']} / {data['source']['data']['name']}"),
           p('Freshness at report generation: '+('STALE - '+ '; '.join(snapshot['freshness']['changes']) if snapshot['freshness']['stale'] else 'current against saved dependency versions')),
           p('Chronology: '+data['chronology']),p('Direct policy: '+data['policy'] if data['request'].get('direct') else 'Direct loading composite not selected'),
           p('Full curves retain chronological cycles, repeated loads and residual movement. No smoothing, baseline reset, acceptance or failure interpretation.'),
           p('Summary: '+json.dumps(data['summary'],sort_keys=True)),p('Warnings / limitations','Heading2')]
    for warning in data['warnings']:story.append(p(warning))
    story.append(p('Full selected point, original source, dependency, annotation and override records are retained in the immutable analysis activity. XLSX/CSV companions cite this report identity.'))
    for view in data['views']:
        story.extend([PageBreak(),p(view['title'],'Heading2'),drawing(view)])
        legend=list(dict.fromkeys(s['label'] for s in view['series']))
        story.append(p('Series: '+'; '.join(legend)))
        selected=[r for r in data['selected'] if r['view']==view['key']]
        if selected:
            table=[[p('Cycle / branch / stage'),p('Reading ID / selection'),p('Load kN / movement mm')]]
            for row in selected:
                table.append([p(f"{row['cycle']} / {row['branch']} / {row['group']}"),p(row['id']+' / '+row['policy']),p(row['x']+' / '+row['y']+' / '+row['load_source']+(' / provisional' if not row['complete'] else ''))])
            t=Table(table,colWidths=[110,270,144],repeatRows=1)
            t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfebef')),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#bdcbd3'))]))
            story.append(t)
        else:story.append(p('Every plotted point retains its source reading ID in the companion chart tables. Missing values break the path; missing timing slots are not zero deviation.'))
    story.extend([PageBreak(),p('Timing evidence at source cutoff','Heading2')])
    for row in data['timing']:
        story.append(p(json.dumps(row,sort_keys=True)))
    if not data['timing']:story.append(p('No physical target/slot evidence. Historical imports do not establish timing adherence.'))
    output=io.BytesIO()
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(35,22,f"PyleMetrics | {snapshot['status']} | {snapshot['report_id'][:8]} | Page {doc.page}")
    SimpleDocTemplate(output,pagesize=(595,842),leftMargin=35,rightMargin=35,topMargin=32,bottomMargin=35).build(story,onFirstPage=footer,onLaterPages=footer)
    return output.getvalue()


def export_analysis(snapshot,format,key='full'):
    record=snapshot['analysis'];data=record['data']
    identity=f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / {snapshot['status']} / analysis {record['id']} v{record['version']} / {data['method_version']}"
    if format=='svg':return svg(next(v for v in data['views'] if v['key']==key),identity)
    if format=='csv':
        stream=io.StringIO(newline='');fields=('report_id','report_revision','status','analysis_id','analysis_version','source_id','source_version',*FIELDS)
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in data['selected']:writer.writerow(dict(row,report_id=snapshot['report_id'],report_revision=snapshot['report_revision'],status=snapshot['status'],analysis_id=record['id'],analysis_version=record['version'],source_id=data['source']['id'],source_version=data['source']['version']))
        return stream.getvalue().encode('utf-8-sig')
    if format!='xlsx':raise ValueError('Select SVG, CSV or XLSX')
    stream=io.BytesIO()
    with xlsxwriter.Workbook(stream,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False}) as wb:
        header=wb.add_format({'bold':True,'bg_color':'#17334D','font_color':'white','text_wrap':True})
        exact=wb.add_format({'num_format':'@'});numeric=wb.add_format({'num_format':'0.000000'})
        meta=wb.add_worksheet('Snapshot');meta.set_column(0,0,110)
        lines=[identity,'Chronology: '+data['chronology'],'Direct: '+data['policy'] if data['request'].get('direct') else 'Direct not selected',
               'Frozen values. No recalculation. Excel chart numbers use 15-digit precision; exact text accompanies each number.',
               'Freshness at generation: '+json.dumps(snapshot['freshness']),json.dumps(data['summary']),*data['warnings']]
        lines += ['Source dependency versions: '+json.dumps(data['dependencies'],sort_keys=True),
                  'Request / reviewed overrides: '+json.dumps(data['request'],sort_keys=True)]
        index=0
        for line in lines:
            for chunk in (line[i:i+30000] for i in range(0,len(line),30000)):
                meta.write_string(index,0,chunk);index+=1
        selected=wb.add_worksheet('Selected Points');selected.write_row(0,0,FIELDS,header);selected.freeze_panes(1,0);selected.set_column(0,12,24);selected.set_column(5,5,45)
        for i,row in enumerate(data['selected'],1):selected.write_row(i,0,[str(row[f]) for f in FIELDS],exact)
        selected.autofilter(0,0,len(data['selected']),len(FIELDS)-1)
        sources=wb.add_worksheet('Source Rows');sources.set_column(0,0,45);sources.set_column(1,4,32)
        sources.write_row(0,0,['Reading ID','Source reference','Eligible','Source row JSON (chunked for Excel cell limit)','Continuation'],header)
        line=1
        for row in data['rows']:
            payload=json.dumps(row,sort_keys=True);chunks=textwrap.wrap(payload,30000,replace_whitespace=False,drop_whitespace=False)
            for n,chunk in enumerate(chunks):
                sources.write_row(line,0,[row['id'],row['source_ref'],str(row['eligible']),chunk,str(n+1)],exact);line+=1
        timing=wb.add_worksheet('Timing');timing.set_column(0,0,120)
        for i,row in enumerate(data['timing']):timing.write_string(i,0,json.dumps(row,sort_keys=True))
        for index,view in enumerate(data['views'],1):
            if sum(bool(s['points']) for s in view['series'])>255:
                raise ValueError('Excel limits a chart to 255 series. Export PDF/SVG for this dataset; the workbook was not saved.')
            ws=wb.add_worksheet(f'View {index}');ws.write_string(0,0,view['title']);ws.write_string(1,0,identity)
            ws.write_row(3,0,['Series','Reading ID',view['x_label'],view['y_label'],'Exact X','Exact Y','Load source'],header)
            ws.set_column(0,1,38);ws.set_column(2,6,25);ws.freeze_panes(4,2)
            chart=wb.add_chart({'type':'scatter','subtype':'straight_with_markers'});row=4;count=0
            for s in view['series']:
                start=row
                for point in s['points']:
                    ws.write_string(row,0,s['label']);ws.write_string(row,1,point['id'])
                    ws.write_number(row,2,float(point['x']),numeric);ws.write_number(row,3,float(point['y']),numeric)
                    ws.write_string(row,4,point['x'],exact);ws.write_string(row,5,point['y'],exact);ws.write_string(row,6,point['load_source']);row+=1
                if row>start:
                    line={'color':s['color'],'width':1.5,'dash_type':'dash' if s['dash'] else 'solid'} if s['line'] else {'none':True}
                    chart.add_series({'name':s['label'],'categories':[ws.name,start,2,row-1,2],'values':[ws.name,start,3,row-1,3],
                                      'line':line,'marker':{'type':'circle','size':4,'border':{'color':s['color']},'fill':{'color':s['color']}},'smooth':False});count+=1
            chart.set_title({'name':view['title']});chart.set_x_axis({'name':view['x_label'],'label_position':'low' if view['y_down'] or not view['x_top'] else 'high','crossing':'min'})
            chart.set_y_axis({'name':view['y_label'],'reverse':view['y_down'],'crossing':'min' if view['x_top'] or not view['y_down'] else 'max'})
            chart.set_legend({'none':True});chart.set_size({'width':800,'height':460})
            if count:ws.insert_chart('I4',chart)
            else:ws.write_string(4,0,'No eligible observations / time evidence unavailable')
            ws.set_landscape();ws.fit_to_pages(1,0);ws.repeat_rows(0,3)
    return stream.getvalue()
