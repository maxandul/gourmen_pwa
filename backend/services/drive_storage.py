"""DriveStorageService – Vereinsdokumente im Google Shared Drive.

Authoritative Spezifikation: docs/capabilities/drive.md (Drive-Browser-Modell).

Authentifiziert via Service-Account-Key aus `GOOGLE_SERVICE_ACCOUNT_KEY`
(Base64-encoded JSON), arbeitet auf dem Shared Drive `GOOGLE_DRIVE_ID`.
Drive und lokale DB bilden keine gemeinsame Transaktion. Kritische externe
Loeschaktionen verwenden ein dauerhaftes lokales Intent-/Abschlussjournal.

Strikte App-Regel: Routes rufen Services, Services rufen Models und externe
APIs. Routes enthalten keine Drive-Aufrufe direkt.
"""

from __future__ import annotations

import base64
import binascii
import io
import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from typing import IO

from flask import current_app
from google.auth.exceptions import TransportError
from googleapiclient.errors import HttpError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from backend.extensions import db
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.document import Document
from backend.models.member import Member
from backend.services.security import SecurityService

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class DriveError(Exception):
    """Generischer Drive-Fehler."""


class DriveNotConfiguredError(DriveError):
    """`GOOGLE_SERVICE_ACCOUNT_KEY` oder `GOOGLE_DRIVE_ID` fehlen."""


class DriveQuotaExceededError(DriveError):
    """Shared Drive ist voll (Workspace Starter: 30 GB)."""


class DriveValidationError(DriveError):
    """Validierung gegen MIME-Allowlist, Groessen-Limit, Filename-Regeln."""


class DriveSanitizationError(DriveError):
    """SVG kann nicht sicher sanitiziert werden."""


def _document_drive_errors(method):
    """Translate transport failures at the document service boundary."""
    @wraps(method)
    def wrapped(*args, **kwargs):
        try:
            return method(*args, **kwargs)
        except HttpError as exc:
            status = exc.resp.status
            message = {
                403: "Drive-Zugriff fehlgeschlagen.",
                404: "Drive-Objekt nicht verfügbar.",
            }.get(status, "Drive-Anfrage fehlgeschlagen.")
            raise DriveError(message) from None
        except (OSError, TransportError):
            raise DriveError("Drive ist gerade nicht erreichbar.") from None

    return wrapped


# ---------------------------------------------------------------------------
# Konstanten (Capability Sektion 11)
# ---------------------------------------------------------------------------


MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024  # 100 MB Hard-Limit pro Datei
MAX_FILENAME_STEM_LENGTH = 200

ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/plain",
        "application/rtf",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "image/heic",
        "image/heif",
        "image/svg+xml",
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.spreadsheet",
        "application/vnd.google-apps.presentation",
    }
)

GOOGLE_FOLDER_MIME = "application/vnd.google-apps.folder"

DRIVE_SCOPES = ("https://www.googleapis.com/auth/drive",)


# ---------------------------------------------------------------------------
# Result-Datentypen
# ---------------------------------------------------------------------------


@dataclass
class FolderRef:
    """Ein Ordner-Pfad-Segment (Drive-File-ID + Anzeigename)."""

    id: str
    name: str


@dataclass
class FolderMeta:
    """Subfolder-Kachel in der UI."""

    id: str
    name: str
    direct_child_count: int


@dataclass
class FileRow:
    """Ein nicht-Ordner-Eintrag aus Drive mit optionaler DB-Verknuepfung."""

    drive_file_id: str
    name: str
    mime_type: str | None
    modified_time: datetime | None
    web_view_link: str | None
    document_id: int | None
    uploader_id: int | None
    size_bytes: int | None
    uploader_display: str = "extern via Drive"
    icon_name: str = "file"
    relative_label: str = "–"
    document_under_archive: bool = False
    document_available: bool = True


@dataclass
class FolderListing:
    """Inhalt eines Drive-Ordners."""

    folder_id: str
    subfolders: list[FolderMeta]
    files: list[FileRow]


@dataclass
class SearchHit:
    """Treffer aus Drive-Volltextsuche."""

    drive_file_id: str
    name: str
    mime_type: str | None
    parent_id: str | None
    breadcrumb: list[FolderRef]
    web_view_link: str | None = None
    icon_name: str = "file"


class SearchResults(list):
    """List-compatible search hits; limited means completeness is not guaranteed."""

    def __init__(self, hits=(), *, limited=False):
        super().__init__(hits)
        self.limited = limited


@dataclass
class SyncResult:
    """Ergebnis eines per-Document-Auto-Syncs (Capability Sektion 9.2)."""

    document_id: int
    drift_detected: bool = False
    actions: list[str] = field(default_factory=list)
    note: str | None = None


@dataclass
class ResyncReport:
    """Sammlung aus dem Admin-Re-Sync (Capability Sektion 9.3)."""

    imported: int = 0
    unavailable: int = 0
    available_again: int = 0
    parent_updates: int = 0
    files_seen: int = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    finished_at: datetime | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def total_changes(self) -> int:
        return self.imported + self.unavailable + self.available_again + self.parent_updates


# ---------------------------------------------------------------------------
# Filename-Sanitization (Capability Sektion 7.4)
# ---------------------------------------------------------------------------


_ILLEGAL_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_MULTI_WHITESPACE = re.compile(r"\s+")


def sanitize_drive_filename(title: str, extension: str | None) -> str:
    """Erzeugt einen Drive-tauglichen Filename aus Titel + Extension."""
    base = title or ""
    base = _ILLEGAL_FILENAME_CHARS.sub("-", base)
    base = _MULTI_WHITESPACE.sub(" ", base).strip()
    base = base[:150].rstrip(". ")
    if not base or not re.search(r"[A-Za-z0-9\u00C0-\u017F]", base):
        base = "Untitled"

    if not extension:
        return base

    ext = extension.lstrip(".").strip()
    return f"{base}.{ext}" if ext else base


