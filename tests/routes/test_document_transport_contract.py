"""Drive transport failures through the actual document routes and service."""
from io import BytesIO
from unittest.mock import Mock

import pytest
from googleapiclient.errors import HttpError
from httplib2 import Response

from backend.extensions import db
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.document import Document
from backend.models.document_deletion import DocumentDeletionRequest
from backend.models.member_area_grant import MemberAreaGrant
from backend.services.drive_storage import DriveStorageService as Drive
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import login, visibility_data
from tests.services.test_accounting_year_guards import csrf

DETAIL_FILENAME = Drive.fetch_drive_filename
AUTO_SYNC = Drive.auto_sync_document
RAW_METADATA = Drive._drive_file_meta
PRIVATE_MARKER = 'Synthetic provider response'


def denied():
    return HttpError(Response({'status': 403}), PRIVATE_MARKER.encode())


def test_rename_failure_is_reported_without_app_mutation(app, client, document_case, monkeypatch, caplog):
    members, docs = document_case
    login(client, members[3])
    api = Mock()
    api.files.return_value.update.return_value.execute.side_effect = denied()
    monkeypatch.setattr(Drive, '_build_drive', lambda: api)
    monkeypatch.setattr(Drive, '_drive_file_meta', lambda *_: {'name': 'Original.pdf', 'parents': ['folder']})
    monkeypatch.setattr(Drive, '_resolve_filename_collision', lambda _drive, _folder, name: name)
    with app.app_context():
        last_seen = db.session.get(Document, docs[0]).last_seen_at

    response = client.post(f'/docs/file/{docs[0]}/rename',
                           data={'csrf_token': csrf(client, app), 'title': 'Corrected'},
                           follow_redirects=True)
    assert response.status_code == 200
    assert 'Umbenennen fehlgeschlagen' in response.text and 'Datei wurde umbenannt.' not in response.text
    assert PRIVATE_MARKER not in response.text + caplog.text
    api.files.return_value.update.assert_called_once()
    with app.app_context():
        assert db.session.get(Document, docs[0]).last_seen_at == last_seen
        assert AuditEvent.query.filter_by(action=AuditAction.DOCUMENT_RENAMED).count() == 0


def test_detail_metadata_failure_responds_503_and_can_be_retried(app, client, document_case, monkeypatch, caplog):
    members, docs = document_case
    login(client, members[1])
    api = Mock()
    api.files.return_value.get.return_value.execute.side_effect = [
        denied(), {'name': 'Recovered filename.pdf', 'parents': ['folder']},
    ]
    monkeypatch.setattr(Drive, '_build_drive', lambda: api)
    monkeypatch.setattr(Drive, '_drive_file_meta', RAW_METADATA)
    monkeypatch.setattr(Drive, 'fetch_drive_filename', DETAIL_FILENAME)

    path = f'/docs/file/{docs[0]}'
    response = client.get(path)
    assert response.status_code == 503
    assert 'Dokument konnte nicht geladen werden.' in response.text
    assert PRIVATE_MARKER not in response.text + caplog.text
    assert client.get(path).status_code == 200
    with app.app_context():
        assert db.session.get(Document, docs[0]).drive_parent_id == 'folder'


def test_detail_reports_failed_sync_when_later_metadata_is_available(app, client, document_case, monkeypatch, caplog):
    members, docs = document_case
    login(client, members[1])
    api = Mock()
    api.files.return_value.get.return_value.execute.side_effect = [
        denied(), {'name': 'Readable filename.pdf', 'parents': ['folder']},
    ]
    monkeypatch.setattr(Drive, '_build_drive', lambda: api)
    monkeypatch.setattr(Drive, 'auto_sync_document', AUTO_SYNC)
    monkeypatch.setattr(Drive, 'fetch_drive_filename', DETAIL_FILENAME)

    response = client.get(f'/docs/file/{docs[0]}')
    assert response.status_code == 200
    assert 'Readable filename.pdf' in response.text
    assert 'Drive-Status konnte gerade nicht abgeglichen werden.' in response.text
    assert PRIVATE_MARKER not in response.text + caplog.text
    with app.app_context():
        document = db.session.get(Document, docs[0])
        assert document.drive_parent_id == 'folder' and document.last_seen_at is None


def test_delete_filename_preflight_failure_creates_no_intent(app, client, document_case, monkeypatch, caplog):
    members, docs = document_case
    login(client, members[3])
    api = Mock()
    monkeypatch.setattr(Drive, '_build_drive', lambda: api)
    monkeypatch.setattr(Drive, '_drive_file_meta', Mock(side_effect=denied()))
    monkeypatch.setattr(Drive, 'document_is_under_archive', lambda _: True)
    monkeypatch.setattr(Drive, 'fetch_drive_filename', DETAIL_FILENAME)

    detail = f'/docs/file/{docs[0]}'
    response = client.post(detail + '/delete', data={
        'csrf_token': csrf(client, app), 'confirm_filename': 'Original.pdf',
        'retention_confirmed': 'on', 'retention_reason': 'Synthetic reason',
    })
    assert (response.status_code, response.location) == (302, detail)
    with client.session_transaction() as state:
        assert state['_flashes'][-1] == ('error', 'Drive-Zugriff fehlgeschlagen.')
    assert PRIVATE_MARKER not in caplog.text
    api.files.assert_not_called()
    with app.app_context():
        assert db.session.get(Document, docs[0]) is not None
        assert DocumentDeletionRequest.query.count() == 0


