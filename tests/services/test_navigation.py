"""Bereichszuordnung der Hauptnavigation (UX-Konzept Regel 5, A-002)."""
import pytest

from backend.services.navigation import nav_area_for


@pytest.mark.parametrize('endpoint, area', [
    ('dashboard.index', 'dashboard'),
    ('member.private_reminders', 'dashboard'),
    ('events.index', 'events'),
    ('events.detail', 'events'),
    ('billbro.correction', 'events'),
    ('admin.create_event', 'events'),
    ('ggl.index', 'ggl'),
    ('member.index', 'verein'),
    ('member.receipts', 'verein'),
    ('member.merch', 'verein'),
    ('admin.members', 'verein'),
    ('accounting.index', 'verein'),
    ('accounting.booking_detail', 'verein'),
    ('docs.index', 'verein'),
    ('docs.folder', 'verein'),
    # Kontoseiten: kein markierter Bereich
    ('member.profile', None),
    ('member.security', None),
    ('member.technical', None),
    ('auth.change_password', None),
    ('auth.enroll_2fa', None),
    # Ausserhalb des Modells
    ('auth.login', None),
    ('public.landing', None),
    ('static', None),
    (None, None),
])
def test_nav_area_for(endpoint, area):
    assert nav_area_for(endpoint) == area


@pytest.mark.parametrize('path', ['/member/profile', '/member/security', '/member/technical'])
def test_account_pages_have_no_marked_area_and_no_back_link(logged_in_client, path):
    html = logged_in_client.get(path).get_data(as_text=True)
    assert 'sidebar__item--active' not in html
    assert 'nav-item--active' not in html
    assert 'Zurück zum Dashboard' not in html


def test_member_hub_marks_verein_in_both_navigations(logged_in_client):
    html = logged_in_client.get('/member/').get_data(as_text=True)
    assert html.count('aria-current="true"') == 2
    assert 'sidebar__item--active' in html and 'nav-item--active' in html


def test_security_subpage_links_back_to_security(logged_in_client):
    html = logged_in_client.get('/auth/change-password').get_data(as_text=True)
    assert 'Zurück zu Sicherheit' in html
    # Abbrechen fuehrt ebenfalls zu Sicherheit (das Kontomenue verlinkt weiter Profil)
    assert 'href="/member/security" class="btn btn--outline">Abbrechen' in html
