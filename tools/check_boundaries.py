"""Static layer checks, including relative imports and from-package imports."""
import ast
from pathlib import Path

ALLOWED = {
    'domain': {'domain'},
    'engineering': {'domain', 'engineering'},
    'application': {'domain', 'engineering', 'application'},
    'infrastructure': {'domain', 'engineering', 'application', 'infrastructure'},
    'presentation': {'application', 'presentation'},
}
EXTERNAL_FORBIDDEN = {
    'domain': {'PySide6', 'sqlite3', 'numpy', 'reportlab', 'xlsxwriter', 'pathlib', 'os'},
    'engineering': {'PySide6', 'sqlite3', 'reportlab', 'xlsxwriter', 'pathlib', 'os'},
    'application': {'PySide6', 'sqlite3', 'reportlab', 'xlsxwriter'},
    'presentation': {'sqlite3', 'numpy', 'reportlab', 'xlsxwriter'},
    'infrastructure': set(),
}

def violations(source, module, layer):
    errors = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            prefix = '.'.join(module.split('.')[:-node.level]) if node.level else ''
            base = '.'.join(filter(None, [prefix, node.module]))
            names = [base, *[base + '.' + alias.name for alias in node.names]]
        else:
            continue
        for name in names:
            parts = name.split('.')
            if parts[0] in EXTERNAL_FORBIDDEN[layer]:
                errors.append((node.lineno, name))
            if (len(parts) > 1 and parts[0] == 'pylemetrics'
                    and parts[1] not in ALLOWED[layer] | {'__version__'}):
                errors.append((node.lineno, name))
    return errors

def check_repository(root):
    errors = []
    for layer in ALLOWED:
        for path in (root/'src/pylemetrics'/layer).rglob('*.py'):
            module = '.'.join(path.relative_to(root/'src').with_suffix('').parts)
            for line, name in violations(path.read_text(encoding='utf-8'), module, layer):
                errors.append(f'{path}:{line}: forbidden import {name}')
    return errors

if __name__ == '__main__':
    errors = check_repository(Path(__file__).resolve().parents[1])
    if errors:
        raise SystemExit('\n'.join(errors))
    print('Architecture boundaries: PASS')