def relative_modified_label(modified: datetime | None) -> str:
    """Relative Zeitangabe fuer Listen (UTC, schlanke Heuristik)."""
    if modified is None:
        return "–"
    now = datetime.utcnow()
    delta = now - modified
    if delta.total_seconds() < 60:
        return "gerade eben"
    if delta.total_seconds() < 3600:
        m = int(delta.total_seconds() // 60)
        return f"vor {m} Min."
    if delta.days == 0:
        h = int(delta.total_seconds() // 3600)
        return f"vor {h} Std."
    if delta.days == 1:
        return "gestern"
    if delta.days < 7:
        return f"vor {delta.days} Tagen"
    return modified.strftime("%d.%m.%Y")


def mime_to_lucide_icon(mime: str | None, filename: str) -> str:
    """Lucide-Icon-Name fuer MIME-Gruppe (Capability UX)."""
    if mime == "application/pdf":
        return "file-text"
    if mime in (
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ):
        return "file-text"
    if mime in (
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ):
        return "sheet"
    if mime in (
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ):
        return "presentation"
    if mime and mime.startswith("image/"):
        return "image"
    low = (filename or "").lower()
    if low.endswith(".pdf"):
        return "file-text"
    return "file"


# ---------------------------------------------------------------------------
# SVG-Sanitization (Capability Sektion 11.3)
# ---------------------------------------------------------------------------


_SAFE_SVG_HREF = re.compile(r"^(#|\s*$)")
_SVG_EVENT_HANDLER_ATTR = re.compile(r"^on[a-z]+$", re.IGNORECASE)
_SVG_FORBIDDEN_TAGS = {"script", "foreignObject", "iframe", "object", "embed"}


def _strip_active_attrs(elem) -> None:
    """Entferne Event-Handler- und unsichere Href-Attribute auf einem Element."""
    for attr_name in list(elem.attrib.keys()):
        attr_local = attr_name.split("}", 1)[1] if "}" in attr_name else attr_name
        if _SVG_EVENT_HANDLER_ATTR.match(attr_local):
            del elem.attrib[attr_name]
            continue
        if attr_local == "href":
            value = (elem.attrib.get(attr_name) or "").strip()
            if not _SAFE_SVG_HREF.match(value):
                del elem.attrib[attr_name]


def sanitize_svg_bytes(svg_bytes: bytes) -> bytes:
    """Strippt aktive Inhalte aus einem SVG."""
    try:
        from defusedxml import ElementTree as DefusedET
    except ImportError as exc:  # pragma: no cover - defusedxml ist Pflicht
        raise DriveSanitizationError(
            "defusedxml fehlt. SVG-Sanitization nicht moeglich."
        ) from exc

    import xml.etree.ElementTree as ET

    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

    try:
        root = DefusedET.fromstring(svg_bytes)
    except Exception as exc:  # malformed XML / DTD-Angriff
        raise DriveSanitizationError(
            f"SVG ist kein gueltiges XML oder enthaelt blockierte Konstrukte: {exc}"
        ) from exc

    def _local(name: str) -> str:
        return name.split("}", 1)[1] if "}" in name else name

    _strip_active_attrs(root)

    def _walk(parent: ET.Element) -> None:
        for child in list(parent):
            tag_local = _local(child.tag)
            if tag_local in _SVG_FORBIDDEN_TAGS:
                parent.remove(child)
                continue
            _strip_active_attrs(child)
            _walk(child)

    _walk(root)

    output = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return output


# ---------------------------------------------------------------------------
# Drive-Helfer
# ---------------------------------------------------------------------------


def _parse_drive_time(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is not None:
        from datetime import timezone as tz

        dt = dt.astimezone(tz.utc).replace(tzinfo=None)
    return dt


def _escape_drive_query_literal(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _is_transient_drive_error(exc: BaseException) -> bool:
    if isinstance(exc, HttpError):
        status = getattr(exc.resp, "status", None) if hasattr(exc, "resp") else None
        try:
            status = int(status) if status is not None else None
        except (TypeError, ValueError):
            status = None
        return status in {429, 500, 502, 503, 504}

    return isinstance(exc, (TimeoutError, ConnectionError))


_drive_retry = retry(
    retry=retry_if_exception(_is_transient_drive_error),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=16),
    reraise=True,
)


class DriveStorageService:
    """Service-Layer fuer Google Shared Drive Operations."""

    @classmethod
    def _require_document_permission(cls, document, actor, *, write=False):
        from backend.services.document_permissions import DocumentPermissionService as Policy
        check = Policy.can_manage_document if write else Policy.can_read_document
        if not check(actor, document, root_id=current_app.config.get('GOOGLE_DRIVE_ID')):
            raise DriveValidationError('Dokumentzugriff nicht erlaubt.')

    @staticmethod
    def _require_folder_write(folder_id, actor):
        from backend.services.document_permissions import DocumentPermissionService as Policy
        if not Policy.can_manage_item(actor, folder_id, is_folder=True):
            raise DriveValidationError('Zielordner nicht erlaubt.')

    @classmethod
    def classification_metadata(cls, drive_id):
        drive = cls._build_drive()
        meta = cls._drive_file_meta(drive, drive_id)
        if meta.get('trashed') or not cls._folder_reachable_from_root(drive, drive_id, cls.get_root_id()):
            raise DriveValidationError('Objekt liegt nicht im Vereins-Drive.')
        return dict(meta, is_folder=meta.get('mimeType') == GOOGLE_FOLDER_MIME)

    # -- Auth / Client ------------------------------------------------------

    @staticmethod
    def _get_drive_id() -> str:
        drive_id = current_app.config.get("GOOGLE_DRIVE_ID")
        if not drive_id:
            raise DriveNotConfiguredError("GOOGLE_DRIVE_ID ist nicht konfiguriert.")
        return drive_id

    @classmethod
    def get_root_id(cls) -> str:
        """Shared-Drive-Wurzel (= konfigurierte GOOGLE_DRIVE_ID)."""
        return cls._get_drive_id()

    @staticmethod
    def _archive_folder_id_config() -> str | None:
        raw = (current_app.config.get("DRIVE_ARCHIVE_FOLDER_ID") or "").strip()
        return raw or None

    @classmethod
    def _archive_folder_id_required(cls) -> str:
        aid = cls._archive_folder_id_config()
        if not aid:
            raise DriveNotConfiguredError(
                "DRIVE_ARCHIVE_FOLDER_ID ist nicht gesetzt (Archiv-Folder-ID aus Drive)."
            )
        return aid

    @staticmethod
    def _load_credentials():
        try:
            from google.oauth2 import service_account
        except ImportError as exc:
            raise DriveError(
                "google-auth ist nicht installiert. requirements.txt aktualisieren."
            ) from exc

        raw_key = current_app.config.get("GOOGLE_SERVICE_ACCOUNT_KEY")
        if not raw_key:
            raise DriveNotConfiguredError(
                "GOOGLE_SERVICE_ACCOUNT_KEY ist nicht konfiguriert."
            )

        try:
            decoded = base64.b64decode(raw_key, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as exc:
            raise DriveNotConfiguredError(
                "GOOGLE_SERVICE_ACCOUNT_KEY ist kein gueltiges Base64."
            ) from exc

        try:
            info = json.loads(decoded)
        except json.JSONDecodeError as exc:
            raise DriveNotConfiguredError(
                "GOOGLE_SERVICE_ACCOUNT_KEY enthaelt kein gueltiges JSON."
            ) from exc

        return service_account.Credentials.from_service_account_info(
            info, scopes=list(DRIVE_SCOPES)
        )

    @classmethod
    def _build_drive(cls):
        try:
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise DriveError(
                "google-api-python-client ist nicht installiert."
            ) from exc

        creds = cls._load_credentials()
        return build("drive", "v3", credentials=creds, cache_discovery=False)

    # -- Validierung --------------------------------------------------------

    @staticmethod
    def validate_upload(
        size_bytes: int,
        mime_type: str,
        filename_stem: str,
    ) -> None:
        """Server-seitige Validierung (Capability Sektion 11.4)."""
        if size_bytes is None or size_bytes <= 0:
            raise DriveValidationError("Datei ist leer.")
        if size_bytes > MAX_FILE_SIZE_BYTES:
            raise DriveValidationError(
                "Datei ist zu gross (Limit: 100 MB)."
            )
        if mime_type not in ALLOWED_MIME_TYPES:
            raise DriveValidationError(
                f"Dateityp «{mime_type}» ist nicht erlaubt."
            )
        stem = (filename_stem or "").strip()
        if not stem:
            raise DriveValidationError("Dateiname (Titel) ist erforderlich.")
        if len(stem) > MAX_FILENAME_STEM_LENGTH:
            raise DriveValidationError(
                f"Dateiname ist zu lang (Limit: {MAX_FILENAME_STEM_LENGTH} Zeichen)."
            )

    # -- Listing ------------------------------------------------------------

    @staticmethod
    @_drive_retry
    def _list_children_paged(drive, parent_id: str, drive_id: str) -> list[dict]:
        out: list[dict] = []
        page_token: str | None = None
        q_parent = _escape_drive_query_literal(parent_id)
        while True:
            response = (
                drive.files()
                .list(
                    q=f"'{q_parent}' in parents and trashed = false",
                    corpora="drive",
                    driveId=drive_id,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                    fields=(
                        "nextPageToken, files(id, name, mimeType, size, "
                        "webViewLink, parents, modifiedTime)"
                    ),
                    pageSize=200,
                    pageToken=page_token,
                )
                .execute()
            )
            out.extend(response.get("files", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return out

    @classmethod
    @_drive_retry
    def _count_direct_children(cls, drive, folder_id: str, drive_id: str) -> int:
        q_parent = _escape_drive_query_literal(folder_id)
        count = 0
        page_token: str | None = None
        while True:
            response = (
                drive.files()
                .list(
                    q=f"'{q_parent}' in parents and trashed = false",
                    corpora="drive",
                    driveId=drive_id,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                    fields="nextPageToken, files(id)",
                    pageSize=1000,
                    pageToken=page_token,
                )
                .execute()
            )
            count += len(response.get("files", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return count

    @classmethod
    @_document_drive_errors
    def list_folder(cls, drive_folder_id: str) -> FolderListing:
        """Listet direkte Children eines Drive-Ordners."""
        drive = cls._build_drive()
        drive_id = cls._get_drive_id()
        raw = cls._list_children_paged(drive, drive_folder_id, drive_id)

        docs_by_drive_id = {}
        file_items = [it for it in raw if it.get("mimeType") != GOOGLE_FOLDER_MIME]
        if file_items:
            ids = [it["id"] for it in file_items]
            for doc in Document.query.filter(Document.drive_file_id.in_(ids)).all():
                docs_by_drive_id[doc.drive_file_id] = doc

        subfolders: list[FolderMeta] = []
        files: list[FileRow] = []
        archive_id = cls._archive_folder_id_config()

        for item in raw:
            mt = item.get("mimeType")
            if mt == GOOGLE_FOLDER_MIME:
                cid = item["id"]
                cnt = cls._count_direct_children(drive, cid, drive_id)
                subfolders.append(
                    FolderMeta(id=cid, name=item.get("name") or "Ordner", direct_child_count=cnt)
                )
            else:
                doc = docs_by_drive_id.get(item["id"])
                u_disp = "extern via Drive"
                uid = None
                did = None
                if doc:
                    did = doc.id
                    uid = doc.uploader_id
                    if doc.uploader:
                        u_disp = doc.uploader.display_name
                    elif doc.uploader_id:
                        u_disp = "Mitglied"
                    else:
                        u_disp = "extern via Drive"
                available = not doc or doc.unavailable_since is None
                under_arch = bool(doc and available and cls.document_is_under_archive(doc))
                files.append(
                    FileRow(
                        drive_file_id=item["id"],
                        name=item.get("name") or "Unbenannt",
                        mime_type=item.get("mimeType"),
                        modified_time=_parse_drive_time(item.get("modifiedTime")),
                        web_view_link=item.get("webViewLink"),
                        document_id=did,
                        uploader_id=uid,
                        uploader_display=u_disp,
                        size_bytes=int(item["size"]) if item.get("size") else None,
                        icon_name=mime_to_lucide_icon(
                            item.get("mimeType"), item.get("name") or ""
                        ),
                        relative_label=relative_modified_label(
                            _parse_drive_time(item.get("modifiedTime"))
                        ),
                        document_under_archive=under_arch,
                        document_available=available,
                    )
                )

        def folder_sort_key(fm: FolderMeta) -> tuple[int, str]:
            last = 1 if archive_id and fm.id == archive_id else 0
            return (last, fm.name.lower())

        subfolders.sort(key=folder_sort_key)
        files.sort(key=lambda fr: (fr.name or "").lower())

        return FolderListing(
            folder_id=drive_folder_id, subfolders=subfolders, files=files
        )

    @classmethod
    @_document_drive_errors
    @_drive_retry
    def get_folder_breadcrumb(cls, drive_folder_id: str) -> list[FolderRef]:
        """Pfad vom Shared-Drive-Root bis zum Ordner (ohne synthetisches Root-Label)."""
        drive = cls._build_drive()
        root_id = cls._get_drive_id()
        chain: list[FolderRef] = []
        fid: str | None = drive_folder_id
        safety = 0
        while fid and fid != root_id and safety < 80:
            safety += 1
            meta = (
                drive.files()
                .get(
                    fileId=fid,
                    fields="id, name, parents",
                    supportsAllDrives=True,
                )
                .execute()
            )
            chain.append(
                FolderRef(id=meta["id"], name=meta.get("name") or "Ordner")
            )
            parents = meta.get("parents") or []
            fid = parents[0] if parents else None
        chain.reverse()
        return chain

    SEARCH_RESULT_LIMIT = 50
    SEARCH_MAX_PAGES = 10
    SEARCH_PATH_BUDGET = 200
    SEARCH_MAX_DEPTH = 80

    @classmethod
    def search_files(cls, query: str, scope_folder_id: str | None = None, *, can_read=None) -> SearchResults:
        """Bounded search, with scope/optional reader filter before the hit limit."""
        q = (query or "").strip()
        if len(q) < 2:
            return SearchResults()
        drive = cls._build_drive()
        drive_id = cls._get_drive_id()
        escaped = _escape_drive_query_literal(q)
        q_str = (f"fullText contains '{escaped}' and trashed = false "
                 f"and mimeType != '{GOOGLE_FOLDER_MIME}'")
        paths = {drive_id: [], None: []}
        metadata_reads = 0

        def path(parent_id):
            nonlocal metadata_reads
            trail = []
            seen = set()
            fid = parent_id
            while fid not in paths:
                if fid in seen:
                    raise DriveError('Zyklischer Ordnerpfad in Suchantwort.')
                if len(trail) >= cls.SEARCH_MAX_DEPTH or metadata_reads >= cls.SEARCH_PATH_BUDGET:
                    return None
                seen.add(fid)
                metadata_reads += 1
                try:
                    meta = drive.files().get(fileId=fid, fields="id, name, parents", supportsAllDrives=True).execute()
                except Exception as exc:
                    raise DriveError('Ordnerpfad konnte nicht geladen werden.') from exc
                if (not isinstance(meta, dict) or meta.get('id') != fid or
                        not isinstance(meta.get('parents', []), list) or
                        (meta.get('name') is not None and not isinstance(meta['name'], str))):
                    raise DriveError('Ungültige Ordnerpfadantwort.')
                parents = meta.get('parents') or []
                if parents and not isinstance(parents[0], str):
                    raise DriveError('Ungültiger Elternordner.')
                trail.append((fid, meta.get('name') or 'Ordner'))
                fid = parents[0] if parents else None
            if len(paths[fid]) + len(trail) > cls.SEARCH_MAX_DEPTH:
                return None
            result = paths[fid]
            for folder_id, name in reversed(trail):
                result = [*result, FolderRef(folder_id, name)]
                paths[folder_id] = result
            return paths[parent_id]

        results = SearchResults()
        page_token = None
        tokens = set()
        ids = set()
        for _ in range(cls.SEARCH_MAX_PAGES):
            tokens.add(page_token)
            try:
                response = drive.files().list(q=q_str, corpora="drive", driveId=drive_id,
                    includeItemsFromAllDrives=True, supportsAllDrives=True,
                    fields="nextPageToken, files(id, name, mimeType, parents, webViewLink)",
                    pageSize=50, pageToken=page_token).execute()
            except Exception as exc:
                raise DriveError('Dokumentensuche konnte nicht ausgeführt werden.') from exc
            if not isinstance(response, dict) or not isinstance(response.get('files', []), list):
                raise DriveError('Ungültige Suchantwort.')
            items = response.get('files', [])
            next_token = response.get('nextPageToken')
            if len(items) > 50 or (next_token is not None and not isinstance(next_token, str)):
                raise DriveError('Ungültige Suchseite.')
            if next_token and next_token in tokens:
                raise DriveError('Wiederholte Suchseite.')
            for index, item in enumerate(items):
                if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id']:
                    raise DriveError('Ungültiger Suchtreffer.')
                if any(item.get(key) is not None and not isinstance(item[key], str)
                        for key in ('name', 'mimeType', 'webViewLink')):
                    raise DriveError('Ungültige Treffermetadaten.')
                if item['id'] in ids:
                    continue
                ids.add(item['id'])
                parents = item.get('parents') or []
                if not isinstance(parents, list) or (parents and not isinstance(parents[0], str)):
                    raise DriveError('Ungültiger Trefferordner.')
                parent_id = parents[0] if parents else None
                if can_read is not None and not can_read(item['id'], parent_id):
                    continue
                crumbs = path(parent_id)
                if crumbs is None:
                    results.limited = True
                    return results
                if (scope_folder_id and scope_folder_id != drive_id and parent_id != scope_folder_id
                        and not cls._path_contains_folder(crumbs, scope_folder_id)):
                    continue
                results.append(SearchHit(drive_file_id=item['id'], name=item.get('name') or 'Unbenannt',
                    mime_type=item.get('mimeType'), parent_id=parent_id, breadcrumb=list(crumbs),
                    web_view_link=item.get('webViewLink'),
                    icon_name=mime_to_lucide_icon(item.get('mimeType'), item.get('name') or '')))
                if len(results) >= cls.SEARCH_RESULT_LIMIT:
                    results.limited = bool(next_token) or index + 1 < len(items)
                    return results
            if not next_token:
                return results
            page_token = next_token
        results.limited = True
        return results

    @staticmethod
    def _path_contains_folder(crumbs: list[FolderRef], folder_id: str) -> bool:
        return any(seg.id == folder_id for seg in crumbs)

    @classmethod
    def list_subfolders_only(cls, drive_folder_id: str) -> list[FolderRef]:
        """Nur direkte Unterordner (Folder-Picker / API)."""
        listing = cls.list_folder(drive_folder_id)
        return [FolderRef(id=f.id, name=f.name) for f in listing.subfolders]

    # -- Ordner-Validierung -------------------------------------------------

    @classmethod
    @_drive_retry
    def assert_is_folder_in_drive(cls, drive_folder_id: str) -> None:
        drive = cls._build_drive()
        drive_id = cls._get_drive_id()
        meta = (
            drive.files()
            .get(
                fileId=drive_folder_id,
                fields="id, mimeType, parents, trashed",
                supportsAllDrives=True,
            )
            .execute()
        )
        if meta.get("trashed"):
            raise DriveValidationError("Zielordner ist nicht verfuegbar.")
        if meta.get("mimeType") != GOOGLE_FOLDER_MIME:
            raise DriveValidationError("Ziel ist kein Ordner.")
        parents = meta.get("parents") or []
        if drive_id not in parents and drive_folder_id != drive_id:
            # Ordner kann verschachtelt sein: Parent-Kette muss unter dem Drive landen
            if not cls._folder_reachable_from_root(drive, drive_folder_id, drive_id):
                raise DriveValidationError("Ordner liegt nicht im Vereins-Drive.")

    @classmethod
    def _folder_reachable_from_root(cls, drive, folder_id: str, root_id: str) -> bool:
        fid: str | None = folder_id
        seen: set[str] = set()
        while fid and fid not in seen:
            seen.add(fid)
            if fid == root_id:
                return True
            meta = (
                drive.files()
                .get(fileId=fid, fields="parents", supportsAllDrives=True)
                .execute()
            )
            pars = meta.get("parents") or []
            fid = pars[0] if pars else None
        return False

    @classmethod
    @_document_drive_errors
    def document_is_under_archive(cls, document: Document) -> bool:
        """True wenn die Datei im Archiv-Baum liegt (ID aus ENV)."""
        aid = cls._archive_folder_id_config()
        if not aid:
            return False
        drive = cls._build_drive()
        return cls._folder_has_ancestor(drive, document.drive_parent_id, aid)

    @classmethod
    def _folder_has_ancestor(cls, drive, folder_id: str, ancestor_id: str) -> bool:
        fid: str | None = folder_id
        root_id = cls._get_drive_id()
        seen: set[str] = set()
        while fid and fid not in seen:
            seen.add(fid)
            if fid == ancestor_id:
                return True
            if fid == root_id:
                break
            meta = (
                drive.files()
                .get(fileId=fid, fields="parents", supportsAllDrives=True)
                .execute()
            )
            pars = meta.get("parents") or []
            fid = pars[0] if pars else None
        return False

    # -- CRUD ---------------------------------------------------------------

    @classmethod
    @_document_drive_errors
    def upload_document(
        cls,
        file_stream: IO[bytes],
        filename_stem: str,
        drive_folder_id: str,
        uploader: Member,
        event_id: int | None = None,
        original_filename: str | None = None,
        mime_type: str | None = None,
    ) -> Document:
        """Laedt nach Drive hoch und legt den Document-Datensatz an."""
        cls._require_folder_write(drive_folder_id, uploader)
        if event_id is not None:
            from backend.models.event import Event
            event = db.session.get(Event, event_id)
            if (uploader is None or not uploader.is_active or event is None
                    or not event.is_visible_to(uploader)):
                raise DriveValidationError("Eventzuordnung nicht erlaubt.")

        try:
            from googleapiclient.http import MediaIoBaseUpload
        except ImportError as exc:
            raise DriveError("google-api-python-client fehlt.") from exc

        cls.assert_is_folder_in_drive(drive_folder_id)

        payload = file_stream.read() if hasattr(file_stream, "read") else file_stream
        if not isinstance(payload, (bytes, bytearray)):
            raise DriveValidationError("Datei-Inhalt muss als Bytes vorliegen.")
        size_bytes = len(payload)

        effective_mime = mime_type or "application/octet-stream"
        cls.validate_upload(size_bytes, effective_mime, filename_stem)

        if effective_mime == "image/svg+xml":
            payload = sanitize_svg_bytes(bytes(payload))
            size_bytes = len(payload)

        drive = cls._build_drive()
        extension = (
            (original_filename or "").rsplit(".", 1)[-1]
            if original_filename and "." in original_filename
            else None
        )
        sanitized_filename = sanitize_drive_filename(filename_stem, extension)
        sanitized_filename = cls._resolve_filename_collision(
            drive, drive_folder_id, sanitized_filename
        )

        media = MediaIoBaseUpload(
            io.BytesIO(payload), mimetype=effective_mime, resumable=False
        )
        body = {
            "name": sanitized_filename,
            "parents": [drive_folder_id],
            "mimeType": effective_mime,
        }

        try:
            drive_response = cls._drive_create_file(drive, body, media)
        except HttpError as exc:
            cls._handle_quota_error(exc, actor=uploader)
            raise

        parents = drive_response.get("parents") or [drive_folder_id]
        parent_id = parents[0]

        try:
            document = Document(
                drive_file_id=drive_response["id"],
                drive_parent_id=parent_id,
                event_id=event_id,
                uploader_id=uploader.id if uploader else None,
                last_seen_at=datetime.utcnow(),
            )
            db.session.add(document)
            from backend.services.document_permissions import DocumentPermissionService as Policy
            from backend.models.document_policy import DocumentPolicy, DocumentPolicyChange
            folder_policy = Policy.policy(drive_folder_id)
            if folder_policy:
                file_policy = DocumentPolicy(drive_id=document.drive_file_id, is_folder=False,
                    access_level=folder_policy.access_level, maintenance_scope=folder_policy.maintenance_scope)
                db.session.add(file_policy)
                db.session.add(DocumentPolicyChange(drive_id=document.drive_file_id, actor_id=uploader.id,
                    reason='Upload: explizite Zielordnerzuordnung uebernommen.', before=None, after=file_policy.snapshot()))
            db.session.commit()
        except Exception:
            db.session.rollback()
            cls._safe_delete_drive_file(drive, drive_response["id"])
            raise

        SecurityService.log_audit_event(
            AuditAction.DOCUMENT_UPLOADED,
            entity="document",
            entity_id=document.id,
            actor_id=uploader.id if uploader else None,
            extra_data={
                "drive_folder_id": drive_folder_id,
                "drive_file_id": document.drive_file_id,
                "size_bytes": size_bytes,
            },
        )
        return document

    @classmethod
    def ensure_subfolder(cls, parent_id: str, name: str) -> str:
        """Find-or-create eines direkten Unterordners (idempotent).

        Liefert die Drive-Folder-ID. Verwendet u.a. von der Buchhaltung
        fuer `Buchhaltung/{Jahr}/` (docs/capabilities/accounting.md 7.3).
        """
        drive = cls._build_drive()
        drive_id = cls._get_drive_id()
        q_parent = _escape_drive_query_literal(parent_id)
        q_name = _escape_drive_query_literal(name)
        response = (
            drive.files()
            .list(
                q=(
                    f"'{q_parent}' in parents "
                    f"and name = '{q_name}' "
                    f"and mimeType = '{GOOGLE_FOLDER_MIME}' "
                    f"and trashed = false"
                ),
                corpora="drive",
                driveId=drive_id,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields="files(id)",
                pageSize=1,
            )
            .execute()
        )
        files = response.get("files", [])
        if files:
            return files[0]["id"]

        created = (
            drive.files()
            .create(
                body={
                    "name": name,
                    "mimeType": GOOGLE_FOLDER_MIME,
                    "parents": [parent_id],
                },
                fields="id",
                supportsAllDrives=True,
            )
            .execute()
        )
        logger.info("Drive-Ordner «%s» unter %s angelegt", name, parent_id)
        return created["id"]

    @classmethod
    def reserve_file_id(cls):
        """Reserve only; caller must persist this ID before creating any file."""
        return cls._build_drive().files().generateIds(count=1, space='drive', type='files').execute()['ids'][0]

    @classmethod
    def upload_reserved_pdf(cls, payload, file_id, folder_id, filename_stem):
        """Create at most one binary file; retry verifies exact persisted content."""
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaIoBaseUpload
        if not isinstance(payload, bytes) or not payload:
            raise DriveValidationError('PDF-Inhalt fehlt.')
        cls.validate_upload(len(payload), 'application/pdf', filename_stem)
        drive = cls._build_drive()

        def metadata():
            try:
                return drive.files().get(
                    fileId=file_id, fields='id,mimeType,parents,trashed,md5Checksum',
                    supportsAllDrives=True).execute()
            except HttpError as exc:
                if exc.resp.status == 404:
                    return None
                raise

        meta = metadata()
        if meta is None:
            body = dict(id=file_id, name=sanitize_drive_filename(filename_stem, 'pdf'),
                        parents=[folder_id], mimeType='application/pdf')
            try:
                cls._drive_create_file(drive, body, MediaIoBaseUpload(
                    io.BytesIO(payload), mimetype='application/pdf', resumable=False))
            except HttpError as exc:
                if exc.resp.status != 409:
                    raise
            meta = metadata()
        # Check binary checksum, not merely a caller-controlled app property.
        if (not meta or meta.get('id') != file_id or meta.get('trashed')
                or meta.get('mimeType') != 'application/pdf' or folder_id not in meta.get('parents', [])
                or meta.get('md5Checksum') != hashlib.md5(payload).hexdigest()):
            raise DriveValidationError('Berichtsdatei weicht ab. Bestehende Datei nicht ersetzen.')
        return meta

    @classmethod
    def upload_bytes(
        cls,
        payload: bytes,
        filename_stem: str,
        drive_folder_id: str,
        mime_type: str,
        extension: str | None = None,
        actor: Member | None = None,
    ) -> dict:
        """Generischer Datei-Upload ohne Document-Datensatz.

        Liefert Drive-Metadaten (`id`, `name`, `parents`). Validierung wie
        bei `upload_document`; Aufrufer pflegt seine eigenen DB-Records
        (z.B. `Receipt` in der Buchhaltung).
        """
        try:
            from googleapiclient.errors import HttpError
            from googleapiclient.http import MediaIoBaseUpload
        except ImportError as exc:
            raise DriveError("google-api-python-client fehlt.") from exc

        if not isinstance(payload, (bytes, bytearray)):
            raise DriveValidationError("Datei-Inhalt muss als Bytes vorliegen.")
        cls.validate_upload(len(payload), mime_type, filename_stem)

        if mime_type == "image/svg+xml":
            payload = sanitize_svg_bytes(bytes(payload))

        drive = cls._build_drive()
        sanitized_filename = sanitize_drive_filename(filename_stem, extension)
        sanitized_filename = cls._resolve_filename_collision(
            drive, drive_folder_id, sanitized_filename
        )

        media = MediaIoBaseUpload(
            io.BytesIO(payload), mimetype=mime_type, resumable=False
        )
        body = {
            "name": sanitized_filename,
            "parents": [drive_folder_id],
            "mimeType": mime_type,
        }
        try:
            return cls._drive_create_file(drive, body, media)
        except HttpError as exc:
            cls._handle_quota_error(exc, actor=actor)
            raise

    @classmethod
    def download_file_by_id(cls, drive_file_id: str) -> tuple[bytes, str, str]:
        """Bytes, MIME, Dateiname fuer eine beliebige Drive-File-ID."""
        try:
            from googleapiclient.http import MediaIoBaseDownload
        except ImportError as exc:
            raise DriveError("google-api-python-client fehlt.") from exc

        drive = cls._build_drive()
        meta = cls._drive_file_meta(drive, drive_file_id)
        name = meta.get("name") or "download"
        mime = meta.get("mimeType") or "application/octet-stream"

        request = drive.files().get_media(
            fileId=drive_file_id, supportsAllDrives=True
        )
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue(), mime, name

    @staticmethod
    @_drive_retry
    def _drive_create_file(drive, body: dict, media) -> dict:
        return (
            drive.files()
            .create(
                body=body,
                media_body=media,
                fields="id, name, webViewLink, parents, mimeType, size",
                supportsAllDrives=True,
            )
            .execute()
        )

    @staticmethod
    def _safe_delete_drive_file(drive, file_id: str) -> None:
        try:
            drive.files().delete(fileId=file_id, supportsAllDrives=True).execute()
        except Exception as exc:  # noqa: BLE001 – verwaister File ist okay
            logger.warning(
                "Rollback-Drive-Delete fehlgeschlagen (verwaister File: %s): %s",
                file_id,
                exc,
            )

    @classmethod
    def _resolve_filename_collision(
        cls, drive, folder_id: str, filename: str
    ) -> str:
        if not cls._filename_exists(drive, folder_id, filename):
            return filename

        base, dot, ext = filename.rpartition(".")
        prefix = base if dot else filename
        suffix = f".{ext}" if dot else ""

        for counter in range(2, 100):
            candidate = f"{prefix} ({counter}){suffix}"
            if not cls._filename_exists(drive, folder_id, candidate):
                return candidate

        stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
        return f"{prefix} ({stamp}){suffix}"

    @staticmethod
    @_drive_retry
    def _filename_exists(drive, folder_id: str, filename: str) -> bool:
        escaped_folder = _escape_drive_query_literal(folder_id)
        escaped_name = _escape_drive_query_literal(filename)
        query = (
            f"'{escaped_folder}' in parents "
            f"and name = '{escaped_name}' "
            f"and trashed = false"
        )
        response = (
            drive.files()
            .list(
                q=query,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
                fields="files(id)",
                pageSize=1,
            )
            .execute()
        )
        return bool(response.get("files"))

    @classmethod
    @_drive_retry
    def _drive_file_meta(cls, drive, file_id: str) -> dict:
        return (
            drive.files()
            .get(
                fileId=file_id,
                fields="id, name, mimeType, parents, webViewLink, trashed, driveId",
                supportsAllDrives=True,
            )
            .execute()
        )

    @classmethod
    def _live_document_meta(cls, drive, document):
        meta = cls._drive_file_meta(drive, document.drive_file_id)
        drive_id = meta.get("driveId")
        if meta.get("trashed") or (drive_id is not None and drive_id != cls._get_drive_id()):
            raise DriveValidationError("Dokument ist im Vereins-Drive nicht verfügbar.")
        return meta

    @classmethod
    @_document_drive_errors
    def fetch_drive_filename(cls, document: Document) -> str:
        drive = cls._build_drive()
        meta = cls._live_document_meta(drive, document)
        return meta.get("name") or "Unbenannt"

    @classmethod
    @_document_drive_errors
    def download_document(cls, document: Document, *, reader: Member) -> tuple[bytes, str, str]:
        """Bytes, MIME, Original-Dateiname aus Drive."""
        cls._require_document_permission(document, reader)
        try:
            from googleapiclient.http import MediaIoBaseDownload
        except ImportError as exc:
            raise DriveError("google-api-python-client fehlt.") from exc

        drive = cls._build_drive()
        meta = cls._live_document_meta(drive, document)
        from backend.services.document_permissions import DocumentPermissionService as Policy
        parent = (meta.get('parents') or [None])[0]
        if not Policy.can_read_file_at(reader, document.drive_file_id, parent, root_id=current_app.config.get('GOOGLE_DRIVE_ID')):
            raise DriveValidationError('Aktueller Dateiordner nicht erlaubt.')
        name = meta.get("name") or "download"
        mime = meta.get("mimeType") or "application/octet-stream"

        request = drive.files().get_media(
            fileId=document.drive_file_id, supportsAllDrives=True
        )
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue(), mime, name

    @classmethod
    @_document_drive_errors
    def get_web_view_link(cls, document: Document) -> str:
        drive = cls._build_drive()
        meta = cls._live_document_meta(drive, document)
        return meta.get("webViewLink") or ""

    @classmethod
    def get_web_view_link_for_folder_id(cls, folder_id: str) -> str | None:
        """Öffentlicher Ordner-Link in der Drive-Web-UI."""
        try:
            drive = cls._build_drive()
            meta = (
                drive.files()
                .get(
                    fileId=folder_id,
                    fields="webViewLink",
                    supportsAllDrives=True,
                )
                .execute()
            )
            return meta.get("webViewLink")
        except Exception:  # noqa: BLE001 – UI-Helfer
            return None

    # -- Lifecycle ----------------------------------------------------------

    @classmethod
    @_document_drive_errors
    def move_document(
        cls,
        document: Document,
        new_parent_id: str,
        moved_by: Member,
        *,
        audit_move: bool = True,
    ) -> None:
        cls._require_document_permission(document, moved_by, write=True)
        from backend.services.document_permissions import DocumentPermissionService as Policy
        is_shared_archive = new_parent_id == cls._archive_folder_id_config()
        if not (is_shared_archive and Policy.can_read_folder(moved_by, new_parent_id, root_id=cls.get_root_id())):
            cls._require_folder_write(new_parent_id, moved_by)
        cls.assert_is_folder_in_drive(new_parent_id)
        drive = cls._build_drive()
        meta = cls._live_document_meta(drive, document)
        parents = meta.get("parents") or []
        old_parent_id = parents[0] if parents else document.drive_parent_id
        from backend.services.document_permissions import DocumentPermissionService as Policy
        if not Policy.can_read_file_at(moved_by, document.drive_file_id, old_parent_id, root_id=current_app.config.get('GOOGLE_DRIVE_ID')):
            raise DriveValidationError('Aktueller Dateiordner nicht erlaubt.')
        if old_parent_id == new_parent_id:
            if document.drive_parent_id != new_parent_id:
                app_parent_id = document.drive_parent_id
                document.drive_parent_id = new_parent_id
                document.last_seen_at = datetime.utcnow()
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    raise
                SecurityService.log_audit_event(
                    AuditAction.DOCUMENT_AUTO_SYNCED, entity="document", entity_id=document.id,
                    actor_id=moved_by.id if moved_by else None,
                    extra_data={"actions": ["parent_updated"], "reason": "move_target_already_reached",
                                "from_folder_id": app_parent_id, "to_folder_id": new_parent_id},
                )
            return
        cls._move_drive_file(
            document.drive_file_id, new_parent_id, old_parent_id
        )
        document.drive_parent_id = new_parent_id
        document.last_seen_at = datetime.utcnow()
        db.session.commit()

        if audit_move:
            SecurityService.log_audit_event(
                AuditAction.DOCUMENT_MOVED,
                entity="document",
                entity_id=document.id,
                actor_id=moved_by.id if moved_by else None,
                extra_data={
                    "from_folder_id": old_parent_id,
                    "to_folder_id": new_parent_id,
                },
            )

    @classmethod
    def archive_document(cls, document: Document, archived_by: Member) -> None:
        cls._require_document_permission(document, archived_by, write=True)
        archive_id = cls._archive_folder_id_required()
        if cls.document_is_under_archive(document):
            return
        from_folder_id = document.drive_parent_id
        cls.move_document(
            document,
            archive_id,
            archived_by,
            audit_move=False,
        )
        SecurityService.log_audit_event(
            AuditAction.DOCUMENT_ARCHIVED,
            entity="document",
            entity_id=document.id,
            actor_id=archived_by.id if archived_by else None,
            extra_data={
                "from_folder_id": from_folder_id,
                "archive_folder_id": archive_id,
            },
        )

    @classmethod
    def _require_restore_target_outside_archive(cls, target_folder_id: str, archive_id: str) -> None:
        drive = cls._build_drive()
        root_id = cls._get_drive_id()
        fid = target_folder_id
        seen = set()
        for _ in range(81):
            if fid == archive_id:
                raise DriveValidationError('Bitte wähle einen Zielordner ausserhalb des Archivs.')
            if fid == root_id:
                return
            if not fid or fid in seen or len(seen) >= 80:
                raise DriveValidationError('Zielordner konnte nicht sicher ausserhalb des Archivs zugeordnet werden.')
            seen.add(fid)
            try:
                meta = cls._drive_file_meta(drive, fid)
            except DriveError:
                raise
            except Exception:
                raise DriveError('Archivzuordnung des Zielordners konnte nicht geprüft werden.') from None
            parents = meta.get('parents') if isinstance(meta, dict) else None
            if not isinstance(parents, list) or len(parents) != 1 or not isinstance(parents[0], str):
                raise DriveValidationError('Zielordner konnte nicht sicher ausserhalb des Archivs zugeordnet werden.')
            fid = parents[0]

    @classmethod
    @_document_drive_errors
    def restore_document(
        cls,
        document: Document,
        target_folder_id: str,
        restored_by: Member,
    ) -> None:
        cls._require_document_permission(document, restored_by, write=True)
        cls._require_folder_write(target_folder_id, restored_by)
        cls.assert_is_folder_in_drive(target_folder_id)
        archive_id = cls._archive_folder_id_required()
        cls._require_restore_target_outside_archive(target_folder_id, archive_id)
        if not cls.document_is_under_archive(document):
            raise DriveError(
                "Wiederherstellen ist nur fuer Dokumente im Archiv-Baum moeglich."
            )
        cls.move_document(
            document,
            target_folder_id,
            restored_by,
            audit_move=False,
        )
        SecurityService.log_audit_event(
            AuditAction.DOCUMENT_RESTORED,
            entity="document",
            entity_id=document.id,
            actor_id=restored_by.id if restored_by else None,
            extra_data={
                "from_archive_folder_id": archive_id,
                "to_folder_id": target_folder_id,
            },
        )

    @classmethod
    @_document_drive_errors
    def permanently_delete_document(cls, document: Document, deleted_by: Member, *,
                                    confirm_filename: str, retention_confirmed: bool, retention_reason: str) -> None:
        from backend.models.accounting import Receipt
        from backend.models.document_deletion import DocumentDeletionRequest
        from backend.services.document_permissions import DocumentPermissionService as Policy
        from sqlalchemy.exc import SQLAlchemyError
        if not deleted_by or not deleted_by.id:
            raise DriveValidationError('Nur Systemadmin darf endgueltig loeschen.')
        actor = Member.query.filter_by(id=deleted_by.id).populate_existing().with_for_update().one()
        if not actor.is_active or not actor.is_admin():
            raise DriveValidationError('Nur Systemadmin darf endgueltig loeschen.')
        document = Document.query.filter_by(id=document.id).populate_existing().with_for_update().one()
        cls._require_document_permission(document, actor, write=True)
        policy = Policy.policy(document.drive_file_id)
        if (not policy or policy.is_folder or policy.access_level not in Policy.ACCESS_LEVELS
                or policy.maintenance_scope not in Policy.MAINTENANCE_SCOPES):
            raise DriveValidationError('Vor dem Loeschen muss die Datei zugeordnet sein.')
        if document.event_id or Receipt.query.filter_by(drive_file_id=document.drive_file_id).first():
            raise DriveValidationError('Verknuepfte Eventdokumente oder Belege duerfen hier nicht geloescht werden.')
        reason = (retention_reason or '').strip()
        if retention_confirmed is not True or not reason or len(reason) > 500:
            raise DriveValidationError('Aufbewahrungspruefung mit Begruendung bestaetigen.')
        if db.session.get(DocumentDeletionRequest, document.drive_file_id):
            raise DriveValidationError('Loeschauftrag bereits vorhanden. Ausgang zuerst separat abklaeren.')
        if not cls.document_is_under_archive(document):
            raise DriveValidationError('Endgueltiges Loeschen ist nur im Archiv moeglich.')
        drive = cls._build_drive()
        meta = cls._live_document_meta(drive, document)
        filename = meta.get('name') or 'Unbenannt'
        live_parent = (meta.get('parents') or [None])[0]
        archive_id = cls._archive_folder_id_required()
        if not live_parent or not cls._folder_has_ancestor(drive, live_parent, archive_id):
            raise DriveValidationError('Die Datei befindet sich nicht mehr im Archiv.')
        if confirm_filename != filename:
            raise DriveValidationError('Dateiname stimmt nicht ueberein.')
        request_record = DocumentDeletionRequest(drive_file_id=document.drive_file_id,
            document_id=document.id, actor_id=actor.id, filename=filename, reason=reason)
        snapshot = {'id':document.id, 'drive_file_id':document.drive_file_id,
                    'drive_parent_id':document.drive_parent_id, 'uploader_id':document.uploader_id,
                    'classification':policy.snapshot()}
        try:
            db.session.add(request_record)
            db.session.commit()  # Durable intent before the external operation.
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise DriveError('Loeschauftrag konnte nicht gespeichert werden.') from exc
        try:
            drive.files().update(fileId=request_record.drive_file_id,
                body={'trashed': True}, supportsAllDrives=True).execute()
            db.session.delete(document)
            request_record.status = 'completed'
            request_record.completed_at = datetime.utcnow()
            db.session.add(AuditEvent(actor_id=actor.id, action=AuditAction.DOCUMENT_PERMANENTLY_DELETED,
                entity='document', entity_id=snapshot['id'],
                extra_json={'snapshot':snapshot, 'retention_reviewed':True, 'retention_reason':reason}))
            db.session.commit()
        except Exception:
            db.session.rollback()
            # The durable pending record deliberately blocks a blind retry after an
            # ambiguous remote response or failed local completion transaction.
            raise DriveError('Loeschauftrag hat einen ungeklaerten Ausgang. Nicht erneut senden; separat abklaeren.') from None

    @classmethod
    @_document_drive_errors
    def rename_document(
        cls,
        document: Document,
        new_filename_stem: str,
        renamed_by: Member,
    ) -> None:
        cls._require_document_permission(document, renamed_by, write=True)
        stem = (new_filename_stem or "").strip()
        if not stem:
            raise DriveValidationError("Dateiname ist erforderlich.")
        if len(stem) > MAX_FILENAME_STEM_LENGTH:
            raise DriveValidationError(
                f"Dateiname ist zu lang (Limit: {MAX_FILENAME_STEM_LENGTH} Zeichen)."
            )

        drive = cls._build_drive()
        existing = cls._live_document_meta(drive, document)
        from backend.services.document_permissions import DocumentPermissionService as Policy
        parent = (existing.get('parents') or [None])[0]
        if not Policy.can_read_file_at(renamed_by, document.drive_file_id, parent, root_id=current_app.config.get('GOOGLE_DRIVE_ID')):
            raise DriveValidationError('Aktueller Dateiordner nicht erlaubt.')
        old_name = existing.get("name") or ""
        ext = old_name.rsplit(".", 1)[-1] if "." in old_name else None
        new_filename = sanitize_drive_filename(stem, ext)

        folder_id = existing.get("parents", [document.drive_parent_id])[0]
        new_filename = cls._resolve_filename_collision(drive, folder_id, new_filename)

        drive.files().update(
            fileId=document.drive_file_id,
            body={"name": new_filename},
            supportsAllDrives=True,
        ).execute()

        document.last_seen_at = datetime.utcnow()
        db.session.commit()

        SecurityService.log_audit_event(
            AuditAction.DOCUMENT_RENAMED,
            entity="document",
            entity_id=document.id,
            actor_id=renamed_by.id if renamed_by else None,
            extra_data={"from": old_name, "to": new_filename},
        )

    @classmethod
    @_drive_retry
    def _move_drive_file(
        cls,
        drive_file_id: str,
        new_parent_id: str,
        old_parent_id: str,
    ) -> None:
        drive = cls._build_drive()
        drive.files().update(
            fileId=drive_file_id,
            addParents=new_parent_id,
            removeParents=old_parent_id,
            fields="id, parents",
            supportsAllDrives=True,
        ).execute()

    # -- Sync ---------------------------------------------------------------

    @staticmethod
    def _record_document_presence(document, actor_id, *, observed_at, parent_id=None, unavailable_reason=None):
        """Stage the local observation and its audit in the caller's transaction."""
        last_observation = max(
            (value for value in (document.last_seen_at, document.unavailable_since) if value),
            default=None,
        )
        if last_observation and last_observation > observed_at:
            return []
        actions = []
        if unavailable_reason:
            if document.unavailable_since is None:
                document.unavailable_since = observed_at
                actions.append("unavailable")
        else:
            if document.unavailable_since is not None:
                document.unavailable_since = None
                actions.append("available_again")
            if parent_id and document.drive_parent_id != parent_id:
                document.drive_parent_id = parent_id
                actions.append("parent_updated")
            document.last_seen_at = observed_at
        if actions:
            details = {"actions": actions}
            if unavailable_reason:
                details["reason"] = unavailable_reason
            db.session.add(AuditEvent(
                action=AuditAction.DOCUMENT_AUTO_SYNCED, entity="document", entity_id=document.id,
                actor_id=actor_id, extra_json=details,
            ))
        return actions

    @classmethod
    def auto_sync_document(cls, document: Document, *, acting_member: Member) -> SyncResult:
        """Preserve local identity when a live lookup cannot find the file."""
        result = SyncResult(document_id=document.id)
        observed_at = datetime.utcnow()
        parent_id = None
        unavailable_reason = None
        drive_id = None
        try:
            drive = cls._build_drive()
            meta = cls._drive_file_meta(drive, document.drive_file_id)
        except HttpError as exc:
            if exc.resp.status == 404:
                unavailable_reason = "drive_file_missing"
            else:
                result.note = "sync_failed"
                return result
        except Exception:
            logger.warning("Drive-Abgleich für Dokument %s fehlgeschlagen.", document.id)
            result.note = "sync_failed"
            return result
        else:
            parents = meta.get("parents") or []
            drive_id = meta.get("driveId")
            if meta.get("trashed"):
                unavailable_reason = "drive_file_trashed"
            elif drive_id is not None and drive_id != cls._get_drive_id():
                unavailable_reason = "outside_shared_drive"
            else:
                parent_id = parents[0] if parents else None

        fresh = Document.query.filter_by(id=document.id).populate_existing().with_for_update().one_or_none()
        if fresh is None:
            return result
        if unavailable_reason or fresh.unavailable_since is None or (
                parent_id and drive_id == cls._get_drive_id()):
            result.actions = cls._record_document_presence(
                fresh, acting_member.id, observed_at=observed_at, parent_id=parent_id,
                unavailable_reason=unavailable_reason,
            )
        result.drift_detected = bool(result.actions)
        db.session.commit()
        return result

    @classmethod
    @_document_drive_errors
    def admin_full_resync(cls, actor: Member) -> ResyncReport:
        """Abgleich lebender Drive-Dateien, ohne lokale Zuordnungen zu löschen."""
        report = ResyncReport()
        drive = cls._build_drive()
        drive_id = cls._get_drive_id()

        seen_file_ids: set[str] = set()
        seen_tokens: set[str | None] = set()
        page_token: str | None = None

        while True:
            seen_tokens.add(page_token)
            observed_at = datetime.utcnow()
            response = (
                drive.files()
                .list(
                    q="trashed = false",
                    corpora="drive",
                    driveId=drive_id,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                    fields="nextPageToken, incompleteSearch, files(id, mimeType, parents)",
                    pageSize=1000,
                    pageToken=page_token,
                )
                .execute()
            )
            if not isinstance(response, dict):
                raise DriveError("Ungültige Antwort beim Drive-Abgleich.")
            items = response.get("files", [])
            next_token = response.get("nextPageToken")
            if (response.get("incompleteSearch") or not isinstance(items, list)
                    or (next_token is not None and not isinstance(next_token, str))
                    or (next_token and next_token in seen_tokens)):
                raise DriveError("Drive-Abgleich lieferte keine vollständige Liste.")
            for item in items:
                if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
                    raise DriveError("Drive-Abgleich lieferte einen ungültigen Eintrag.")
                if item.get("mimeType") == GOOGLE_FOLDER_MIME or item.get("trashed"):
                    continue
                fid = item["id"]
                if fid in seen_file_ids:
                    continue
                seen_file_ids.add(fid)
                parents = item.get("parents", [])
                if (not isinstance(parents, list)
                        or (parents and (not isinstance(parents[0], str) or not parents[0]))):
                    raise DriveError("Drive-Abgleich lieferte einen ungültigen Zielordner.")
                if not parents:
                    continue
                parent_id = parents[0]
                report.files_seen += 1

                existing = Document.query.filter_by(drive_file_id=fid).populate_existing().with_for_update().one_or_none()
                if existing is None:
                    doc = Document(drive_file_id=fid, drive_parent_id=parent_id, last_seen_at=observed_at)
                    db.session.add(doc)
                    db.session.flush()
                    report.imported += 1
                    db.session.add(AuditEvent(
                        action=AuditAction.DOCUMENT_AUTO_IMPORTED, entity="document", entity_id=doc.id,
                        actor_id=actor.id, extra_json={"drive_file_id": fid, "drive_parent_id": parent_id},
                    ))
                else:
                    actions = cls._record_document_presence(
                        existing, actor.id, observed_at=observed_at, parent_id=parent_id,
                    )
                    report.parent_updates += "parent_updated" in actions
                    report.available_again += "available_again" in actions

            db.session.commit()

            if not next_token:
                break
            page_token = next_token

        missing = Document.query.filter(
            ~Document.drive_file_id.in_(seen_file_ids),
            Document.unavailable_since.is_(None),
            Document.created_at <= report.started_at,
            db.or_(Document.last_seen_at.is_(None), Document.last_seen_at <= report.started_at),
        ).order_by(Document.id).populate_existing().with_for_update().all()
        for document in missing:
            actions = cls._record_document_presence(
                document, actor.id, observed_at=report.started_at, unavailable_reason="not_listed",
            )
            report.unavailable += "unavailable" in actions
        db.session.add(AuditEvent(
            action=AuditAction.DRIVE_RESYNC_RAN, entity="document", actor_id=actor.id,
            extra_json={
                "imported": report.imported, "parent_updates": report.parent_updates,
                "unavailable": report.unavailable, "available_again": report.available_again,
                "files_seen": report.files_seen,
            },
        ))
        db.session.commit()
        report.finished_at = datetime.utcnow()
        return report

    # -- Member-Lifecycle ---------------------------------------------------

    @staticmethod
    def _membership_permissions(drive, drive_id, email):
        """Read every page; listing failures must never mean permission absent."""
        matches = []
        page_token = None
        while True:
            page = drive.permissions().list(
                fileId=drive_id, supportsAllDrives=True,
                fields='nextPageToken,permissions(id,emailAddress,type,role)',
                pageToken=page_token,
            ).execute()
            matches.extend(permission for permission in page.get('permissions', [])
                           if permission.get('type') == 'user'
                           and (permission.get('emailAddress') or '').lower() == email.lower())
            page_token = page.get('nextPageToken')
            if not page_token:
                return matches

    @classmethod
    def apply_membership(cls, drive_id, email, action):
        """Idempotent outbox transport. No DB writes, audit helper or commits."""
        from googleapiclient.errors import HttpError

        if action not in ('invite', 'revoke'):
            raise DriveValidationError('Unbekannte Drive-Aktion.')
        drive = cls._build_drive()
        permissions = cls._membership_permissions(drive, drive_id, email)
        if action == 'invite':
            if not permissions:
                # Do not blindly retry a timed-out create: the next outbox
                # attempt must list first in case Google already applied it.
                drive.permissions().create(
                    fileId=drive_id, supportsAllDrives=True, sendNotificationEmail=False,
                    body={'type': 'user', 'role': 'fileOrganizer', 'emailAddress': email},
                ).execute()
            return
        for permission in permissions:
            try:
                drive.permissions().delete(fileId=drive_id, permissionId=permission['id'],
                                           supportsAllDrives=True).execute()
            except HttpError as exc:
                if exc.resp.status != 404:
                    raise
                # A missing drive or lost API access can also yield 404.
                if cls._membership_permissions(drive, drive_id, email):
                    raise
        if cls._membership_permissions(drive, drive_id, email):
            raise DriveError('Drive-Widerruf noch nicht bestaetigt.')

    @classmethod
    def invite_member_to_drive(cls, member: Member) -> None:
        """Drive-Permission anlegen fuer verifizierte google_email."""
        if not member.google_email or not member.google_email_verified:
            raise DriveError(
                "Mitglied hat keine verifizierte Google-Login-Adresse."
            )

        drive = cls._build_drive()
        drive_id = cls._get_drive_id()
        body = {
            "type": "user",
            "role": "fileOrganizer",
            "emailAddress": member.google_email,
        }
        try:
            cls._drive_create_permission(drive, drive_id, body)
        except Exception as exc:
            SecurityService.log_audit_event(
                AuditAction.DRIVE_MEMBERSHIP_FAILED,
                entity="member",
                entity_id=member.id,
                actor_id=member.id,
                extra_data={"error": str(exc)[:300]},
            )
            raise

        SecurityService.log_audit_event(
            AuditAction.DRIVE_MEMBERSHIP_ADDED,
            entity="member",
            entity_id=member.id,
            actor_id=member.id,
            extra_data={"google_email": member.google_email},
        )

    @staticmethod
    @_drive_retry
    def _drive_create_permission(drive, drive_id: str, body: dict) -> dict:
        return (
            drive.permissions()
            .create(
                fileId=drive_id,
                body=body,
                supportsAllDrives=True,
                sendNotificationEmail=False,
            )
            .execute()
        )

    @classmethod
    def remove_member_from_drive(cls, member: Member) -> None:
        if not member.google_email:
            return

        drive = cls._build_drive()
        drive_id = cls._get_drive_id()

        permissions = (
            drive.permissions()
            .list(
                fileId=drive_id,
                supportsAllDrives=True,
                fields="permissions(id, emailAddress)",
            )
            .execute()
        )
        target_id: str | None = None
        for perm in permissions.get("permissions", []):
            if (perm.get("emailAddress") or "").lower() == member.google_email.lower():
                target_id = perm.get("id")
                break

        if not target_id:
            return

        drive.permissions().delete(
            fileId=drive_id, permissionId=target_id, supportsAllDrives=True
        ).execute()
        SecurityService.log_audit_event(
            AuditAction.DRIVE_MEMBERSHIP_REMOVED,
            entity="member",
            entity_id=member.id,
            actor_id=member.id,
            extra_data={"google_email": member.google_email},
        )

    # -- Quota-Handling (Capability Sektion 11.5) ---------------------------

    @classmethod
    def _handle_quota_error(cls, exc: Exception, actor: Member | None) -> None:
        if not isinstance(exc, HttpError):
            return
        try:
            content = json.loads(exc.content.decode("utf-8") if exc.content else "{}")
        except (ValueError, AttributeError):
            content = {}
        reason = ""
        try:
            reason = content["error"]["errors"][0].get("reason", "")
        except (KeyError, IndexError, TypeError):
            pass
        if reason == "storageQuotaExceeded":
            SecurityService.log_audit_event(
                AuditAction.DRIVE_QUOTA_EXCEEDED,
                entity="document",
                actor_id=actor.id,
                extra_data={"raw_reason": reason},
            )
            raise DriveQuotaExceededError(
                "Drive-Speicher ist voll. Bitte wende dich an den Vorstand."
            )
