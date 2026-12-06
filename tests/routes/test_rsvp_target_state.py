"""A-138: serial explicit RSVP requests, real CSRF and failure boundaries."""
from contextlib import contextmanager
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import pytest
from flask import session
from flask_wtf.csrf import generate_csrf
from sqlalchemy import event as sa_event
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.datastructures import MultiDict
from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from backend.models.audit_event import AuditEvent, AuditAction
from backend.services.ggl_rules import GGLService
from backend.services.security import SecurityService
from tests.routes.test_event_visibility import visibility_data, login
from tests.services.test_audit_failure_boundary import failed_audit


@pytest.fixture
def rsvp_case(app,client,visibility_data):
    members,events=visibility_data
    login(client,members[1]);app.config['WTF_CSRF_ENABLED']=True
    with app.test_request_context():signed=generate_csrf();raw=session['csrf_token']
    with client.session_transaction() as state:state['csrf_token']=raw
    return members[1],events[1],signed,members,events


def post(client,case,value,*,ajax=True,**extra):
    return client.post(f'/events/{case[1]}/rsvp',data={'csrf_token':case[2],'teilnahme':value},
        headers={'X-Requested-With':'XMLHttpRequest'} if ajax else {},**extra)


def seed_part(app,case,value,responded=True):
    with app.app_context():
        row=Participation(member_id=case[0],event_id=case[1],teilnahme=value,
            responded_at=datetime(2026,1,1) if responded else None,
            guess_bill_amount_rappen=12345,billbro_attendance=True)
        db.session.add(row);db.session.commit()


def state(app,case):
    with app.app_context():
        rows=Participation.query.order_by(Participation.id).all()
        return ([(p.id,p.teilnahme,p.responded_at,p.updated_at,p.guess_bill_amount_rappen,
                  p.billbro_attendance,p.rank,p.points) for p in rows],
                [(a.action,a.entity_id,a.extra_json,a.at) for a in AuditEvent.query.order_by(AuditEvent.id)])


@contextmanager
def statements(app):
    with app.app_context():engine=db.engine
    sql=[]
    def capture(conn,cursor,statement,*args):sql.append(statement.lstrip().upper())
    sa_event.listen(engine,'before_cursor_execute',capture)
    try:yield sql
    finally:sa_event.remove(engine,'before_cursor_execute',capture)


@pytest.mark.parametrize('initial',['missing',None,False,True])
@pytest.mark.parametrize('desired',['true','false'])
def test_explicit_choice_replay_and_later_change(app,client,rsvp_case,initial,desired):
    c=rsvp_case
    if initial!='missing':seed_part(app,c,initial)
    response=post(client,c,desired)
    assert response.status_code==200 and response.json['teilnahme'] is (desired=='true')
    saved=state(app,c);assert len(saved[0])==1 and saved[0][0][2] is not None
    if initial!='missing':assert saved[0][0][4:6]==(12345,True)
    if len(saved[1]):
        assert saved[1][-1][0]==AuditAction.RSVP_UPDATE
        assert saved[1][-1][2]['action']=='set' and saved[1][-1][2]['teilnahme'] is (desired=='true')
    with statements(app) as sql,patch.object(GGLService,'refresh_event_points') as refresh,patch.object(db.session,'commit') as commit:
        again=post(client,c,desired)
        assert again.status_code==200 and again.json['teilnahme'] is (desired=='true')
        refresh.assert_not_called();commit.assert_not_called()
    assert not any(s.startswith(('INSERT','UPDATE','DELETE')) for s in sql)
    assert state(app,c)==saved
    opposite='false' if desired=='true' else 'true'
    assert post(client,c,opposite).json['teilnahme'] is (opposite=='true')
    changed=state(app,c);assert changed[0][0][1] is (opposite=='true')
    assert len(changed[1])==len(saved[1])+1 and changed[0][0][2]!=saved[0][0][2]


@pytest.mark.parametrize('desired',['true','false'])
def test_legacy_bool_without_response_time_is_acknowledged_once(app,client,rsvp_case,desired):
    c=rsvp_case;seed_part(app,c,desired=='true',responded=False)
    assert post(client,c,desired).status_code==200
    saved=state(app,c);assert saved[0][0][2] and len(saved[1])==1
    assert post(client,c,desired).status_code==200 and state(app,c)==saved


