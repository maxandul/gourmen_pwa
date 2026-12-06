"""Rendered tab identities/defaults, conditional content and server-only gates."""
from datetime import datetime,timedelta
from html.parser import HTMLParser
import pytest
from backend.extensions import db
from backend.models.event import Event
from backend.models.member import Member,Funktion
from tests.services.test_merch_rounds import seed,login,another


@pytest.fixture(autouse=True)
def fiscal_year(app):
    from backend.services.accounting import AccountingService
    from backend.models.accounting import Account,AccountKind
    with app.app_context():
        AccountingService.get_or_create_fiscal_year(2026)
        db.session.add(Account(code='3000',name='Synthetic tab income',kind=AccountKind.INCOME));db.session.commit()


class Tabs(HTMLParser):
    def __init__(self,text):
        super().__init__();self.containers=[];self.links=[];self.panels=[];self.nodes=[];self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.nodes.append((tag,a));classes=a.get('class','').split()
        if 'tabs' in classes:self.containers.append(a)
        if 'tabs__tab' in classes:self.links.append(a)
        if 'tabs__panel' in classes:self.panels.append(a)


def assert_tabs(html,default,selected,expected,*,server=(),orphan=()):
    tabs=Tabs(html)
    assert len(tabs.containers)==1
    assert tabs.containers[0]['data-default-tab']==default
    assert [l['data-tab'] for l in tabs.links]==list(expected)
    assert len({p['data-tab'] for p in tabs.panels})==len(tabs.panels)
    for key in expected:assert len([p for p in tabs.panels if p['data-tab']==key])==1
    assert [p['data-tab'] for p in tabs.panels if 'tabs__panel--active' in p['class'].split()]==[selected]
    assert [l['data-tab'] for l in tabs.links if 'tabs__tab--active' in l['class'].split()]==([] if selected in orphan else [selected])
    for l in tabs.links:assert (l.get('data-force-navigation')=='true')==(l['data-tab'] in server)
    return tabs


@pytest.mark.parametrize('path,default,keys,server',[('/events/','kommend',('kommend','archiv','stats'),('kommend','archiv','stats')),
    ('/ggl/','performance',('performance','tabelle','rennen'),('performance','tabelle','rennen')),
    ('/member/profile','profile',('profile','sensitive'),('sensitive',)),
    ('/member/merch','shop',('shop','orders'),()),
    ('/admin/merch','orders',('orders','articles'),('orders','articles')),
    ('/accounting/','uebersicht',('uebersicht','journal','belege','import','posten','budget','abschluss','statistik','kontenplan'),())])
@pytest.mark.parametrize('unknown',['','?tab=does-not-exist','?tab='])
def test_standard_pages_have_explicit_defaults_and_valid_keys_without_unknown_blank_panels(app,client,seed,path,default,keys,server,unknown):
    login(client,seed[0]);response=client.get(path+unknown)
    assert response.status_code==200,response.text
    assert_tabs(response.text,default,default,keys,server=server)


@pytest.mark.parametrize('value',['','info','billbro','ratings','missing'])
def test_event_detail_unknown_and_valid_tabs_are_rendered_consistently(app,client,seed,value):
    login(client,seed[0]);response=client.get(f'/events/{seed[1]}?tab={value}')
    assert response.status_code==200
    assert_tabs(response.text,'info',value if value in ('info','billbro','ratings') else 'info',('info','billbro','ratings'))


def test_disabled_ratings_do_not_have_a_pair_or_an_active_panel(app,client,seed):
    with app.app_context():db.session.get(Event,seed[1]).allow_ratings=False;db.session.commit()
    login(client,seed[0]);response=client.get(f'/events/{seed[1]}?tab=ratings')
    assert response.status_code==200
    assert_tabs(response.text,'info','info',('info','billbro'))


def test_events_dynamic_default_today_is_distinct_from_explicit_archive(app,client,seed):
    with app.app_context():db.session.get(Event,seed[1]).datum=datetime.now();db.session.commit()
    login(client,seed[0]);response=client.get('/events/?tab=archiv')
    assert response.status_code==200
    assert_tabs(response.text,'heute','archiv',('heute','kommend','archiv','stats'),server=('heute','kommend','archiv','stats'))
    for query in ('','?tab=missing'):
        response=client.get('/events/'+query)
        assert_tabs(response.text,'heute','heute',('heute','kommend','archiv','stats'),server=('heute','kommend','archiv','stats'))


def test_missing_today_tab_uses_actual_upcoming_default(app,client,seed):
    login(client,seed[0]);response=client.get('/events/?tab=heute')
    assert_tabs(response.text,'kommend','kommend',('kommend','archiv','stats'),server=('kommend','archiv','stats'))


