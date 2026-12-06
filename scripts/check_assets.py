"""Read-only offline asset consistency check. No Flask, network or build mutations."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
try:
    from . import build_css
    from .asset_bytes import canonical_bytes
except ImportError:
    import build_css
    from asset_bytes import canonical_bytes

ROOT = Path(__file__).resolve().parent.parent
HASHED = re.compile(r'^(.*)\.([0-9a-f]{8})(\.[^./]+)$')
STATIC_CALL = re.compile(r'''url_for\(\s*['"]static['"]\s*,\s*filename\s*=\s*['"]([^'"]+)['"]''')
STATIC_LITERAL = re.compile(r'''["'](/static/[^"'\s<>]+)["']''')


def check(root: Path) -> list[str]:
    root = root.resolve()
    errors: list[str] = []

    def fail(path, message):
        errors.append(f'{path}: {message}')

    def asset(path):
        if not isinstance(path, str) or not path.startswith('static/') or '\\' in path:
            return None
        result = root / path
        if '..' in Path(path).parts or not result.resolve().is_relative_to(root / 'static'):
            return None
        return result

    def read(path):
        try:
            return (root / path).read_text(encoding='utf-8')
        except (OSError, UnicodeError) as error:
            fail(path, f'nicht lesbar ({type(error).__name__})')
            return ''

    try:
        mapping = json.loads(read('static/asset-manifest.json'))
        if not isinstance(mapping, dict):
            raise ValueError('expected mapping')
    except (ValueError, TypeError):
        fail('static/asset-manifest.json', 'gültiges JSON-Objekt erwartet')
        return errors

    for source, target in mapping.items():
        src, dst = asset(source), asset(target)
        if src is None or dst is None:
            fail('static/asset-manifest.json', f'ungültiger Assetpfad: {source!r} -> {target!r}')
            continue
        if not src.is_file() or not dst.is_file():
            for name, path in ((source, src), (target, dst)):
                if not path.is_file(): fail(name, 'Datei fehlt')
            continue
        try:
            original, copied = src.read_bytes(), dst.read_bytes()
        except OSError as error:
            fail(source, f'Bytes nicht lesbar ({type(error).__name__})')
            continue
        digest = hashlib.sha256(copied).hexdigest()[:8]
        expected = str(Path(source).with_name(f'{src.stem}.{digest}{src.suffix}')).replace('\\', '/')
        if target != expected:
            hint = ''
            if b'\r\n' not in copied and hashlib.sha256(copied.replace(b'\n', b'\r\n')).hexdigest()[:8] in target:
                hint = ' (alter Name entspricht CRLF; keine Ausnahme)'
            fail(target, f'Hashname passt nicht zu Bytes; erwartet {expected}{hint}')
        if canonical_bytes(dst, copied) != copied:
            fail(target, 'Textkopie ist nicht kanonisch (CRLF statt LF)')
        if canonical_bytes(src, original) != copied:
            fail(target, f'Kopie weicht von Quelle {source} ab')

    try:
        expected_css = build_css.build(root / 'static/css')
        if (root / 'static/css/main-v2.css').read_bytes() != expected_css.encode('utf-8'):
            fail('static/css/main-v2.css', 'Bundle veraltet; python scripts/build_css.py ausführen')
    except (OSError, UnicodeError, SystemExit):
        fail('static/css/main-v2.css', 'CSS-Quelle fehlt oder ist nicht lesbar')

    sw = read('static/sw.js')
    pwa = read('static/js/pwa.js')
    def version(text, name, path):
        values = re.findall(rf"const {name}\s*=\s*['\"](\d+\.\d+\.\d+)['\"]", text)
        if len(values) != 1:
            fail(path, f'genau eine {name}-Version erwartet')
            return None
        return values[0]
    release = version(sw, 'VERSION', 'static/sw.js')
    if version(pwa, 'PWA_VERSION', 'static/js/pwa.js') != release:
        fail('static/js/pwa.js', 'PWA-/SW-Version verschieden')
    for name in ('templates/base.html', 'templates/events/hamburg2026.html'):
        versions = re.findall(r'\?v=([\d.]+)', read(name))
        if not versions or any(v != release for v in versions):
            fail(name, 'versionierte URLs fehlen oder weichen von SW-Version ab')

    for source, name in (('static/js/pwa.js', 'templates/partials/_head_deferred_scripts.html'),
                         ('static/css/main-v2.css', 'templates/partials/_head_stylesheets.html')):
        target = mapping.get(source)
        if not isinstance(target, str) or target.removeprefix('static/') not in STATIC_CALL.findall(read(name)):
            fail(name, f'aktuelle zentrale Referenz für {source} fehlt')
    precache = re.search(r'const STATIC_ASSETS\s*=\s*\[([\s\S]*?)\]', sw)
    precache_refs = STATIC_LITERAL.findall(precache.group(1)) if precache else []
    for source in ('static/css/main-v2.css', 'static/css/public.css', 'static/icons/lucide-sprite.svg', 'static/offline.html'):
        target = mapping.get(source)
        if not isinstance(target, str) or '/' + target not in precache_refs:
            fail('static/sw.js', f'aktuelle Precache-Referenz für {source} fehlt')

    files = sorted((root / 'templates').rglob('*.html'))
    files += [root / name for name in ('static/sw.js', 'static/offline.html', 'static/manifest.json')]
    for path in files:
        name = path.relative_to(root).as_posix()
        text = read(name)
        refs = ['static/' + v for v in STATIC_CALL.findall(text)]
        refs += [v.removeprefix('/') for v in STATIC_LITERAL.findall(text)]
        for ref in sorted(set(refs)):
            ref = ref.split('?', 1)[0].split('#', 1)[0]
            if '{' in ref or '}' in ref: continue  # Dynamic references need runtime coverage.
            dst = asset(ref)
            if dst is None or not dst.is_file():
                fail(name, f'Statikziel fehlt/ungültig: {ref}')
                continue
            match = HASHED.match(ref)
            if match:
                source = match[1] + match[3]
                if mapping.get(source) != ref:
                    fail(name, f'veraltete/nicht zugeordnete Hashreferenz: {ref}')
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Repository-Wurzel (nur lesend)')
    args = parser.parse_args(argv)
    errors = check(args.root)
    for error in errors: print(f'FEHLER {error}')
    print(f'Assetprüfung: {len(errors)} Fehler' if errors else 'Assetprüfung erfolgreich.')
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
