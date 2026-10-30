"""Source and bundle inventories: no projects, environment variables or credentials."""
import argparse
from hashlib import sha256
import importlib.metadata as metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def digest(path):
    with path.open('rb') as stream:
        return __import__('hashlib').file_digest(stream, 'sha256').hexdigest()

def inventory(bundle):
    return {p.relative_to(bundle).as_posix(): digest(p) for p in sorted(bundle.rglob('*'))
            if p.is_file() and p.name != 'BUNDLE-SHA256.json'}

def prepare(bundle):
    notices = bundle / 'licenses'
    notices.mkdir()
    versions = {}
    for name in ('PySide6-Essentials', 'PySide6-Pdf', 'shiboken6', 'numpy', 'tzdata',
                 'XlsxWriter', 'reportlab', 'pillow', 'charset-normalizer', 'PyInstaller'):
        dist = metadata.distribution(name)
        versions[name] = dist.version
        for entry in dist.files or ():
            if 'license' in str(entry).lower() or 'copying' in str(entry).lower():
                source = Path(dist.locate_file(entry))
                if source.is_file():
                    target = notices / name / Path(str(entry))
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
    for source in (Path(sys.base_prefix) / 'LICENSE.txt', Path(sys.base_prefix) / 'LICENSE'):
        if source.is_file():
            shutil.copy2(source, notices / 'Python-LICENSE.txt')
            break
    assert (notices / 'Python-LICENSE.txt').exists(), 'Python runtime license required'
    files = subprocess.check_output(['git', 'ls-files', '-co', '--exclude-standard'], cwd=ROOT, text=True).splitlines()
    sources = {name: digest(ROOT / name) for name in sorted(set(files)) if (ROOT / name).is_file()}
    from pylemetrics import __version__
    manifest = dict(version=__version__, scope='development preview; clean-machine and engineering gates outstanding',
                    commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                    dirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip()),
                    source_sha256=sources, dependencies=versions, python=sys.version,
                    requirements_sha256=digest(ROOT / 'requirements.lock'))
    (bundle / 'BUILD-MANIFEST.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    # Preserve the actual document folders so offline Markdown links resolve.
    # Only version-controlled text documentation is eligible; never source originals.
    for name in files:
        source = ROOT / name
        if name.replace('\\', '/').startswith('Docs/') and source.suffix in ('.md', '.json'):
            target = bundle / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    (bundle / 'README.md').write_text(
        '# PyleMetrics 0.10.0 development preview\n\n'
        'Start PyleMetrics.exe. Keep this entire folder, including _internal.\n\n'
        '[Quick start](Docs/release/quick_start.md) | '
        '[Release notes](Docs/release/release_notes.md) | '
        '[Timing and recovery](Docs/release/field_timing_recovery.md) | '
        '[Clean Windows drill](Docs/release/clean_windows_qualification.md)\n', encoding='utf-8')

def seal(bundle):
    (bundle / 'BUNDLE-SHA256.json').write_text(json.dumps(inventory(bundle), indent=2), encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'seal', 'verify'))
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    if args.action == 'prepare': prepare(args.bundle)
    elif args.action == 'seal': seal(args.bundle)
    else:
        assert inventory(args.bundle) == json.loads((args.bundle / 'BUNDLE-SHA256.json').read_text()), 'Bundle hashes differ'
        print('Bundle file hashes: PASS')
