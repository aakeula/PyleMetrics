"""Immutable captured-activity PDF. Values are saved arithmetic, not fresh calculations."""
import io
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether

def render_capture_pdf(serialized):
    snapshot=json.loads(serialized);record=snapshot["execution"];execution=record["data"];config=execution["configuration"]
    styles=getSampleStyleSheet();styles["BodyText"].fontSize=9;styles["BodyText"].leading=12
    def p(value,style="BodyText"):return Paragraph(escape(str(value)),styles[style])
    story=[p("PyleMetrics - Capture activity","Title"),p(snapshot["status"].upper(),"Heading2"),
        p(f"Report {snapshot['report_id']} / revision {snapshot['report_revision']} / {snapshot['generated_at']}"),
        p(snapshot["warning"]),p(f"Execution {record['id']} v{record['version']} / protocol {execution['protocol_id']} v{execution['protocol_version']}"),
        p(f"{config['name']} / timezone {config['timezone']} / turnaround limit {config['max_turnaround_seconds']} s"),
        p("Target is planned load. Measured load and pressure-derived load retain their declared sources. Rates compare compatible channels within a stage; no cross-stage creep interpretation."),
        p("Corrections preserve earlier observations and their arithmetic. Later stored comparisons are not silently recomputed after a correction; review their cited comparison IDs."),Spacer(1,4*mm)]
    capture=config.get("capture",{})
    if capture:
        gauges=capture["gauges"]
        story += [p(f"Gauge setup {gauges['id']} v{gauges['version']} / {gauges['data']['convention']} / positive {gauges['data']['positive_direction']}"),
            p(f"Reduced-channel policy: {capture['policy'] or 'Not enabled'} / method {capture['method_version']}"),
            p("Frozen baselines (mm): "+", ".join(f"{c['name']}: {c['baseline_mm']}" for c in gauges['data']['channels']))]
        calibration=capture.get("calibration")
        if calibration:
            cal=calibration["data"]
            story.append(p(f"Calibration {cal['name']} / {calibration['id']} v{calibration['version']}: {cal['direction'].replace('_',' ')}. {cal['output_unit']} = {cal['coefficient']} x {cal['input_unit']} + {cal['offset']}; valid input {cal['range_min']} to {cal['range_max']} {cal['input_unit']}."))
        else:story.append(p("No calibration selected; pressure is retained without inferred load."))
    events=execution["events"];superseded={e["observation"].get("supersedes") for e in events if e.get("observation")}
    for event in events:
        reading=event.get("observation")
        if not reading:continue
        state="SUPERSEDED - retained" if reading["id"] in superseded else "Current observation"
        blocks=[p(f"Stage {reading['stage']} / cycle {reading['cycle']} / {state}","Heading2"),
            p(f"Reading {reading['id']} / correction of {reading.get('supersedes') or 'none'} / author {reading['author']}"),
            p(f"Acquired {reading['acquired_at']} / entered {reading['entered_at']}"),
            p(f"Target {reading['target_kn']} kN / actual {reading['actual_load_kn']} kN ({reading['load_source']}) / pressure {reading['pressure_raw']} {reading['pressure_unit']}"),
            p(f"Raw measured load: {reading['actual_load_raw']} {reading['load_unit']} / calibration-derived load: {reading['calculated_load_kn']} kN"),
            p(f"Slot {reading['slot']} / due {reading['due_utc']} / lateness {reading['lateness_seconds']} s"),
            p(f"Raw gauges ({reading['gauge_unit']}): {reading['raw']} / excluded indices {reading['excluded']} / reason {reading['exclusion_reason']}"),
            p(f"Normalized movements (mm): {reading['movements_mm']}"),
            p(f"Mean {reading['mean_mm']} mm / spread {reading['spread_mm']} mm / denominator {reading['denominator']} / channels {reading['used']}"),
            p(f"Signed change {reading['change_mm']} mm / within-stage rate {reading['rate_mm_per_min']} mm/min / stage increment {reading['stage_increment_mm']} mm / comparison {reading['comparison_reading_id']}"),
            p("Notes: "+reading["notes"]),p("Warnings: "+("; ".join(reading["warnings"]) or "None recorded")),Spacer(1,4*mm)]
        story.append(KeepTogether(blocks))
    story.append(p("Physical events and timing/recovery evidence","Heading2"))
    rows=[[p("Event / stage"),p("UTC physical / entry stamp"),p("Operator note")]]
    for event in events:
        if event["kind"]=="observation":continue
        rows.append([p(f"{event['kind']} / cycle {event['cycle']} stage {event['stage']}"),
            p(f"{(event.get('physical_stamp') or event['stamp'])['utc']} / entered {event['stamp']['utc']}"),p(event["note"])])
    table=Table(rows,colWidths=[44*mm,62*mm,68*mm],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),.25,colors.HexColor("#bccbd5")),
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce9ed")),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.append(table)
    # Replay for procedural deviation evidence; no clocks or new measurements are consulted.
    from pylemetrics.application.protocols import Execution
    from pylemetrics.domain.timing import FakeClock
    replay=Execution(FakeClock(),lambda e:None,config,execution["protocol_id"],execution["protocol_version"],events)
    for index,event in enumerate(replay.state.events):
        if event.kind=="unloading_begun":
            peak=next((e for e in reversed(replay.state.events[:index]) if e.kind=="peak_observation_complete" and e.cycle==event.cycle),None)
            if peak:
                from pylemetrics.domain.timing import elapsed
                seconds,warning=elapsed(peak.physical_stamp or peak.stamp,event.physical_stamp or event.stamp)
                story.append(p(f"Cycle {event.cycle} peak-complete to unloading-begun: {seconds} s / limit {config['max_turnaround_seconds']} s / "+
                    (warning or ("PROCEDURAL DEVIATION" if seconds>float(config['max_turnaround_seconds']) else "Within configured turnaround"))+". Not a geotechnical failure judgement."))
    story.append(p(f"Saved execution state: {replay.state.state}. Acquisition cutoff activity: {snapshot['activity']['id']}. No timers run while this application is closed."))
    buffer=io.BytesIO()
    def footer(canvas,doc):
        canvas.setFont("Helvetica",8);canvas.drawString(18*mm,10*mm,f"PyleMetrics | {snapshot['status']} | Capture v{record['version']} | Page {doc.page}")
    SimpleDocTemplate(buffer,pagesize=(210*mm,297*mm),leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=18*mm).build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
