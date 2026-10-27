from pathlib import Path
import numpy as np
import xlsxwriter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from pylemetrics.domain.snapshot import SpikeSnapshot

def export_spike(destination: Path):
    destination.mkdir(parents=True, exist_ok=True)
    snapshot = SpikeSnapshot()
    # Packaging arithmetic only: this is not the production settlement kernel.
    mean = float(np.mean(snapshot.gauges))
    workbook = xlsxwriter.Workbook(destination / "synthetic-spike.xlsx")
    sheet = workbook.add_worksheet("Synthetic")
    number = workbook.add_format({"num_format": "0.000", "border": 1})
    sheet.write(0, 0, "SYNTHETIC - packaging spike only")
    sheet.write(1, 0, snapshot.identity)
    sheet.write_row(3, 0, ["Load (kN)", "Movement (mm)"])
    for row, point in enumerate(snapshot.points, 4):
        sheet.write_row(row, 0, point, number)
    sheet.write_row(10, 0, ["Gauge 1 (mm)", "Gauge 2 (mm)", "Gauge 3 (mm)", "Gauge 4 (mm)", "Mean (mm)"])
    sheet.write_row(11, 0, snapshot.gauges, number)
    sheet.write_formula(11, 4, "=AVERAGE(A12:D12)", number, mean)
    chart = workbook.add_chart({"type": "scatter", "subtype": "straight_with_markers"})
    chart.add_series({"name": "Synthetic chronological path", "categories": "=Synthetic!$A$5:$A$9", "values": "=Synthetic!$B$5:$B$9"})
    chart.set_title({"name": "SYNTHETIC - no engineering interpretation"})
    chart.set_x_axis({"name": "Load (kN)", "position_axis": "on_tick", "label_position": "high"})
    chart.set_y_axis({"name": "Movement (mm)", "reverse": True, "crossing": 0})
    sheet.insert_chart("A15", chart)
    sheet.set_column("A:E", 19)
    sheet.set_landscape()
    sheet.set_paper(9)
    sheet.fit_to_pages(1, 1)
    sheet.print_area("A1:H31")
    workbook.close()
    styles = getSampleStyleSheet()
    rows = [["Synthetic row", "Load (kN)", "Movement (mm)"]]
    rows += [[f"DEMO-{i+1}", f"{x:.3f}", f"{y:.3f}"] for i, (x,y) in enumerate(snapshot.points)]
    table = Table(rows, colWidths=[150, 140, 140])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#152d46")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), .5, colors.grey), ("BOTTOMPADDING", (0,0), (-1,-1), 10), ("TOPPADDING", (0,0), (-1,-1), 10)]))
    SimpleDocTemplate(str(destination / "synthetic-spike.pdf")).build([
        Paragraph("PyleMetrics", styles["Title"]),
        Paragraph("SYNTHETIC - packaging spike only", styles["Heading2"]),
        Paragraph(f"Snapshot: {snapshot.identity}. No real project, observed test, criteria assessment or standard conformity is represented.", styles["BodyText"]),
        Spacer(1, 20), table, Spacer(1, 20),
        Paragraph(f"Synthetic gauge mean: {mean:.3f} mm. XLSX cell E12 contains AVERAGE(A12:D12) and an explicit cached result of {mean:.3f}.", styles["BodyText"]),
        Spacer(1, 20), Paragraph("Development preview 0.2.0 | Page 1 of 1", styles["BodyText"])
    ])
