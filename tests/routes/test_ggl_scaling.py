"""A-104: measured original routes and known season sums, no production data."""
from collections import Counter
from contextlib import contextmanager
from datetime import datetime,timedelta
from flask import template_rendered
from sqlalchemy import event as sa_event
import pytest
from backend.extensions import db
from backend.models.event import Event,EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.services.ggl_rules import GGLService
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login


def populate(app,seed,events,members,seasons):
    with app.app_context():
        owner=db.session.get(Member,seed[0]);players=[owner]
        for i in range(1,members):
            player=Member(vorname=f'Player{i}',nachname='Synthetic',email=f'ggl-scale-{i}@example.test',passwort_hash='unused')
            db.session.add(player);players.append(player)
        db.session.flush()
        for season in range(2026-seasons+1,2027):
            for i in range(events):
                event=Event(organisator_id=owner.id,datum=datetime.now()+timedelta(days=i+2),season=season,
                    event_typ=EventType.MONATSESSEN,published=season==2026,rechnungsbetrag_rappen=10000)
                db.session.add(event);db.session.flush()
                for j,player in enumerate(players):
                    db.session.add(Participation(member_id=player.id,event_id=event.id,teilnahme=True,
                        guess_bill_amount_rappen=10000,points=2.5 if j<2 else 1.5,rank=1.5 if j<2 else 3,
                        diff_amount_rappen=0))
        db.session.commit()
        return [p.id for p in players]


@contextmanager
def observe(app):
    statements=[];contexts=[]
    with app.app_context():engine=db.engine
    def sql(conn,cursor,statement,parameters,context,executemany):statements.append(statement.lower().lstrip())
    def capture(sender,template,context,**extra):
        if template.name=='ggl/index.html':contexts.append(context)
    sa_event.listen(engine,'before_cursor_execute',sql);template_rendered.connect(capture,app)
    try:yield statements,contexts
    finally:sa_event.remove(engine,'before_cursor_execute',sql);template_rendered.disconnect(capture,app)


@pytest.mark.parametrize('size',[(5,5,1),(30,5,1),(5,30,1),(5,5,6)])
@pytest.mark.parametrize('tab',['tabelle','performance','rennen'])
def test_routes_bound_queries_reuse_only_needed_season_and_preserve_results(app,client,seed,monkeypatch,size,tab):
    events,members,seasons=size;ids=populate(app,seed,*size)
    monkeypatch.setattr(GGLService,'get_current_season',staticmethod(lambda:2026))
    calls=Counter();original=GGLService.get_season_ranking
    def ranking(year):calls[year]+=1;return original(year)
    monkeypatch.setattr(GGLService,'get_season_ranking',staticmethod(ranking))
    login(client,seed[0])
    with observe(app) as (statements,contexts):response=client.get(f'/ggl/?tab={tab}&season=2026')
    assert response.status_code==200
    assert not any(sql.startswith(('insert','update','delete')) for sql in statements)
    assert calls==({2026:1} if tab!='rennen' else {})
    assert len(statements)<=22
    context=contexts[-1]
    assert context['active_tab']==tab and context['selected_season']==2026
    assert all(f'tab={target}' in response.text for target in ['performance','tabelle','rennen'])
    if tab=='tabelle':
        rows={row['member_id']:row for row in context['season_ranking']}
        assert rows[ids[0]]['total_points']==events*2.5
        assert rows[ids[1]]['rank']==1 and rows[ids[2]]['rank']==3
        assert len(rows)==members
    elif tab=='performance':
        assert context['current_stats']['total_points']==events*2.5
        assert context['current_stats']['rank']==context['performance_context']['rank']==1
        assert context['performance_context']['rank_total']==members
    else:
        progression=context['progression_data']
        assert len(progression['events'])==events
        assert progression['progression_data'][ids[0]]['cumulative_points']==[2.5*(i+1) for i in range(events)]
    print(f'tab={tab}; events={events}; members={members}; seasons={seasons}; sql={len(statements)}')


