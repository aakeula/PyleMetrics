"""Clearly synthetic layout equivalents; no client workbook is copied."""
from pathlib import Path
import xlsxwriter

def write_layouts(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    a=folder/'SYNTHETIC-Arowojobe.xlsx'
    with xlsxwriter.Workbook(a) as book:
        sheet=book.add_worksheet('P110 AROWOJOBE');sheet.write('A1','SYNTHETIC LAYOUT - NOT FIELD EVIDENCE')
        sheet.write('G5','SYNTHETIC TEST PILE P38');sheet.write('G6','SYNTHETIC SWL 200 kN ULT 300 kN')
        sheet.write('D1',200);sheet.write_formula('F1','=D1*2.5',None,500);sheet.write('D2',.2165)
        sheet.write('E10','PRESSURE (BAR)');sheet.write('B13',840)
        for row,clock,load,gauges in [(13,.5,50,[.243,.781,.583,.390]),(14,.5+5/1440,50,[.4,.5,.6,.7]),(15,1+5/1440,0,[.1,.2,.3,None])]:
            sheet.write_number(row-1,2,clock);sheet.write_number(row-1,3,load)
            for i,gauge in enumerate(gauges):
                if gauge is not None:sheet.write_number(row-1,6+i,gauge)
            if row==13:sheet.write_formula(f'K{row}',f'=AVERAGE(G{row}:J{row})',None,.49925)
            if row==14:sheet.write('K14',.6)
        chart=book.add_worksheet('loadVsettlement');chart.write('M6',50);chart.write('N6',.9)
    c=folder/'SYNTHETIC-CHARVET.xlsx'
    with xlsxwriter.Workbook(c) as book:
        sheet=book.add_worksheet('Sheet1');sheet.write('A1','SYNTHETIC LAYOUT - NOT FIELD EVIDENCE')
        for row,clock,gauges in [(10,'2:41pm',[.08,.08,.01,.02]),(18,'3:41pm',[.18,.2,.11,.08]),(24,'4:40pm',[.21,.22,.14,.09]),
                                 (56,'8:40pm',[2.6,2.61,2.6,2.6]),(102,'11:50am',[2,2,2,2]),(103,'12:00am',[2.1,2.1,2.1,2.1]),(104,'12:10pm',[2.2,2.2,2.2,2.2]),(115,'1:00pm',[1.6,1.6,1.6,1.6])]:
            sheet.write(row-1,0,'22/10/24' if row<100 else '23/10/24');sheet.write(row-1,1,clock);sheet.write(row-1,2,250 if row in (18,24) else 750 if row==56 else 125);sheet.write(row-1,3,2.913)
            for i,gauge in enumerate(gauges):sheet.write_number(row-1,5+i,gauge)
        sheet.write('J18',.143);sheet.write('K24',.022)
    return a,c
