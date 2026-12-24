"""Accounting-Blueprint – Buchhaltungsmodul (Phase 4).

Spezifikation: docs/capabilities/accounting.md (Routes: Sektion 16,
Berechtigungen: Sektion 5). Routes enthalten keine Geschäftslogik –
alles läuft über AccountingService.
"""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from flask_wtf.csrf import validate_csrf
from wtforms.validators import ValidationError

from backend.extensions import db, limiter
from backend.forms.accounting import (
    AccountForm,
    BankImportForm,
    BookingForm,
    ReceiptUploadForm,
    RevisionCommentForm,
)
from backend.models.accounting import (
    Account,
    Booking,
    ClaimStatus,
    ClaimType,
    FiscalYear,
    FiscalYearStatus,
    MemberClaim,
    Receipt,
)
from backend.models.event import Event
from backend.models.member import Funktion, Member
from backend.services.accounting import (
    AccountingError,
    AccountingService,
    AccountingValidationError,
)
from backend.services.bank_import import BankImportService
from backend.services.area_permissions import AreaPermissionService
from backend.services.accounting_pdf import AccountingPdfService
from backend.services.accounting_revision import AccountingRevisionService
from backend.services.accounting_report import AccountingReportService
from backend.models.accounting_revision import AccountingRevision
from backend.services.drive_storage import (
    DriveError,
    DriveStorageService,
    DriveValidationError,
)
from backend.services.notifier import NotifierService

bp = Blueprint('accounting', __name__)

