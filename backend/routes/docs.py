"""Routes fuer Vereinsdokumente (Drive-Browser, Stand UX-7).

Die App zeigt, sucht und oeffnet; gepflegt wird im Drive (Nutzerentscheid
24.12.2026, Steckbrief DOKUMENTE.md D1-D11). Pfade:
- /docs/                          Wurzel: Ordnerliste + Suche
- /docs/folder/<drive_folder_id>  Ordner: Unterordner, Dateien, Suche darin
- /docs/file/<doc_id>             Details einer Datei, die die App kennt
- /docs/file/<doc_id>/download    Herunterladen ueber das Dienstkonto
- /docs/upload?folder=<id>        Hochladen in den offenen Ordner (Formularseite)
- /docs/admin/resync              Drive abgleichen (Admin)
Umbenennen, Verschieben, Archivieren, Wiederherstellen, Loeschen, Zuordnung und
Ordnerwaehler gibt es seit UX-7 nicht mehr in der App.
"""

from __future__ import annotations

import io

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
    send_file,
)
from flask_login import current_user, login_required
from flask_wtf.csrf import validate_csrf
from wtforms.validators import ValidationError

from backend.extensions import db
from backend.models.audit_event import AuditEvent
from backend.models.document import Document
from backend.models.event import Event
from backend.services.drive_storage import (
    DriveError,
    DriveQuotaExceededError,
    DriveStorageService,
    DriveValidationError,
    MAX_FILE_SIZE_BYTES,
)

from backend.services.document_browser import DocumentBrowserService as Browser, drive_errors

bp = Blueprint("docs", __name__)


@bp.errorhandler(PermissionError)
def permission_denied(error):
    return render_template('errors/403.html'), 403


@bp.after_request
def private_documents(response):
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


def _drive_enabled() -> bool:
    return bool(current_app.config.get("DRIVE_FEATURE_ENABLED"))


def _require_feature() -> None:
    if not _drive_enabled():
        abort(404)


def _require_admin() -> None:
    if not current_user.is_authenticated or not current_user.is_admin():
        abort(403)


def _validate_csrf_or_403() -> None:
    token = (
        request.form.get("csrf_token")
        or request.headers.get("X-CSRFToken")
        or request.headers.get("X-CSRF-Token")
    )
    try:
        validate_csrf(token)
    except (ValidationError, Exception):
        abort(403)


# ---------------------------------------------------------------------------
# Liste / Ordner / Suche
# ---------------------------------------------------------------------------


def _folder_link(folder_id: str) -> str | None:
    try:
        with drive_errors():
            return DriveStorageService.get_web_view_link_for_folder_id(folder_id) or None
    except DriveError:
        return None


def _back_target(path, parent_index=-2):
    """Rueckweg eine Ebene hoch: Elternordner aus dem Pfad, sonst Dokumente."""
    if len(path) >= -parent_index:
        parent = path[parent_index]
        return url_for("docs.folder_view", drive_folder_id=parent.id), f"Zurück zu {parent.name}"
    return url_for("docs.index"), "Zurück zu Dokumente"


@bp.route("/")
@login_required
def index():
    _require_feature()
    root_id = DriveStorageService.get_root_id()
    search = Browser.search(current_user, request.args.get("q"))

    folders, load_failed = [], False
    if not search.active:
        try:
            folders = Browser.listing(current_user, root_id).subfolders
        except DriveError as exc:
            current_app.logger.error("Drive-Ordnerliste Wurzel fehlgeschlagen: %s", exc)
            load_failed = True

    return render_template(
        "docs/index.html",
        folders=folders,
        load_failed=load_failed,
        search=search,
        drive_link=_folder_link(root_id),
        archive_folder_id=(current_app.config.get("DRIVE_ARCHIVE_FOLDER_ID") or "").strip(),
    )


