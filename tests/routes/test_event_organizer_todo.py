"""«Jetzt zu tun» fuer die Organisation und «Weitere Aktionen» (Entscheid 16.12.2026).

Wer organisiert, wird nicht nach Zu- oder Absage gefragt: bis zum Event Details
erfassen oder die Organisation tauschen, am Event BillBro starten (Restaurant
zuerst), nach dem Abschluss bewerten. Mitglieder und Admins ohne Organisation
sehen weiter «Zusagen / Absagen».

Wer organisiert, ist dabei: die App setzt die Zusage selbst (Event erfassen,
Jahresplanung, Wechsel der Organisation) und lehnt Absage und «Abwesend» ab.
"""
import re
from datetime import datetime, timedelta

from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.event import Event, EventType
from backend.models.member import Member, Role
from backend.models.participation import Participation
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_billbro_correction import final_round  # noqa: F401 (Fixture)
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
    assert 'Nach dem Essen kannst du hier BillBro starten.' in page
    assert 'Das Restaurant ist erfasst' not in page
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
    assert 'Abrechnung korrigieren' in page and 'Weitere Aktionen <span class="disclosure__count">1</span>' in page
    assert 'Beträge, Zahlweg, Anwesenheit oder Ess-Typen ändern.</p>' in page
    assert 'Du siehst vor dem Speichern' not in page
    # Ohne Zahlungen und ohne Entwurf gibt es bei den Entwuerfen nichts zu sehen.
    assert 'Vereinskorrektur ansehen' not in page and 'Korrektur-Entwürfe' not in page

    with app.app_context():
        MemberClaim.query.filter_by(event_id=round_data[1]).first().paid_rappen = 100
        db.session.commit()
    page = detail(client, round_data)
    assert 'Weitere Aktionen <span class="disclosure__count">2</span>' in page and 'Korrektur-Entwürfe ansehen' in page
    assert 'Vorbereitete Korrekturen, die die Finanzen noch bestätigen müssen.' in page
    assert 'Vereinskorrektur ansehen' not in page


# ---------- Wer organisiert, ist dabei: Zusage automatisch, Absage gesperrt ----------

def card(page):
    """Die Karte «Jetzt zu tun» der Eventseite."""
    found = re.search(r'<section class="next-step.*?</section>', page, re.S)
    return found.group(0) if found else ''


def new_member(app, name, role=Role.MEMBER):
    with app.app_context():
        member = Member(vorname='Synthetic', nachname=name, passwort_hash='unused', role=role,
                        password_changed_at=datetime(2026, 1, 1), email=f'{name.lower()}-orga@example.com')
        db.session.add(member)
        db.session.commit()
        return member.id


def answer(app, ids, member_id=None):
    with app.app_context():
        part = Participation.query.filter_by(event_id=ids[1], member_id=member_id or ids[0]).first()
        return None if part is None else (part.teilnahme, part.responded_at is not None)


def edit_data(app, ids, organizer_id):
    with app.app_context():
        event = db.session.get(Event, ids[1])
        return {'datum': event.datum.date().isoformat(), 'event_typ': event.event_typ.value, 'audience': 'all',
                'organisator_id': str(organizer_id), 'allow_ratings': 'y', 'restaurant': 'Synthetic'}


def test_organizer_cannot_decline(app, client, seed):
    login(client, seed[0])
    confirm(client, seed)
    for data in ({'teilnahme': 'false'}, {}):  # Knopf «Absagen» und altes Umschalten
        response = client.post(f'/events/{seed[1]}/rsvp', data=data)
        assert response.status_code == 302 and response.location.endswith(f'/events/{seed[1]}')
        assert answer(app, seed) == (True, True)
    assert 'Wer organisiert, ist dabei. Kannst du nicht kommen, gib zuerst die Organisation ab' in detail(client, seed)
    response = client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'false'},
                           headers={'X-Requested-With': 'XMLHttpRequest'})
    assert response.status_code == 409 and response.get_json()['success'] is False
    assert answer(app, seed) == (True, True)

    # Andere Mitglieder sagen weiter ab.
    guest = new_member(app, 'Guest')
    login(client, guest)
    assert client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'false'}).status_code == 302
    assert answer(app, seed, guest) == (False, True)


def test_changing_the_organizer_signs_the_new_one_up(app, client, seed):
    login(client, seed[0])
    confirm(client, seed)
    successor = new_member(app, 'Successor')
    response = client.post(f'/events/{seed[1]}/edit', data=edit_data(app, seed, successor))
    assert response.status_code == 302
    assert answer(app, seed, successor) == (True, True)
    assert answer(app, seed) == (True, True)  # die bisherige Antwort bleibt
    page = detail(client, seed)
    assert 'Synthetic ist jetzt angemeldet.' in page and 'bleibt, wie sie war.' in page

    # Wer abgegeben hat, kann danach absagen; die neue Organisation nicht.
    assert client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'false'}).status_code == 302
    assert answer(app, seed) == (False, True)
    login(client, successor)
    client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'false'})
    assert answer(app, seed, successor) == (True, True)
    assert 'Du organisierst dieses Event im Synthetic.' in detail(client, seed)


def test_changing_the_organizer_overrides_an_earlier_decline(app, client, seed):
    login(client, seed[0])
    successor = new_member(app, 'Successor')
    with app.app_context():
        db.session.add(Participation(event_id=seed[1], member_id=successor, teilnahme=False,
                                     responded_at=datetime(2026, 1, 2)))
        db.session.commit()
    assert client.post(f'/events/{seed[1]}/edit', data=edit_data(app, seed, successor)).status_code == 302
    assert answer(app, seed, successor) == (True, True)


