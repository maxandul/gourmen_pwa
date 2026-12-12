"""Alembic-Migrationen gegen eine lokale Wegwerf-PostgreSQL pruefen (Release-Vorbereitung).

Kein dotenv, keine Umgebungs-Secrets, keine ausgehenden Python-Verbindungen.
Die Ziel-DB liegt auf PG_TEST_BASE (Standard: postgresql://postgres@localhost:55432).

Aufruf aus der Repository-Wurzel:
    python docs/initiatives/app-audit/check_migrations_postgres.py <dbname> <schritt> [...]

Schritte:
    create            DB neu anlegen (vorher DROP)
    createall         db.create_all() mit den Modellen von MIG_ROOT
    stamp:<rev>       Alembic-Version setzen ohne Migration
    up:<rev>          upgrade (z.B. up:head)
    down:<rev>        downgrade
    current           aktuelle Revision ausgeben
    compare           Modell (MIG_ROOT) gegen DB-Schema vergleichen

MIG_ROOT (optional) zeigt auf einen anderen Checkout, z.B. einen Worktree von
origin/master, um das Schema des Live-Codes nachzubauen.
Ablauf und Ergebnisse: RELEASE_VORBEREITUNG.md.
"""
import os
import socket
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
ROOT = Path(os.environ.get('MIG_ROOT', str(REPO)))
BASE = os.environ.get('PG_TEST_BASE', 'postgresql://postgres@localhost:55432')
os.chdir(ROOT)
sys.path.insert(0, str(REPO / 'venv/Lib/site-packages'))
sys.path.insert(0, str(ROOT))
dbname = sys.argv[1]
for key in list(os.environ):
    if key.upper() not in {'SYSTEMROOT', 'WINDIR', 'PATH', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT'}:
        del os.environ[key]
os.environ.update(FLASK_ENV='development', PYTHON_DOTENV_DISABLED='1',
                  DATABASE_URL=f'{BASE}/{dbname}', SECRET_KEY='migtest-only')
import dotenv  # noqa: E402

dotenv.load_dotenv = lambda *a, **k: False


def _blocked(*args, **kwargs):
    raise RuntimeError('Migrationstest blockiert ausgehende Python-Verbindungen')


socket.create_connection = _blocked

import psycopg  # noqa: E402
from flask_migrate import current, downgrade, stamp, upgrade  # noqa: E402

from backend.app import create_app  # noqa: E402
from backend.extensions import db  # noqa: E402

app = create_app('development')
with app.app_context():
    print('Ziel-DB:', db.engine.url.host, db.engine.url.port, db.engine.url.database)
    for step in sys.argv[2:]:
        print(f'===== {step} =====', flush=True)
        if step == 'create':
            with psycopg.connect(f'{BASE}/postgres', autocommit=True) as conn:
                conn.execute(f'DROP DATABASE IF EXISTS "{dbname}"')
                conn.execute(f'CREATE DATABASE "{dbname}"')
        elif step == 'createall':
            db.create_all()
        elif step.startswith('stamp:'):
            stamp(revision=step[6:])
        elif step.startswith('up:'):
            upgrade(revision=step[3:])
        elif step.startswith('down:'):
            downgrade(revision=step[5:])
        elif step == 'current':
            current(verbose=False)
        elif step == 'compare':
            from alembic.autogenerate import compare_metadata
            from alembic.migration import MigrationContext
            with db.engine.connect() as conn:
                diff = compare_metadata(MigrationContext.configure(conn), db.metadata)
            print(f'{len(diff)} Abweichungen Modell vs. DB')
            for item in diff:
                print('  ', item)
        else:
            raise SystemExit(f'Unbekannter Schritt: {step}')
