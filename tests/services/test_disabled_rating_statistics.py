"""A-047: disabled ratings disappear, visits and financial data stay intact."""
import json
from contextlib import contextmanager
from datetime import datetime
import pytest
from sqlalchemy import event as sa_event
from backend.extensions import db
from backend.models.member import Member
from backend.models.event import Event, EventType, EventAudience
from backend.models.participation import Participation, Esstyp
from backend.models.rating import EventRating
from backend.services.monatsessen_stats import get_monatsessen_statistics as statistics, get_landing_restaurant_table
from tests.conftest import auth_id


@pytest.fixture
def visits(app,client):
    with app.app_context():
        members=[Member(vorname=f'Visible{i}',nachname='Synthetic',email=f'visible{i}@example.test',
            passwort_hash='unused',password_changed_at=datetime(2020,1,1)) for i in range(4)]
        db.session.add_all(members);db.session.flush()
        events=[]
        for n in range(3):
            attendees=members if n==0 else [members[0],members[3]] if n==1 else [members[0]]
            share=[1000,2000,10000][n]
            ev=Event(organisator_id=members[1 if n==1 else 0].id,datum=datetime(2020,n+1,1),season=2020,
                event_typ=EventType.MONATSESSEN,published=True,allow_ratings=True,
                restaurant='Shared Bistro' if n<2 else 'Disabled Only',kueche='Italian' if n!=1 else 'French',
                rechnungsbetrag_rappen=share*len(attendees),trinkgeld_rappen=[100,200,900][n])
            db.session.add(ev);db.session.flush();events.append(ev)
            for member in attendees:
                db.session.add(Participation(member_id=member.id,event_id=ev.id,teilnahme=False,
                    billbro_attendance=True,esstyp=Esstyp.NORMAL,calculated_share_rappen=share))
        for member in members[:3]:
            db.session.add(EventRating(event_id=events[0].id,participant_id=member.id,food_rating=5,
                highlights='PRIVATE_RATING_ONLY'))
        db.session.add(EventRating(event_id=events[1].id,participant_id=members[3].id,
            food_rating=3,drinks_rating=3,service_rating=3,highlights='PRIVATE_RATING_ONLY'))
        db.session.add(EventRating(event_id=events[2].id,participant_id=members[0].id,
            food_rating=2,drinks_rating=2,service_rating=None,highlights='PRIVATE_RATING_ONLY'))
        db.session.commit();ids=[ev.id for ev in events];mids=[m.id for m in members]
    with client.session_transaction() as session:
        session['_user_id']=auth_id(client,mids[0]);session['_fresh']=True
    return ids,mids


def stats(app,case,*,member=None,year=2020,organizer=None):
    with app.app_context():
        return statistics(now=datetime(2026,1,1),season_year=year,organizer_id=organizer,
            current_member_id=member or case[1][0])


def financial(context):
    result={key:value for key,value in context.items() if key not in ['charts_json','record_best_rated','record_worst_rated']}
    result['record_max_tip']={key:value for key,value in result['record_max_tip'].items() if key!='overall_avg'}
    result['charts_json']={key:value for key,value in context['charts_json'].items() if key not in ['restaurantRatings','organizerRatings']}
    return result


def stored(app):
    with app.app_context():
        return [tuple(getattr(row,col.name) for col in row.__table__.columns)
            for model in [EventRating,Participation] for row in model.query.order_by(model.id)]


def flags(app,ids,enabled):
    with app.app_context():
        for eid in ids:db.session.get(Event,eid).allow_ratings=enabled
        db.session.commit()


@contextmanager
def readonly_sql(app):
    with app.app_context():engine=db.engine
    sql=[]
    def record(conn,cursor,statement,*args):sql.append(statement.lstrip().upper())
    sa_event.listen(engine,'before_cursor_execute',record)
    try:yield
    finally:sa_event.remove(engine,'before_cursor_execute',record)
    assert not any(statement.startswith(('INSERT','UPDATE','DELETE')) for statement in sql)


