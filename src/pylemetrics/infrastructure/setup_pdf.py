"""PDF renderer: consumes a serialized activity snapshot, never queries SQLite."""
import io
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

LABELS = {"swl_kn":"SWL (kN)","planned_max_kn":"Planned maximum test load (kN)",
          "actual_load_kn":"Actual applied load (kN)","interpreted_failure_kn":"Interpreted failure load (kN)",
          "diameter_mm":"Diameter (mm)","length_m":"Length (m)","baseline_mm":"Baseline (mm)",
    "resolution_mm":"Resolution (mm)","capacity_kn":"Equipment capacity (kN)"}

def render_setup_pdf(serialized):
    snapshot = json.loads(serialized)
    if snapshot.get('report_template'):
        from pylemetrics.infrastructure.test_reports import render_bundle
        return render_bundle(serialized)
    if snapshot.get('report_type') in ('criteria','assessment'):
        from pylemetrics.infrastructure.assessment_pdf import render_assessment_pdf
        return render_assessment_pdf(serialized)
    if snapshot.get('report_type')=='analysis':
        from pylemetrics.infrastructure.analysis_exports import render_analysis_pdf
        return render_analysis_pdf(serialized)
    if snapshot.get('report_type')=='historical_import':
        from pylemetrics.infrastructure.import_pdf import render_import_pdf
        return render_import_pdf(serialized)
    if snapshot.get("report_type")=="capture":
        from pylemetrics.infrastructure.capture_pdf import render_capture_pdf
        return render_capture_pdf(serialized)
    if snapshot.get("report_type") == "protocol":
        from pylemetrics.infrastructure.protocol_pdf import render_protocol_pdf
        return render_protocol_pdf(serialized)
    activity = snapshot["activity"]
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    def paragraph(value, style=body):
        return Paragraph(escape(str(value)), style)
    story = [paragraph("PyleMetrics - Setup activity", styles["Title"]),
             paragraph(snapshot["status"].upper(),styles["Heading2"]),
             paragraph(f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / generated {snapshot['generated_at']}"),
             paragraph(snapshot["warning"]), Spacer(1,8*mm)]
    for key in ("id","kind","author","reason","acquired_at","entered_at","timezone"):
        story.append(paragraph(f"{key.replace('_',' ').title()}: {activity[key]}"))
    story.append(Spacer(1,5*mm))
    records = activity["snapshot"]["records"]
    identity = {record["id"]:record["data"]["name"] for record in records}
    for record in records:
        heading=paragraph(f"{record['kind'].title()}: {record['data']['name']} / revision {record['version']}", styles["Heading2"])
        record_id=paragraph(f"Record ID: {record['id']}")
        if record['kind'] in ('criteria','assessment','assessment_review'):
            story.extend([heading,record_id,paragraph('Versioned criterion/assessment/review evidence. Use its dedicated activity report for limits, selections, separate outcomes and attributed comments.'),Spacer(1,5*mm)])
            continue
        if record['kind']=='analysis':
            story.extend([heading,record_id,paragraph(f"Immutable analysis / {record['data']['method_version']} / source {record['data']['source']['id']} v{record['data']['source']['version']}. See dedicated analysis report for figures and selected points."),Spacer(1,5*mm)])
            continue
        if record['kind']=='historical_import':
            # Setup reports cite the import cutoff; the dedicated provider owns its rows.
            source=record['data']['source']
            story.extend([heading,record_id,paragraph(f"Historical source: {source['name']} / SHA256 {source['sha256']}"),
                          paragraph(f"{record['data'].get('row_count',len(record['data'].get('rows',[])))} reviewed source rows. Detailed cells, decisions and amendments are in the historical import activity report."),Spacer(1,5*mm)])
            continue
        rows=[[paragraph("Field"),paragraph("Saved value")]]
        for key,value in record["data"].items():
            if key == "channels":
                for channel in value:
                    rows.append([paragraph("Gauge " + channel["name"]), paragraph(f"Resolution {channel['resolution_mm']} mm; baseline " + ("missing" if channel['baseline_mm'] is None else str(channel['baseline_mm'])+" mm"))])
            else:
                if key == "direction":
                    value={"pressure_to_load":"Pressure to load","load_to_pressure":"Load to pressure"}.get(value,value)
                if key.endswith("_id"):
                    value = identity.get(value, value)
                if value is None or value == "":
                    value = "Not recorded / unavailable"
                rows.append([paragraph(LABELS.get(key,key.replace('_',' ').title())),paragraph(value)])
        table=Table(rows,colWidths=[58*mm,112*mm],hAlign="LEFT",repeatRows=1)
        table.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"), ("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e4ecf3")),("GRID",(0,0),(-1,-1),.3,colors.HexColor("#bccbd5")),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
        story.append(KeepTogether([heading,record_id,table,Spacer(1,4*mm)]))
    story.append(paragraph("Evidence at activity cutoff",styles["Heading2"]))
    for attachment in activity["snapshot"]["attachments"]:
        story.append(paragraph(f"{attachment['name']} / SHA256 {attachment['sha256']}"))
    if not activity["snapshot"]["attachments"]:
        story.append(paragraph("No evidence attached at this activity cutoff."))
    story.append(paragraph("Missing baselines/calibration or reviewed criteria remain missing. Setup is not authorization to conduct a physical test.",body))
    buffer=io.BytesIO()
    def footer(canvas, document):
        canvas.setFont("Helvetica",8)
        canvas.drawString(20*mm,12*mm,f"PyleMetrics | {snapshot['status']} | Activity {activity['id'][:8]} | Page {document.page}")
    SimpleDocTemplate(buffer,pagesize=(210*mm,297*mm),leftMargin=20*mm,rightMargin=20*mm,
                      topMargin=18*mm,bottomMargin=20*mm).build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
