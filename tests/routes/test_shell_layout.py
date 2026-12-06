"""Real synthetic responses for shared-shell contract and offline Chromium probes."""
from datetime import datetime
from html.parser import HTMLParser

import pytest
from backend.extensions import db
from backend.models.event import Event, EventType
from tests.routes.test_booking_values import setup


class Shell(HTMLParser):
    def __init__(self, text):
        super().__init__();self.body={};self.sidebars=[];self.nodes=[];self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs);self.nodes.append((tag,attrs))
        if tag=='body':self.body=attrs
        if 'sidebar' in attrs.get('class','').split():self.sidebars.append(attrs)


@pytest.mark.parametrize('scenario,authenticated,public',[
    ('event',True,False),('accounting',True,False),('profile',True,False),
    ('login',False,False),('missing',False,False),
    ('public_anonymous',False,True),('public_member',True,True)])
def test_shell_navigation_matches_body_context_and_export_synthetic_response(app,client,setup,tmp_path,scenario,authenticated,public):
    with app.app_context():
        event=Event(organisator_id=setup[0],datum=datetime(2026,1,1),season=2026,
                    event_typ=EventType.MONATSESSEN,published=True,restaurant='Synthetic shell')
        next_event=Event(organisator_id=setup[0],datum=datetime(2026,2,1),season=2026,
                    event_typ=EventType.MONATSESSEN,published=True,restaurant='Synthetic next')
        db.session.add_all([event,next_event]);db.session.commit();eid=event.id
    if not authenticated:
        with client.session_transaction() as session:session.clear()
    path={'event':f'/events/{eid}','accounting':'/accounting/','profile':'/member/profile',
          'login':'/auth/login','missing':'/synthetic-missing-path',
          'public_anonymous':'/','public_member':'/ueber-uns'}[scenario]
    response=client.get(path)
    assert response.status_code==(404 if scenario=='missing' else 200)
    shell=Shell(response.text)
    assert (shell.body.get('data-authenticated')=='true')==authenticated
    assert (shell.body.get('data-layout')=='public')==public
    assert bool(shell.sidebars)==(authenticated and not public)
    # Temporary outputs contain only this synthetic in-memory fixture, never production data.
    (tmp_path/f'{scenario}.html').write_text(response.text,encoding='utf-8')


@pytest.mark.parametrize('path',['/ueber-uns','/restaurants'])
def test_public_drawer_and_desktop_links_share_native_navigation_contract(app,client,setup,path):
    response=client.get(path);assert response.status_code==200
    shell=Shell(response.text)
    trigger=next(a for tag,a in shell.nodes if a.get('id')=='public-nav-menu-btn')
    dialog=next(a for tag,a in shell.nodes if a.get('id')=='public-nav-drawer')
    assert trigger['type']=='button' and trigger['aria-controls']=='public-nav-drawer'
    assert trigger['aria-expanded']=='false' and 'open' not in dialog
    assert any(a.get('id')==dialog['aria-labelledby'] for tag,a in shell.nodes)
    desktop={a['href'] for tag,a in shell.nodes if 'pill-tabs__tab' in a.get('class','').split()}
    mobile={a['href'] for tag,a in shell.nodes if 'public-drawer__link' in a.get('class','').split()}
    assert desktop==mobile and len(desktop)==3
    close=[a for tag,a in shell.nodes if 'data-drawer-close' in a]
    assert close and all(a.get('type')=='button' for a in close)
