"""UX-7: Rechte der Dokumentseiten vorher und nachher.

Die Tabelle BEFORE haelt den Stand vor UX-7 fest (master 2987893, mit diesem Test
aufgenommen). AFTER beschreibt den Stand nach UX-7 (Steckbrief DOKUMENTE.md, D1-D11
vom Nutzer am 24.12.2026 bestaetigt). Lesen bleibt fuer dieselben Rollen; es
entfallen nur Schreibaktionen in der App, die es im Drive weiter gibt.

Wie in Production gibt es keine Zuordnung (document_policies leer): jedes aktive
Mitglied liest alles. Drive ist durch Attrappen ersetzt, kein echter Zugriff.
"""
from datetime import datetime
from io import BytesIO
from types import SimpleNamespace

import pytest

from backend.extensions import db
from backend.models.document import Document
from backend.models.member import Member, Role
from backend.models.member_area_grant import MemberAreaGrant
from backend.services.drive_storage import (
    DriveStorageService as Drive, FileRow, FolderListing, FolderMeta, FolderRef,
)
from tests.conftest import auth_id

ROLES = ('guest', 'member', 'pflege', 'admin')


@pytest.fixture
def people(app, monkeypatch):
    app.config.update(GOOGLE_DRIVE_ID='root', DRIVE_ARCHIVE_FOLDER_ID='archive',
                      DRIVE_FEATURE_ENABLED=True)
    with app.app_context():
        def make(name, **kw):
            m = Member(vorname=name, nachname='Synthetic', email=f'{name.lower()}@example.test',
                       passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
            db.session.add(m)
            return m
        rows = {'member': make('Reader'), 'pflege': make('Keeper'), 'admin': make('Admin', role=Role.ADMIN)}
        db.session.flush()
        db.session.add(MemberAreaGrant(member_id=rows['pflege'].id, scope='documents_manage',
                                       granted_by=rows['admin'].id))
        doc = Document(drive_file_id='file-a', drive_parent_id='folder')
        archived = Document(drive_file_id='file-arch', drive_parent_id='archive')
        db.session.add_all([doc, archived])
        db.session.commit()
        ids = {key: m.id for key, m in rows.items()}
        ids['doc'], ids['arch'] = doc.id, archived.id

    def listing(folder):
        return FolderListing(folder, [FolderMeta('sub', 'Unterordner', 1)],
                             [FileRow('file-a', 'Protokoll.pdf', 'application/pdf', datetime(2026, 1, 1),
                                      'https://drive.example.test/file-a', ids['doc'], None, 10)])

    monkeypatch.setattr(Drive, 'list_folder', staticmethod(listing))
    monkeypatch.setattr(Drive, 'list_subfolders_only', staticmethod(lambda folder: [FolderRef('sub', 'Unterordner')]))
    monkeypatch.setattr(Drive, 'search_files', staticmethod(lambda *a, **k: []))
    monkeypatch.setattr(Drive, 'get_folder_breadcrumb', staticmethod(lambda folder: [FolderRef(folder, 'Ordner')]))
    monkeypatch.setattr(Drive, 'get_web_view_link_for_folder_id', staticmethod(lambda folder: ''))
    monkeypatch.setattr(Drive, 'auto_sync_document', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(Drive, 'fetch_drive_filename', staticmethod(lambda doc: doc.drive_file_id + '.pdf'))
    monkeypatch.setattr(Drive, 'get_web_view_link', staticmethod(lambda doc: ''))
    monkeypatch.setattr(Drive, 'document_is_under_archive', staticmethod(lambda doc: doc.drive_parent_id == 'archive'))
    monkeypatch.setattr(Drive, 'download_document', staticmethod(lambda *a, **k: (b'x', 'application/pdf', 'x.pdf')))
    monkeypatch.setattr(Drive, 'classification_metadata', staticmethod(lambda drive_id: {'is_folder': False, 'name': 'x', 'parents': ['folder']}))
    monkeypatch.setattr(Drive, 'upload_document', staticmethod(lambda **k: SimpleNamespace(drive_file_id='new')))
    for name in ('rename_document', 'move_document', 'archive_document', 'restore_document',
                 'permanently_delete_document'):
        monkeypatch.setattr(Drive, name, staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(Drive, 'admin_full_resync', staticmethod(lambda **k: SimpleNamespace(total_changes=0)))
    monkeypatch.setattr('backend.routes.docs._validate_csrf_or_403', lambda: None)
    return ids


def login_as(client, people, role):
    if role == 'guest':
        return
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, people[role])
        state['_fresh'] = True


def requests(people):
    d, a = people['doc'], people['arch']
    return {
        'index': ('GET', '/docs/', None),
        'index_search': ('GET', '/docs/?q=Protokoll', None),
        'folder': ('GET', '/docs/folder/folder', None),
        'folder_search': ('GET', '/docs/folder/folder?q=Protokoll', None),
        'detail': ('GET', f'/docs/file/{d}', None),
        'download': ('GET', f'/docs/file/{d}/download', None),
        'upload_page': ('GET', '/docs/upload?folder=folder', None),
        'upload': ('POST', '/docs/upload', {'file': (BytesIO(b'x'), 'x.pdf'), 'drive_folder_id': 'folder'}),
        'rename': ('POST', f'/docs/file/{d}/rename', {'title': 'neu'}),
        'move': ('POST', f'/docs/file/{d}/move', {'new_parent_id': 'sub'}),
        'archive': ('POST', f'/docs/file/{d}/archive', {}),
        'restore': ('POST', f'/docs/file/{a}/restore', {'target_folder_id': 'folder'}),
        'delete': ('POST', f'/docs/file/{a}/delete', {'confirm_filename': 'file-arch.pdf'}),
        'picker_root': ('GET', '/docs/api/root', None),
        'picker_children': ('GET', '/docs/api/folder/root/children', None),
        'classify': ('GET', '/docs/classify/file-a', None),
        'classify_post': ('POST', '/docs/classify/file-a', {'access_level': 'board'}),
        'deletions': ('GET', '/docs/admin/deletions', None),
        'resync': ('POST', '/docs/admin/resync', {}),
    }


def outcome(response, people):
    """Kurzform: Statuscode, bei Weiterleitung mit Ziel ({d} = Dokument, {a} = archiviertes)."""
    if response.status_code in (301, 302, 303, 307, 308):
        target = response.headers['Location'].split('?')[0].replace('http://localhost', '')
        target = target.replace(f"/file/{people['doc']}", '/file/{d}').replace(f"/file/{people['arch']}", '/file/{a}')
        return f'{response.status_code}>{target}'
    return str(response.status_code)


def matrix(app, people):
    result = {}
    for key, (method, path, data) in requests(people).items():
        result[key] = {}
        for role in ROLES:
            client = app.test_client()
            login_as(client, people, role)
            if method == 'GET':
                response = client.get(path)
            else:
                payload = dict(data or {})
                if 'file' in payload:
                    payload['file'] = (BytesIO(b'x'), 'x.pdf')
                response = client.post(path, data=payload)
            result[key][role] = outcome(response, people)
    return result


LOGIN = '302>/auth/login'
FOLDER = '302>/docs/folder/folder'

# Stand vor UX-7 (master 2987893).
BEFORE = {
    'index': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'index_search': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'folder': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'folder_search': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'detail': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'download': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'upload_page': {'guest': '405', 'member': '405', 'pflege': '405', 'admin': '405'},
    'upload': {'guest': LOGIN, 'member': '403', 'pflege': FOLDER, 'admin': FOLDER},
    'rename': {'guest': LOGIN, 'member': '403', 'pflege': FOLDER, 'admin': FOLDER},
    'move': {'guest': LOGIN, 'member': '403', 'pflege': FOLDER, 'admin': FOLDER},
    'archive': {'guest': LOGIN, 'member': '403', 'pflege': '302>/docs/folder/archive', 'admin': '302>/docs/folder/archive'},
    'restore': {'guest': LOGIN, 'member': '403', 'pflege': FOLDER, 'admin': FOLDER},
    'delete': {'guest': LOGIN, 'member': '403', 'pflege': '403', 'admin': '302>/docs/folder/archive'},
    'picker_root': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'picker_children': {'guest': LOGIN, 'member': '200', 'pflege': '200', 'admin': '200'},
    'classify': {'guest': LOGIN, 'member': '403', 'pflege': '403', 'admin': '200'},
    'classify_post': {'guest': LOGIN, 'member': '403', 'pflege': '403', 'admin': '200'},
    'deletions': {'guest': LOGIN, 'member': '403', 'pflege': '403', 'admin': '200'},
    'resync': {'guest': LOGIN, 'member': '403', 'pflege': '403', 'admin': '302>/docs/'},
}

# Nach UX-7 (Steckbrief DOKUMENTE.md, bestaetigt 24.12.2026):
# - Lesen (Liste, Suche, Ordner, Details, Herunterladen) unveraendert.
# - Hochladen: dieselben Rollen; neu als eigene Formularseite (D3).
# - Umbenennen, Verschieben, Archivieren, Wiederherstellen, Loeschen und
#   Ordnerwaehler gibt es nicht mehr (D2): 404 fuer alle.
# - Zuordnung und Loeschauftraege ohne Oberflaeche (D1): die Adressen fuehren
#   auf Dokumente, das Absenden der Zuordnung ist nicht mehr moeglich.
# - Drive abgleichen bleibt nur Admin (D11).
GONE = {'guest': '404', 'member': '404', 'pflege': '404', 'admin': '404'}
DOCS = '302>/docs/'
AFTER = {
    **{key: BEFORE[key] for key in ('index', 'index_search', 'folder', 'folder_search', 'detail', 'download', 'resync')},
    'upload_page': {'guest': LOGIN, 'member': '403', 'pflege': '200', 'admin': '200'},
    'upload': {'guest': LOGIN, 'member': '403', 'pflege': FOLDER, 'admin': FOLDER},
    **{key: GONE for key in ('rename', 'move', 'archive', 'restore', 'delete', 'picker_root', 'picker_children')},
    'classify': {'guest': LOGIN, 'member': DOCS, 'pflege': DOCS, 'admin': DOCS},
    'classify_post': {'guest': '405', 'member': '405', 'pflege': '405', 'admin': '405'},
    'deletions': {'guest': LOGIN, 'member': DOCS, 'pflege': DOCS, 'admin': DOCS},
}


REPLACED = ('classify', 'deletions')  # Umleitung auf Dokumente ersetzt die Seite


def has_access(result, key=''):
    if key in REPLACED and result == DOCS:
        return False
    return not (result in ('403', '404', '405') or result == LOGIN)


def access_roles(table, key):
    return {role for role in ROLES if has_access(table[key][role], key)}


def test_matrix_matches_after(app, people):
    assert matrix(app, people) == AFTER


READ_KEYS = ('index', 'index_search', 'folder', 'folder_search', 'detail', 'download')


def test_reading_is_unchanged():
    for key in READ_KEYS:
        assert AFTER[key] == BEFORE[key], key


def test_upload_roles_are_unchanged():
    assert access_roles(AFTER, 'upload') == access_roles(BEFORE, 'upload') == {'pflege', 'admin'}
    assert access_roles(AFTER, 'upload_page') == {'pflege', 'admin'}


def test_nobody_gains_write_access():
    for key in AFTER:
        assert access_roles(AFTER, key) <= access_roles(BEFORE, key) or key == 'upload_page', key


def test_resync_stays_admin_only():
    assert access_roles(AFTER, 'resync') == {'admin'}
