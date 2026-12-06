"""Actual action templates and POST services with real CSRF; no external effects."""
import pytest
from flask import session
from flask_wtf.csrf import generate_csrf
from backend.extensions import db
from backend.models.document import Document
from backend.models.audit_event import AuditEvent, AuditAction
from backend.services.drive_storage import DriveStorageService as Drive
from tests.services.test_document_actions import action_case
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import visibility_data, login
from tests.routes.test_field_errors import Nodes


@pytest.mark.parametrize('surface',['folder','detail'])
@pytest.mark.parametrize('archived',[False,True])
def test_action_dialogs_describe_full_filename_and_each_trigger(app,client,document_case,monkeypatch,surface,archived):
    members,docs=document_case;login(client,members[3])
    name='A long Ä-name <b> & "quoted".pdf'
    monkeypatch.setattr(Drive,'fetch_drive_filename',lambda doc:name)
    listing=Drive.list_folder
    def named_listing(folder):
        result=listing(folder)
        for item in result.files:item.name=name;item.document_under_archive=archived
        return result
    monkeypatch.setattr(Drive,'list_folder',named_listing)
    monkeypatch.setattr(Drive,'document_is_under_archive',lambda doc:archived)
    response=client.get('/docs/folder/folder' if surface=='folder' else f'/docs/file/{docs[0]}')
    assert response.status_code==200 and '&lt;b&gt;' in response.text
    nodes=Nodes(response.text).nodes
    for action in ['rename','move','archive','restore']:
        dialog=[a for tag,a in nodes if tag=='dialog' and a.get('id')=='drive-quick-'+action+'-dialog']
        assert len(dialog)==1
        assert dialog[0]['aria-describedby']=='drive-quick-'+action+'-filename'
        described=[a for tag,a in nodes if a.get('id')==dialog[0]['aria-describedby']]
        assert len(described)==1 and 'data-drive-quick-filename' in described[0]
        triggers=[a for tag,a in nodes if 'data-drive-quick-'+action in a]
        if action in ['rename','move', 'restore' if archived else 'archive']:
            assert triggers and all(a['data-filename']==name for a in triggers)
        else:assert not triggers
    assert 'name="csrf_token"' in response.text


def token(app,client):
    with app.test_request_context():signed=generate_csrf();raw=session['csrf_token']
    with client.session_transaction() as state:state['csrf_token']=raw
    return signed


@pytest.mark.parametrize('target',['archive','under2'])
def test_restore_post_uses_target_guard_and_returns_to_safe_local_context(app,client,action_case,target):
    c=action_case;login(client,c[0][3]);csrf=token(app,client)
    with app.app_context():db.session.get(Document,c[1]).drive_parent_id='archive';db.session.commit()
    response=client.post(f'/docs/file/{c[1]}/restore',data={'csrf_token':csrf,'target_folder_id':target,'next':'/docs/folder/archive?view=list#files'})
    assert response.status_code==302 and response.location=='/docs/folder/archive?view=list#files'
    with client.session_transaction() as state:
        assert any('ausserhalb' in message for category,message in state.get('_flashes',[]))
    with app.app_context():
        assert db.session.get(Document,c[1]).drive_parent_id=='archive' and AuditEvent.query.count()==0
    c[4].assert_not_called()


def test_move_post_reconciles_stale_app_parent_and_keeps_safe_return(app,client,action_case):
    c=action_case;c[2]['club']['parents']=['target'];login(client,c[0][3]);csrf=token(app,client)
    response=client.post(f'/docs/file/{c[1]}/move',data={'csrf_token':csrf,'new_parent_id':'target','next':'/docs/folder/target?view=list#files'})
    assert response.status_code==302 and response.location=='/docs/folder/target?view=list#files'
    with app.app_context():
        assert db.session.get(Document,c[1]).drive_parent_id=='target'
        assert [event.action for event in AuditEvent.query.all()]==[AuditAction.DOCUMENT_AUTO_SYNCED]
    c[4].assert_not_called()
