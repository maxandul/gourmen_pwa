"""UX-5: Rechte der Buchhaltungsseiten bleiben unveraendert.

BEFORE haelt den Stand vor UX-5 fest (master 3db231f, mit diesem Test
aufgenommen): jede Adresse des Blueprints ``accounting`` plus «Meine Belege»,
je Rolle Gast, Mitglied, Revisor, Schatzmeister, Bereichsfreigabe
``accounting_read`` bzw. ``accounting_write`` und Admin. AFTER beschreibt den
Stand nach UX-5. Fuer Formular-Adressen (POST) zaehlt nur, ob die Rolle an der
Rechtepruefung vorbeikommt; was die Aktion danach fachlich tut, ist nicht
Gegenstand dieses Tests.
"""
from datetime import date, datetime

import pytest

from backend.extensions import db
from backend.models.accounting import (
    Account, AccountKind, BankStatementImport, BankTransaction, Booking, BookingDirection,
    ClaimType, FiscalYear, MemberClaim, Receipt,
)
from backend.models.member import Funktion, Member, Role
from backend.models.member_area_grant import MemberAreaGrant
from tests.conftest import auth_id

ROLES = ('guest', 'member', 'revisor', 'treasurer', 'read_grant', 'write_grant', 'admin')
LOGIN = '302>/auth/login'


@pytest.fixture
def data(app, monkeypatch):
    from backend.routes import accounting as accounting_routes
    from backend.services.accounting import AccountingService
    from backend.services.notifier import NotifierService
    monkeypatch.setattr(accounting_routes, '_validate_csrf_or_403', lambda: None)
    monkeypatch.setattr(AccountingService, 'download_receipt',
                        staticmethod(lambda receipt: (b'synthetic', 'application/pdf', 'synthetic.pdf')))
    monkeypatch.setattr(NotifierService, 'send_push_notification', staticmethod(lambda *a, **k: None))
    with app.app_context():
        def make(name, **kw):
            m = Member(vorname=name, nachname='Synthetic', email=f'{name.lower()}@example.test',
                       passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
            db.session.add(m)
            return m
        people = {
            'member': make('Reader'),
            'revisor': make('Revisor', funktion=Funktion.RECHNUNGSPRUEFER),
            'treasurer': make('Treasurer', funktion=Funktion.SCHATZMEISTER),
            'read_grant': make('Readgrant'),
            'write_grant': make('Writegrant'),
            'admin': make('Admin', role=Role.ADMIN),
        }
        db.session.flush()
        for role, scope in (('read_grant', 'accounting_read'), ('write_grant', 'accounting_write')):
            db.session.add(MemberAreaGrant(member_id=people[role].id, scope=scope,
                                           granted_by=people['admin'].id))
        year = date.today().year
        fy = FiscalYear(year=year, start_date=date(year, 1, 1), end_date=date(year, 12, 31),
                        membership_fee_rappen=12000)
        expense = Account(code='5000', name='Synthetic Aufwand', kind=AccountKind.EXPENSE)
        income = Account(code='3000', name='Synthetic Beitrag', kind=AccountKind.INCOME)
        db.session.add_all([fy, expense, income])
        db.session.flush()
        booking = Booking(fiscal_year_id=fy.id, booking_date=date(year, 1, 15), description='Synthetic Buchung',
                          amount_rappen=4200, direction=BookingDirection.OUT, account_id=expense.id,
                          created_by=people['treasurer'].id)
        db.session.add(booking)
        db.session.flush()
        receipt = Receipt(drive_file_id='synthetic-file', drive_file_name='synthetic.pdf',
                          drive_folder_id='synthetic-folder', uploader_id=people['member'].id)
        statement = BankStatementImport(fiscal_year_id=fy.id, filename='synthetic.csv',
                                        imported_by=people['treasurer'].id)
        db.session.add_all([receipt, statement])
        db.session.flush()
        tx = BankTransaction(import_id=statement.id, line_key='synthetic-line', booked_date=date(year, 1, 20),
                             amount_rappen=12000, direction=BookingDirection.IN, buchungstext='Synthetic Eingang')
        claim = MemberClaim(member_id=people['member'].id, claim_type=ClaimType.MITGLIEDERBEITRAG,
                            fiscal_year_id=fy.id, expected_rappen=12000)
        db.session.add_all([tx, claim])
        db.session.commit()
        ids = {key: m.id for key, m in people.items()}
        ids.update(fy=fy.id, account=expense.id, booking=booking.id, receipt=receipt.id,
                   statement=statement.id, tx=tx.id, claim=claim.id, year=year)
        return ids


def login_as(client, ids, role):
    if role == 'guest':
        return
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids[role])
        state['_fresh'] = True


