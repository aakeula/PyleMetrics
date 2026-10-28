"""Bounded, non-executing CSV/OpenXML reader. Originals and XML lexemes survive."""
import csv
import hashlib
import io
from pathlib import Path, PurePosixPath
import posixpath
import re
import zipfile
from xml.etree import ElementTree as ET

NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
MAX_FILE=32*1024**2
MAX_CELLS=200000

def column(index):
    result=''
    while index:
        index,rest=divmod(index-1,26);result=chr(65+rest)+result
    return result

def empty(ref):
    return dict(cell=ref,raw=None,value=None,formula=None,cached=None,type='blank',number_format=None)

def read_source(path):
    path=Path(path)
    if path.suffix.lower() not in ('.csv','.xlsx'):raise ValueError('Choose CSV or macro-free XLSX')
    if path.stat().st_size>MAX_FILE:raise ValueError('Import exceeds 32 MiB')
    with path.open('rb') as stream:data=stream.read(MAX_FILE+1)
    if len(data)>MAX_FILE:raise ValueError('Import exceeds 32 MiB')
    source=read_bytes(data,path.suffix.lower())
    source.update(name=path.name,sha256=hashlib.sha256(data).hexdigest(),size=len(data))
    return source

def xml(data):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('XML entities are prohibited')
    return ET.fromstring(data)

def read_bytes(data,extension):
    if extension=='.csv':
        cells={};rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'),newline='')))
        if sum(map(len,rows))>MAX_CELLS:raise ValueError('Too many source cells')
        for r,row in enumerate(rows,1):
            for c,value in enumerate(row,1):
                ref=f'{column(c)}{r}'
                cells[ref]=dict(empty(ref),raw=value,value=value,type='text')
        return dict(format='csv',epoch=None,sheets={'CSV':cells},charts=[])
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos=archive.infolist();names=[i.filename for i in infos]
        if len(names)>2000 or len(names)!=len(set(names)) or sum(i.file_size for i in infos)>128*1024**2:
            raise ValueError('Oversized/duplicate XLSX archive')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):raise ValueError('Unsafe XLSX paths')
        if any('vbaproject' in n.lower() or 'embeddings/' in n.lower() for n in names):
            raise ValueError('Macros and embedded objects are prohibited')
        blocked=[]
        for name in names:
            if name.endswith('.rels'):
                if any(r.get('TargetMode')=='External' for r in xml(archive.read(name))):blocked.append(name)
        book=xml(archive.read('xl/workbook.xml'))
        rels={r.get('Id'):r.get('Target') for r in xml(archive.read('xl/_rels/workbook.xml.rels'))}
        shared=[]
        if 'xl/sharedStrings.xml' in names:
            shared=[''.join(item.itertext()) for item in xml(archive.read('xl/sharedStrings.xml'))]
        formats={};styles=[]
        if 'xl/styles.xml' in names:
            style=xml(archive.read('xl/styles.xml'))
            formats={int(e.get('numFmtId')):e.get('formatCode') for e in style.findall('s:numFmts/s:numFmt',NS)}
            styles=[formats.get(int(e.get('numFmtId','0')),f'builtin:{e.get("numFmtId","0")}') for e in style.findall('s:cellXfs/s:xf',NS)]
        sheets={};count=0
        for sheet in book.findall('s:sheets/s:sheet',NS):
            target=rels[sheet.get('{'+REL+'}id')]
            part=posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/'+target)
            if not part.startswith('xl/'):raise ValueError('Unsafe worksheet relationship')
            cells={}
            for cell in xml(archive.read(part)).findall('.//s:sheetData/s:row/s:c',NS):
                count+=1
                if count>MAX_CELLS:raise ValueError('Too many source cells')
                ref=cell.get('r')
                if not ref or not re.fullmatch(r'[A-Z]{1,3}[1-9][0-9]{0,6}',ref):raise ValueError('Invalid cell reference')
                raw=cell.findtext('s:v',default=None,namespaces=NS);kind=cell.get('t','n')
                formula=cell.find('s:f',NS);value=raw
                if kind=='s':value=shared[int(raw)] if raw is not None else None
                elif kind=='inlineStr':value=''.join(cell.find('s:is',NS).itertext())
                index=int(cell.get('s','0'))
                cells[ref]=dict(cell=ref,raw=raw,value=value,formula=None if formula is None else '='+''.join(formula.itertext()),
                    formula_attributes={} if formula is None else dict(formula.attrib),cached=raw if formula is not None else None,
                    type=kind,number_format=styles[index] if index<len(styles) else None)
            sheets[sheet.get('name')]=cells
        prop=book.find('s:workbookPr',NS)
        charts=[dict(part=n,xml=archive.read(n).decode('utf-8')) for n in names if re.fullmatch(r'xl/charts/chart[0-9]+\.xml',n)]
        return dict(format='xlsx',epoch='1904' if prop is not None and prop.get('date1904') in ('1','true') else '1900',sheets=sheets,charts=charts,blocked_external_relationships=blocked)

class ImportFiles:
    read=staticmethod(read_source)

    @staticmethod
    def verify(path,sha256):
        path=Path(path)
        with path.open('rb') as stream:data=stream.read(MAX_FILE+1)
        if len(data)>MAX_FILE or hashlib.sha256(data).hexdigest()!=sha256:
            raise ValueError('Source changed after preview; load it again')

    @staticmethod
    def template(format):
        from pylemetrics.infrastructure.import_exports import template
        return template(format)

    @staticmethod
    def export(rows,format,metadata):
        from pylemetrics.infrastructure.import_exports import excluded_rows
        return excluded_rows(rows,format,metadata)