def test_resync_second_page_failure_keeps_progress_and_skips_orphan_pass(app, client, document_case, monkeypatch):
    members, docs = document_case
    login(client, members[3])
    api = Mock()
    imported = {'id': 'synthetic-import', 'mimeType': 'application/pdf', 'parents': ['folder']}
    api.files.return_value.list.return_value.execute.side_effect = [
        {'nextPageToken': 'second', 'files': [imported]}, denied(),
    ]
    monkeypatch.setattr(Drive, '_build_drive', lambda: api)
    response = client.post('/docs/admin/resync', data={'csrf_token': csrf(client, app)}, follow_redirects=True)
    assert response.status_code == 200
    assert 'Drive-Abgleich abgebrochen' in response.text
    assert 'Bereits gespeicherte Änderungen bleiben erhalten.' in response.text
    assert 'Drive-Re-Sync fertig' not in response.text
    with app.app_context():
        row = Document.query.filter_by(drive_file_id='synthetic-import').one()
        imported_id = row.id
        assert row.uploader_id is None
        assert all(db.session.get(Document, did) is not None for did in docs)

    existing = {'id': 'club', 'mimeType': 'application/pdf', 'parents': ['folder']}
    # Include the full existing inventory in the successful retry.
    remainder = [dict(existing, id=drive_id) for drive_id in ('club', 'board', 'unknown', 'event')]
    api.files.return_value.list.return_value.execute.side_effect = [
        {'nextPageToken': 'second', 'files': [imported]}, {'files': remainder},
    ]
    retry = client.post('/docs/admin/resync', data={'csrf_token': csrf(client, app)}, follow_redirects=True)
    assert 'Drive-Re-Sync fertig' in retry.text
    with app.app_context():
        assert Document.query.filter_by(drive_file_id='synthetic-import').one().id == imported_id


@pytest.mark.parametrize('outcome', ['timeout', 'quota', 'saved'])
def test_upload_reports_transport_failure_or_saved_file_when_filename_read_fails(
    app, client, document_case, monkeypatch, outcome
):
    members, docs = document_case
    login(client, members[3])
    monkeypatch.setattr(Drive, 'assert_is_folder_in_drive', lambda *_: None)
    monkeypatch.setattr(Drive, '_build_drive', lambda: object())
    monkeypatch.setattr(Drive, '_resolve_filename_collision', lambda _drive, _folder, name: name)
    monkeypatch.setattr(Drive, 'fetch_drive_filename', DETAIL_FILENAME)
    metadata = Mock(side_effect=denied())
    monkeypatch.setattr(Drive, '_drive_file_meta', metadata)
    quota = HttpError(Response({'status': 403}), b'{"error":{"errors":[{"reason":"storageQuotaExceeded"}]}}')
    create = Mock(return_value={'id': 'saved-file', 'parents': ['folder']})
    if outcome != 'saved':
        create.side_effect = quota if outcome == 'quota' else TimeoutError(PRIVATE_MARKER)
    monkeypatch.setattr(Drive, '_drive_create_file', create)

    response = client.post('/docs/upload', data={
        'csrf_token': csrf(client, app), 'file': (BytesIO(b'synthetic'), 'test.pdf'),
        'drive_folder_id': 'folder', 'title': 'Synthetic title',
    }, follow_redirects=True)
    assert PRIVATE_MARKER not in response.text
    create.assert_called_once()
    if outcome == 'saved':
        assert response.status_code == 200 and 'Datei wurde hochgeladen.' in response.text
        metadata.assert_called_once()
    else:
        assert response.status_code == 503
        assert ('Drive-Speicher ist voll' if outcome == 'quota' else 'Drive-Upload fehlgeschlagen') in response.text
        assert 'Synthetic title' in response.text
        metadata.assert_not_called()
    with app.app_context():
        assert Document.query.filter_by(drive_file_id='saved-file').count() == int(outcome == 'saved')


@pytest.mark.parametrize('invalid', ['unknown', 'hidden'])
def test_invalid_event_is_rejected_before_file_creation(
    app, client, document_case, visibility_data, monkeypatch, invalid
):
    members, _ = document_case
    _, events = visibility_data
    login(client, members[1])
    with app.app_context():
        db.session.add(MemberAreaGrant(member_id=members[1], scope='documents_manage', granted_by=members[3]))
        db.session.commit()
        before = Document.query.count()
    create = Mock()
    monkeypatch.setattr(Drive, '_drive_create_file', create)

    event_id = 99999 if invalid == 'unknown' else events[2]
    response = client.post('/docs/upload', data={
        'csrf_token': csrf(client, app), 'file': (BytesIO(b'synthetic'), 'test.pdf'),
        'drive_folder_id': 'folder', 'title': 'Synthetic title', 'event_id': str(event_id),
    })
    assert response.status_code == 403
    create.assert_not_called()
    with app.app_context():
        assert Document.query.count() == before