def get_urls(ids):
    tabs = {f'tab_{tab}': f"/accounting/?year={ids['fy']}&tab={tab}" for tab in (
        'uebersicht', 'journal', 'belege', 'import', 'posten', 'budget', 'abschluss', 'statistik', 'kontenplan')}
    return {
        'index': '/accounting/',
        **tabs,
        'booking_detail': f"/accounting/booking/{ids['booking']}",
        'booking_new': '/accounting/booking/new',
        'receipt_upload': '/accounting/receipt/upload',
        'receipt_view': f"/accounting/receipt/{ids['receipt']}",
        'accounts': '/accounting/accounts',
        'account_edit': f"/accounting/accounts/{ids['account']}/edit",
        'stats': '/accounting/stats',
        'import_review': f"/accounting/import/{ids['statement']}/review",
        'review_all': '/accounting/import/review',
        'allocations': f"/accounting/import/tx/{ids['tx']}/allocations",
        'reverse': f"/accounting/import/tx/{ids['tx']}/reverse",
        'revisions': f"/accounting/year/{ids['fy']}/revisions",
        'export_csv': f"/accounting/export/{ids['fy']}/csv",
        'export_pdf': f"/accounting/export/{ids['fy']}/pdf",
        'my_receipts': '/member/receipts',
        # neu mit UX-5 (vorher nur POST bzw. nicht vorhanden)
        'account_new': '/accounting/accounts/new',
        'booking_edit_get': f"/accounting/booking/{ids['booking']}/edit",
    }


def post_urls(ids):
    fy, tx = ids['fy'], ids['tx']
    return {
        'booking_edit': f"/accounting/booking/{ids['booking']}/edit",
        'booking_attach_receipt': f"/accounting/booking/{ids['booking']}/receipt",
        'year_comment': f'/accounting/year/{fy}/comment',
        'comment_resolve': '/accounting/comment/999/resolve',
        'account_create': '/accounting/accounts',
        'account_edit': f"/accounting/accounts/{ids['account']}/edit",
        'year_budget': f'/accounting/year/{fy}/budget',
        'year_claims_create': f'/accounting/year/{fy}/claims/create',
        'claim_settle': f"/accounting/claims/{ids['claim']}/settle",
        'claim_confirm': f"/accounting/claims/{ids['claim']}/confirm",
        'bank_import_upload': '/accounting/import',
        'payment_allocate': f'/accounting/import/tx/{tx}/allocate',
        'bank_tx_book': f'/accounting/import/tx/{tx}/book',
        'bank_tx_ignore': f'/accounting/import/tx/{tx}/ignore',
        'payment_reverse': f'/accounting/import/tx/{tx}/reverse',
        'refund_confirm': f'/accounting/import/tx/{tx}/refund/999/confirm',
        'refund_payment': f'/accounting/import/tx/{tx}/refund-payment',
        'claim_refund_payment': f'/accounting/import/tx/{tx}/claim-refund-payment',
        'revision_report': '/accounting/revision/999/report',
        'year_submit': f'/accounting/year/{fy}/submit',
        'year_withdraw': f'/accounting/year/{fy}/withdraw',
        'year_approve': f'/accounting/year/{fy}/approve',
        'year_revoke': f'/accounting/year/{fy}/revoke',
        'year_create': '/accounting/year/create',
        'bank_import_delete': f"/accounting/import/{ids['statement']}/delete",
    }


def outcome(response, ids):
    """Kurzform: Statuscode, bei Weiterleitung mit Ziel ohne Query und Anker."""
    if response.status_code in (301, 302, 303, 307, 308):
        target = response.headers['Location'].split('?')[0].split('#')[0].replace('http://localhost', '')
        for key in ('booking', 'fy', 'tx', 'statement'):
            target = target.replace(f'/{ids[key]}/', '/{%s}/' % key)
            if target.endswith(f'/{ids[key]}'):
                target = target[:-len(str(ids[key]))] + '{%s}' % key
        return f'{response.status_code}>{target}'
    return str(response.status_code)


def get_matrix(app, ids):
    result = {}
    for key, path in get_urls(ids).items():
        result[key] = {}
        for role in ROLES:
            client = app.test_client()
            login_as(client, ids, role)
            result[key][role] = outcome(client.get(path), ids)
    return result


def passes_guard(app, ids, role, path):
    """True, wenn die Rolle an der Rechtepruefung vorbeikommt (weder 403 noch Anmeldung)."""
    client = app.test_client()
    login_as(client, ids, role)
    try:
        response = client.post(path, data={})
    except Exception:  # fachlicher Fehler nach der Rechtepruefung
        db.session.rollback()
        return True
    return outcome(response, ids) not in ('403', LOGIN)


# Stand vor UX-5 (master 3db231f). {fy}, {booking}, {tx}, {statement} = Testobjekte.
_FIN = {'guest': LOGIN, 'member': '403', 'revisor': '200', 'treasurer': '200',
        'read_grant': '200', 'write_grant': '200', 'admin': '200'}
_WRITE = {'guest': LOGIN, 'member': '403', 'revisor': '403', 'treasurer': '200',
          'read_grant': '403', 'write_grant': '200', 'admin': '200'}
