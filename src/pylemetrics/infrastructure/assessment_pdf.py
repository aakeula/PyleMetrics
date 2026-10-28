"""Activity PDFs from frozen criteria/assessment/review snapshots only."""
import io
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer


def render_assessment_pdf(serialized):
    snapshot=json.loads(serialized);styles=getSampleStyleSheet();styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
    def p(value,style='BodyText'):return Paragraph(escape(str(value)),styles[style])
    def table(pairs):
        t=Table([[p(k),p(v if v is not None and v!='' else 'Not configured / unavailable')] for k,v in pairs],colWidths=[150,375],hAlign='LEFT')
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#dfeaf0')),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#bdccd6')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        return t
    title='Criteria registry activity' if snapshot['report_type']=='criteria' else 'Assessment and review activity'
    story=[p('PyleMetrics - '+title,'Title'),p(f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / {snapshot['status']} / {snapshot['generated_at']}"),
           p(f"Activity {snapshot['activity']['id']} / {snapshot['activity']['author']} / {snapshot['activity']['entered_at']}"),
           p('Local attribution and report issue are not authenticated engineering signatures or independent validation.'),Spacer(1,10)]
    def criterion(record):
        c=record['data'];story.extend([p(c['name'],'Heading2'),p(f"Criterion {record['id']} v{record['version']} / author {record['author']} / reason {record['reason']}"),table(list(c.items())),Spacer(1,10)])
    if snapshot['report_type']=='criteria':criterion(snapshot['criterion'])
    else:
        record=snapshot['assessment'];data=record['data'];review=snapshot.get('review');state=review['data']['status'] if review else 'draft'
        story += [p(data['name'],'Heading1'),p(f"Assessment {record['id']} v{record['version']} / method {data['method_version']}"),
                  p(f"Analysis {data['analysis']['id']} v{data['analysis']['version']} / source {data['analysis']['data']['source']['id']} v{data['analysis']['data']['source']['version']}"),
                  p('Freshness at generation: '+('STALE: '+'; '.join(snapshot['freshness']['changes']) if snapshot['freshness']['stale'] else 'saved dependencies current')),
                  p(f"Review state at selected cutoff: {state}. Current local review state at generation: {snapshot['current_review_status']}."),
                  p('Separate outcome dimensions','Heading2'),table([(k.replace('_',' ').title(),state if k=='review_status' else v) for k,v in data['dimensions'].items()]),
                  p('Satisfactory/unsatisfactory applies only to the configured applicable performance criteria. No overall test pass is inferred from a non-crossing diameter threshold.'),
                  table([('Maximum observed applied load (kN)',data['maximum_applied_load_kn']),('Ultimate failure load','Not established'),('Numerical validation',data['numerical_validation']),('Independent engineering validation',data['independent_validation'])])]
        if review:
            story.extend([p('Attributed review / issue record','Heading2'),table([(k,review['data'].get(k)) for k in ('assessment_id','assessment_version','status','previous_status','previous_review_id','role','note','local_attribution')]),p(f"Review {review['id']} / actor {review['author']} / {review['entered_at']}")])
        story.append(p('Generated deterministic comments - preserved verbatim','Heading2'))
        for text in data['generated_text'].split('\n\n'):story.append(p(text))
        story.extend([p('Analyst text - separate from generated comments','Heading2'),p(data['analyst_text'] or 'No analyst text entered'),
                      p('Qualitative interpretation - analyst attribution','Heading2'),p(data['qualitative_interpretation'] or 'No qualitative interpretation entered'),
                      p('Reference-report classification - comparison only','Heading2'),table(list(data['reference_classification'].items())),
                      p('Independent validation evidence reference - not verified by this application','Heading2'),p(data['independent_validation_reference'] or 'No independent validation evidence supplied')])
        story.append(p('Criterion result evidence','Heading2'))
        for result in data['criteria_results']:
            story.extend([p(result['name'],'Heading3'),table([(k,json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v) for k,v in result.items() if k!='narrative'])])
        if not data['criteria_results']:story.append(p('No criteria selected. Performance and failure interpretation remain not evaluated.'))
        story.append(p('Frozen criterion configurations','Heading2'))
        for c in data['criteria']:criterion(c)
    story.append(p('No online AI, automatic remedial design, tangent fit or exact ultimate capacity model is used. Missing evidence and unqualified methods remain explicit.'))
    output=io.BytesIO()
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(35,22,f"PyleMetrics | {snapshot['status']} | {snapshot['report_id'][:8]} | Page {doc.page}")
    SimpleDocTemplate(output,pagesize=(595,842),leftMargin=35,rightMargin=35,topMargin=32,bottomMargin=35).build(story,onFirstPage=footer,onLaterPages=footer)
    return output.getvalue()
