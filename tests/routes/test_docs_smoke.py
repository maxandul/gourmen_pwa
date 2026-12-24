"""Smoke-Tests fuer Vereinsdokumente (/docs, Stand UX-7): Template + DB, kein Google Live-API."""

from datetime import datetime
from unittest.mock import patch

import pytest

from backend.extensions import db
from backend.models.document import Document
from backend.models.member import Member
from backend.models.member_area_grant import MemberAreaGrant
from backend.services.drive_storage import (
    DriveError, DriveStorageService as Drive, FileRow, FolderListing, FolderMeta, FolderRef,
    SearchHit, SearchResults,
)

ROOT = 'test-shared-drive-id'


@pytest.fixture
def drive(app, monkeypatch):
    app.config.update(GOOGLE_DRIVE_ID=ROOT, DRIVE_ARCHIVE_FOLDER_ID='archiv', DRIVE_FEATURE_ENABLED=True)
    with app.app_context():
        doc = Document(drive_file_id='known', drive_parent_id='prot')
        db.session.add(doc); db.session.commit()
        doc_id = doc.id

    def listing(folder):
        if folder == ROOT:
            return FolderListing(ROOT, [FolderMeta('prot', 'Protokolle', 3), FolderMeta('archiv', 'Archiv', 1)], [])
        return FolderListing(folder, [FolderMeta('gv', 'GV 2026', 1)], [
            FileRow('known', 'Protokoll März.pdf', 'application/pdf', datetime(2026, 3, 1),
                    'https://drive.example.test/known', doc_id, None, 10, relative_label='vor 3 Tagen'),
            FileRow('extern', 'Statuten.pdf', 'application/pdf', datetime(2025, 3, 12),
                    'https://drive.example.test/extern', None, None, 10)])

    monkeypatch.setattr(Drive, 'list_folder', staticmethod(listing))
    monkeypatch.setattr(Drive, 'get_folder_breadcrumb', staticmethod(
        lambda f: {'prot': [FolderRef('prot', 'Protokolle')],
                   'gv': [FolderRef('prot', 'Protokolle'), FolderRef('gv', 'GV 2026')]}.get(f, [])))
    monkeypatch.setattr(Drive, 'get_web_view_link_for_folder_id', staticmethod(lambda f: 'https://drive.example.test/f/' + f))
    monkeypatch.setattr(Drive, 'search_files', staticmethod(lambda *a, **k: SearchResults()))
    return doc_id


def test_index_lists_folders_with_search_and_no_legacy_tools(logged_in_client, drive):
    html = logged_in_client.get('/docs/').get_data(as_text=True)
    assert 'Dokumente</h1>' in html and 'Suche in allen Dokumenten' in html
    assert 'Protokolle' in html and 'Archiv' in html and 'Im Drive öffnen' in html
    for gone in ('Root-Zuordnung', 'Loeschauftraege', 'docs-folder-tile', 'Einträge', 'Ordner wählen',
                 'docs-upload-modal', 'Hochladen'):
        assert gone not in html, gone


def test_folder_has_parent_back_link_and_split_rows(app, logged_in_client, drive):
    html = logged_in_client.get('/docs/folder/gv').get_data(as_text=True)
    assert 'Zurück zu Protokolle' in html and 'Dokumente › Protokolle › GV 2026' in html
    html = logged_in_client.get('/docs/folder/prot').get_data(as_text=True)
    assert 'Zurück zu Dokumente' in html
    # Datei, die die App kennt: Name oeffnet im Drive, Nebenknopf zu den Details (Symbol).
    assert 'item-list__item--split' in html and f'/docs/file/{drive}"' in html
    assert 'aria-label="Details zu Protokoll März.pdf"' in html
    assert 'im Drive abgelegt' in html and 'https://drive.example.test/extern' in html
    assert html.count('class="item-list__aside') == 1
    assert 'docs-file-row__kebab' not in html and 'Umbenennen' not in html


def test_search_states_are_distinct(logged_in_client, drive, monkeypatch):
    html = logged_in_client.get('/docs/?q=P').get_data(as_text=True)
    assert 'Gib mindestens 2 Zeichen ein.' in html and 'noch keine Ordner' not in html
    html = logged_in_client.get('/docs/?q=Sushi').get_data(as_text=True)
    assert 'Keine Treffer für «Sushi».' in html and 'nicht geklappt' not in html

    def broken(*a, **k):
        raise DriveError('synthetisch')
    monkeypatch.setattr(Drive, 'search_files', staticmethod(broken))
    html = logged_in_client.get('/docs/folder/prot?q=Protokoll').get_data(as_text=True)
    assert 'Die Suche hat gerade nicht geklappt.' in html and 'Keine Treffer' not in html
    assert 'Erneut versuchen' in html and 'value="Protokoll"' in html

    many = SearchResults([SearchHit('known', 'Protokoll März.pdf', 'application/pdf', 'prot', [FolderRef('prot', 'Protokolle')], 'https://drive.example.test/known')])
    many.incomplete = True
    monkeypatch.setattr(Drive, 'search_files', staticmethod(lambda *a, **k: many))
    html = logged_in_client.get('/docs/?q=Protokoll').get_data(as_text=True)
    assert '1 Treffer für «Protokoll»' in html and 'Es gibt mehr Treffer' in html
    assert 'aria-label="Ordner von Protokoll März.pdf"' in html and 'Dokumente › Protokolle' in html


