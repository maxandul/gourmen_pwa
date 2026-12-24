"""Permission-filtered presentation boundary over the Drive transport.

UX-7 (A-091): Jeder Drive-Aufruf der Dokumentseiten laeuft durch
``drive_errors()``. Fehler der Google-API (fehlende Rechte, Quota, Netz)
kommen damit als ``DriveError`` an und werden von den Routen als Meldung
gezeigt, nie als unbehandelte Ausnahme. Ungueltige Ziele bleiben
``DriveValidationError``.
"""
from contextlib import contextmanager

from flask import current_app

from backend.services.document_permissions import DocumentPermissionService as Policy
from backend.services.drive_storage import DriveError, DriveStorageService as Drive, DriveValidationError

MIN_QUERY_LENGTH = 2


def _external_errors():
    errors = [OSError]
    try:
        from googleapiclient.errors import Error as GoogleApiError
        errors.append(GoogleApiError)
    except ImportError:  # pragma: no cover - Bibliothek ist im Betrieb installiert
        pass
    return tuple(errors)


@contextmanager
def drive_errors():
    """Uebersetzt externe Drive-Fehler in ``DriveError`` (eigene Fehler bleiben)."""
    try:
        yield
    except DriveError:
        raise
    except _external_errors() as exc:
        raise DriveError(f'Drive nicht erreichbar: {type(exc).__name__}') from exc


class SearchOutcome:
    """Ergebnis einer Suche mit eindeutigem Zustand (A-132).

    ``state``: ``idle`` (kein Begriff), ``too_short``, ``error``, ``empty``, ``hits``.
    """

    def __init__(self, query, state, hits=(), incomplete=False):
        self.query, self.state, self.hits, self.incomplete = query, state, list(hits), incomplete

    @property
    def active(self):
        return self.state != 'idle'


class DocumentBrowserService:
    @staticmethod
    def _root_id():
        return current_app.config.get('GOOGLE_DRIVE_ID')

    @classmethod
    def require_folder(cls, actor, folder_id, *, write=False):
        allowed = Policy.can_manage_item(actor, folder_id, is_folder=True) if write else Policy.can_read_folder(actor, folder_id, root_id=cls._root_id())
        if not allowed:
            raise PermissionError('Kein Zugriff auf diesen Ordner.')

    @classmethod
    def require_document(cls, actor, document, *, write=False):
        check = Policy.can_manage_document if write else Policy.can_read_document
        if not check(actor, document, root_id=cls._root_id()):
            raise PermissionError('Kein Zugriff auf dieses Dokument.')

    @classmethod
    def can_upload(cls, actor, folder_id):
        return Policy.can_manage_item(actor, folder_id, is_folder=True)

    @classmethod
    def breadcrumbs(cls, actor, crumbs):
        return [seg for seg in crumbs if Policy.can_read_folder(actor, seg.id, root_id=cls._root_id())]

    @classmethod
    def folder_path(cls, actor, folder_id):
        """Lesbare Ordnerkette bis ``folder_id`` (ohne Wurzel)."""
        if not folder_id or folder_id == cls._root_id():
            return []
        with drive_errors():
            return cls.breadcrumbs(actor, Drive.get_folder_breadcrumb(folder_id))

    @classmethod
    def folders(cls, actor, folders):
        visible = [folder for folder in folders if Policy.can_read_folder(actor, folder.id, root_id=cls._root_id())]
        for folder in visible:
            # Anzahl Eintraege zeigt keine Seite mehr (UX-7, D6).
            if hasattr(folder, 'direct_child_count'):
                folder.direct_child_count = None
        return visible

    @classmethod
    def listing(cls, actor, folder_id):
        cls.require_folder(actor, folder_id)
        with drive_errors():
            listing = Drive.list_folder(folder_id)
        listing.subfolders = cls.folders(actor, listing.subfolders)
        listing.files = [row for row in listing.files if Policy.can_read_file_at(actor,
            row.drive_file_id, folder_id, root_id=cls._root_id())]
        return listing

    @classmethod
    def search(cls, actor, query, scope_folder_id=None):
        """Suche mit klarem Zustand; Fehler werden geloggt, nicht als leer gemeldet."""
        q = (query or '').strip()
        if not q:
            return SearchOutcome(q, 'idle')
        if len(q) < MIN_QUERY_LENGTH:
            return SearchOutcome(q, 'too_short')
        if scope_folder_id:
            cls.require_folder(actor, scope_folder_id)
        try:
            with drive_errors():
                raw = Drive.search_files(q, scope_folder_id=scope_folder_id)
        except DriveError as exc:
            current_app.logger.warning('Drive-Suche fehlgeschlagen: %s', exc)
            return SearchOutcome(q, 'error')
        hits = [hit for hit in raw if Policy.can_read_file_at(actor, hit.drive_file_id,
                hit.parent_id, root_id=cls._root_id())]
        for hit in hits:
            hit.breadcrumb = cls.breadcrumbs(actor, hit.breadcrumb)
        return SearchOutcome(q, 'hits' if hits else 'empty', hits, getattr(raw, 'incomplete', False))


__all__ = ['DocumentBrowserService', 'SearchOutcome', 'drive_errors', 'DriveError', 'DriveValidationError']