@bp.route("/folder/<drive_folder_id>")
@login_required
def folder_view(drive_folder_id: str):
    _require_feature()
    Browser.require_folder(current_user, drive_folder_id)
    root_id = DriveStorageService.get_root_id()
    if drive_folder_id == root_id:
        return redirect(url_for("docs.index"))
    search = Browser.search(current_user, request.args.get("q"), scope_folder_id=drive_folder_id)

    try:
        path = Browser.folder_path(current_user, drive_folder_id)
        listing = None if search.active else Browser.listing(current_user, drive_folder_id)
    except DriveValidationError:
        abort(404)
    except DriveError as exc:
        current_app.logger.error("Drive-Ordner fehlgeschlagen: %s", exc)
        flash("Der Ordner liess sich gerade nicht laden. Bitte versuche es später noch einmal.", "error")
        return redirect(url_for("docs.index"))

    back_url, back_label = _back_target(path)
    return render_template(
        "docs/folder.html",
        drive_folder_id=drive_folder_id,
        folder_name=path[-1].name if path else "Ordner",
        path=path,
        back_url=back_url,
        back_label=back_label,
        listing=listing,
        search=search,
        can_upload=Browser.can_upload(current_user, drive_folder_id),
        drive_link=_folder_link(drive_folder_id),
        archive_folder_id=(current_app.config.get("DRIVE_ARCHIVE_FOLDER_ID") or "").strip(),
    )


# ---------------------------------------------------------------------------
# Details
# ---------------------------------------------------------------------------


