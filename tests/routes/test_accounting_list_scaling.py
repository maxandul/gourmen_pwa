"""A-105: bounded actual widget responses, complete financial aggregates and exports."""
from datetime import date,datetime
from contextlib import contextmanager
from urllib.parse import urlsplit,parse_qs
from flask import template_rendered
from sqlalchemy import event as sa_event
import pytest
from backend.extensions import db
from backend.models.accounting import (Account,AccountKind,Booking,BookingDirection,Receipt,MemberClaim,
    ClaimType,ClaimStatus,BankStatementImport,RevisionComment)
from backend.services.accounting import AccountingService
from backend.services.accounting_index import AccountingIndexService as Lists
from tests.routes.test_booking_values import setup
from tests.routes.test_field_errors import Nodes


@contextmanager
def observe(app):
    statements=[];contexts=[];loaded=[]
    with app.app_context():engine=db.engine
    def sql(conn,cursor,statement,parameters,context,executemany):statements.append(statement.lower().lstrip())
    def capture(sender,template,context,**extra):
        if template.name=='accounting/index.html':contexts.append(context)
    def load(session,obj):loaded.append(type(obj).__name__)
    sa_event.listen(engine,'before_cursor_execute',sql);sa_event.listen(db.session.session_factory.class_,'loaded_as_persistent',load)
    template_rendered.connect(capture,app)
    try:yield statements,contexts,loaded
    finally:
        sa_event.remove(engine,'before_cursor_execute',sql);sa_event.remove(db.session.session_factory.class_,'loaded_as_persistent',load)
        template_rendered.disconnect(capture,app)


def populate(app,setup,kind,start,end):
    with app.app_context():
        account=setup[2]
        if kind=='contributions':
            a=Account.query.filter_by(code='3000').first()
            if a is None:
                a=Account(code='3000',name='Synthetic contributions',kind=AccountKind.INCOME);db.session.add(a);db.session.flush()
            account=a.id
        for i in range(start,end):
            if kind in ('journal','contributions'):
                b=Booking(fiscal_year_id=setup[1],booking_date=date(2026,6,1),description=f'Synthetic booking {i:03}',
                    amount_rappen=100+i,direction=BookingDirection.IN if kind=='contributions' else BookingDirection.OUT,
                    account_id=account,member_id=setup[0],created_by=setup[0])
                db.session.add(b);db.session.flush()
                if kind=='journal':db.session.add(Receipt(booking_id=b.id,drive_file_id=f'synthetic-{i}',drive_file_name=f'file{i:03}.pdf',drive_folder_id='synthetic',uploader_id=setup[0]))
            elif kind=='receipts':db.session.add(Receipt(drive_file_id=f'synthetic-{i}',drive_file_name=f'file{i:03}.pdf',drive_folder_id='synthetic',uploader_id=setup[0]))
            elif kind=='claims':db.session.add(MemberClaim(member_id=setup[0],fiscal_year_id=setup[1],claim_type=ClaimType.SONSTIGES,
                expected_rappen=100+i,paid_rappen=0,status=ClaimStatus.OFFEN,note=f'Synthetic claim {i:03}'))
            elif kind=='imports':db.session.add(BankStatementImport(fiscal_year_id=setup[1],imported_by=setup[0],filename=f'file{i:03}.csv'))
            elif kind=='comments':db.session.add(RevisionComment(fiscal_year_id=setup[1],author_id=setup[0],text=f'Synthetic comment {i:03}'))
        db.session.commit()


@pytest.mark.parametrize('kind',['journal','receipts','claims','imports','comments','contributions'])
def test_hidden_and_visible_lists_bound_html_and_queries(app,client,setup,kind):
    populate(app,setup,kind,0,40)
    sizes=[];query_counts=[]
    for total in [40,80]:
        if total==80:populate(app,setup,kind,40,80)
        with observe(app) as (sql,contexts,loaded):response=client.get(f'/accounting/?year={setup[1]}&tab=uebersicht')
        assert response.status_code==200
        page=contexts[-1]['list_pages'][kind+'_page']
        assert page.total==total and page.page==1
        rows=sum(len(group['claims']) for group in page.items) if kind=='claims' else len(page.items)
        assert rows==25
        assert not any(s.startswith(('insert','update','delete')) for s in sql)
        # No full detailed ORM list is loaded merely to build a fixed-size chart.
        if kind in ['journal','contributions']:assert loaded.count('Booking')<=50  # journal + contribution page
        if kind=='claims':assert loaded.count('MemberClaim')==25
        if kind in ['journal','receipts']:assert loaded.count('Receipt')<=25
        sizes.append(len(response.data));query_counts.append(len(sql))
        if kind=='claims':
            assert page.items[0]['open_rappen']==sum(100+i for i in range(total))
            assert 'insgesamt offen' in response.text
        if kind in ['journal','contributions']:
            summary=contexts[-1]['summary'];expected=sum(100+i for i in range(total))
            assert summary['income_rappen' if kind=='contributions' else 'expense_rappen']==expected
    assert query_counts[0]==query_counts[1]
    assert abs(sizes[1]-sizes[0])<2000
    print(f'kind={kind}; sql40/80={query_counts}; html40/80={sizes}')


