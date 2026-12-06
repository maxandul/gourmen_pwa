"""Visible primary event actions preserve roles and stay outside optional disclosures."""
from html.parser import HTMLParser
from backend.extensions import db
from backend.models.member import Member, Role
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login


class Actions(HTMLParser):
    def __init__(self):
        super().__init__();self.depth=0;self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='details':self.depth+=1
        if tag=='a':self.links.append((dict(attrs).get('href',''),self.depth))
    def handle_endtag(self,tag):
        if tag=='details':self.depth-=1


def test_event_creation_actions_are_visible_but_still_role_scoped(app,client,seed):
    login(client,seed[0])
    response=client.get('/events/');assert response.status_code==200
    parser=Actions();parser.feed(response.text)
    targets=[(href,depth) for href,depth in parser.links if '/admin/events/new' in href or '/admin/events/create' in href or '/year-planning' in href]
    assert len(targets)==2 and all(depth==0 for _,depth in targets)
    assert 'id="events-index-filter-disclosure"' in response.text
    with app.app_context():db.session.get(Member,seed[0]).role=Role.MEMBER;db.session.commit()
    response=client.get('/events/');assert response.status_code==200
    assert not any(href in response.text for href,_ in targets)