@pytest.mark.parametrize('value',[None,'','yes','TRUE','0','null',['true','false']])
@pytest.mark.parametrize('ajax',[False,True])
def test_invalid_or_missing_choice_never_writes(app,client,rsvp_case,value,ajax):
    c=rsvp_case;seed_part(app,c,True);before=state(app,c)
    data=MultiDict([('csrf_token',c[2])])
    if isinstance(value,list):
        for item in value:data.add('teilnahme',item)
    elif value is not None:data.add('teilnahme',value)
    with statements(app) as sql:
        response=client.post(f'/events/{c[1]}/rsvp',data=data,headers={'X-Requested-With':'XMLHttpRequest'} if ajax else {})
    assert response.status_code==400
    if ajax:assert response.is_json and response.json['success'] is False
    assert not any(s.startswith(('INSERT','UPDATE','DELETE')) for s in sql)
    assert state(app,c)==before


@pytest.mark.parametrize('referer,endpoint',[('', '/events/'),('https://example.test/dashboard','/dashboard')])
def test_native_return_and_success_message_are_preserved(app,client,rsvp_case,referer,endpoint):
    c=rsvp_case
    response=client.post(f'/events/{c[1]}/rsvp',data={'csrf_token':c[2],'teilnahme':'false'},headers={'Referer':referer})
    assert response.status_code==302 and response.location.startswith(endpoint)
    with client.session_transaction() as value:assert ('success','Teilnahme abgesagt') in value['_flashes']


def test_optional_audit_insert_failure_does_not_flip_on_replay(app,client,rsvp_case):
    c=rsvp_case
    with failed_audit():assert post(client,c,'true').status_code==200
    saved=state(app,c);assert saved[0][0][1] is True and not saved[1]
    with failed_audit():assert post(client,c,'true').status_code==200
    assert state(app,c)==saved


def test_failure_after_business_commit_still_replays_without_mutation(app,client,rsvp_case,monkeypatch):
    c=rsvp_case;audit=Mock(side_effect=RuntimeError('Synthetic postcommit failure'))
    monkeypatch.setattr(SecurityService,'log_audit_event',audit)
    with pytest.raises(RuntimeError):post(client,c,'false')
    saved=state(app,c);assert saved[0][0][1] is False
    assert post(client,c,'false').status_code==200 and state(app,c)==saved
    assert audit.call_count==1


def test_failed_commit_rolls_back_and_retry_sets_same_choice(app,client,rsvp_case):
    c=rsvp_case;seed_part(app,c,False);before=state(app,c)
    with patch.object(db.session,'commit',side_effect=SQLAlchemyError('Synthetic commit')):
        with pytest.raises(SQLAlchemyError):post(client,c,'true')
    assert state(app,c)==before
    assert post(client,c,'true').json['teilnahme'] is True


def test_failed_point_refresh_rolls_back_all_pending_changes(app,client,rsvp_case,monkeypatch):
    c=rsvp_case;seed_part(app,c,False)
    with app.app_context():db.session.get(Event,c[1]).rechnungsbetrag_rappen=10000;db.session.commit()
    before=state(app,c)
    def failed_refresh(event):
        Participation.query.filter_by(member_id=c[0],event_id=c[1]).one().points=999
        db.session.flush();raise RuntimeError('Synthetic point failure')
    monkeypatch.setattr(GGLService,'refresh_event_points',failed_refresh)
    with pytest.raises(RuntimeError):post(client,c,'true')
    assert state(app,c)==before


@pytest.mark.parametrize('gate',['csrf','login','private','finalized'])
def test_existing_guards_prevent_mutation(app,client,rsvp_case,gate):
    c=rsvp_case;seed_part(app,c,True);before=state(app,c)
    path=f'/events/{c[1]}/rsvp';data={'csrf_token':c[2],'teilnahme':'false'}
    if gate=='csrf':data.pop('csrf_token')
    if gate=='login':
        with client.session_transaction() as value:value.pop('_user_id',None)
    if gate=='private':path=f'/events/{c[4][2]}/rsvp'
    if gate=='finalized':
        with app.app_context():db.session.get(Event,c[1]).gesamtbetrag_rappen=10000;db.session.commit()
    response=client.post(path,data=data,headers={'X-Requested-With':'XMLHttpRequest'})
    assert response.status_code=={'csrf':400,'login':302,'private':403,'finalized':409}[gate]
    assert state(app,c)==before


def test_old_unlabelled_request_does_not_create_a_participation(app,client,rsvp_case):
    c=rsvp_case
    response=client.post(f'/events/{c[1]}/rsvp',data={'csrf_token':c[2]},headers={'X-Requested-With':'XMLHttpRequest'})
    assert response.status_code==400 and response.is_json
    assert state(app,c)==([],[])
