"""Build and validate static assets in staging before copying changed outputs back."""
from __future__ import annotations

import argparse
from graphlib import TopologicalSorter, CycleError
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
try:
    from . import build_css, fingerprint_assets, update_pwa_version, check_assets
except ImportError:
    import build_css, fingerprint_assets, update_pwa_version, check_assets

ROOT = Path(__file__).resolve().parent.parent
# Match exactly the supported concrete references, retaining quotes/context.
CALL = re.compile(r'''(url_for\(\s*['"]static['"]\s*,\s*filename\s*=\s*['"])([^'"]+)(['"])''')
LITERAL = re.compile(r'''(["'])(/static/[^"'\s<>]+)(["'])''')


def refs(text):
    return ['static/' + value for value in check_assets.STATIC_CALL.findall(text)] + [v.lstrip('/') for v in check_assets.STATIC_LITERAL.findall(text)]


def sync(path: Path, mapping: dict[str, str]):
    text = path.read_text(encoding='utf-8')
    def resolve(value, prefix):
        base, *tail = re.split(r'(?=[?#])', value, maxsplit=1)
        source = prefix + base
        match = check_assets.HASHED.match(source)
        if not match: return value  # Leave intentional unversioned URLs intact.
        key = match[1] + match[3]
        if key not in mapping: raise ValueError(f'{path.name}: Hashreferenz ohne Manifestzuordnung: {key}')
        return mapping[key].removeprefix(prefix) + ''.join(tail)
    text = CALL.sub(lambda m: m[1] + resolve(m[2], 'static/') + m[3], text)
    text = LITERAL.sub(lambda m: m[1] + '/' + resolve(m[2].lstrip('/'), '') + m[3], text)
    if text != path.read_text(encoding='utf-8'):
        path.write_text(text, encoding='utf-8', newline='\n')


def inventory(root):
    result = {}
    for directory in ('static', 'templates'):
        base = root / directory
        if not base.is_dir(): raise ValueError(f'{directory}: Verzeichnis fehlt')
        if base.is_symlink(): raise ValueError(f'{directory}: Symlinks nicht erlaubt')
        for path in base.rglob('*'):
            if path.is_symlink(): raise ValueError(f'{path.relative_to(root)}: Symlinks nicht erlaubt')
            if path.is_file(): result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).digest()
    return result


def staged_build(root, version):
    manifest_path = root / 'static/asset-manifest.json'
    mapping = json.loads(manifest_path.read_text(encoding='utf-8'))
    if not isinstance(mapping, dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in mapping.items()):
        raise ValueError('Ungültiges Asset-Manifest')
    for key,value in mapping.items():
        for entry in (key,value):
            if not entry.startswith('static/') or '\\' in entry or '..' in Path(entry).parts:
                raise ValueError('Ungültiger Manifestpfad')
    required = ['static/sw.js','static/js/pwa.js','templates/base.html','templates/events/hamburg2026.html']
    for name in required:
        if not (root/name).is_file(): raise ValueError(f'{name}: Datei fehlt')
    # Derive dependency order from concrete references, before any stage mutation.
    graph = {}
    known = set(fingerprint_assets.FILES)
    for rel in fingerprint_assets.FILES:
        path = root/'static'/rel
        dependencies = set()
        if path.suffix.lower() in {'.css','.js','.html','.svg'} and path.is_file():
            for ref in refs(path.read_text(encoding='utf-8')):
                base = re.split(r'[?#]',ref, maxsplit=1)[0]
                match = check_assets.HASHED.match(base)
                source = match[1] + match[3] if match else base
                dependency = source.removeprefix('static/')
                if dependency in known: dependencies.add(dependency)
        graph[rel] = tuple(sorted(dependencies))
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise ValueError('Zyklische statische Assetreferenz; keine Ausgabe') from error
    if not (root/'static/offline.html').is_file(): raise ValueError('static/offline.html: Datei fehlt')
    if refs(build_css.build(root/'static/css')):
        raise ValueError('Referenztragende CSS-Bundlequelle: Buildgraph zuerst erweitern')
    if version is not None: update_pwa_version.update_version(version, root)
    build_css.main(root)
    for rel in order:
        path = root/'static'/rel
        mapping = json.loads(manifest_path.read_text(encoding='utf-8'))
        if path.is_file() and path.suffix.lower() in {'.css','.js','.html','.svg'}:
            sync(path,mapping)
        fingerprint_assets.main(root,files=[rel])
    mapping = json.loads(manifest_path.read_text(encoding='utf-8'))
    for path in [*sorted((root/'templates').rglob('*.html')),root/'static/sw.js',root/'static/manifest.json']:
        sync(path,mapping)
    errors = check_assets.check(root)
    if errors: raise ValueError('\n'.join(errors))


def build(root: Path = ROOT, version: str | None = None):
    root = root.resolve()
    if version is not None and not re.fullmatch(r'\d+\.\d+\.\d+',version):
        raise ValueError('Version muss MAJOR.MINOR.PATCH entsprechen')
    before = inventory(root)
    with tempfile.TemporaryDirectory(prefix='gourmen-assets-') as temp:
        stage = Path(temp)
        for directory in ('static','templates'): shutil.copytree(root/directory,stage/directory)
        staged_build(stage,version)
        after = inventory(stage)
        changed = [name for name,digest in after.items() if before.get(name)!=digest]
        if inventory(root) != before: raise ValueError('Eingaben während Build geändert; keine Übernahme')
        for name in changed:
            path = root/name;path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(stage/name,path)
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--version')
    args = parser.parse_args(argv)
    try:
        changed = build(args.root,args.version)
    except (OSError,ValueError,SystemExit) as error:
        print(f'Asset-Build fehlgeschlagen: {error}')
        return 1
    print(f'Asset-Build erfolgreich: {len(changed)} Dateien geändert.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
