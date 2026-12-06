"""A-030: bounded reads and unchanged visibility/completion contracts."""
from contextlib import contextmanager
from datetime import datetime,timedelta
from unittest.mock import Mock
from sqlalchemy import event as sa_event
import pytest
from backend.extensions import db
from backend.models.event import Event,EventType,EventAudience
from backend.models.member import Member,Role
from backend.models.participation import Participation
from backend.models.rating import EventRating
from backend.services.retro_cleanup import RetroCleanupService as Cleanup
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login


@contextmanager
def queries(app):
    with app.app_context():engine=db.engine
    statements=[]
    def record(conn,cursor,statement,parameters,context,executemany):statements.append(statement.lower().lstrip())
    sa_event.listen(engine,'before_cursor_execute',record)
    try:yield statements
    finally:sa_event.remove(engine,'before_cursor_execute',record)


def history(app,seed,count):
    with app.app_context():
        Participation.query.delete()
        events=[db.session.get(Event,seed[1])]
        for i in range(1,count):
            event=Event(organisator_id=seed[0],datum=datetime.now()-timedelta(days=i+2),season=2026,
                        event_typ=EventType.MONATSESSEN,published=True)
            db.session.add(event);events.append(event)
        events[0].datum=datetime.now()-timedelta(days=2)
        db.session.commit()
        return [e.id for e in events]


@pytest.mark.parametrize('count',[1,21])
def test_snapshot_and_legacy_pair_do_not_query_per_event(app,seed,count):
    ids=history(app,seed,count)
    with queries(app) as snapshot_sql,app.app_context():state=Cleanup.get_cleanup_state(seed[0])
    assert len(snapshot_sql)<=4
    assert [e.id for e in state['open_events']]==ids
    assert state['progress']=={'total':count,'completed':0,'pending':count}
    with queries(app) as pair_sql,app.app_context():
        assert Cleanup.get_progress(seed[0])==state['progress']
        assert [e.id for e in Cleanup.list_open_cleanup_events(seed[0])]==ids
    assert len(pair_sql)<=8
    assert not any(sql.startswith(('insert','update','delete')) for sql in snapshot_sql+pair_sql)
    print(f'events={count}; snapshot_sql={len(snapshot_sql)}; wrapper_pair_sql={len(pair_sql)}')


@pytest.mark.parametrize('response,rated,allow,attendance,completed',[
    (None,False,True,None,False), (False,False,True,None,True),
    (True,False,True,None,False), (True,True,True,None,True),
    (True,False,False,None,True), (True,False,True,False,True),
    (False,False,True,True,False),
])
def test_snapshot_keeps_completion_rules(app,seed,response,rated,allow,attendance,completed):
    history(app,seed,1)
    with app.app_context():
        event=db.session.get(Event,seed[1]);event.allow_ratings=allow
        if response is not None:
            db.session.add(Participation(member_id=seed[0],event_id=event.id,teilnahme=response,
                responded_at=datetime.utcnow(),billbro_attendance=attendance))
        if rated:db.session.add(EventRating(event_id=event.id,participant_id=seed[0],food_rating=3,drinks_rating=3,service_rating=3))
        db.session.commit()
        state=Cleanup.get_cleanup_state(seed[0])
        assert state['progress']=={'total':1,'completed':int(completed),'pending':int(not completed)}
        assert bool(state['open_events']) is (not completed)


def test_join_visibility_and_foreign_rating_do_not_change_queue(app,seed):
    ids=history(app,seed,4)
    with app.app_context():
        owner=db.session.get(Member,seed[0]);owner.role=Role.MEMBER
        owner.beitritt=(datetime.utcnow()-timedelta(days=4)).date()
        foreign=Member(vorname='Foreign',nachname='Rating',email='cleanup-foreign@example.test',passwort_hash='unused')
        db.session.add(foreign);db.session.flush()
        hidden=db.session.get(Event,ids[1]);hidden.audience=EventAudience.BOARD;hidden.organisator_id=foreign.id
        for eid in ids:
            db.session.add(EventRating(event_id=eid,participant_id=foreign.id,food_rating=3,drinks_rating=3,service_rating=3))
        db.session.commit()
        state=Cleanup.get_cleanup_state(seed[0])
        # -2 days and -4 days inclusive; -3 board event and -5 pre-join excluded.
        assert [e.id for e in state['open_events']]==[ids[0],ids[2]]
        assert state['rated_event_ids']==set()
        assert state['progress']=={'total':2,'completed':0,'pending':2}


def test_fresh_snapshot_after_mutation_does_not_reuse_stale_progress(app,seed):
    history(app,seed,1)
    with app.app_context():
        assert Cleanup.get_progress(seed[0])['pending']==1
        db.session.add(Participation(member_id=seed[0],event_id=seed[1],teilnahme=False,responded_at=datetime.utcnow()))
        db.session.commit()
        assert Cleanup.get_progress(seed[0])=={'total':1,'completed':1,'pending':0}
        assert Cleanup.list_open_cleanup_events(seed[0])==[]


def test_cleanup_route_builds_one_snapshot_and_other_pages_skip_progress(app,client,seed,monkeypatch):
    history(app,seed,21);login(client,seed[0])
    snapshot=Mock(wraps=Cleanup.get_cleanup_state);monkeypatch.setattr(Cleanup,'get_cleanup_state',snapshot)
    response=client.get('/events/cleanup');assert response.status_code==200
    assert snapshot.call_count==1
    snapshot.reset_mock()
    assert client.get('/ggl/?tab=tabelle&season=2026').status_code==200
    assert snapshot.call_count==0
    assert client.get('/dashboard/').status_code==200
    assert snapshot.call_count==1