# UX-5: vier Tabs. Fruehere Tab-Adressen (Lesezeichen, Push-Links) zeigen den
# Tab, in dem ihr Inhalt heute steht; der Kontenplan ist eine eigene Seite.
VALID_TABS = ('buchen', 'journal', 'planen', 'abschluss')
TAB_ALIASES = {
    'uebersicht': 'buchen', 'belege': 'buchen', 'import': 'buchen',
    'posten': 'buchen', 'budget': 'planen', 'statistik': 'planen',
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _require_funktion(*funktionen) -> None:
    """Native functions plus explicit scoped grants; revision transitions stay separate."""
    if not current_user.is_authenticated or not current_user.is_active:
        abort(403)
    if current_user.is_admin() or any(current_user.has_funktion(f) for f in funktionen):
        return
    # Explicit endpoint sets fail closed for future routes, including revision actions.
    read_endpoints = {'accounting.index', 'accounting.booking_detail',
                      'accounting.export_csv', 'accounting.export_pdf', 'accounting.stats', 'accounting.payment_allocations', 'accounting.revision_history'}
    write_endpoints = {'accounting.claim_refund_payment', 'accounting.refund_payment', 'accounting.refund_confirm', 'accounting.payment_reverse', 'accounting.payment_allocate', 'accounting.booking_edit', 'accounting.booking_attach_receipt',
                       'accounting.booking_new', 'accounting.year_comment', 'accounting.comment_resolve',
                       'accounting.bank_import_upload', 'accounting.bank_import_review',
                       'accounting.bank_review_all', 'accounting.bank_tx_book', 'accounting.bank_tx_ignore',
                       'accounting.bank_import_delete', 'accounting.year_claims_create',
                       'accounting.claim_settle', 'accounting.year_budget', 'accounting.year_fee'}
    scope = ('accounting_read' if request.endpoint in read_endpoints else
             'accounting_write' if request.endpoint in write_endpoints else None)
    if scope is None or not AreaPermissionService.has_scope(current_user, scope):
        abort(403)


def _validate_csrf_or_403() -> None:
    token = (
        request.form.get('csrf_token')
        or request.headers.get('X-CSRFToken')
        or request.headers.get('X-CSRF-Token')
    )
    try:
        validate_csrf(token)
    except (ValidationError, Exception):
        abort(403)


def _is_treasurer() -> bool:
    return AreaPermissionService.has_scope(current_user, 'accounting_write')


def _is_reviewer() -> bool:
    return current_user.has_funktion('RECHNUNGSPRUEFER')


def _resolve_fiscal_year() -> FiscalYear | None:
    """Gewähltes Jahr aus `?year=<id>`, sonst aktuellstes Jahr."""
    year_id = request.args.get('year', type=int)
    if year_id:
        return db.session.get(FiscalYear, year_id)
    return FiscalYear.query.order_by(FiscalYear.year.desc()).first()


def _truncate_label(text: str, max_len: int = 36) -> str:
    text = (text or '').strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + '…'


def _build_stats_context(fy: FiscalYear) -> dict:
    """Auswertung im Tab Planen (UX-5): nur Darstellung bestehender Zahlen."""
    timeline = AccountingService.get_saldo_timeline(fy.id)
    comparison = AccountingService.get_year_comparison()
    budget_groups = AccountingService.get_budget_grouped(fy.id)

    budget_usage = []
    for group in budget_groups:
        if group['budget_rappen'] <= 0:
            continue
        pct = round(group['actual_rappen'] / group['budget_rappen'] * 100)
        budget_usage.append({**group, 'pct': pct, 'pct_capped': min(pct, 100)})

    expense_groups = sorted(
        (g for g in budget_groups
         if g['kind'].value == 'expense' and g['actual_rappen'] > 0),
        key=lambda g: -g['actual_rappen'],
    )
    expense_total = sum(g['actual_rappen'] for g in expense_groups)
    expense_share = [
        {**g, 'pct': round(g['actual_rappen'] / expense_total * 100) if expense_total else 0}
        for g in expense_groups
    ]

    return {
        'chart_data': {
            'saldo': {
                'labels': timeline['labels'],
                'values': [round(v / 100, 2) for v in timeline['values_rappen']],
            },
        },
        'budget_usage': budget_usage,
        'expense_share': expense_share,
        'comparison': comparison,
    }


def _events_for_year(fy: FiscalYear) -> list[Event]:
    return (
        Event.apply_audience_filter(Event.query.filter(
            Event.datum >= datetime(fy.year, 1, 1),
            Event.datum < datetime(fy.year + 1, 1, 1),
        ), current_user)
        .order_by(Event.datum.desc())
        .all()
    )


def _booking_form_with_choices(fy: FiscalYear, obj=None) -> BookingForm:
    form = BookingForm(obj=obj)
    form.fiscal_year = fy
    form.booking_date.render_kw = {"min": fy.start_date.isoformat(), "max": fy.end_date.isoformat()}
    form.account_id.choices = [
        (a.id, f'{a.code} {a.name}') for a in AccountingService.get_active_accounts()
    ]
    form.event_id.choices = [(0, '–')] + [
        (e.id, f'{e.display_date} {e.restaurant or e.event_typ.value}')
        for e in _events_for_year(fy)
    ]
    form.member_id.choices = [(0, '–')] + [
        (m.id, m.display_spirit_rufname)
        for m in Member.query.filter_by(is_active=True)
        .order_by(Member.vorname, Member.nachname)
        .all()
    ]
    return form


# ---------------------------------------------------------------------------
# Tab-Index
# ---------------------------------------------------------------------------


@bp.route('/')
@login_required
def index():
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')

    fiscal_years = AccountingService.get_all_fiscal_years()
    accounts = AccountingService.get_active_accounts()
    fy = _resolve_fiscal_year()

    if fy is None or not accounts:
        return render_template(
            'accounting/index.html',
            fiscal_year=None,
            fiscal_years=fiscal_years,
            needs_seed=True,
            active_tab='buchen',
            is_treasurer=_is_treasurer(),
            is_reviewer=_is_reviewer(),
        )

    requested_tab = request.args.get('tab', 'buchen')
    if requested_tab == 'kontenplan':
        if not _is_treasurer():
            abort(403)
        return redirect(url_for('accounting.accounts'))

    is_treasurer = _is_treasurer()
    is_reviewer = _is_reviewer()
    if requested_tab == 'import' and not is_treasurer:
        abort(403)
    active_tab = TAB_ALIASES.get(requested_tab, requested_tab)
    if active_tab not in VALID_TABS:
        active_tab = 'buchen'
    summary = AccountingService.get_year_summary(fy.id)

    # Journal-Filter
    filter_account_id = request.args.get('konto', type=int)
    filter_direction = request.args.get('richtung') or None
    if filter_direction not in ('in', 'out'):
        filter_direction = None
    bookings = AccountingService.get_journal(
        fy.id, account_id=filter_account_id, direction=filter_direction
    )

    # Belege im Tab Buchen: offene oben, verbuchte zugeklappt (B6)
    open_receipts = AccountingService.get_receipts_with_filters(booked=False)
    booked_receipts = AccountingService.get_receipts_with_filters(booked=True)

    budget_groups = AccountingService.get_budget_grouped(fy.id)

    comments = AccountingService.get_comments_for_year(fy.id)
    comment_form = RevisionCommentForm()

    filter_account = (
        db.session.get(Account, filter_account_id) if filter_account_id else None
    )
    stats_ctx = _build_stats_context(fy)
    budget_edit = (
        request.args.get('budget') == 'bearbeiten' and is_treasurer and fy.is_open
    )

    # Import-Tab (Schatzmeister): Import-Historie + offene Transaktionen
    bank_imports = BankImportService.get_imports() if is_treasurer else []
    pending_tx = BankImportService.get_pending_transactions() if is_treasurer else []
    pending_tx_count = len(pending_tx)
    import_form = BankImportForm() if is_treasurer else None

    # Offene-Posten-Tab: Übersicht pro Mitglied
    claims_overview = AccountingService.get_claims_overview()
    membership_claims_exist = MemberClaim.query.filter_by(
        fiscal_year_id=fy.id, claim_type=ClaimType.MITGLIEDERBEITRAG,
    ).first() is not None
    membership_claims_missing = bool(
        is_treasurer and fy.membership_fee_rappen and not membership_claims_exist
    )

    next_fiscal_year = None
    if is_treasurer:
        max_year = max(fy.year for fy in fiscal_years) if fiscal_years else fy.year
        candidate = max_year + 1
        if not FiscalYear.query.filter_by(year=candidate).first():
            next_fiscal_year = candidate

    return render_template(
        'accounting/index.html',
        fiscal_year=fy,
        fiscal_years=fiscal_years,
        needs_seed=False,
        active_tab=active_tab,
        summary=summary,
        bookings=bookings,
        open_receipts=open_receipts,
        booked_receipts=booked_receipts,
        budget_groups=budget_groups,
        budget_edit=budget_edit,
        comments=comments,
        comment_form=comment_form,
        accounts=accounts,
        next_fiscal_year=next_fiscal_year,
        membership_claims_exist=membership_claims_exist,
        filter_account_id=filter_account_id,
        filter_account=filter_account,
        filter_direction=filter_direction,
        abschluss_phase=fy.abschluss_phase,
        is_treasurer=is_treasurer,
        is_reviewer=is_reviewer,
        can_manage_revision=(current_user.is_admin() or current_user.has_funktion('SCHATZMEISTER')),
        opening_difference=AccountingRevisionService.opening_difference(fy),
        bank_imports=bank_imports,
        pending_tx_count=pending_tx_count,
        open_comment_count=sum(1 for c in comments if not c.resolved),
        import_form=import_form,
        claims_overview=claims_overview,
        membership_claims_missing=membership_claims_missing,
        **stats_ctx,
    )


# ---------------------------------------------------------------------------
# Buchungen
# ---------------------------------------------------------------------------


@bp.route('/booking/<int:booking_id>')
@login_required
def booking_detail(booking_id: int):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    booking = Booking.query.get_or_404(booking_id)
    return _render_booking_detail(booking)


def _booking_can_edit(booking) -> bool:
    return (_is_treasurer() and booking.fiscal_year.is_open
            and not AccountingService.is_import_booking(booking))


def _render_booking_detail(booking):
    fy = booking.fiscal_year
    can_edit = _booking_can_edit(booking)
    unbooked_receipts = [r for r in AccountingService.get_inbox()
                         if AccountingService.can_read_receipt(r, current_user)] if can_edit else []

    return render_template(
        'accounting/booking_detail.html',
        booking=booking,
        fiscal_year=fy,
        can_edit=can_edit,
        unbooked_receipts=unbooked_receipts,
        comment_form=RevisionCommentForm(),
        is_treasurer=_is_treasurer(),
        is_reviewer=_is_reviewer(),
    )


def _render_booking_edit(booking, form):
    """Formularseite «Buchung bearbeiten» (UX-5, Regel 6: eigene Seite)."""
    return render_template(
        'accounting/booking_edit.html',
        booking=booking,
        fiscal_year=booking.fiscal_year,
        form=form,
    )


@bp.route('/booking/<int:booking_id>/edit', methods=['GET', 'POST'])
@login_required
def booking_edit(booking_id: int):
    _require_funktion('SCHATZMEISTER')
    booking = Booking.query.get_or_404(booking_id)

    if request.method == 'GET':
        if not _booking_can_edit(booking):
            flash('Diese Buchung lässt sich hier nicht bearbeiten.', 'info')
            return redirect(url_for('accounting.booking_detail', booking_id=booking.id))
        form = _booking_form_with_choices(booking.fiscal_year, obj=booking)
        form.amount_chf.data = booking.amount_rappen / 100
        form.direction.data = booking.direction.value
        form.event_id.data = booking.event_id or 0
        form.member_id.data = booking.member_id or 0
        return _render_booking_edit(booking, form)

    form = _booking_form_with_choices(booking.fiscal_year)

    if not form.validate_on_submit():
        flash('Bitte Eingaben prüfen.', 'error')
        return _render_booking_edit(booking, form), 400

    try:
        amount_rappen = form.amount_rappen
    except ValueError as exc:
        flash(str(exc), 'error')
        return _render_booking_edit(booking, form), 400

    try:
        AccountingService.update_booking(
            booking.id,
            booking_date=form.booking_date.data,
            description=form.description.data,
            amount_rappen=amount_rappen,
            direction=form.direction.data,
            account_id=form.account_id.data,
            event_id=form.event_id.data or None,
            member_id=form.member_id.data or None,
        )
        flash('Buchung aktualisiert.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
        return _render_booking_edit(booking, form), 400
    return redirect(url_for('accounting.booking_detail', booking_id=booking.id))


@bp.route('/booking/<int:booking_id>/receipt', methods=['POST'])
@login_required
def booking_attach_receipt(booking_id: int):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    booking = Booking.query.get_or_404(booking_id)
    receipt_id = request.form.get('receipt_id', type=int)
    if not receipt_id:
        flash('Kein Beleg gewählt.', 'error')
        return redirect(url_for('accounting.booking_detail', booking_id=booking.id))
    try:
        AccountingService.attach_receipt_to_booking(receipt_id, booking.id, current_user)
        flash('Beleg verknüpft.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('accounting.booking_detail', booking_id=booking.id))


# ---------------------------------------------------------------------------
# Beleg-Upload (alle aktiven Mitglieder) und Beleg-Anzeige
# ---------------------------------------------------------------------------


def _open_year_bookings() -> list[Booking]:
    return (
        AccountingService.receipt_booking_choices_query(current_user)
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .limit(50)
        .all()
    )


def _receipt_upload_form_with_choices(year: int) -> ReceiptUploadForm:
    form = ReceiptUploadForm()
    form.suggested_account_id.choices = [(0, '–')] + [
        (a.id, _truncate_label(a.name, 40))
        for a in AccountingService.get_active_accounts(kind='expense')
    ]
    cutoff = datetime(year - 1, 1, 1)
    events = (
        Event.apply_audience_filter(Event.query.filter(Event.datum >= cutoff), current_user)
        .order_by(Event.datum.desc())
        .limit(20)
        .all()
    )
    form.suggested_event_id.choices = [(0, '–')] + [
        (
            e.id,
            _truncate_label(
                f'{e.display_date} {e.restaurant or e.event_typ.value}', 40
            ),
        )
        for e in events
    ]
    form.booking_id.choices = [(0, '–')] + [
        (
            b.id,
            _truncate_label(
                f'{b.booking_date.strftime("%d.%m.%Y")} · '
                f'{b.description} · CHF {b.amount_rappen / 100:.2f}',
                48,
            ),
        )
        for b in _open_year_bookings()
    ]
    return form


@bp.route('/receipt/upload', methods=['GET', 'POST'])
@login_required
@limiter.limit("10 per minute", methods=['POST'])
def receipt_upload():
    if not current_user.is_active:
        abort(403)

    year = date.today().year
    form = _receipt_upload_form_with_choices(year)

    # Kontext: Aufruf aus einer Buchung (Schatzmeister erfasst Beleg direkt)
    context_booking_id = request.args.get('booking', type=int)
    context_booking = (
        AccountingService.receipt_booking_choices_query(current_user).filter(Booking.id == context_booking_id).first()
        if context_booking_id else None
    )
    if context_booking_id and context_booking is None:
        abort(403)
    if request.method == 'GET' and context_booking is not None:
        form.booking_id.data = context_booking.id

    if form.validate_on_submit():
        fy = AccountingService.get_or_create_fiscal_year(year)
        try:
            AccountingService.upload_receipt(
                file=form.file.data,
                uploader=current_user,
                fiscal_year_id=fy.id,
                suggested_account_id=form.suggested_account_id.data or None,
                suggested_event_id=form.suggested_event_id.data or None,
                comment=form.comment.data,
                display_name=form.display_name.data,
                booking_id=form.booking_id.data or None,
            )
            if form.booking_id.data:
                flash('Beleg eingereicht und mit der Buchung verknüpft.', 'success')
                return redirect(url_for(
                    'accounting.booking_detail', booking_id=form.booking_id.data
                ))
            flash('Beleg eingereicht. Der Schatzmeister prüft und verbucht ihn.', 'success')
            return redirect(url_for('member.receipts'))
        except (AccountingError, DriveValidationError) as exc:
            flash(str(exc), 'error')
        except DriveError:
            current_app.logger.error('Beleg-Upload fehlgeschlagen', exc_info=True)
            flash('Upload fehlgeschlagen. Bitte später erneut versuchen.', 'error')

    return render_template(
        'accounting/receipt_upload.html',
        form=form,
        context_booking=context_booking,
    )


@bp.route('/receipt/<int:receipt_id>')
@login_required
def receipt_view(receipt_id: int):
    receipt = Receipt.query.get_or_404(receipt_id)
    if not AccountingService.can_read_receipt(receipt, current_user):
        abort(403)
    try:
        payload, mime, name = AccountingService.download_receipt(receipt)
    except DriveError:
        current_app.logger.error('Beleg-Download fehlgeschlagen', exc_info=True)
        flash('Beleg konnte nicht aus Drive geladen werden.', 'error')
        return redirect(request.referrer or url_for('accounting.index'))
    return Response(
        payload,
        mimetype=mime,
        headers={'Content-Disposition': f'inline; filename="{name}"'},
    )


# ---------------------------------------------------------------------------
# Buchungsworkflow (Schatzmeister)
# ---------------------------------------------------------------------------


@bp.route('/booking/new', methods=['GET', 'POST'])
@login_required
def booking_new():
    _require_funktion('SCHATZMEISTER')

    fy = _resolve_fiscal_year()
    if fy is None:
        flash('Kein Geschäftsjahr vorhanden. Bitte Seed-Script ausführen.', 'error')
        return redirect(url_for('accounting.index'))

    receipt = None
    receipt_id = request.args.get('receipt', type=int) or request.form.get(
        'receipt_id', type=int
    )
    if receipt_id:
        receipt = db.session.get(Receipt, receipt_id)
        if receipt is None or not AccountingService.can_read_receipt(receipt, current_user):
            abort(403)

    form = _booking_form_with_choices(fy)

    if request.method == 'GET':
        form.booking_date.data = date.today()
        if receipt is not None:
            if receipt.suggested_account_id:
                form.account_id.data = receipt.suggested_account_id
                form.direction.data = 'out'
            if receipt.suggested_event_id:
                form.event_id.data = receipt.suggested_event_id
            if receipt.comment:
                form.description.data = receipt.comment[:255]

    if form.validate_on_submit():
        try:
            amount_rappen = form.amount_rappen
        except ValueError as exc:
            flash(str(exc), 'error')
        else:
            try:
                booking = AccountingService.create_booking(
                    fiscal_year_id=fy.id,
                    booking_date=form.booking_date.data,
                    description=form.description.data,
                    amount_rappen=amount_rappen,
                    direction=form.direction.data,
                    account_id=form.account_id.data,
                    event_id=form.event_id.data or None,
                    member_id=form.member_id.data or None,
                    created_by=current_user,
                )
                if receipt is not None and not receipt.is_booked:
                    AccountingService.attach_receipt_to_booking(receipt.id, booking.id, current_user)
                flash('Buchung erfasst.', 'success')
                return redirect(url_for('accounting.booking_detail', booking_id=booking.id))
            except AccountingError as exc:
                flash(str(exc), 'error')
    elif request.method == 'POST':
        flash('Bitte Eingaben prüfen.', 'error')

    return render_template(
        'accounting/booking_new.html',
        form=form,
        fiscal_year=fy,
        receipt=receipt,
    )


# ---------------------------------------------------------------------------
# Revisions-Kommentare
# ---------------------------------------------------------------------------


@bp.route('/year/<int:fiscal_year_id>/comment', methods=['POST'])
@login_required
def year_comment(fiscal_year_id: int):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    form = RevisionCommentForm()
    booking_id = request.form.get('booking_id', type=int)

    if form.validate_on_submit():
        try:
            AccountingService.add_revision_comment(
                booking_id=booking_id,
                fiscal_year_id=fy.id,
                author=current_user,
                text=form.text.data,
                expected_version=request.form.get('review_version', type=int),
                blocking=request.form.get('blocking') == '1',
            )
            flash('Kommentar gespeichert.', 'success')
        except AccountingError as exc:
            flash(str(exc), 'error')
    else:
        flash('Kommentar darf nicht leer sein.', 'error')

    if booking_id:
        return redirect(url_for('accounting.booking_detail', booking_id=booking_id))
    return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))


@bp.route('/comment/<int:comment_id>/resolve', methods=['POST'])
@login_required
def comment_resolve(comment_id: int):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    _validate_csrf_or_403()
    try:
        comment = AccountingService.resolve_comment(comment_id, current_user, expected_version=request.form.get('review_version', type=int))
        flash('Kommentar als erledigt markiert.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index'))
    if comment.booking_id:
        return redirect(
            url_for('accounting.booking_detail', booking_id=comment.booking_id)
        )
    return redirect(
        url_for('accounting.index', year=comment.fiscal_year_id, tab='abschluss')
    )


