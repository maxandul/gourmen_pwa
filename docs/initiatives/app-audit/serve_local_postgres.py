"""App lokal gegen die Wegwerf-PostgreSQL starten oder dort Seed-Skripte ausfuehren.

Nur fuer synthetische Testdaten. Kein dotenv, keine Umgebungs-Secrets; ausgehende
Python-Verbindungen nur zu localhost (kein Mail-, Drive- oder Push-Versand).

Aufruf aus der Repository-Wurzel (UTF-8-Ausgabe fuer Emoji in Seed-Skripten):
    python -X utf8 docs/initiatives/app-audit/serve_local_postgres.py seed seed_test_data.py seed_accounting_chart.py seed_merch_test_data.py
    python -X utf8 docs/initiatives/app-audit/serve_local_postgres.py serve

DB: PG_TEST_URL (Standard postgresql://postgres@localhost:55432/mig_prod), Port 5055.
Ablauf und Ergebnisse: RELEASE_VORBEREITUNG.md.
"""
import builtins
import os
import runpy
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB_URL = os.environ.get('PG_TEST_URL', 'postgresql://postgres@localhost:55432/mig_prod')
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'venv/Lib/site-packages'))
sys.path.insert(0, str(ROOT))
for key in list(os.environ):
    if key.upper() not in {'SYSTEMROOT', 'WINDIR', 'PATH', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT'}:
        del os.environ[key]
os.environ.update(FLASK_ENV='development', PYTHON_DOTENV_DISABLED='1',
                  DATABASE_URL=DB_URL, SECRET_KEY='local-smoke-only')
import dotenv  # noqa: E402

dotenv.load_dotenv = lambda *a, **k: False

_orig_connect = socket.socket.connect


def _local_only(self, address):
    host = address[0] if isinstance(address, tuple) else address
    if host not in ('127.0.0.1', 'localhost', '::1'):
        raise RuntimeError(f'Lokaler Test blockiert Verbindung nach {host}')
    return _orig_connect(self, address)


socket.socket.connect = _local_only
builtins.input = lambda *a, **k: 'j'  # Seed-Rueckfragen automatisch bestaetigen

if sys.argv[1] == 'seed':
    from backend.extensions import db
    from backend.models.event import Event

    # scripts/seed_test_data.py setzt event_id vor dem Flush; Events beim add sofort flushen.
    _orig_add = db.session.add

    def _add(obj, *args, **kwargs):
        _orig_add(obj, *args, **kwargs)
        if isinstance(obj, Event):
            db.session.flush()

    db.session.add = _add
    for script in sys.argv[2:]:
        print(f'##### {script}', flush=True)
        sys.argv = [script]
        runpy.run_path(str(ROOT / 'scripts' / script), run_name='__main__')
elif sys.argv[1] == 'serve':
    from backend.app import create_app

    create_app('development').run(host='127.0.0.1', port=5055, debug=False, use_reloader=False)
else:
    raise SystemExit('Verwendung: seed <script.py> [...] | serve')
