"""UX-4: Rechte der Verein- und Kontoseiten bleiben unveraendert.

Die Tabelle BEFORE haelt den Stand vor UX-4 fest (master 5587ac1, mit diesem Test
aufgenommen). AFTER beschreibt den Stand nach UX-4. Verschobene oder entfernte
Adressen leiten weiter; der Test belegt, dass dieselben Rollen wie vorher Zugang
haben und alle anderen nicht (Auftrag UX-4, Punkt 5).
"""
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.member import Funktion, Member, Role
from tests.conftest import auth_id

ROLES = ('guest', 'member', 'travel', 'admin')


@pytest.fixture
def people(app):
    with app.app_context():
        def make(name, **kw):
            m = Member(vorname=name, nachname='Synthetic', email=f'{name.lower()}@example.test',
                       passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
            db.session.add(m)
            return m
        rows = {
            'member': make('Reader'),
            'travel': make('Travel', funktion=Funktion.REISEKOMMISSAR, vorstandsmitglied=True),
            'admin': make('Admin', role=Role.ADMIN),
            'target': make('Target', rufname='Ziel', spirit_animal='Otter'),
            'second_admin': make('Second', role=Role.ADMIN),
        }
        db.session.commit()
        return {key: m.id for key, m in rows.items()}


def login_as(client, people, role):
    if role == 'guest':
        return
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, people[role])
        state['_fresh'] = True


def urls(people):
    t = people['target']
    return {
        'admin_hub': '/admin/',
        'members': '/admin/members',
        'member_detail': f'/admin/members/{t}',
        'member_new': '/admin/members/new',
        'member_edit': f'/admin/members/{t}/edit',
        'member_sensitive': f'/admin/members/{t}/sensitive',
        'member_travel': f'/admin/members/{t}/travel-documents',
        'member_security': f'/admin/members/{t}/security-overview',
        'member_grants': f'/admin/members/{t}/area-permissions',
        'own_grants': 'OWN_GRANTS',
        'member_onboarding': f'/admin/members/{t}/onboarding',
        'member_recovery': f'/admin/members/{t}/recovery-links',
        'member_reset_pw': f'/admin/members/{t}/reset-password',
        'member_reset_2fa': f'/admin/members/{t}/reset-2fa',
        'verein': '/member/',
        'profile': '/member/profile',
        'profile_sensitive': '/member/profile?tab=sensitive',
        'security': '/member/security',
        'technical': '/member/technical',
    }


def outcome(response, people):
    """Kurzform: Statuscode, bei Weiterleitung mit Ziel (ohne Query, Zielmitglied als {t})."""
    if response.status_code in (301, 302, 303, 307, 308):
        target = response.headers['Location'].split('?')[0].replace('http://localhost', '')
        target = target.replace(f"/{people['target']}/", '/{t}/')
        if target.endswith(f"/{people['target']}"):
            target = target[:-len(str(people['target']))] + '{t}'
        return f'{response.status_code}>{target}'
    return str(response.status_code)


def matrix(app, people, monkeypatch, step_up):
    from backend.services.security import SecurityService
    if step_up:
        monkeypatch.setattr(SecurityService, 'check_step_up_access', staticmethod(lambda *a, **k: True))
    result = {}
    for role in ROLES:
        for key, path in urls(people).items():
            if path == 'OWN_GRANTS':
                path = f"/admin/members/{people.get(role, people['member'])}/area-permissions"
            client = app.test_client()
            login_as(client, people, role)
            result[(key, role)] = outcome(client.get(path), people)
    return result


# Stand vor UX-4 (master 5587ac1), ohne Passwort-Bestaetigung. {t} = Zielmitglied,
# own_grants = eigene Zugriffe der angemeldeten Person.
LOGIN = '302>/auth/login'
STEP = '302>/auth/step-up'
BEFORE = {
    'admin_hub': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'members': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'member_detail': {'guest': '404', 'member': '404', 'travel': '404', 'admin': '404'},
    'member_new': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_edit': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_sensitive': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': STEP},
    'member_travel': {'guest': LOGIN, 'member': '403', 'travel': STEP, 'admin': STEP},
    'member_security': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_grants': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'own_grants': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'member_onboarding': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_recovery': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_reset_pw': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'member_reset_2fa': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '200'},
    'verein': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'profile': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'profile_sensitive': {'guest': LOGIN, 'member': STEP, 'travel': STEP, 'admin': STEP},
    'security': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'technical': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
}

# Stand nach UX-4: nur diese Zeilen aendern sich.
#  - /admin/ entfaellt und leitet zum Verein-Hub (Rechte-Decorator bleibt).
#  - /admin/members/<id> ist neu: dieselben Rollen wie die Mitgliederliste.
#  - Die Sicherheitsuebersicht ist im Mitglied-Detail aufgegangen und leitet dorthin.
AFTER = dict(BEFORE)
AFTER.update({
    'admin_hub': {'guest': LOGIN, 'member': '302>/member/', 'travel': '302>/member/', 'admin': '302>/member/'},
    'member_detail': {'guest': LOGIN, 'member': '200', 'travel': '200', 'admin': '200'},
    'member_security': {'guest': LOGIN, 'member': '403', 'travel': '403', 'admin': '302>/admin/members/{t}'},
})


def has_access(result):
    return not (result in ('403', '404') or result == LOGIN)


def access_roles(table, key):
    return {role for role in ROLES if has_access(table[key][role])}