# ---------------------------------------------------------------------------
# Export (CSV / PDF)
# ---------------------------------------------------------------------------


@bp.route('/export/<int:fiscal_year_id>/csv')
@login_required
def export_csv(fiscal_year_id: int):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    csv_payload = AccountingService.export_csv(fy.id)
    return Response(
        csv_payload,
        mimetype='text/csv; charset=utf-8',
        headers={
            'Content-Disposition': f'attachment; filename="Buchhaltung_{fy.year}.csv"'
        },
    )


@bp.route('/export/<int:fiscal_year_id>/pdf')
@login_required
def export_pdf(fiscal_year_id: int):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    pdf_payload = AccountingPdfService.generate_report(fy)
    return Response(
        pdf_payload,
        mimetype='application/pdf',
        headers={
            'Content-Disposition': f'attachment; filename="Jahresabschluss_{fy.year}.pdf"'
        },
    )


# ---------------------------------------------------------------------------
# Kontenplan-Verwaltung (Admin)
# ---------------------------------------------------------------------------


@bp.route('/accounts', methods=['GET', 'POST'])
@login_required
def accounts():
    if not _is_treasurer():
        abort(403)

    if request.method == 'GET':
        return render_template(
            'accounting/accounts.html',
            all_accounts=Account.query.order_by(Account.sort_order, Account.code).all(),
        )

    form = AccountForm()
    if form.validate_on_submit():
        try:
            AccountingService.create_account(
                code=form.code.data,
                name=form.name.data,
                kind=form.kind.data,
                group_name=form.group_name.data,
            )
            flash(f'Konto {form.code.data} angelegt.', 'success')
            return redirect(url_for('accounting.accounts'))
        except AccountingError as exc:
            flash(str(exc), 'error')
    else:
        flash('Bitte Eingaben prüfen.', 'error')
    return render_template('accounting/account_edit.html', form=form, account=None), 400


