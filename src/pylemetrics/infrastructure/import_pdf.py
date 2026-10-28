"""Immutable historical import summary; source formulas are printed, never executed."""
import io
import json
from collections import Counter
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle

def render_import_pdf(serialized):
    snapshot=json.loads(serialized);batch=snapshot['batch'];data=batch['data'];styles=getSampleStyleSheet()
    def p(text,style='BodyText'):return Paragraph(escape(str(text)),styles[style])
    story=[p('PyleMetrics - Historical import summary','Title'),p(snapshot['status'].upper(),'Heading2'),
        p(f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / generated {snapshot['generated_at']}"),p(snapshot['warning']),
        p(f"Import {batch['id']} v{batch['version']} / method {data['method_version']} / adapter {data['adapter']}"),
        p(f"Source: {data['source']['name']} / SHA256 {data['source']['sha256']}"),
        p(f"Target test ID {data['test_id']} / ingestion UTC {data['entered_at']} / operator {data['author']}"),
        p('Counts: '+', '.join(f'{k}: {v}' for k,v in Counter(r['status'] for r in data['rows']).items())),
        p('Review: '+data['review_note']),p('Chronology acknowledgement: '+(data['uncertainty_note'] or 'Real source dates supplied')),
        p(f"Gauge convention {data['options']['convention']} / positive {data['options']['positive_direction']} / units {data['options']['gauge_unit']} / baselines mm {data['options']['baselines_mm']}"),
        p(f"Reduced-channel policy: {data['options'].get('reduced_policy') or 'Not permitted'}"),
        p('Source formulas/caches are evidence, not recalculated workbook truth. Exact means use valid raw channels and the frozen import policy. Adjacent signed changes are not stage creep.'),
        p('Source discrepancies','Heading2')]
    for flag in data['flags']:story.append(p(flag['code']+' / '+', '.join(flag['references'])+': '+flag['message']))
    story.append(p('Observation review','Heading2'))
    rows=[[p('Source / status'),p('Time / load'),p('Derived mm'),p('Quality / amendments')]]
    for row in data['rows']:
        issues='; '.join(row['errors']+row['warnings']) or 'No row warnings'
        edits='; '.join(a['author']+': '+a['reason']+' / '+json.dumps(a['changes']) for a in row['amendments'])
        rows.append([p(row['key']+' / '+row['status']),p(f"{row.get('acquired_at') or row.get('chronology','unavailable')} / actual {row.get('actual_load_kn')} kN"),
            p(f"Mean {row.get('mean_mm')} / spread {row.get('spread_mm')} / n {row.get('denominator')} / source mean {row.get('source_mean')} / source differential {row.get('source_differential')} / exact contiguous-load change {row.get('contiguous_load_change_mm')} from {row.get('comparison_source_row')}"),p(issues+(' / AMENDMENT '+edits if edits else ''))])
    table=Table(rows,colWidths=[95,115,115,190],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfecef')),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#b5c5ce')),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
    story+=[Spacer(1,8),table]
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(40,25,f"PyleMetrics | historical import v{batch['version']} | {snapshot['status']} | Page {doc.page}")
    buffer=io.BytesIO();SimpleDocTemplate(buffer,rightMargin=40,leftMargin=40,topMargin=40,bottomMargin=45).build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