def test_matrix_matches_after(app, people, monkeypatch):
    result = matrix(app, people, monkeypatch, step_up=False)
    actual = {key: {role: result[(key, role)] for role in ROLES} for key in urls(people)}
    assert actual == AFTER


def test_step_up_opens_the_same_pages(app, people, monkeypatch):
    """Mit bestaetigtem Passwort fuehren alle Step-up-Weiterleitungen auf die Seite selbst."""
    result = matrix(app, people, monkeypatch, step_up=True)
    for key in urls(people):
        for role in ROLES:
            expected = AFTER[key][role]
            if expected == STEP:
                assert result[(key, role)] == '200', (key, role)
            else:
                assert result[(key, role)] == expected, (key, role)


def test_same_roles_have_access_as_before():
    """Auftrag UX-4: verschobene oder entfernte Adressen - dieselben Rollen, alle anderen nicht."""
    for key in BEFORE:
        if key == 'member_detail':
            continue
        assert access_roles(AFTER, key) == access_roles(BEFORE, key), key
    # Die neue Detailseite oeffnet nur, wer die Mitgliederliste oeffnen darf.
    assert access_roles(AFTER, 'member_detail') == access_roles(BEFORE, 'members')


@pytest.mark.parametrize('role, expected', [('member', 403), ('travel', 403), ('admin', 302)])
def test_drive_retry_stays_admin_only(app, people, monkeypatch, role, expected):
    from backend.services.drive_access import DriveAccessService
    calls = []
    monkeypatch.setattr(DriveAccessService, 'process_member',
                        staticmethod(lambda *a, **k: calls.append(a) or True))
    client = app.test_client()
    login_as(client, people, role)
    response = client.post(f"/admin/drive-access/{people['target']}/retry")
    assert response.status_code == expected
    if expected == 302:
        assert outcome(response, people) == '302>/admin/members/{t}'
        assert calls
    else:
        assert not calls


@pytest.mark.parametrize('role, expected', [('member', 403), ('travel', 403), ('admin', 302)])
def test_docs_resync_stays_admin_only(app, people, monkeypatch, role, expected):
    from backend.routes import docs as docs_routes
    from backend.services.drive_storage import DriveStorageService
    calls = []

    class Report:
        total_changes = 0

    monkeypatch.setattr(docs_routes, '_validate_csrf_or_403', lambda: None)
    monkeypatch.setattr(DriveStorageService, 'admin_full_resync',
                        staticmethod(lambda **k: calls.append(k) or Report()))
    client = app.test_client()
    login_as(client, people, role)
    response = client.post('/docs/admin/resync')
    assert response.status_code == expected
    if expected == 302:
        assert outcome(response, people) == '302>/docs/'
        assert calls
    else:
        assert not calls


@pytest.mark.parametrize('role, expected', [('member', 403), ('travel', 403)])
def test_mail_test_stays_admin_only(app, people, role, expected):
    client = app.test_client()
    login_as(client, people, role)
    assert client.get('/admin/mail/test').status_code == expected


# --- Inhalt der neuen Seite «Mitglied»: wer sieht welche Abschnitte ---

ADMIN_ONLY = ('Zugang und Sicherheit', 'Weitere Aktionen', 'Sensible Daten', 'Wiederherstellungslinks',
              '/reset-password', '/reset-2fa', '/onboarding', '/area-permissions')


def detail_html(app, people, role):
    client = app.test_client()
    login_as(client, people, role)
    response = client.get(f"/admin/members/{people['target']}")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_member_sees_details_without_access_sections(app, people):
    html = detail_html(app, people, 'member')
    assert 'Otter Ziel' in html and 'Kontakt' in html and 'Grössen und Vorlieben' in html
    for text in ADMIN_ONLY + ('Reisedokumente', '/edit'):
        assert text not in html, text


def test_travel_role_sees_travel_documents_row_only(app, people):
    html = detail_html(app, people, 'travel')
    assert '/travel-documents' in html
    for text in ADMIN_ONLY + ('/edit',):
        assert text not in html, text


def test_admin_sees_everything_without_decrypting(app, people, monkeypatch):
    from backend.services.security import SecurityService
    calls = []
    monkeypatch.setattr(SecurityService, 'read_member_sensitive',
                        staticmethod(lambda *a, **k: calls.append(a) or {}))
    html = detail_html(app, people, 'admin')
    for text in ADMIN_ONLY + ('/travel-documents', '/edit', 'leer'):
        assert text in html, text
    assert not calls  # «hinterlegt/leer» ohne Entschluesseln


def test_admin_detail_is_not_cached(app, people):
    client = app.test_client()
    login_as(client, people, 'admin')
    response = client.get(f"/admin/members/{people['target']}")
    assert 'no-store' in response.headers.get('Cache-Control', '')


def test_own_permissions_page_marks_no_area_for_members(app, people):
    client = app.test_client()
    login_as(client, people, 'member')
    html = client.get(f"/admin/members/{people['member']}/area-permissions").get_data(as_text=True)
    assert 'Zurück zu Sicherheit' in html
    assert 'sidebar__item--active' not in html


def test_verein_hub_groups_and_no_placeholders(app, people):
    client = app.test_client()
    login_as(client, people, 'member')
    html = client.get('/member/').get_data(as_text=True)
    assert 'Für mich' in html and 'Verwaltung' in html
    for text in ('Übersicht', 'GV-Protokoll', 'Coming soon', 'Bald verfuegbar', '/admin/"'):
        assert text not in html, text