@bp.route('/accounts/new')
@login_required
def account_new():
    """Formularseite «Konto anlegen» (UX-5); gespeichert wird ueber POST /accounts."""
    if not _is_treasurer():
        abort(403)
    return render_template('accounting/account_edit.html', form=AccountForm(), account=None)


@bp.route('/accounts/<int:account_id>/edit', methods=['GET', 'POST'])
@login_required
def account_edit(account_id: int):
    if not _is_treasurer():
        abort(403)

    account = Account.query.get_or_404(account_id)
    form = AccountForm(obj=account)
    if request.method == 'GET':
        form.kind.data = account.kind.value

    if form.validate_on_submit():
        try:
            AccountingService.update_account(
                account.id,
                code=form.code.data,
                name=form.name.data,
                kind=form.kind.data,
                group_name=form.group_name.data,
                is_active=form.is_active.data,
            )
            flash(f'Konto {form.code.data} gespeichert.', 'success')
            return redirect(url_for('accounting.accounts'))
        except AccountingError as exc:
            flash(str(exc), 'error')
    elif request.method == 'POST':
        flash('Bitte Eingaben prüfen.', 'error')

    return render_template('accounting/account_edit.html', form=form, account=account)


# ---------------------------------------------------------------------------
# Statistik
# ---------------------------------------------------------------------------


