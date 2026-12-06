"""A-122: consumer receives pagination styles; native links retain archive context."""
from datetime import datetime,timedelta
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import pytest
from backend.extensions import db
from backend.models.event import Event,EventType
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login
from tests.routes.test_field_errors import Nodes

def loaded_css(html):
    paths=[Path(urlsplit(a['href']).path.lstrip('/')) for tag,a in Nodes(html).nodes
        if tag=='link' and a.get('rel')=='stylesheet']
    return '\n'.join(path.read_text() for path in paths if path.is_file())

@pytest.mark.parametrize('page,targets',[(1,[2]),(2,[1,3]),(3,[2])])
def test_archive_styles_and_navigation_keep_search_year_organizer(app,client,seed,page,targets):
    with app.app_context():
        for day in range(25):
            db.session.add(Event(organisator_id=seed[0],datum=datetime(2025,1,1)+timedelta(days=day),
                season=2025,event_typ=EventType.MONATSESSEN,published=True,restaurant=f'Archive needle {day}'))
        db.session.commit()
    login(client,seed[0])
    response=client.get(f'/events/?tab=archiv&page={page}&year=2025&organisator_id={seed[0]}&q=needle')
    assert response.status_code==200
    nodes=Nodes(response.text).nodes
    links=[a for tag,a in nodes if tag=='a' and 'Seite der Archiv-Tabelle' in a.get('aria-label','')]
    assert [int(parse_qs(urlsplit(a['href']).query)['page'][0]) for a in links]==targets
    for link in links:
        target=urlsplit(link['href']);query=parse_qs(target.query)
        assert target.path=='/events/' and target.fragment=='gourmen-tabs'
        assert query['tab']==['archiv'] and query['q']==['needle']
        assert query['year']==['2025'] and query['organisator_id']==[str(seed[0])]
    css=loaded_css(response.text)
    assert '.landing-pagination {' in css and '.landing-pagination__status {' in css


def test_public_consumer_keeps_the_shared_pagination_rules(app,client):
    response=client.get('/ueber-uns');assert response.status_code==200
    css=loaded_css(response.text)
    assert '.landing-pagination {' in css and '.landing-pagination__status {' in css
