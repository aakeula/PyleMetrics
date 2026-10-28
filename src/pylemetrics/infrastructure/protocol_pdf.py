"""Protocol export from an immutable report snapshot, shared with CSV output."""
import io
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

def render_protocol_pdf(serialized):
    snapshot=json.loads(serialized)
    record=snapshot["protocol"];data=record["data"]
    styles=getSampleStyleSheet()
    styles["BodyText"].fontSize=9
    styles["BodyText"].leading=12
    def p(value,style="BodyText"): return Paragraph(escape(str(value)),styles[style])
    story=[p("PyleMetrics - Protocol plan","Title"),p(snapshot["status"].upper(),"Heading2"),
           p(f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / {snapshot['generated_at']}"),
           p(f"Protocol {data['name']} / ID {record['id']} / version {record['version']} / configuration format {data['format_version']} / {data['status']}"),
           p(f"Related saved test ID: {data['test_id']} / reference SWL scale: {data['reference_swl_kn']} kN"),
           p(data["warning"]),p(data["basis"]),
           p(f"Maximum hold confirmed: {data['confirmed_maximum_minutes']} min. Basis: {data['confirmation_note']}"),
           p("Confirmed maximum-load holds: "+("; ".join(f"cycle {s['cycle']}: {float(s['target_kn']):g} kN / {float(s['hold_minutes']):g} min" for s in data["confirmed_peak_holds"]) or "No peak configured")),
           p(f"Maximum same-cycle turnaround: {data['max_turnaround_seconds']} seconds. Inter-cycle rest: {data['inter_cycle_rest_minutes']} minutes (separate)."),
           p("Turnaround runs from actual peak observation completion to actual unloading begun. Next target reached is a separate physical event."),
           p(f"Preview start: {data['preview_start']} / zone {data['timezone']}. No physical target timestamps are asserted."),
           p("Preview assumes immediate target changes. Physical loading duration is unknown; live deadlines start only when the operator confirms target reached. Rest is applied at cycle boundaries. Clock/sleep uncertainty requires explicit reconciliation."),Spacer(1,4*mm)]
    header=["Stage / cycle / branch","Target kN / hold min","Pattern / entered minutes","Resolved stage elapsed min","Resolved overall min / wall time"]
    rows=[[p(v) for v in header]]
    for row in snapshot["schedule"]:
        rows.append([p(f"{row['stage']} / {row['cycle']} / {row['branch']}"),
                     p(f"{row['target_kn']:g} / {row['hold_minutes']:g}"),
                     p(f"{row['pattern']}: {row['entered_intervals']}"),p(f"{row['stage_elapsed_seconds']/60:g}"),
                     p(f"{row['elapsed_seconds']/60:g} / {row['wall_time']}")])
    table=Table(rows,colWidths=[33*mm,25*mm,40*mm,25*mm,51*mm],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce9ed")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f5f8")]),
        ("GRID",(0,0),(-1,-1),.25,colors.HexColor("#b6c6d0")),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.append(table)
    story.append(p("Configuration notes","Heading2"))
    for index,stage in enumerate(data["stages"]):
        if stage["pattern_note"]: story.append(p(f"Stage {index+1}: {stage['pattern_note']}"))
    story += [p(f"Activity {snapshot['activity']['id']} / author {snapshot['activity']['author']} / entered {snapshot['activity']['entered_at']}"),
              p("Draft/reviewed plan and issued artifact status do not establish engineering approval. No readings or interpretations are generated.")]
    output=io.BytesIO()
    def footer(canvas,doc):
        canvas.setFont("Helvetica",8)
        canvas.drawString(18*mm,10*mm,f"PyleMetrics | {snapshot['status']} | Protocol v{record['version']} | Page {doc.page}")
    SimpleDocTemplate(output,pagesize=(210*mm,297*mm),leftMargin=18*mm,rightMargin=18*mm,
        topMargin=16*mm,bottomMargin=18*mm).build(story,onFirstPage=footer,onLaterPages=footer)
    return output.getvalue()