@bp.route('/stats')
@login_required
def stats():
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    fy = _resolve_fiscal_year()
    if fy is None:
        flash('Kein Geschäftsjahr vorhanden. Bitte Seed-Script ausführen.', 'error')
        return redirect(url_for('accounting.index'))
    return redirect(url_for(
        'accounting.index',
        year=fy.id,
        tab='planen',
        _anchor='auswertung',
    ))


# ---------------------------------------------------------------------------
# Revisions-Workflow (Jahresfreigabe und Bestätigung)
# ---------------------------------------------------------------------------


@bp.route('/year/<int:fiscal_year_id>/withdraw', methods=['POST'])
@login_required
def year_withdraw(fiscal_year_id: int):
    """Freigabe zurückziehen: in_review → open."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    try:
        AccountingService.withdraw_from_review(fy.id, current_user, expected_version=request.form.get('review_version', type=int), reason=request.form.get('reason'))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))
    flash(
        f'Jahr {fy.year} ist wieder offen. Buchungen und Belege können bearbeitet werden.',
        'success',
    )
    return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))


@bp.route('/year/<int:fiscal_year_id>/revoke', methods=['POST'])
@login_required
def year_revoke(fiscal_year_id: int):
    """Abschluss mit Grund wiederöffnen: closed → open."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    try:
        AccountingService.revoke_approval(fy.id, current_user, expected_version=request.form.get('review_version', type=int), reason=request.form.get('reason'))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))
    flash(
        f'Abschluss {fy.year} rückgängig. Das Jahr ist wieder offen und benötigt eine neue Revision.',
        'success',
    )
    return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))


@bp.route('/year/create', methods=['POST'])
@login_required
def year_create():
    """Neues Geschäftsjahr anlegen (Admin)."""
    if not _is_treasurer():
        abort(403)
    _validate_csrf_or_403()
    year = request.form.get('year', type=int)
    if not year:
        flash('Ungültiges Jahr.', 'error')
        return redirect(url_for('accounting.index'))
    try:
        fy = AccountingService.create_fiscal_year(year, current_user)
        flash(
            f'Geschäftsjahr {fy.year} eröffnet. Jahresbeitrag und Budget sind vom '
            'Vorjahr übernommen und lassen sich unter «Budget bearbeiten» anpassen.',
            'success',
        )
        return redirect(url_for('accounting.index', year=fy.id, tab='planen'))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index'))