def test_sensitive_profile_tab_still_requires_step_up_and_is_never_loaded_by_default(app,client,seed):
    login(client,seed[0]);response=client.get('/member/profile?tab=sensitive')
    assert response.status_code==302 and '/auth/step-up' in response.location
    response=client.get('/member/profile?tab=missing')
    assert_tabs(response.text,'profile','profile',('profile','sensitive'),server=('sensitive',))


def test_finance_reader_has_no_mutating_tab_links_and_direct_admin_tab_remains_denied(app,client,seed):
    mid=another(app,function=Funktion.RECHNUNGSPRUEFER);login(client,mid)
    response=client.get('/accounting/')
    assert response.status_code==200
    tabs=Tabs(response.text)
    assert 'import' not in [l['data-tab'] for l in tabs.links]
    assert 'kontenplan' not in [l['data-tab'] for l in tabs.links]
    assert client.get('/accounting/?tab=kontenplan').status_code==403


@pytest.mark.parametrize('path',['/events/{eid}','/member/profile','/member/merch','/accounting/'])
def test_local_widgets_render_complete_stable_reciprocal_ids_and_hidden_panels(app,client,seed,path):
    login(client,seed[0]);response=client.get(path.format(eid=seed[1]));assert response.status_code==200
    tabs=Tabs(response.text)
    nav=next(a for tag,a in tabs.nodes if 'tabs__nav' in a.get('class','').split())
    assert nav.get('role')=='tablist' and nav.get('aria-label')
    for link in tabs.links:
        assert link.get('role')=='tab' and link.get('aria-selected') in ('true','false')
        assert link.get('href') and link.get('tabindex')!='-1'  # Native links remain reachable without JS.
        assert len([a for tag,a in tabs.nodes if a.get('id')==link['id']])==1
        controlled=[a for tag,a in tabs.nodes if a.get('id')==link['aria-controls']]
        assert len(controlled)==1
        panel=controlled[0]
        assert panel.get('role')=='tabpanel' and panel.get('aria-labelledby')==link['id']
        assert ('hidden' not in panel)==(link['aria-selected']=='true')


@pytest.mark.parametrize('path',['/events/','/ggl/','/admin/merch'])
def test_server_navigation_uses_real_link_semantics_instead_of_incomplete_tab_widgets(app,client,seed,path):
    login(client,seed[0]);response=client.get(path);assert response.status_code==200
    tabs=Tabs(response.text)
    nav=next(a for tag,a in tabs.nodes if 'tabs__nav' in a.get('class','').split())
    assert nav.get('role') is None and nav.get('aria-label')
    assert len([a for a in tabs.links if a.get('aria-current')=='page'])==1
    for link in tabs.links:
        assert link.get('role') is None and 'aria-selected' not in link and 'aria-controls' not in link
        assert link.get('data-force-navigation')=='true' and link.get('href')
    assert all(p.get('role') is None for p in tabs.panels)


def test_standalone_hamburg_loads_shared_controller_once_and_keeps_visibility_gate(app,client,seed,monkeypatch):
    import backend.routes.events as events
    login(client,seed[0]);monkeypatch.setattr(events,'hamburg2026_is_visible',lambda:False)
    assert client.get('/events/hamburg2026').status_code==404
    with monkeypatch.context() as patch:
        patch.setattr(events,'hamburg2026_is_visible',lambda:True)
        response=client.get('/events/hamburg2026');assert response.status_code==200
    assert client.get('/events/hamburg2026').status_code==404
    html=response.text
    assert html.count('/static/js/v2/tabs.js?v=')==1
    assert "const tabs = document.querySelectorAll('.hamburg-tabs__tab')" not in html
    parsed=Tabs(html)
    controls=[a for tag,a in parsed.nodes if 'hamburg-tabs__tab' in a.get('class','').split()]
    assert len(controls)==3
    for control in controls:
        panel=next(a for tag,a in parsed.nodes if a.get('id')==control['aria-controls'])
        assert panel['aria-labelledby']==control['id'] and control['type']=='button'


def test_version_bumper_keeps_standalone_controller_in_same_update_cycle(tmp_path,monkeypatch):
    import runpy
    from pathlib import Path
    script=Path('scripts/update_pwa_version.py').resolve()
    (tmp_path/'static/js').mkdir(parents=True);(tmp_path/'templates/events').mkdir(parents=True)
    (tmp_path/'static/sw.js').write_text("const VERSION = '1.0.0';")
    (tmp_path/'static/js/pwa.js').write_text("const PWA_VERSION = '1.0.0';")
    for name in ('base.html','events/hamburg2026.html'):(tmp_path/'templates'/name).write_text('<script src="tabs.js?v=1.0.0"></script>')
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(script),run_name='version_test')['update_version']('9.9.9')
    for name in ('base.html','events/hamburg2026.html'):assert '?v=9.9.9' in (tmp_path/'templates'/name).read_text()