@bp.route("/file/<int:doc_id>")
@login_required
def detail(doc_id: int):
    _require_feature()
    document = db.get_or_404(Document, doc_id)
    Browser.require_document(current_user, document, write=False)

    sync_failed = False
    try:
        with drive_errors():
            DriveStorageService.auto_sync_document(document, acting_member=current_user)
    except Exception as exc:  # noqa: BLE001 - Anzeige mit letztem bekanntem Stand
        db.session.rollback()
        current_app.logger.warning("auto_sync_document fehlgeschlagen fuer doc %s: %s", doc_id, exc)
        sync_failed = True

    fresh = db.session.get(Document, doc_id)
    if fresh is None:
        flash("Die Datei wurde im Drive entfernt und ist nicht mehr da.", "warning")
        return redirect(url_for("docs.index"))
    Browser.require_document(current_user, fresh)

    filename, drive_link, path = "Datei", "", []
    try:
        with drive_errors():
            filename = DriveStorageService.fetch_drive_filename(fresh)
            drive_link = DriveStorageService.get_web_view_link(fresh)
        path = Browser.folder_path(current_user, fresh.drive_parent_id)
    except DriveError as exc:
        current_app.logger.warning("Drive-Angaben fuer doc %s fehlgeschlagen: %s", doc_id, exc)
        sync_failed = True

    back_url, back_label = _back_target(path, parent_index=-1)
    event = db.session.get(Event, fresh.event_id) if fresh.event_id else None
    history = (
        AuditEvent.query.filter_by(entity="document", entity_id=fresh.id)
        .order_by(AuditEvent.at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "docs/detail.html",
        document=fresh,
        filename=filename,
        drive_link=drive_link,
        path=path,
        back_url=back_url,
        back_label=back_label,
        event=event if event and event.is_visible_to(current_user) else None,
        history=history,
        sync_failed=sync_failed,
    )


@bp.route("/file/<int:doc_id>/download")
@login_required
def download(doc_id: int):
    _require_feature()
    document = db.get_or_404(Document, doc_id)
    Browser.require_document(current_user, document, write=False)
    try:
        with drive_errors():
            payload, mime, fname = DriveStorageService.download_document(document, reader=current_user)
    except DriveValidationError:
        abort(403)
    except DriveError as exc:
        current_app.logger.error("Drive-Download fehlgeschlagen: %s", exc, exc_info=True)
        flash("Herunterladen hat gerade nicht geklappt. Bitte versuche es später noch einmal.", "error")
        return redirect(url_for("docs.detail", doc_id=doc_id))

    return send_file(
        io.BytesIO(payload),
        mimetype=mime,
        as_attachment=True,
        download_name=fname,
    )


# ---------------------------------------------------------------------------
# Hochladen (Formularseite, UX-7 D3/D4)
# ---------------------------------------------------------------------------


@bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    _require_feature()
    folder_id = ((request.form.get("drive_folder_id") if request.method == "POST" else None)
                 or request.args.get("folder") or "").strip()
    root_id = DriveStorageService.get_root_id()
    if not folder_id or folder_id == root_id:
        if request.method == "POST":
            abort(400)
        return redirect(url_for("docs.index"))
    Browser.require_folder(current_user, folder_id, write=True)

    try:
        path = Browser.folder_path(current_user, folder_id)
    except DriveValidationError:
        abort(404)
    except DriveError as exc:
        current_app.logger.error("Drive-Ordner fuer Upload fehlgeschlagen: %s", exc)
        flash("Der Ordner liess sich gerade nicht laden. Bitte versuche es später noch einmal.", "error")
        return redirect(url_for("docs.index"))

    values, errors, form_error = {"title": ""}, {}, None
    if request.method == "POST":
        _validate_csrf_or_403()
        values["title"] = (request.form.get("title") or "").strip()
        upload_file = request.files.get("file")
        if upload_file is None or not upload_file.filename:
            errors["file"] = "Bitte wähle eine Datei."
        else:
            title = values["title"] or upload_file.filename.rsplit(".", 1)[0]
            try:
                with drive_errors():
                    document = DriveStorageService.upload_document(
                        file_stream=io.BytesIO(upload_file.read()),
                        filename_stem=title,
                        drive_folder_id=folder_id,
                        uploader=current_user,
                        original_filename=upload_file.filename,
                        mime_type=upload_file.mimetype or "application/octet-stream",
                    )
            except DriveValidationError as exc:
                errors["file"] = str(exc)
            except DriveQuotaExceededError as exc:
                form_error = str(exc)
            except DriveError as exc:
                # Rechte, Netz: Meldung oben, Eingaben bleiben stehen (A-127).
                current_app.logger.error("Drive-Upload fehlgeschlagen: %s", exc, exc_info=True)
                form_error = "Hochladen hat gerade nicht geklappt. Bitte versuche es später noch einmal."
            else:
                try:
                    with drive_errors():
                        name = DriveStorageService.fetch_drive_filename(document)
                except DriveError:
                    name = title
                flash(f"«{name}» ist hochgeladen.", "success")
                return redirect(url_for("docs.folder_view", drive_folder_id=folder_id))

    back_url, back_label = _back_target(path, parent_index=-1)
    status = 400 if (errors or form_error) else 200
    return render_template(
        "docs/upload.html",
        folder_id=folder_id,
        path=path,
        back_url=back_url,
        back_label=back_label,
        values=values,
        errors=errors,
        form_error=form_error,
        max_file_size_mb=MAX_FILE_SIZE_BYTES // (1024 * 1024),
    ), status


# ---------------------------------------------------------------------------
# Admin: Re-Sync
# ---------------------------------------------------------------------------


@bp.route("/admin/resync", methods=["POST"])
@login_required
def admin_resync():
    _require_feature()
    _require_admin()
    _validate_csrf_or_403()

    try:
        with drive_errors():
            report = DriveStorageService.admin_full_resync(actor=current_user)
    except DriveError as exc:
        # Seiten werden einzeln gespeichert: Was schon uebernommen ist, bleibt (A-091).
        db.session.rollback()
        current_app.logger.error("Drive-Resync fehlgeschlagen: %s", exc, exc_info=True)
        flash("Drive abgleichen hat nicht ganz geklappt. Was schon übernommen ist, bleibt; "
              "starte den Abgleich später noch einmal.", "error")
        return redirect(url_for("docs.index"))

    if report.total_changes == 0:
        flash("Drive abgeglichen: Die App war schon auf dem neusten Stand.", "success")
    else:
        flash(
            "Drive abgeglichen: "
            f"{report.imported} Dateien übernommen, "
            f"{report.parent_updates} Ordner nachgeführt, "
            f"{report.orphans_removed} entfernte Dateien ausgetragen.",
            "success",
        )
    return redirect(url_for("docs.index"))


# Zuordnung und Loeschauftraege entfallen mit UX-7 (D1): die Adressen fuehren
# auf Dokumente. Tabellen und Rechtepruefung bleiben ohne Oberflaeche bestehen.


@bp.route('/classify/<drive_id>')
@login_required
def classify(drive_id):
    _require_feature()
    return redirect(url_for('docs.index'))


@bp.route('/admin/deletions')
@login_required
def deletion_requests():
    _require_feature()
    return redirect(url_for('docs.index'))
