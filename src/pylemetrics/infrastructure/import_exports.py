"""Runtime exports using the project's selected XlsxWriter path; source text is inert."""
import csv
import io
import json
from math import ceil
import xlsxwriter

HEADERS=['observation_id','date','time','load','pressure','g1','g2','g3','g4','mean','differential','load_unit','pressure_unit','gauge_unit']

def csv_bytes(rows):
    stream=io.StringIO(newline='');writer=csv.writer(stream)
    # CSV has no text cell type; prefix dangerous text on exported copies only.
    writer.writerows([["'"+str(v) if str(v).lstrip().startswith(('=','+','-','@','\t','\r')) else v for v in row] for row in rows])
    return stream.getvalue().encode('utf-8-sig')

def workbook(rows,title,widths):
    buffer=io.BytesIO()
    with xlsxwriter.Workbook(buffer,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False}) as book:
        sheet=book.add_worksheet(title)
        header=book.add_format(dict(bold=True,bg_color='#17324D',font_color='white',text_wrap=True,valign='top'))
        body=book.add_format(dict(text_wrap=True,valign='top',font_size=10))
        for r,row in enumerate(rows):
            for c,v in enumerate(row):
                # Exact audit values/lexemes/formulas deliberately remain strings.
                if v is None or v=='':sheet.write_blank(r,c,None,header if r==0 else body)
                else:
                    if len(str(v))>32767:raise ValueError('Source text exceeds Excel cell limit; export CSV instead')
                    sheet.write_string(r,c,str(v),header if r==0 else body)
            lines=max((sum(max(1,ceil(len(part)/max(1,widths[c]-2))) for part in str(v or '').split('\n')) for c,v in enumerate(row)),default=1)
            sheet.set_row(r,min(409,max(30 if r==0 else 20,lines*13+8)))
        for c,width in enumerate(widths):sheet.set_column(c,c,width)
        sheet.freeze_panes(1,0);sheet.autofilter(0,0,max(1,len(rows)-1),len(rows[0])-1)
        sheet.hide_gridlines(2)
        sheet.set_landscape();sheet.set_paper(9);sheet.fit_to_pages(1,0);sheet.repeat_rows(0)
        sheet.print_area(0,0,max(1,len(rows)-1),len(rows[0])-1)
        sheet.set_footer('PyleMetrics | &A | Page &P of &N')
    return buffer.getvalue()

def template(format):
    rows=[HEADERS,['SYNTHETIC-DELETE-EXAMPLE','2026-01-02','14:41:00','125','1.25','0.01','0.02','0.03','0.04','','','kN','MPa','mm']]
    if format=='csv':return csv_bytes(rows)
    if format!='xlsx':raise ValueError('Choose CSV or XLSX')
    return workbook(rows,'Readings',[32,14,14,12,12,12,12,12,12,12,16,12,16,14])

def excluded_rows(rows,format,metadata):
    header=['Source SHA256','Source file','Row / status','Issues / decision','Cell / mapped field','XML raw / CSV text','Decoded value','Formula (text)','Cached value','Mean mm (exact text)']
    table=[header]
    for row in rows:
        issues='; '.join(row['errors']+row['warnings'])+'; '+json.dumps(row['decision'],ensure_ascii=False)
        if row['amendments']:issues+='; amendments '+json.dumps(row['amendments'],ensure_ascii=False)
        for field,cell in row['evidence'].items():
            table.append([metadata['source_sha256'],metadata['source_name'],row['key']+' / '+row['status'],issues,
                          row['sheet']+'!'+cell['cell']+' / '+field,cell.get('raw'),cell.get('value'),cell.get('formula'),cell.get('cached'),row.get('mean_mm')])
    if format=='csv':return csv_bytes(table)
    if format!='xlsx':raise ValueError('Choose CSV or XLSX')
    return workbook(table,'Excluded source rows',[22,25,25,55,28,22,22,35,18,22])