def test_root_load_error_is_not_an_empty_drive(logged_in_client, drive, monkeypatch):
    def broken(folder):
        raise DriveError('synthetisch')
    monkeypatch.setattr(Drive, 'list_folder', staticmethod(broken))
    html = logged_in_client.get('/docs/').get_data(as_text=True)
    assert 'Die Ordner liessen sich gerade nicht laden.' in html and 'noch keine Ordner' not in html


def test_google_api_error_becomes_a_message(app, logged_in_client, drive, monkeypatch):
    """A-091: ein HttpError (z.B. 403) endet als Meldung, nicht als Absturz."""
    from googleapiclient.errors import HttpError
    from httplib2 import Response

    def forbidden(*a, **k):
        raise HttpError(Response({'status': 403}), b'{"error": "forbidden"}')
    monkeypatch.setattr(Drive, 'search_files', staticmethod(forbidden))
    assert 'nicht geklappt' in logged_in_client.get('/docs/?q=Protokoll').get_data(as_text=True)
    monkeypatch.setattr(Drive, 'list_folder', staticmethod(forbidden))
    response = logged_in_client.get('/docs/folder/prot')
    assert response.status_code == 302 and response.headers['Location'].endswith('/docs/')
    monkeypatch.setattr(Drive, 'auto_sync_document', staticmethod(forbidden))
    monkeypatch.setattr(Drive, 'fetch_drive_filename', staticmethod(forbidden))
    monkeypatch.setattr(Drive, 'get_web_view_link', staticmethod(forbidden))
    html = logged_in_client.get(f'/docs/file/{drive}').get_data(as_text=True)
    assert 'Der Stand im Drive liess sich gerade nicht prüfen.' in html
    monkeypatch.setattr(Drive, 'download_document', staticmethod(forbidden))
    response = logged_in_client.get(f'/docs/file/{drive}/download')
    assert response.status_code == 302 and response.headers['Location'].endswith(f'/docs/file/{drive}')


@pytest.fixture
def keeper(app, logged_in_client, drive):
    with app.app_context():
        member = Member.query.first()
        db.session.add(MemberAreaGrant(member_id=member.id, scope='documents_manage', granted_by=member.id))
        db.session.commit()
    return logged_in_client


def test_upload_page_keeps_input_on_missing_file(app, keeper, monkeypatch):
    """A-127: fehlt die Datei, bleibt der Dateiname stehen und der Fehler steht am Feld."""
    monkeypatch.setattr('backend.routes.docs._validate_csrf_or_403', lambda: None)
    html = keeper.get('/docs/folder/prot').get_data(as_text=True)
    assert '/docs/upload?folder=prot' in html
    page = keeper.get('/docs/upload?folder=prot')
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert 'Ordner: Dokumente › Protokolle' in html and 'Zurück zu Protokolle' in html and 'event_id' not in html
    with patch.object(Drive, 'upload_document') as upload:
        response = keeper.post('/docs/upload', data={'drive_folder_id': 'prot', 'title': 'Mein Protokoll'})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert 'Bitte wähle eine Datei.' in html and 'value="Mein Protokoll"' in html
    upload.assert_not_called()


def test_upload_drive_failure_keeps_input(app, keeper, monkeypatch):
    from io import BytesIO
    monkeypatch.setattr('backend.routes.docs._validate_csrf_or_403', lambda: None)

    def broken(**k):
        raise DriveError('synthetisch')
    monkeypatch.setattr(Drive, 'upload_document', staticmethod(broken))
    response = keeper.post('/docs/upload', data={'drive_folder_id': 'prot', 'title': 'Mein Protokoll',
                                                 'file': (BytesIO(b'x'), 'p.pdf')})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert 'Hochladen hat gerade nicht geklappt.' in html and 'value="Mein Protokoll"' in html


def test_upload_without_folder_goes_back_to_documents(keeper):
    response = keeper.get('/docs/upload')
    assert response.status_code == 302 and response.headers['Location'].endswith('/docs/')
    response = keeper.get(f'/docs/upload?folder={ROOT}')
    assert response.status_code == 302


def test_detail_shows_values_and_history(app, logged_in_client, drive, monkeypatch):
    monkeypatch.setattr(Drive, 'auto_sync_document', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(Drive, 'fetch_drive_filename', staticmethod(lambda doc: 'Protokoll März.pdf'))
    monkeypatch.setattr(Drive, 'get_web_view_link', staticmethod(lambda doc: 'https://drive.example.test/known'))
    html = logged_in_client.get(f'/docs/file/{drive}').get_data(as_text=True)
    assert 'Protokoll März.pdf</h1>' in html or 'Protokoll März.pdf' in html
    assert 'Zurück zu Protokolle' in html and 'Im Drive öffnen' in html and 'Herunterladen' in html
    assert 'Angaben' in html and 'Verlauf' in html and 'Endgültig löschen' not in html
    assert 'Zuordnung' not in html and 'Umbenennen' not in html