_ALL = {'guest': LOGIN, 'member': '200', 'revisor': '200', 'treasurer': '200',
        'read_grant': '200', 'write_grant': '200', 'admin': '200'}
_STATS = '302>/accounting/'
BEFORE_GET = {
    'index': _FIN,
    'tab_uebersicht': _FIN,
    'tab_journal': _FIN,
    'tab_belege': _FIN,
    'tab_import': _WRITE,
    'tab_posten': _FIN,
    'tab_budget': _FIN,
    'tab_abschluss': _FIN,
    'tab_statistik': _FIN,
    'tab_kontenplan': _WRITE,
    'booking_detail': _FIN,
    'booking_new': _WRITE,
    'receipt_upload': _ALL,
    'receipt_view': _ALL,
    'accounts': {**_WRITE, 'treasurer': _STATS, 'write_grant': _STATS, 'admin': _STATS},
    'account_edit': _WRITE,
    'stats': {**_FIN, **{r: _STATS for r in ('revisor', 'treasurer', 'read_grant', 'write_grant', 'admin')}},
    'import_review': _WRITE,
    'review_all': _WRITE,
    'allocations': _FIN,
    'reverse': _WRITE,
    'revisions': _FIN,
    'export_csv': _FIN,
    'export_pdf': _FIN,
    'my_receipts': _ALL,
}

# Formular-Adressen: welche Rollen kommen an der Rechtepruefung vorbei.
_P_WRITE = {'treasurer', 'write_grant', 'admin'}
_P_FIN = {'revisor', 'treasurer', 'read_grant', 'write_grant', 'admin'}
_P_ALL = {'member', 'revisor', 'treasurer', 'read_grant', 'write_grant', 'admin'}
BEFORE_POST = {
    'booking_edit': _P_WRITE,
    'booking_attach_receipt': _P_WRITE,
    'year_comment': {'revisor', 'treasurer', 'write_grant', 'admin'},
    'comment_resolve': {'revisor', 'treasurer', 'write_grant', 'admin'},
    'account_create': _P_WRITE,
    'account_edit': _P_WRITE,
    'year_budget': _P_WRITE,
    'year_claims_create': _P_WRITE,
    'claim_settle': _P_WRITE,
    'claim_confirm': _P_ALL,  # stillgelegt: antwortet allen Angemeldeten mit 410
    'bank_import_upload': _P_WRITE,
    'payment_allocate': _P_WRITE,
    'bank_tx_book': _P_WRITE,
    'bank_tx_ignore': _P_WRITE,
    'payment_reverse': _P_WRITE,
    'refund_confirm': _P_WRITE,
    'refund_payment': _P_WRITE,
    'claim_refund_payment': _P_WRITE,
    'revision_report': {'revisor', 'treasurer', 'admin'},
    'year_submit': {'treasurer', 'admin'},
    'year_withdraw': {'treasurer', 'admin'},
    'year_approve': {'revisor', 'admin'},
    'year_revoke': {'treasurer', 'admin'},
    'year_create': _P_WRITE,
    'bank_import_delete': _P_WRITE,
}

# Stand nach UX-5: dieselben Rollen kommen hinein wie vorher. Geaendert hat sich
# nur, wohin berechtigte Rollen gelangen: Kontenplan ist eine eigene Seite
# (alter Tab leitet dorthin weiter), Konto anlegen und Buchung bearbeiten haben
# eine eigene Formularseite (GET) mit derselben Pruefung wie das Speichern.
_WRITE_ROLES = ('treasurer', 'write_grant', 'admin')
AFTER_GET = {
    **BEFORE_GET,
    'tab_kontenplan': {**_WRITE, **{r: '302>/accounting/accounts' for r in _WRITE_ROLES}},
    'accounts': _WRITE,
    'account_new': _WRITE,
    'booking_edit_get': _WRITE,
}
AFTER_POST = dict(BEFORE_POST)


def test_get_matrix_matches_after(app, data):
    assert get_matrix(app, data) == AFTER_GET


@pytest.mark.parametrize('key', list(BEFORE_POST))
def test_post_guards_match_after(app, data, key):
    path = post_urls(data)[key]
    allowed = {role for role in ROLES if passes_guard(app, data, role, path)}
    assert allowed == AFTER_POST[key], key


def has_access(result):
    return result not in ('403', '404', LOGIN)


def test_same_roles_have_access_as_before():
    for key in BEFORE_GET:
        before = {r for r in ROLES if has_access(BEFORE_GET[key][r])}
        after = {r for r in ROLES if has_access(AFTER_GET[key][r])}
        assert before == after, key
    assert AFTER_POST == BEFORE_POST


def test_new_form_pages_use_the_save_guard():
    """Neue GET-Seiten lassen genau die Rollen hinein, die auch speichern duerfen."""
    for get_key, post_key in (('account_new', 'account_create'), ('booking_edit_get', 'booking_edit')):
        assert {r for r in ROLES if has_access(AFTER_GET[get_key][r])} == AFTER_POST[post_key], get_key
