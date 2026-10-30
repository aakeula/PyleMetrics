"""Reopen full-profile exports and compare them with their immutable snapshots."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from openpyxl import load_workbook
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf

def verify(folder):
    results=[]
    for number in (1,2,3):
        case=folder/str(number)
        service=ProjectService(ProjectBackend(case/'qa-recent.json'),render_setup_pdf)
        service.open(case/'Restored.pmetrics')
        try:
            for template in ('field','complete'):
                matching=[r for r in service.reports() if json.loads(r['snapshot']).get('report_template')==template]
                # The exported copy precedes complete-report regeneration.
                report=min(matching,key=lambda r:r['revision'])
                snapshot=json.loads(report['snapshot']);content=snapshot['content']
                formula=load_workbook(case/f'{template}.xlsx',data_only=False)
                cached=load_workbook(case/f'{template}.xlsx',data_only=True)
                reader=PdfReader(case/f'{template}.pdf')
                text=' '.join(p.extract_text() for p in reader.pages)
                assert snapshot['report_id'] in text
                all_cells=[c.value for ws in cached for row in ws for c in row]
                assert any(snapshot['report_id'] in str(v) for v in all_cells)
                for ws in formula:
                    assert ws.print_area and ws.print_title_rows=='$1:$4'
                ws=formula['Field Record'];data=cached['Field Record']
                observations=[i for i in range(5,ws.max_row+1) if hasattr(ws.cell(i,1).value,'year')]
                assert len(observations)==len(content['rows'])
                for row, raw in zip(observations,content['rows']):
                    assert math.isclose(data.cell(row,11).value,float(raw['mean_mm']),abs_tol=1e-12)
                    assert ws.cell(row,11).data_type=='f'
                    assert str(data.cell(row,1).value.date())==raw['local_acquired'][:10]
                measured=len(observations)
                for name in ('Load-Settlement','Direct Loading'):
                    charts=formula[name]._charts
                    assert charts and charts[0].scatterStyle=='lineMarker'
                    assert charts[0].y_axis.scaling.orientation=='maxMin'
                    for series in charts[0].series:
                        for ref in (series.xVal.numRef,series.yVal.numRef):
                            assert name in ref.f and ref.numCache.ptCount>0
                results.append(dict(profile=number,template=template,pages=len(reader.pages),observations=measured,
                                    sheets=formula.sheetnames,pdf_sha256=sha256((case/f'{template}.pdf').read_bytes()).hexdigest(),
                                    xlsx_sha256=sha256((case/f'{template}.xlsx').read_bytes()).hexdigest(),status='passed'))
        finally:service.close()
    (folder/'export-verification.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('folder',type=Path)
    verify(parser.parse_args().folder)
