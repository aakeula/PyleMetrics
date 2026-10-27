from PyInstaller.utils.hooks import collect_data_files

from pathlib import Path
root = Path(SPECPATH).resolve().parents[1]
a = Analysis([str(root / 'packaging/windows/entry.py')], pathex=[str(root / 'src')],
    datas=collect_data_files('pylemetrics'), hiddenimports=["pylemetrics.resources"],
    excludes=['PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets'])
# This Python runtime ships a suffixed ICU build incompatible with Qt's
# Windows ICU ABI. Windows 11 supplies the unsuffixed system ICU functions.
a.binaries = [item for item in a.binaries if Path(item[0]).name.lower() not in {'icuuc.dll', 'icuin.dll', 'icudt.dll'}]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PyleMetrics', console=False)
coll = COLLECT(exe, a.binaries, a.datas, name='PyleMetrics')