def test_profile_forms_keep_their_own_submission_target_after_local_tab_switch(app,client,seed):
    import time
    from tests.conftest import auth_id
    login(client,seed[0])
    with client.session_transaction() as session:
        session['sensitive_access_until']=int(time.time())+600
        session['sensitive_access_member_id']=auth_id(client,seed[0])
    response=client.get('/member/profile?tab=sensitive')
    assert response.status_code==200
    inputs={a.get('name'):a.get('value') for tag,a in Tabs(response.text).nodes if tag=='input'}
    assert inputs['profile-active_tab']=='profile'
    assert inputs['sensitive-active_tab']=='sensitive'

    # The form identity wins over a stale URL; invalid input cannot save another form.
    response=client.post('/member/profile?tab=sensitive',data={'profile-active_tab':'profile'})
    assert response.status_code==200
    assert_tabs(response.text,'profile','profile',('profile','sensitive'),server=('sensitive',))


def test_prefixed_sensitive_form_cannot_bypass_step_up_via_profile_url(app,client,seed):
    login(client,seed[0])
    response=client.post('/member/profile?tab=profile',data={'sensitive-active_tab':'sensitive'})
    assert response.status_code==302 and '/auth/step-up' in response.location


@pytest.mark.parametrize('requested,selected',[('info','info'),('billbro','billbro'),('ratings','ratings'),('missing','info')])
def test_event_neighbours_bind_only_their_tab_context_and_keep_server_fallback(app,client,seed,requested,selected):
    from backend.models.event import EventType
    from urllib.parse import urlsplit,parse_qs
    with app.app_context():
        current=db.session.get(Event,seed[1])
        neighbours=[Event(organisator_id=seed[0],datum=current.datum+timedelta(days=offset),
            event_typ=EventType.MONATSESSEN,season=2026,restaurant='Synthetic neighbour',published=True)
            for offset in (-1,1)]
        db.session.add_all(neighbours);db.session.commit();ids=[e.id for e in neighbours]
    login(client,seed[0]);response=client.get(f'/events/{seed[1]}?tab={requested}')
    assert response.status_code==200
    tabs=Tabs(response.text)
    bindings=[(tag,a) for tag,a in tabs.nodes if a.get('data-tab-context-for')]
    assert len(bindings)==2
    assert [urlsplit(a['href']).path for tag,a in bindings]==[f'/events/{eid}' for eid in ids]
    for tag,a in bindings:
        assert tag=='a' and a['data-tab-context-for']==tabs.containers[0]['id']
        assert parse_qs(urlsplit(a['href']).query)['tab']==[selected]
    # Native server navigation also handles the selected tab with no JS.
    for tag,a in bindings:
        target=client.get(a['href']);assert target.status_code==200
        assert_tabs(target.text,'info',selected,('info','billbro','ratings'))


def test_accounting_global_get_filter_binds_context_but_panel_filters_keep_fixed_tabs(app,client,seed):
    import re
    from urllib.parse import urlsplit,parse_qs
    from backend.services.accounting import AccountingService
    with app.app_context():
        other=AccountingService.get_or_create_fiscal_year(2027);db.session.commit();year_id=other.id
    login(client,seed[0])
    response=client.get(f'/accounting/?year={year_id}&tab=journal');assert response.status_code==200
    tabs=Tabs(response.text)
    bindings=[(tag,a) for tag,a in tabs.nodes if a.get('data-tab-context-for')]
    assert len(bindings)==2
    field=next(a for tag,a in bindings if tag=='input')
    reset=next(a for tag,a in bindings if tag=='a')
    assert field['type']=='hidden' and field['name']=='tab' and field['value']=='journal'
    assert all(a['data-tab-context-for']==tabs.containers[0]['id'] for tag,a in bindings)
    assert parse_qs(urlsplit(reset['href']).query)=={'tab':['journal']}
    assert urlsplit(reset['href']).fragment=='gourmen-tabs'
    forms=re.findall(r'<form\b([^>]*)>(.*?)</form>',response.text,re.S)
    bound=[(attrs,body) for attrs,body in forms if 'data-tab-context-for' in body]
    assert len(bound)==1 and 'method="GET"' in bound[0][0] and 'name="year"' in bound[0][1]
    fixed=[a for tag,a in tabs.nodes if tag=='input' and a.get('name')=='tab' and not a.get('data-tab-context-for')]
    assert {'journal','belege'} <= {a['value'] for a in fixed}
    assert not any(a.get('data-tab-context-for') for tag,a in tabs.nodes if tag=='select')
