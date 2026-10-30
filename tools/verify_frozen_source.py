"""Check the actual EXE's embedded Python modules against the reviewed source."""
from pathlib import Path
from types import CodeType
from PyInstaller.archive.readers import CArchiveReader

def signature(code):
    if not isinstance(code,CodeType):return code
    return (code.co_code,tuple(signature(c) for c in code.co_consts),code.co_names,code.co_varnames,
            code.co_freevars,code.co_cellvars,code.co_flags,code.co_argcount,code.co_posonlyargcount,code.co_kwonlyargcount)

def verify(root, exe=None):
    archive=CArchiveReader(str(exe or root/'dist/PyleMetrics/PyleMetrics.exe'))
    pyz=archive.open_embedded_archive('PYZ.pyz')
    count=0
    for path in (root/'src/pylemetrics').rglob('*.py'):
        if path.name=='__main__.py':continue # Frozen entry is packaging/windows/entry.py.
        parts=list(path.relative_to(root/'src').with_suffix('').parts)
        if parts[-1]=='__init__':parts.pop()
        module='.'.join(parts)
        expected=compile(path.read_text(encoding='utf-8'),str(path),'exec',optimize=0)
        assert module in pyz.toc,'Module missing from bundle: '+module
        assert signature(pyz.extract(module))==signature(expected),'Bundled Python differs from source: '+module
        count+=1
    print(f'Frozen/source Python correspondence: PASS ({count} modules; actual EXE archive)')

if __name__=='__main__':verify(Path(__file__).resolve().parents[1])