@pytest.mark.parametrize('kind,tab',[('journal','journal'),('receipts','belege'),('claims','posten'),
    ('imports','import'),('comments','abschluss'),('contributions','statistik')])
def test_native_list_paging_reaches_all_rows_and_keeps_widget_context(app,client,setup,kind,tab):
    populate(app,setup,kind,0,40)
    key=kind+'_page';ids=[]
    for number in [1,2]:
        with observe(app) as (_,contexts,_):response=client.get('/accounting/',query_string={'year':setup[1],'tab':tab,key:number})
        assert response.status_code==200
        page=contexts[-1]['list_pages'][key]
        items=[claim for group in page.items for claim in group['claims']] if kind=='claims' else page.items
        ids.extend(row.id for row in items)
        nodes=Nodes(response.text).nodes
        tabs=[a for tag,a in nodes if tag=='a' and a.get('role')=='tab']
        assert len(tabs)>=8
        for link in tabs:
            query=parse_qs(urlsplit(link['href']).query)
            assert query[key]==[str(number)] and query['year']==[str(setup[1])]
        assert 'data-tabs-mode="widget"' in response.text
    assert len(ids)==len(set(ids))==40


@pytest.mark.parametrize('raw,expected',[('bad',1),('-3',1),('0',1),('999',2),('9'*100,2)])
def test_invalid_pages_clamp_without_losing_rows_or_overflow(app,client,setup,raw,expected):
    populate(app,setup,'journal',0,40)
    with observe(app) as (_,contexts,_):response=client.get('/accounting/',query_string={'year':setup[1],'tab':'journal','journal_page':raw})
    assert response.status_code==200 and contexts[-1]['list_pages']['journal_page'].page==expected


def test_csv_export_and_timeline_use_all_bookings(app,client,setup):
    populate(app,setup,'journal',0,40)
    response=client.get(f'/accounting/export/{setup[1]}/csv')
    assert response.status_code==200
    assert all(f'Synthetic booking {i:03}' in response.text for i in range(40))
    with app.app_context():
        timeline=AccountingService.get_saldo_timeline(setup[1])
        total=-sum(100+i for i in range(40))
        assert timeline['values_rappen']==[0]*5+[total]*7


def test_claim_projection_keeps_full_group_totals_sorting_credits_waivers_and_private_filter(app,setup):
    from backend.models.member import Member
    from tests.accounting_index_helpers import assert_index_claim_balances_match
    populate(app,setup,'claims',0,40)
    with app.app_context():
        other=Member(vorname='Other',nachname='Alpha',email='index-other@example.test',passwort_hash='unused')
        db.session.add(other);db.session.flush()
        db.session.add_all([
            MemberClaim(member_id=other.id,claim_type=ClaimType.SONSTIGES,expected_rappen=10000,paid_rappen=1200,
                        settlement_credit_rappen=300,status=ClaimStatus.TEILWEISE),
            MemberClaim(member_id=other.id,claim_type=ClaimType.SONSTIGES,expected_rappen=500,paid_rappen=200,status=ClaimStatus.ERLASSEN),
            MemberClaim(member_id=other.id,creditor_member_id=setup[0],claim_type=ClaimType.SONSTIGES,expected_rappen=99999,paid_rappen=0),
        ]);db.session.commit()
        assert_index_claim_balances_match()
        first=Lists.claims(None)
        assert first.total==42 and first.items[0]['member'].id==other.id
        assert first.items[0]['open_rappen']==8500 and first.items[0]['paid_rappen']==1200


def test_journal_paging_preserves_filters_and_actual_loaded_receipt_marker(app,client,setup):
    populate(app,setup,'journal',0,40)
    with observe(app) as (_,contexts,_):
        response=client.get('/accounting/',query_string={'year':setup[1],'tab':'journal','journal_page':2,
            'konto':setup[2],'richtung':'out','receipts_page':2})
    assert response.status_code==200
    context=contexts[-1]
    assert len(context['bookings'])==15
    assert context['booking_receipt_ids']=={b.id for b in context['bookings']}
    links=[a for tag,a in Nodes(response.text).nodes if tag=='a' and a.get('aria-label')=='Vorherige Seite Journal']
    params=parse_qs(urlsplit(links[0]['href']).query)
    assert params['konto']==[str(setup[2])] and params['richtung']==['out']
    assert params['journal_page']==['1'] and params['receipts_page']==['2']
    assert params['tab']==['journal'] and urlsplit(links[0]['href']).fragment=='gourmen-tabs'
