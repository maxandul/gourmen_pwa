"""Native chart dialogs are rendered by real active routes with named close controls."""
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs

import pytest

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.participation import Participation
from tests.routes.test_booking_values import setup


class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.nodes=[]
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


@pytest.mark.parametrize('family', ['events', 'ggl', 'accounting'])
def test_active_chart_pages_render_native_named_dialog(app, client, setup, family):
    with app.app_context():
        event = Event(organisator_id=setup[0], datum=datetime(2026, 1, 1),
                      season=2026, event_typ=EventType.MONATSESSEN, published=True,
                      restaurant='Synthetic chart', rechnungsbetrag_rappen=10000)
        db.session.add(event)
        db.session.flush()
        db.session.add(Participation(member_id=setup[0], event_id=event.id, teilnahme=True,
                                    guess_bill_amount_rappen=10000, diff_amount_rappen=0, rank=1, points=1))
        db.session.commit()
    urls={'events':'/events/?tab=stats', 'ggl':'/ggl/?tab=rennen&season=2026',
          'accounting':f'/accounting/?year={setup[1]}&tab=statistik'}
    response=client.get(urls[family])
    assert response.status_code == 200
    nodes=Markup(response.text).nodes
    prefix='events-stats' if family=='events' else family
    tag, attrs=next((tag,a) for tag,a in nodes if a.get('id')==f'{prefix}-chart-fullscreen-modal')
    assert tag=='dialog' and 'hidden' in attrs
    assert attrs['aria-labelledby']==f'{prefix}-chart-fullscreen-title'
    assert any(a.get('id')==attrs['aria-labelledby'] for _,a in nodes)
    close=next(a for t,a in nodes if t=='button' and a.get('class')=='modal__close')
    assert close['type']=='button' and 'autofocus' in close
    assert close['aria-label']=='Vollbild schliessen'


def test_old_accounting_stats_still_redirects_to_current_active_page(client, setup):
    response=client.get(f'/accounting/stats?year={setup[1]}')
    assert response.status_code==302
    query=parse_qs(urlsplit(response.location).query)
    assert urlsplit(response.location).path=='/accounting/'
    assert query['tab']==['statistik']
