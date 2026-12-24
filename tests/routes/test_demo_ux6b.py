"""UX-6b: Musterseite zeigt die Abschnitte 34 und 35 (Lieferausnahmen), ohne neue Klasse."""
from datetime import datetime

from backend.extensions import db
from backend.models.member import Member
from tests.conftest import auth_id


def test_design_system_shows_delivery_exception_sections(app):
    with app.app_context():
        m = Member(vorname='Demo', nachname='Synthetic', email='demo@example.test', passwort_hash='unused',
                   password_changed_at=datetime(2026, 1, 1))
        db.session.add(m)
        db.session.commit()
        member_id = m.id
    client = app.test_client()
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    page = client.get('/demo/design-system')
    assert page.status_code == 200
    text = page.get_data(as_text=True)
    assert 'id="merch-ausnahmen"' in text and 'id="merch-ausnahmen-mitglied"' in text
    assert 'Storno bestätigen' in text and 'Ersatz annehmen' in text and 'Für alle 3 stornieren' in text
