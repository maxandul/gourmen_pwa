"""«Jetzt zu tun» fuer die Organisation und «Weitere Aktionen» (Entscheid 16.12.2026).

Wer organisiert, wird nicht nach Zu- oder Absage gefragt: bis zum Event Details
erfassen oder die Organisation tauschen, am Event BillBro starten (Restaurant
zuerst), nach dem Abschluss bewerten. Mitglieder und Admins ohne Organisation
sehen weiter «Zusagen / Absagen».
"""
from datetime import datetime, timedelta

from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.event import Event
from backend.models.member import Member, Role
from backend.models.participation import Participation
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_billbro_shares import round_data  # noqa: F401 (Fixture)


def login(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True


def change(app, ids, **values):
    with app.app_context():
        event = db.session.get(Event, ids[1])
        for key, value in values.items():
            setattr(event, key, value)
        db.session.commit()


def detail(client, ids):
    return client.get(f'/events/{ids[1]}').text


def confirm(client, ids):
    return client.post(f'/events/{ids[1]}/rsvp', data={'teilnahme': 'true', 'next': f'/events/{ids[1]}'})


def test_organizer_is_not_asked_to_accept_or_decline(app, client, seed):
    login(client, seed[0])
    page = detail(client, seed)
    assert 'Du organisierst dieses Event. Bestätige, dass du dabei bist.' in page
    assert '<span>Ich bin dabei</span>' in page and '<span>Organisation tauschen</span>' in page
    assert 'Kommst du am' not in page and '<span>Absagen</span>' not in page
    assert f'/events/{seed[1]}/edit#organisation' in page

    assert confirm(client, seed).status_code == 302
    page = detail(client, seed)
    assert 'Du organisierst dieses Event im Synthetic. Am Eventtag startest du hier BillBro.' in page
    assert '<span>Details ändern</span>' in page and '<span>Organisation tauschen</span>' in page
    assert 'Doch absagen' not in page and 'Du bist dabei.' not in page


def test_organizer_is_asked_for_details_until_the_restaurant_is_set(app, client, seed):
    login(client, seed[0])
    confirm(client, seed)
    change(app, seed, restaurant=None)
    page = detail(client, seed)
    assert 'Du organisierst dieses Event. Erfasse die Details, zum Beispiel das Restaurant.' in page
    assert '<span>Details erfassen</span>' in page and '<span>Organisation tauschen</span>' in page


def test_organizer_starts_billbro_at_the_event_once_the_restaurant_is_set(app, client, seed):
    login(client, seed[0])
    confirm(client, seed)
    change(app, seed, datum=datetime.utcnow(), restaurant=None)
    page = detail(client, seed)
    assert 'Erfasse zuerst das Restaurant. Danach kannst du BillBro starten.' in page
    assert '<span>Details erfassen</span>' in page and 'BillBro starten</span>' not in page

    change(app, seed, restaurant='Synthetic')
    page = detail(client, seed)
    assert 'Das Restaurant ist erfasst. Jetzt kannst du BillBro starten.' in page
    assert '<span>BillBro starten</span>' in page
    assert f'/events/{seed[1]}?tab=billbro#billbro-schritt' in page

    # Auch am Tag danach, solange BillBro nicht begonnen ist.
    change(app, seed, datum=datetime.now() - timedelta(days=1))
    assert '<span>BillBro starten</span>' in detail(client, seed)


def test_running_billbro_names_the_step_even_without_restaurant(app, client, round_data):
    change(app, round_data, datum=datetime.now() - timedelta(days=1), restaurant=None)
    page = detail(client, round_data)
    assert 'Schritt 1 von 5: Deine Angaben.' in page and '<span>Zum Tab BillBro</span>' in page
    assert 'Erfasse zuerst das Restaurant' not in page


def test_members_and_admins_without_the_event_still_answer(app, client, seed):
    with app.app_context():
        member = Member(vorname='Synthetic', nachname='Guest', passwort_hash='unused',
                        password_changed_at=datetime(2026, 1, 1), email='guest-todo@example.com')
        admin = Member(vorname='Synthetic', nachname='Admin', passwort_hash='unused', role=Role.ADMIN,
                       password_changed_at=datetime(2026, 1, 1), email='admin-todo@example.com')
        db.session.add_all([member, admin])
        db.session.commit()
        member_id, admin_id = member.id, admin.id
    for other in (member_id, admin_id):
        login(client, other)
        page = detail(client, seed)
        assert 'Kommst du am' in page and '<span>Absagen</span>' in page
        assert 'Du organisierst dieses Event' not in page


def test_edit_form_explains_how_to_hand_over_the_event(app, client, seed):
    login(client, seed[0])
    page = client.get(f'/events/{seed[1]}/edit').text
    assert 'id="organisation"' in page
    assert 'Kannst du nicht kommen? Wähle hier, wer das Event an deiner Stelle organisiert.' in page
    assert 'Kannst du nicht kommen?' not in client.get('/events/new').text


def test_more_actions_are_named_plainly(app, client, round_data):
    change(app, round_data, datum=datetime.now() - timedelta(days=1))  # vergangen: kein «Event löschen»
    url = f'/billbro/{round_data[1]}/accept_suggested_total'
    assert client.post(url, data={'gesamtbetrag_manual': '100.00'}).status_code == 302
    page = detail(client, round_data)
    assert 'Abrechnung korrigieren' in page and 'Weitere Aktionen (1)' in page
    assert 'Beträge, Zahlweg, Anwesenheit oder Ess-Typen ändern.</p>' in page
    assert 'Du siehst vor dem Speichern' not in page
    # Ohne Zahlungen und ohne Entwurf gibt es bei den Entwuerfen nichts zu sehen.
    assert 'Vereinskorrektur ansehen' not in page and 'Korrektur-Entwürfe' not in page

    with app.app_context():
        MemberClaim.query.filter_by(event_id=round_data[1]).first().paid_rappen = 100
        db.session.commit()
    page = detail(client, round_data)
    assert 'Weitere Aktionen (2)' in page and 'Korrektur-Entwürfe ansehen' in page
    assert 'Vorbereitete Korrekturen, die die Finanzen noch bestätigen müssen.' in page
    assert 'Vereinskorrektur ansehen' not in page