def test_disable_shared_visit_and_unique_restaurant_then_restore(app,client,visits):
    ids,mids=visits;before=stats(app,visits);rows=stored(app)
    assert before['charts_json']['restaurantRatings'][0]['overall_avg']==4.5
    for eid in [ids[0],ids[2]]:assert client.post(f'/events/{eid}/ratings/disable').status_code==302
    with readonly_sql(app):after=stats(app,visits)
    ratings=after['charts_json']['restaurantRatings']
    assert ratings==[dict(restaurant='Shared Bistro',overall_avg=3,food_avg=3,drinks_avg=3,service_avg=3,
        count=1,category_counts=dict(food=1,drinks=1,service=1))]
    assert after['charts_json']['organizerRatings']['values']==[3]
    assert len(after['charts_json']['organizerRatings']['labels'])==1
    assert after['record_best_rated'] is None and after['record_worst_rated'] is None
    assert after['record_max_tip']['restaurant']=='Disabled Only' and after['record_max_tip']['overall_avg'] is None
    assert financial(after)==financial(before) and stored(app)==rows
    for eid in [ids[0],ids[2]]:assert client.post(f'/events/{eid}/ratings/enable').status_code==302
    assert stats(app,visits)==before and stored(app)==rows


def test_all_disabled_keeps_events_and_financial_metrics_without_rating_zeros(app,visits):
    before=stats(app,visits);rows=stored(app);flags(app,visits[0],False)
    with readonly_sql(app):after=stats(app,visits)
    assert after['count_past_monatsessen']==after['count_billbro_monatsessen']==3
    assert after['charts_json']['restaurantRatings']==[]
    assert after['charts_json']['organizerRatings']==dict(labels=[],values=[])
    assert after['record_best_rated'] is None and after['record_worst_rated'] is None
    assert after['record_max_tip']['overall_avg'] is None
    assert financial(after)==financial(before) and stored(app)==rows


@pytest.mark.parametrize('organizer_index,expected_visits,expected_ratings',[(0,2,0),(1,1,1),(None,3,1)])
def test_existing_year_and_organizer_filters_apply_to_both_metrics(app,visits,organizer_index,expected_visits,expected_ratings):
    flags(app,[visits[0][0],visits[0][2]],False)
    organizer=visits[1][organizer_index] if organizer_index is not None else None
    context=stats(app,visits,organizer=organizer)
    assert context['count_past_monatsessen']==expected_visits
    assert len(context['charts_json']['restaurantRatings'])==expected_ratings
    assert stats(app,visits,year=2021,organizer=organizer) is None


@pytest.mark.parametrize('private_enabled',[False,True])
def test_board_visibility_and_flag_are_independent(app,visits,private_enabled):
    ids,mids=visits
    with app.app_context():
        private=db.session.get(Event,ids[2]);private.audience=EventAudience.BOARD;private.allow_ratings=private_enabled
        db.session.get(Event,ids[0]).allow_ratings=False;db.session.commit()
    reader=stats(app,visits,member=mids[3]);owner=stats(app,visits,member=mids[0])
    assert reader['count_past_monatsessen']==2 and owner['count_past_monatsessen']==3
    assert [r['restaurant'] for r in reader['charts_json']['restaurantRatings']]==['Shared Bistro']
    assert len(owner['charts_json']['restaurantRatings'])==(2 if private_enabled else 1)
    assert reader['record_max_tip']['restaurant']=='Shared Bistro'


def test_actual_stats_json_api_and_public_list_share_enabled_selection(app,client,visits):
    ids,mids=visits;rows=stored(app);flags(app,[ids[0],ids[2]],False)
    with readonly_sql(app):
        response=client.get('/events/?tab=stats&year=2020')
        assert response.status_code==200
        match=response.text.split('<script type="application/json" id="events-monatsessen-charts-data">',1)[1].split('</script>',1)[0]
        charts=json.loads(match)
        assert [r['restaurant'] for r in charts['restaurantRatings']]==['Shared Bistro']
        assert charts['restaurantRatings'][0]['count']==1
        assert 'Disabled Only' in charts['avgShareTrend']['restaurants']
        assert len(charts['avgShareTrend']['values'])==3
        assert client.get(f'/ratings/event/{ids[0]}/ratings/api').status_code==403
        detail=client.get(f'/events/{ids[0]}?tab=ratings')
        assert detail.status_code==200 and 'PRIVATE_RATING_ONLY' not in detail.text
        public=app.test_client().get('/restaurants')
        assert public.status_code==200 and 'Disabled Only' not in public.text and 'PRIVATE_RATING_ONLY' not in public.text
        with app.app_context():
            public_rows=get_landing_restaurant_table(datetime(2026,1,1))[0]
            assert len(public_rows)==1 and public_rows[0]['count']==1 and public_rows[0]['overall_avg']==3
    assert stored(app)==rows