@bp.route('/year/<int:fiscal_year_id>/submit', methods=['POST'])
@login_required
def year_submit(fiscal_year_id: int):
    """Jahr zur Revision freigeben (Schatzmeister/Admin) → in_review."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    try:
        AccountingService.submit_for_review(fy.id, current_user, expected_version=request.form.get('review_version', type=int))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))

    reviewers = Member.query.filter_by(
        funktion=Funktion.RECHNUNGSPRUEFER, is_active=True
    ).all()
    for reviewer in reviewers:
        try:
            NotifierService.send_push_notification(
                reviewer.id,
                f'Revision {fy.year} bereit',
                f'Der Schatzmeister hat das Geschäftsjahr {fy.year} zur Prüfung freigegeben.',
                data={'url': url_for('accounting.index', year=fy.id, tab='abschluss')},
                notification_type='accounting',
            )
        except Exception:
            current_app.logger.warning(
                'Revisor-Notification fehlgeschlagen (Member %s)', reviewer.id,
                exc_info=True,
            )

    flash(f'Jahr {fy.year} ist zur Prüfung freigegeben. Eine Benachrichtigung wurde versucht.', 'success')
    return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))


@bp.route('/year/<int:fiscal_year_id>/approve', methods=['POST'])
@login_required
def year_approve(fiscal_year_id: int):
    """Jahr bestätigen (Revisor) → closed + Revisorenbericht-PDF in Drive."""
    _require_funktion('RECHNUNGSPRUEFER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    try:
        fy = AccountingService.approve_year(fy.id, current_user, expected_version=request.form.get('review_version', type=int))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))

    revision_id = fy.revision_approval.id
    try:
        AccountingReportService.run(revision_id, current_user)
        flash(f'Jahr {fy.year} bestätigt. Bericht dieser Fassung ist in Drive abgelegt.', 'success')
    except AccountingError as exc:
        flash(f'Jahr {fy.year} ist bestätigt. {exc}', 'warning')
    return redirect(url_for('accounting.index', year=fy.id, tab='abschluss'))


# ---------------------------------------------------------------------------
# ZKB-Kontoauszug-Import (Schatzmeister) – Spec Sektion 11
# ---------------------------------------------------------------------------


def _review_context(pending):
    """Wahl-Listen für den Review-Screen (Konten, Mitglieder, offene Posten)."""
    accounts = AccountingService.get_active_accounts()
    members = (
        Member.query.filter_by(is_active=True)
        .order_by(Member.vorname, Member.nachname)
        .all()
    )
    open_claims = (
        MemberClaim.query.filter(
            MemberClaim.creditor_member_id.is_(None),
            MemberClaim.status.in_((ClaimStatus.OFFEN, ClaimStatus.TEILWEISE)),
        )
        .order_by(MemberClaim.created_at)
        .all()
    )
    years = {tx.booked_date.year for tx in pending}
    events = []
    if years:
        events = (
            Event.query.filter(
                Event.datum >= datetime(min(years), 1, 1),
                Event.datum < datetime(max(years) + 1, 1, 1),
            )
            .order_by(Event.datum.desc())
            .all()
        )
    # Vorgeschlagener Posten pro Transaktion (exakter Betrag / ältester Posten)
    suggested_claims = {}
    for tx in pending:
        if tx.suggested_member is not None and tx.is_income:
            claim = BankImportService.match_open_claim(
                tx.suggested_member, tx.amount_rappen
            )
            if claim is not None:
                suggested_claims[tx.id] = claim.id
    from backend.services.payment_allocations import PaymentAllocationService
    allocation_summaries = {tx.id: PaymentAllocationService.summary(tx) for tx in pending}
    allocation_claims = {claim.id: claim for claim in open_claims}
    for summary in allocation_summaries.values():
        for row in summary['rows']:
            if row.claim:
                allocation_claims[row.claim.id] = row.claim
    from backend.services.refund_payment import RefundPaymentService
    from backend.services.claim_refunds import ClaimRefundService
    return {
        'claim_refund_options': ClaimRefundService.available(current_user) if any(not tx.is_income and tx.is_pending for tx in pending) else [],
        'refund_options': RefundPaymentService.available() if any(not tx.is_income and tx.is_pending for tx in pending) else [],
        'allocation_summaries': allocation_summaries,
        'allocation_claims': list(allocation_claims.values()),
        'can_allocate': _is_treasurer(),
        'accounts': accounts,
        'members': members,
        'open_claims': open_claims,
        'events': events,
        'suggested_claims': suggested_claims,
    }


@bp.route('/import', methods=['POST'])
@login_required
@limiter.limit("5 per minute")
def bank_import_upload():
    _require_funktion('SCHATZMEISTER')
    form = BankImportForm()
    if not form.validate_on_submit():
        flash('Bitte CSV-Datei auswählen.', 'error')
        return redirect(url_for('accounting.index', tab='buchen', _anchor='kontoauszuege'))
    try:
        statement = BankImportService.import_statement(form.file.data, current_user)
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', tab='buchen', _anchor='kontoauszuege'))
    flash(
        f'{statement.filename}: {statement.new_count} neue Transaktionen, '
        f'{statement.duplicate_count} bereits bekannt.',
        'success',
    )
    if statement.pending_count:
        return redirect(url_for('accounting.bank_import_review', import_id=statement.id))
    return redirect(url_for('accounting.index', tab='buchen', _anchor='kontoauszuege'))


@bp.route('/import/<int:import_id>/review')
@login_required
def bank_import_review(import_id: int):
    _require_funktion('SCHATZMEISTER')
    try:
        statement = BankImportService.get_statement(import_id)
    except AccountingError:
        abort(404)
    pending = BankImportService.get_pending_transactions(statement.id)
    return render_template(
        'accounting/import_review.html',
        statement=statement,
        pending=pending,
        **_queue_position(pending),
        **_review_context(pending),
    )


@bp.route('/import/review')
@login_required
def bank_review_all():
    """Alle offenen Transaktionen (import-übergreifend)."""
    _require_funktion('SCHATZMEISTER')
    pending = BankImportService.get_pending_transactions()
    return render_template(
        'accounting/import_review.html',
        statement=None,
        pending=pending,
        **_queue_position(pending),
        **_review_context(pending),
    )


def _queue_position(pending) -> dict:
    """Warteschlange (UX-5, Konzept 2.9): eine Bewegung im Fokus, Position aus `?pos=`."""
    total = len(pending)
    pos = request.args.get('pos', type=int) or 1
    pos = min(max(pos, 1), total) if total else 1
    return {'queue_pos': pos, 'queue_total': total,
            'current_tx': pending[pos - 1] if total else None}


def _review_redirect(tx):
    # Nach Verbuchen/Ignorieren faellt die Bewegung aus der Liste; dieselbe
    # Position zeigt dann die naechste offene Bewegung.
    pos = request.form.get('pos', type=int)
    extra = {'pos': pos} if pos and pos > 1 else {}
    if request.form.get('all') == '1':
        return redirect(url_for('accounting.bank_review_all', **extra))
    return redirect(url_for('accounting.bank_import_review', import_id=tx.import_id, **extra))


@bp.route('/import/tx/<int:tx_id>/allocations')
@login_required
def payment_allocations(tx_id):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    tx = BankImportService.get_transaction(tx_id)
    return render_template('accounting/payment_allocations.html', tx=tx, **_review_context([tx]))


@bp.route('/import/tx/<int:tx_id>/allocate', methods=['POST'])
@login_required
def payment_allocate(tx_id):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    from backend.forms.accounting import chf_to_rappen
    from backend.services.payment_allocations import PaymentAllocationService
    try:
        PaymentAllocationService.allocate(tx_id,
            expected_version=request.form.get('version', type=int),
            kind=request.form.get('kind'), amount_rappen=chf_to_rappen(request.form.get('amount_chf')),
            actor=current_user, account_id=request.form.get('account_id', type=int) or None,
            claim_id=request.form.get('claim_id', type=int) or None,
            member_id=request.form.get('member_id', type=int) or None,
            event_id=request.form.get('event_id', type=int) or None)
        flash('Zuordnung gespeichert. Rest und Rückzahlungsbedarf bleiben getrennt sichtbar.', 'success')
    except (AccountingError, ValueError) as exc:
        flash(str(exc), 'error')
        tx = BankImportService.get_transaction(tx_id)
        return render_template('accounting/payment_allocations.html', tx=tx,
            submitted_allocation=request.form, **_review_context([tx])), 400
    return redirect(url_for('accounting.payment_allocations', tx_id=tx_id))


@bp.route('/import/tx/<int:tx_id>/book', methods=['POST'])
@login_required
def bank_tx_book(tx_id: int):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    tx = BankImportService.get_transaction(tx_id)
    account_id = request.form.get('account_id', type=int)
    if not account_id:
        flash('Bitte ein Konto wählen.', 'error')
        return _review_redirect(tx)
    try:
        booking = BankImportService.book_transaction(
            tx.id,
            account_id=account_id,
            member_id=request.form.get('member_id', type=int) or None,
            event_id=request.form.get('event_id', type=int) or None,
            claim_id=request.form.get('claim_id', type=int) or None,
            booked_by=current_user,
            excess_action=request.form.get("excess_action") or None,
            learn_payer_alias=request.form.get("learn_payer_alias") == "1",
        )
        flash(f'Verbucht: {booking.description} (CHF {booking.amount_rappen / 100:.2f}).', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return _review_redirect(tx)


@bp.route('/import/tx/<int:tx_id>/ignore', methods=['POST'])
@login_required
def bank_tx_ignore(tx_id: int):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    try:
        tx = BankImportService.ignore_transaction(tx_id)
        flash('Transaktion ignoriert.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('accounting.index', tab='buchen', _anchor='kontoauszuege'))
    return _review_redirect(tx)


@bp.route('/import/<int:import_id>/delete', methods=['POST'])
@login_required
def bank_import_delete(import_id: int):
    """Import inkl. pending/ignored Zeilen löschen (nur ohne verbuchte Zeilen)."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    try:
        filename = BankImportService.delete_import(import_id)
        flash(f'Import «{filename}» gelöscht. Die Datei kann erneut hochgeladen werden.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('accounting.index', tab='buchen', _anchor='kontoauszuege'))


# ---------------------------------------------------------------------------
# Offene Posten (MemberClaims)
# ---------------------------------------------------------------------------


@bp.route('/year/<int:fiscal_year_id>/claims/create', methods=['POST'])
@login_required
def year_claims_create(fiscal_year_id: int):
    """Beitrags-Claims für alle aktiven Mitglieder anlegen."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    try:
        created = AccountingService.create_claims_for_fiscal_year(fy.id, current_user)
        flash(f'{len(created)} Beitrags-Posten für {fy.year} angelegt.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('accounting.index', year=fy.id, tab='buchen', _anchor='offene-posten'))


@bp.route('/claims/<int:claim_id>/settle', methods=['POST'])
@login_required
def claim_settle(claim_id: int):
    """Posten manuell abschliessen (beglichen oder erlassen)."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    waive = request.form.get('waive') == '1'
    try:
        claim = AccountingService.settle_claim(claim_id, waive=waive)
        flash(
            f'Posten «{claim.type_display}» von {claim.member.display_spirit_rufname} '
            f'als {"erlassen" if waive else "beglichen"} markiert.',
            'success',
        )
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('accounting.index', tab='buchen', _anchor='offene-posten'))


