"""Native disclosure integration and unchanged filter/action contexts on real views."""
from html.parser import HTMLParser
from urllib.parse import urlsplit,parse_qs
import pytest
from flask import render_template,template_rendered
from flask_login import login_user
from backend.extensions import db
from backend.models.member import Member,Funktion
from tests.routes.test_tabs_contract import fiscal_year
from tests.services.test_merch_rounds import seed,login,another


class Markup(HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self,html):
        super().__init__();self.nodes=[];self.stack=[];self.feed(html)
    def handle_starttag(self,tag,attrs):
        node=(tag,dict(attrs),list(self.stack));self.nodes.append(node)
        if tag not in self.VOID:self.stack.append(node)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:self.stack=self.stack[:i];break
    def managed(self):return [n for n in self.nodes if n[0]=='details' and 'data-disclosure-key' in n[1]]


KEYS={
'events-index-filter-disclosure':'eventsIndexFilterDisclosureOpen',
'event-detail-edit-disclosure':'eventDetailEditDisclosureOpen',
'ggl-filter-disclosure':'gglFilterDisclosureOpen',
'accounting-filter-disclosure':'accountingFilterDisclosureOpen',
'accounting-journal-filter-disclosure':'accountingJournalFilterDisclosureOpen',
'accounting-belege-filter-disclosure':'accountingBelegeFilterDisclosureOpen',
'accounting-kontenplan-create-disclosure':'accountingKontenplanCreateDisclosureOpen',
'accounting-stats-filter-disclosure':'accountingStatsFilterDisclosureOpen'}


def assert_contract(html):
    markup=Markup(html);managed=markup.managed();assert managed
    assert len({n[1]['data-disclosure-key'] for n in managed})==len(managed)
    for _,attrs,_ in managed:
        assert attrs['data-disclosure-key']=='gourmen:'+KEYS[attrs['id']]
        assert 'open' not in attrs
    scripts=[a for tag,a,_ in markup.nodes if tag=='script' and '/js/v2/disclosures.js?' in a.get('src','')]
    assert len(scripts)==1 and 'defer' in scripts[0]
    assert 'bindDisclosure(' not in html and 'collapseDisclosureOn' not in html
    for tag,attrs,parents in markup.nodes:
        owner=next((n for n in reversed(parents) if n in managed),None)
        if tag=='form':
            method=attrs.get('method','get').lower()
            if owner and method=='get':assert 'data-disclosure-close' in attrs
            if method!='get':assert 'data-disclosure-close' not in attrs
        if 'data-disclosure-close' in attrs:
            assert owner and tag in ('form','a')
            if tag=='a':assert attrs.get('href') and 'onclick' not in attrs
    return markup


@pytest.mark.parametrize('path',['/events/?tab=archiv&year=2026','/events/{event}?tab=info','/ggl/?tab=rennen',
'/accounting/?tab=journal','/accounting/?tab=belege','/accounting/?tab=kontenplan','/accounting/?tab=statistik'])
def test_shared_script_and_declarative_native_contract_on_real_views(app,client,seed,path):
    login(client,seed[0]);response=client.get(path.format(event=seed[1]));assert response.status_code==200
    assert_contract(response.text)


def test_event_filter_reset_and_capture_keep_targets_and_context(app,client,seed):
    login(client,seed[0]);response=client.get('/events/?tab=archiv&year=2026')
    markup=assert_contract(response.text)
    hidden={a['name']:a.get('value') for tag,a,_ in markup.nodes if tag=='input' and a.get('type')=='hidden'}
    assert hidden['tab']=='archiv'
    links=[a for tag,a,_ in markup.nodes if tag=='a' and 'data-disclosure-close' in a]
    reset=next(a for a in links if 'events-index-capture__action' not in a.get('class',''))
    assert parse_qs(urlsplit(reset['href']).query).get('tab')==['archiv']
    assert 'year' not in parse_qs(urlsplit(reset['href']).query)
    capture=[(a,parents) for tag,a,parents in markup.nodes if tag=='a' and 'events-index-capture__action' in a.get('class','')]
    assert any('/admin/events/create' in a['href'] or '/admin/events/new' in a['href'] for a,_ in capture)
    assert all(not any(parent[0]=='details' for parent in parents) for _,parents in capture)


@pytest.mark.parametrize('tab', ['journal','belege'])
def test_accounting_filter_keeps_year_tab_and_export_actions_are_explicit(app,client,seed,tab):
    login(client,seed[0]);response=client.get('/accounting/?tab='+tab);markup=assert_contract(response.text)
    did='accounting-'+tab+'-filter-disclosure'
    form=next(n for n in markup.nodes if n[0]=='form' and any(p[1].get('id')==did for p in n[2]))
    inputs={a['name']:a.get('value') for tag,a,parents in markup.nodes if tag=='input' and form in parents and 'name' in a}
    assert inputs['tab']==tab and int(inputs['year'])>0
    actions=[a for tag,a,_ in markup.nodes if 'accounting-index-actions__action' in a.get('class','').split()]
    assert len(actions)==2 and all('data-disclosure-close' in a for a in actions)
    assert any('/export/' in a['href'] and a['href'].endswith('/csv') for a in actions)
    assert any('/export/' in a['href'] and a['href'].endswith('/pdf') for a in actions)


def test_unmanaged_event_stats_disclosure_stays_native(app,client,seed):
    from datetime import datetime,timedelta
    from backend.models.event import Event
    with app.app_context():
        db.session.get(Event,seed[1]).datum=datetime.now()-timedelta(days=1)
        db.session.commit()
    login(client,seed[0]);response=client.get('/events/?tab=stats');markup=Markup(response.text)
    detail=next(a for tag,a,_ in markup.nodes if a.get('id')=='events-stats-top-flop-disclosure')
    assert 'data-disclosure-key' not in detail


def test_reader_cannot_gain_account_create_controls(app,client,seed):
    mid=another(app,function=Funktion.RECHNUNGSPRUEFER);login(client,mid)
    markup=assert_contract(client.get('/accounting/').text)
    assert not any(n[1].get('id')=='accounting-kontenplan-create-disclosure' for n in markup.nodes)
    assert client.get('/accounting/?tab=kontenplan').status_code==403


def test_legacy_stats_redirect_and_template_compatibility_are_distinct(app,client,seed):
    login(client,seed[0]);response=client.get('/accounting/stats')
    assert response.status_code==302 and 'tab=statistik' in response.location
    captured=[]
    def capture(sender,template,context,**extra):captured.append(dict(context))
    with template_rendered.connected_to(capture,app):
        assert client.get(response.location).status_code==200
    with app.test_request_context('/accounting/stats'):
        login_user(db.session.get(Member,seed[0]))
        html=render_template('accounting/stats.html',**captured[-1])
    markup=assert_contract(html)
    assert markup.managed()[0][1]['id']=='accounting-stats-filter-disclosure'
