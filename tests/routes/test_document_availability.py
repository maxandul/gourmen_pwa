"""Passive Drive absence and reappearance preserve App identity and access policy."""
from datetime import datetime
from unittest.mock import Mock

import pytest
from googleapiclient.errors import HttpError
from httplib2 import Response

from backend.extensions import db
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.document import Document
from backend.models.document_policy import DocumentPolicy
from backend.models.member import Member
from backend.services.document_browser import DocumentBrowserService as Browser
from backend.services.drive_storage import DriveError, DriveStorageService as Drive
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import login, visibility_data

AUTO_SYNC = Drive.auto_sync_document
FETCH_NAME = Drive.fetch_drive_filename
LIVE_LISTING = Drive.list_folder


def snapshot(doc_id):
    row = db.session.get(Document, doc_id)
    return row.id, row.drive_file_id, row.uploader_id, row.event_id, row.created_at


@pytest.mark.parametrize("disappearance", ["trashed", "missing"])
def test_detail_recovers_the_same_document_with_its_board_event(
    app, client, document_case, monkeypatch, disappearance
):
    members, docs = document_case
    doc_id = docs[3]
    with app.app_context():
        db.session.get(Document, doc_id).uploader_id = members[0]
        db.session.commit()
        original = snapshot(doc_id)
    api = Mock()
    get = api.files.return_value.get.return_value.execute
    monkeypatch.setattr(Drive, "_build_drive", lambda: api)
    monkeypatch.setattr(Drive, "auto_sync_document", AUTO_SYNC)
    monkeypatch.setattr(Drive, "fetch_drive_filename", FETCH_NAME)
    live = {"name": "Synthetic document.pdf", "driveId": "root", "parents": ["archive"]}
    if disappearance == "trashed":
        get.return_value = dict(live, trashed=True)
    else:
        get.side_effect = HttpError(Response({"status": 404}), b"synthetic")
    path = f"/docs/file/{doc_id}"
    login(client, members[3])
    assert client.get(path).location == "/docs/"
    assert client.get(path).location == "/docs/"
    with app.app_context():
        unavailable_since = db.session.get(Document, doc_id).unavailable_since
        assert unavailable_since is not None and snapshot(doc_id) == original
        change = AuditEvent.query.filter_by(entity_id=doc_id, action=AuditAction.DOCUMENT_AUTO_SYNCED).one()
        assert change.extra_json == {"actions": ["unavailable"], "reason": f"drive_file_{disappearance}"}

    ordinary = app.test_client()
    login(ordinary, members[1])
    before = get.call_count
    assert ordinary.get(path).status_code == 403
    assert get.call_count == before

    get.side_effect = None
    # A live response for a different Shared Drive cannot reactivate the record.
    get.return_value = dict(live, driveId="other")
    assert client.get(path).location == "/docs/"
    get.return_value = live
    assert client.get(path).status_code == 200
    assert ordinary.get(path).status_code == 403
    with app.app_context():
        row = db.session.get(Document, doc_id)
        assert row.unavailable_since is None and row.drive_parent_id == "archive"
        assert snapshot(doc_id) == original
        assert db.session.get(DocumentPolicy, row.drive_file_id).access_level == "club"
        changes = AuditEvent.query.filter_by(entity_id=doc_id, action=AuditAction.DOCUMENT_AUTO_SYNCED).order_by(AuditEvent.id).all()
        assert [entry.extra_json["actions"] for entry in changes] == [
            ["unavailable"], ["available_again", "parent_updated"],
        ]


def test_only_complete_resync_marks_absence_and_same_id_recovers(app, document_case, monkeypatch):
    members, docs = document_case
    api = Mock()
    list_page = api.files.return_value.list.return_value.execute
    monkeypatch.setattr(Drive, "_build_drive", lambda: api)
    original_file = {"id": "event", "parents": ["archive"]}
    new_file = {"id": "external", "parents": ["folder"]}
    with app.app_context():
        actor = db.session.get(Member, members[3])
        doc_id = docs[3]
        db.session.get(Document, doc_id).uploader_id = members[2]
        db.session.commit()
        original = snapshot(doc_id)

        list_page.side_effect = [
            {"files": [new_file], "nextPageToken": "next"},
            {"files": [], "incompleteSearch": True},
        ]
        with pytest.raises(DriveError, match="vollständige Liste"):
            Drive.admin_full_resync(actor)
        assert db.session.get(Document, doc_id).unavailable_since is None
        external = Document.query.filter_by(drive_file_id="external").one()
        assert external.uploader_id is None and external.event_id is None

        list_page.side_effect = None
        list_page.return_value = {"files": [new_file]}
        assert Drive.admin_full_resync(actor).unavailable == len(docs)
        assert db.session.get(Document, doc_id).unavailable_since is not None
        assert Drive.admin_full_resync(actor).total_changes == 0

        list_page.return_value = {"files": [original_file, new_file]}
        report = Drive.admin_full_resync(actor)
        assert (report.available_again, report.imported, report.parent_updates) == (1, 0, 1)
        assert snapshot(doc_id) == original
        assert db.session.get(Document, doc_id).unavailable_since is None
        assert Drive.admin_full_resync(actor).total_changes == 0


def test_download_does_not_fetch_media_for_a_trashed_document(app, document_case, monkeypatch):
    members, docs = document_case
    api = Mock()
    monkeypatch.setattr(Drive, "_build_drive", lambda: api)
    monkeypatch.setattr(Drive, "_drive_file_meta", lambda *_: {"trashed": True, "parents": ["folder"]})
    with app.app_context():
        with pytest.raises(DriveError, match="nicht verfügbar"):
            Drive.download_document(db.session.get(Document, docs[0]), reader=db.session.get(Member, members[1]))
    api.files.return_value.get_media.assert_not_called()


def test_live_folder_keeps_uploader_and_filters_protected_event_after_reappearance(
    app, document_case, monkeypatch
):

    members, docs = document_case
    monkeypatch.setattr(Drive, "_build_drive", lambda: object())
    monkeypatch.setattr(Drive, "list_folder", LIVE_LISTING)
    monkeypatch.setattr(Drive, "_list_children_paged", lambda *_: [
        {"id": "event", "name": "Synthetic document.pdf", "mimeType": "application/pdf"},
    ])
    with app.app_context():
        document = db.session.get(Document, docs[3])
        document.uploader_id = members[0]
        document.unavailable_since = datetime.utcnow()
        db.session.commit()
        admin = db.session.get(Member, members[3])
        ordinary = db.session.get(Member, members[1])
        row, = Browser.listing(admin, "folder").files
        assert (row.document_id, row.uploader_id, row.can_manage) == (document.id, members[0], False)
        assert Browser.listing(ordinary, "folder").files == []
        with pytest.raises(PermissionError):
            Browser.require_document(admin, document, write=True)
