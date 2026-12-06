"""Task-based navigation on real pages and both responsive DOM surfaces."""
import re
from html.parser import HTMLParser
import pytest
from flask import render_template_string
from flask_login import login_user
from backend.extensions import db
from backend.models.member import Member,Funktion
from backend.models.merch_v2 import MerchRound,MerchRoundStatus as Status
from backend.services.navigation import NavigationService as Service
from tests.services.test_merch_rounds import seed,login,another
from tests.services.test_merch_finance import setup
from tests.services.test_merch_invoice_classification import existing


class Links(HTMLParser):
    def __init__(self,text):
        super().__init__();self.sidebar=[];self.bottom=[];self.feed(text)

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag!='a':return
        classes=attrs.get('class','').split()
        if 'sidebar__item' in classes:self.sidebar.append(attrs)
        if 'nav-item' in classes:self.bottom.append(attrs)


def assert_navigation(html,active,*,exact=False):
    links=Links(html)
    assert len(links.sidebar)==len(links.bottom)==4
    assert [a['href'] for a in links.sidebar]==[a['href'] for a in links.bottom]
    assert [a['aria-label'] for a in links.sidebar]==['Dashboard','Events','GGL','Verein']
    for rows,active_class in ((links.sidebar,'sidebar__item--active'),(links.bottom,'nav-item--active')):
        selected=[a for a in rows if active_class in a.get('class','').split()]
        assert [a['aria-label'] for a in selected]==([active] if active else [])
        assert [a for a in rows if 'aria-current' in a]==selected
        if active:assert selected[0]['aria-current']==('page' if exact else 'location')


@pytest.mark.parametrize('endpoint,expected',[('dashboard.index','dashboard'),('events.create','events'),
    ('admin.create_event','events'),('billbro.index','events'),('ratings.edit_rating','events'),
    ('ggl.user','ggl'),('docs.download','club'),('accounting.payment_allocations','club'),
    ('merch_rounds.classify_invoice','club'),('merch_rounds.replacements','club'),('admin.index','club'),
    ('member.receipts','club'),('member.profile',None),('member.security',None),('member.technical',None),
    ('member.calendar_feed_enable',None),('member.google_email_verify',None),('auth.step_up',None),
    ('public.restaurants',None),('unknown.index',None),(None,None)])
def test_area_is_determined_by_task_endpoint_not_path_or_return_url(endpoint,expected):
    assert Service.area(endpoint)==expected


def test_every_registered_blueprint_has_an_explicit_policy(app):
    assert set(app.blueprints)<=set(Service.BLUEPRINTS)
    for rule in app.url_map.iter_rules():
        if '.' in rule.endpoint:
            assert rule.endpoint.partition('.')[0] in Service.BLUEPRINTS
            assert Service.area(rule.endpoint) in (None,'dashboard','events','ggl','club')


@pytest.mark.parametrize('endpoint,active,exact',[(item['endpoint'],item['label'],True) for item in Service.ITEMS]+
    [('admin.create_event','Events',False),('billbro.finalize','Events',False),('docs.index','Verein',False),
     ('accounting.index','Verein',False),('merch_rounds.classify_invoice','Verein',False),
     ('member.profile',None,False),('auth.change_password',None,False),(None,None,False)])
def test_both_surfaces_share_context_order_links_aria_and_task_exceptions(app,seed,endpoint,active,exact):
    with app.test_request_context('/synthetic?next=/accounting/'):
        login_user(db.session.get(Member,seed[0]))
        context=Service.context(endpoint)
        # Exercise actual shared partials with synthetic endpoint binding, without DB writes.
        from flask import request
        request.url_rule=None
        app_context=dict(context)
        # request.endpoint is derived from url_rule; a minimal rule supplies the observed endpoint.
        from types import SimpleNamespace
        if endpoint:request.url_rule=SimpleNamespace(endpoint=endpoint)
        html=render_template_string("{% include 'partials/_sidebar.html' %}{% include 'partials/_bottom_nav.html' %}",**app_context)
    assert_navigation(html,active,exact=exact)


@pytest.mark.parametrize('url,active,exact',[('/dashboard/','Dashboard',True),('/events/','Events',True),
    ('/ggl/','GGL',True),('/member/','Verein',True),('/accounting/','Verein',False),
    ('/member/receipts','Verein',False),('/admin/events/new','Events',False),
    ('/member/profile',None,False),('/member/security',None,False),('/member/technical',None,False)])
def test_actual_pages_use_identical_area_for_mobile_and_desktop(app,client,seed,url,active,exact):
    login(client,seed[0]);response=client.get(url)
    assert response.status_code==200,response.status_code
    assert_navigation(response.text,active,exact=exact)


def test_actual_deep_merch_and_bound_invalid_classification_keep_club_context(app,client,seed):
    rid=setup(app,client,seed);iid=existing(app,rid)
    for suffix in ('','/finance','/goods','/replacements','/supplier-failure',f'/finance/invoices/{iid}/classify'):
        response=client.get(f'/merch/rounds/{rid}{suffix}')
        assert response.status_code==200,response.text
        assert_navigation(response.text,'Verein')
    response=client.post(f'/merch/rounds/{rid}/finance/invoices/{iid}/classify',data=dict(action='preview'))
    assert response.status_code==400
    assert_navigation(response.text,'Verein')


def test_permission_failure_keeps_task_and_unknown_url_has_no_fabricated_area(app,client,seed):
    login(client,another(app))
    response=client.get('/accounting/')
    assert response.status_code==403
    assert_navigation(response.text,'Verein')
    response=client.get('/not-a-real-gourmen-route')
    assert response.status_code==404
    assert_navigation(response.text,None)


def test_public_and_anonymous_pages_have_no_app_navigation(app,client,seed):
    for url in ('/','/auth/login'):
        response=client.get(url);assert response.status_code==200
        links=Links(response.text);assert not links.sidebar and not links.bottom
    login(client,seed[0]);response=client.get('/ueber-uns')
    assert response.status_code==200
    links=Links(response.text);assert not links.sidebar and not links.bottom


def test_document_root_with_replaced_drive_transport_uses_club_area(app,client,seed,monkeypatch):
    from backend.services.drive_storage import DriveStorageService,FolderListing
    app.config['GOOGLE_DRIVE_ID']='synthetic-navigation-drive'
    monkeypatch.setattr(DriveStorageService,'list_folder',lambda *a,**k:FolderListing(folder_id='synthetic-navigation-drive',files=[],subfolders=[]))
    login(client,seed[0]);response=client.get('/docs/')
    assert response.status_code==200
    assert_navigation(response.text,'Verein')


def test_deep_bank_assignment_and_event_error_keep_the_task_context(app,client,seed):
    from tests.services.test_merch_finance import tx
    from backend.models.accounting import BookingDirection
    rid=setup(app,client,seed);tid=tx(app,seed,100,BookingDirection.IN)
    response=client.get(f'/accounting/import/tx/{tid}/allocations')
    assert response.status_code==200
    assert_navigation(response.text,'Verein')
    response=client.get('/admin/events/new?next=/member/')
    assert response.status_code==200
    assert_navigation(response.text,'Events')
    login(client,another(app));response=client.get('/admin/events/new')
    assert response.status_code==403
    assert_navigation(response.text,'Events')