def test_sparse_progression_and_inactive_history_keep_existing_rules(app,seed):
    with app.app_context():
        first=db.session.get(Event,seed[1]);first.season=2026;first.rechnungsbetrag_rappen=10000
        owner=Participation.query.one();owner.teilnahme=True;owner.guess_bill_amount_rappen=10000
        owner.points=1.5;owner.rank=2;owner.diff_amount_rappen=0
        inactive=Member(vorname='Inactive',nachname='History',email='ggl-inactive@example.test',passwort_hash='unused',is_active=False)
        db.session.add(inactive);db.session.flush()
        second=Event(organisator_id=seed[0],datum=first.datum+timedelta(days=1),season=2026,
                     event_typ=EventType.MONATSESSEN,rechnungsbetrag_rappen=10000)
        third=Event(organisator_id=seed[0],datum=first.datum+timedelta(days=2),season=2026,event_typ=EventType.MONATSESSEN)
        db.session.add_all([second,third]);db.session.flush()
        for event,guess,points in [(first,11000,2.5),(second,9000,0.5)]:
            db.session.add(Participation(member_id=inactive.id,event_id=event.id,teilnahme=True,
                guess_bill_amount_rappen=guess,points=points,diff_amount_rappen=1000))
        db.session.add(Participation(member_id=seed[0],event_id=third.id,teilnahme=True,guess_bill_amount_rappen=10000))
        db.session.commit()
        ranking=GGLService.get_season_ranking(2026)
        assert {row['member_id'] for row in ranking}=={seed[0],inactive.id}
        owner_row=next(row for row in ranking if row['member_id']==seed[0])
        assert owner_row['total_points']==1.5 and owner_row['participation_count']==1
        assert GGLService.get_member_season_stats(seed[0],2026)['participation_count']==1
        progression=GGLService.get_season_progression_data(2026)
        assert [e.id for e in progression['events']]==[first.id,second.id]
        assert progression['progression_data'][seed[0]]['cumulative_points']==[1.5,1.5]
        assert progression['progression_data'][seed[0]]['ranks']==[2,None]
        historical=progression['progression_data'][inactive.id]
        assert historical['cumulative_points']==[2.5,3.0]
        assert historical['cumulative_signed_diff_rappen']==[1000,0]
        assert historical['cumulative_abs_diff_rappen']==[1000,2000]


def test_prepared_performance_context_matches_standalone_without_requerying_inputs(app,seed,monkeypatch):
    from unittest.mock import Mock
    populate(app,seed,3,3,1)
    with app.app_context():
        standalone=GGLService.get_member_performance_view_context(seed[0],2026)
        ranking=GGLService.get_season_ranking(2026)
        stats=GGLService.get_member_season_stats(seed[0],2026)
        members={m.id:m for m in Member.query.all()}
        for method in ['get_season_ranking','get_member_season_stats']:
            monkeypatch.setattr(GGLService,method,Mock(side_effect=AssertionError('Prepared data must be reused')))
        prepared=GGLService.get_member_performance_view_context(seed[0],2026,ranking=ranking,member_stats=stats,members_by_id=members)
        assert prepared==standalone


@pytest.mark.parametrize('season,tab,expected_tab',[(2025,'performance','performance'),
    (2099,'performance','performance'),(2026,'invalid','performance'),(2026,'tabelle','tabelle')])
def test_season_selection_fallback_and_native_tab_links(app,client,seed,monkeypatch,season,tab,expected_tab):
    populate(app,seed,2,3,2)
    monkeypatch.setattr(GGLService,'get_current_season',staticmethod(lambda:2026));login(client,seed[0])
    with observe(app) as (_,contexts):response=client.get('/ggl/',query_string={'season':season,'tab':tab})
    assert response.status_code==200
    context=contexts[-1]
    assert context['selected_season']==season and context['active_tab']==expected_tab
    if expected_tab=='performance':
        assert context['current_stats']['season']==(2026 if season==2099 else season)
    assert f'season={season}' in response.text and 'data-force-navigation="true"' in response.text


@pytest.mark.parametrize('tab',['performance','tabelle','rennen'])
def test_empty_season_and_zero_point_members_keep_defined_views(app,client,seed,monkeypatch,tab):
    monkeypatch.setattr(GGLService,'get_current_season',staticmethod(lambda:2026));login(client,seed[0])
    with observe(app) as (_,contexts):response=client.get('/ggl/',query_string={'season':2026,'tab':tab})
    assert response.status_code==200
    context=contexts[-1]
    if tab=='tabelle':
        assert context['season_ranking'][0]['total_points']==0 and context['season_ranking'][0]['rank']==1
    elif tab=='rennen':assert context['progression_data']['events']==[]
    else:assert context['current_stats']['total_points']==0