@bp.route('/claims/<int:claim_id>/confirm', methods=['POST'])
@login_required
def claim_confirm(claim_id: int):
    """Retired compatibility endpoint; no private-payment mutation."""
    return 'Private Zahlungen werden nicht mehr bestaetigt. Betrag und Empfaenger stehen im Event unter BillBro.',410


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


@bp.route('/year/<int:fiscal_year_id>/budget', methods=['POST'])
@login_required
def year_budget(fiscal_year_id: int):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    account_id = request.form.get('account_id', type=int)
    # Nach dem Speichern an derselben Zeile im Bearbeitungsmodus bleiben (UX-5, B8).
    back = url_for('accounting.index', year=fy.id, tab='planen', budget='bearbeiten',
                   _anchor=f'budget-{account_id}' if account_id else 'budget')
    amount_raw = (request.form.get('amount_chf') or '').strip().replace(',', '.')
    try:
        from backend.forms.accounting import chf_to_rappen
        amount = Decimal(amount_raw)
        amount_rappen = 0 if amount.is_finite() and amount == 0 else chf_to_rappen(amount)
    except (ValueError, InvalidOperation):
        flash('Ungültiger Betrag.', 'error')
        return redirect(back)
    try:
        AccountingService.set_budget(fy.id, account_id, amount_rappen, current_user)
        flash('Budget gespeichert.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(back)


@bp.route('/year/<int:fiscal_year_id>/fee', methods=['POST'])
@login_required
def year_fee(fiscal_year_id: int):
    """Jahresbeitrag eines offenen Jahres setzen (Tab Planen, Bearbeitungsmodus)."""
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    back = url_for('accounting.index', year=fy.id, tab='planen', budget='bearbeiten',
                   _anchor='jahresbeitrag')
    amount_raw = (request.form.get('amount_chf') or '').strip().replace(',', '.')
    try:
        from backend.forms.accounting import chf_to_rappen
        amount_rappen = chf_to_rappen(amount_raw)
    except ValueError:
        flash('Ungültiger Jahresbeitrag. Bitte einen Betrag grösser als 0 angeben.', 'error')
        return redirect(back)
    try:
        AccountingService.set_membership_fee(fy.id, amount_rappen, current_user)
        flash('Jahresbeitrag gespeichert. Bereits angelegte Beitrags-Posten bleiben unverändert.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(back)


@bp.route('/year/<int:fiscal_year_id>/revisions')
@login_required
def revision_history(fiscal_year_id):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    fy = FiscalYear.query.get_or_404(fiscal_year_id)
    return render_template('accounting/revisions.html', fiscal_year=fy,
                           comments=AccountingService.get_comments_for_year(fy.id))


@bp.route('/revision/<int:revision_id>/report', methods=['POST'])
@login_required
def revision_report(revision_id):
    _require_funktion('SCHATZMEISTER', 'RECHNUNGSPRUEFER')
    _validate_csrf_or_403()
    revision = AccountingRevision.query.get_or_404(revision_id)
    year_id = revision.fiscal_year_id
    try:
        AccountingReportService.run(revision_id, current_user)
        flash('Bericht dieser Fassung ist in Drive abgelegt.', 'success')
    except AccountingError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('accounting.revision_history', fiscal_year_id=year_id))


@bp.route('/import/tx/<int:tx_id>/reverse', methods=['GET', 'POST'])
@login_required
def payment_reverse(tx_id):
    _require_funktion('SCHATZMEISTER')
    from backend.services.payment_allocations import PaymentAllocationService
    from backend.services.allocation_reversal import AllocationReversalService
    try:
        BankImportService.get_transaction(tx_id)
    except AccountingError:
        abort(404)
    if request.method == 'POST':
        _validate_csrf_or_403()
        try:
            AllocationReversalService.reverse(tx_id, current_user,
                expected_version=request.form.get('version', type=int), reason=request.form.get('reason'))
            flash('Zuordnungen zurückgenommen. Bankbetrag bleibt zur erneuten Zuordnung offen.', 'success')
            return redirect(url_for('accounting.payment_allocations', tx_id=tx_id))
        except AccountingError as exc:
            flash(str(exc), 'error')
    tx = BankImportService.get_transaction(tx_id)
    return render_template('accounting/allocation_reverse.html', tx=tx,
        state=PaymentAllocationService.summary(tx)), (400 if request.method == 'POST' else 200)


@bp.route('/import/tx/<int:tx_id>/refund/<int:allocation_id>/confirm', methods=['POST'])
@login_required
def refund_confirm(tx_id, allocation_id):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    from backend.services.refund_confirmation import RefundConfirmationService
    try:
        RefundConfirmationService.confirm(tx_id, allocation_id, current_user,
            expected_version=request.form.get('version', type=int))
    except AccountingError as exc:
        flash(str(exc), 'error')
        return str(exc), 400
    flash('Überschuss auf 3620 bestätigt. Rückzahlung weiterhin offen; keine Überweisung ausgelöst.', 'success')
    return redirect(url_for('accounting.payment_allocations', tx_id=tx_id))


@bp.route('/import/tx/<int:tx_id>/refund-payment', methods=['POST'])
@login_required
def refund_payment(tx_id):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    from backend.services.refund_payment import RefundPaymentService
    from backend.forms.accounting import chf_to_rappen
    try:
        amount = chf_to_rappen(request.form.get('amount_chf', ''))
        RefundPaymentService.allocate(tx_id, request.form.get('confirmation_id', type=int), current_user,
            expected_version=request.form.get('version', type=int), amount_rappen=amount)
    except (AccountingError, ValueError) as exc:
        flash(str(exc), 'error')
        tx = BankImportService.get_transaction(tx_id)
        return render_template('accounting/payment_allocations.html', tx=tx,
            submitted_refund=request.form, **_review_context([tx])), 400
    flash('Bankausgang auf 6710 zugeordnet. Keine Überweisung ausgelöst.', 'success')
    return redirect(url_for('accounting.payment_allocations', tx_id=tx_id))


@bp.route('/import/tx/<int:tx_id>/claim-refund-payment', methods=['POST'])
@login_required
def claim_refund_payment(tx_id):
    _require_funktion('SCHATZMEISTER')
    _validate_csrf_or_403()
    from backend.services.claim_refunds import ClaimRefundService
    from backend.forms.accounting import chf_to_rappen
    try:
        raw=request.form.get('source','').split(':')
        if len(raw)!=2:
            raise ValueError('Korrigierte Forderung auswaehlen.')
        merch=raw[1].startswith('m')  # UX-6b: Merch-Aenderung statt BillBro-Korrektur
        claim_id,source_id=int(raw[0]),int(raw[1][1:] if merch else raw[1])
        ClaimRefundService.allocate(tx_id,claim_id,None if merch else source_id,current_user,
            expected_version=request.form.get('version',type=int),amount_rappen=chf_to_rappen(request.form.get('amount_chf','')),
            merch_change_id=source_id if merch else None)
    except (AccountingError,ValueError) as exc:
        flash(str(exc),'error')
        tx=BankImportService.get_transaction(tx_id)
        return render_template('accounting/payment_allocations.html',tx=tx,
            submitted_claim_refund=request.form,**_review_context([tx])),400
    flash('Tatsaechlichen Ausgang auf 6710 abgeglichen. Keine Ueberweisung ausgeloest.','success')
    return redirect(url_for('accounting.payment_allocations',tx_id=tx_id))