def test_changing_the_organizer_after_closing_keeps_attendance(app, client, round_data):
    """Nach «Runde schliessen» haengen Anteile an der Anwesenheit: keine automatische Zusage."""
    successor = new_member(app, 'Successor')
    change(app, round_data, billbro_closed=True)
    assert client.post(f'/events/{round_data[1]}/edit', data=edit_data(app, round_data, successor)).status_code == 302
    assert answer(app, round_data, successor) is None
    with app.app_context():
        assert db.session.get(Event, round_data[1]).organisator_id == successor


def test_new_event_and_year_planning_sign_the_organizer_up(app, client, seed):
    login(client, seed[0])
    other = new_member(app, 'Other')
    day = (datetime.now() + timedelta(days=40)).date().isoformat()
    response = client.post('/events/new', data={'datum': day, 'event_typ': EventType.MONATSESSEN.value,
                                                'audience': 'all', 'organisator_id': str(other), 'allow_ratings': 'y'})
    assert response.status_code == 302
    with app.app_context():
        event = Event.query.order_by(Event.id.desc()).first()
        part = Participation.query.filter_by(event_id=event.id).one()
        assert (part.member_id, part.teilnahme, part.responded_at is not None) == (other, True, True)

    year = datetime.utcnow().year + 2
    assert client.post('/events/year-planning', data={'year': str(year)}).status_code == 302
    with app.app_context():
        planned = Event.query.filter_by(season=year).all()
        assert len(planned) == 12
        for event in planned:
            part = Participation.query.filter_by(event_id=event.id).one()
            assert (part.member_id, part.teilnahme, part.responded_at is not None) == (event.organisator_id, True, True)


def test_organizer_cannot_be_marked_absent_in_billbro(app, client, round_data):
    change(app, round_data, rechnungsbetrag_rappen=None, trinkgeld_rappen=None)
    with app.app_context():
        for part in Participation.query:
            part.guess_bill_amount_rappen = 9000
        db.session.commit()
        guest = Participation.query.filter(Participation.member_id != round_data[0]).first().member_id
    page = client.get(f'/events/{round_data[1]}?tab=billbro&schritt=1').text
    assert 'Schritt 1 von 5' in page and 'Ich war nicht dabei' not in page
    page = client.get(f'/events/{round_data[1]}?tab=billbro&schritt=2').text
    assert f'/mark_absent/{guest}' in page and f'/mark_absent/{round_data[0]}' not in page
    assert '· organisiert' in page

    response = client.post(f'/billbro/{round_data[1]}/mark_absent/{round_data[0]}', data={'return_to': 'abrechnen'})
    assert response.status_code == 302
    with app.app_context():
        assert Participation.query.filter_by(member_id=round_data[0]).one().billbro_attending
    assert 'Wer organisiert, ist dabei.' in client.get(response.location).text

    # Admins, die das Event nicht organisieren, sehen die Schritte gar nicht
    # (Entscheid 17.12.2026, tests/routes/test_billbro_settle_permission.py).
    admin = new_member(app, 'Admin', Role.ADMIN)
    with app.app_context():
        db.session.add(Participation(event_id=round_data[1], member_id=admin, teilnahme=True,
                                     responded_at=datetime(2026, 1, 2)))
        db.session.commit()
    login(client, admin)
    page = client.get(f'/events/{round_data[1]}?tab=billbro&schritt=1').text
    assert 'Ich war nicht dabei' not in page and 'id="billbro-schritt"' not in page


def test_organizer_has_no_absent_choice_without_ggl(app, client, round_data):
    change(app, round_data, event_typ=EventType.AUSFLUG, rechnungsbetrag_rappen=None, trinkgeld_rappen=None,
           bill_paid_by=None)
    page = client.get(f'/events/{round_data[1]}?tab=billbro&schritt=2').text
    assert page.count('<option value="absent">Abwesend</option>') == 2  # die zwei anderen Anwesenden
    response = client.post(f'/billbro/{round_data[1]}/esstypen',
                           data={'return_to': 'abrechnen', 'then': 'save', f'esstyp_{round_data[0]}': 'absent'})
    assert response.status_code == 302
    with app.app_context():
        assert Participation.query.filter_by(member_id=round_data[0]).one().billbro_attending


def test_event_list_does_not_ask_the_organizer_today(app, client, seed):
    login(client, seed[0])
    change(app, seed, datum=datetime.utcnow())
    page = client.get('/events/').text
    assert 'Du organisierst dieses Event.' in page
    assert '<span>Absagen</span>' not in page and 'Du hast noch nicht geantwortet.' not in page

    guest = new_member(app, 'Guest')
    login(client, guest)
    page = client.get('/events/').text
    assert '<span>Absagen</span>' in page and 'Du hast noch nicht geantwortet.' in page


def test_rating_comes_before_paying(app, client, final_round):
    change(app, final_round, datum=datetime.now() - timedelta(days=2), allow_ratings=True)
    task = card(detail(client, final_round))
    assert 'Wie war es im' in task and 'Dein Anteil von' in task
    assert task.index('<span>Bewerten</span>') < task.index('<span>Zahlungsstand ansehen</span>')

    rating = {'food_rating': '4', 'drinks_rating': '4', 'service_rating': '4', 'comment': 'Synthetic'}
    assert client.post(f'/ratings/event/{final_round[1]}/rate', data=rating).status_code == 302
    task = card(detail(client, final_round))
    assert 'Wie war es im' not in task and '<span>Bewerten</span>' not in task
    assert 'Dein Anteil von' in task and '<span>Zahlungsstand ansehen</span>' in task
