"""A-135/A-136: real document permissions/DB/audit with fake Drive metadata only."""
from unittest.mock import Mock, patch
import pytest
from sqlalchemy.exc import SQLAlchemyError
from backend.extensions import db
from backend.models.document import Document
from backend.models.document_policy import DocumentPolicy
from backend.models.member import Member
from backend.models.audit_event import AuditEvent, AuditAction
from backend.services.drive_storage import DriveStorageService as Drive, DriveError, DriveValidationError
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import visibility_data


@pytest.fixture
def action_case(app,document_case,monkeypatch):
    members,documents=document_case
    meta={'club':{'name':'Synthetic.pdf','parents':['archive']},
          'folder':{'parents':['root']},'target':{'parents':['root']},
          'child':{'parents':['target']},'under1':{'parents':['archive']},
          'under2':{'parents':['under1']},'archive':{'parents':['root']}}
    reads=[]
    def get(**kwargs):
        fid=kwargs['fileId'];reads.append(fid)
        def execute():
            value=meta[fid]
            if isinstance(value,Exception):raise value
            return value
        return Mock(execute=execute)
    client=Mock();client.files.return_value.get.side_effect=get
    monkeypatch.setattr(Drive,'_build_drive',lambda:client)
    monkeypatch.setattr(Drive,'assert_is_folder_in_drive',lambda *a:None)
    move=Mock();monkeypatch.setattr(Drive,'_move_drive_file',move)
    return members,documents[0],meta,reads,move


def objects(case):return db.session.get(Member,case[0][3]),db.session.get(Document,case[1])


@pytest.mark.parametrize('target',['archive','under1','under2'])
def test_restore_rejects_archive_and_nested_targets_before_move_or_audit(app,action_case,target):
    c=action_case
    with app.app_context():
        actor,doc=objects(c);doc.drive_parent_id='archive';db.session.commit()
        before=doc.last_seen_at
        with pytest.raises(DriveValidationError,match='ausserhalb'):Drive.restore_document(doc,target,actor)
        assert doc.drive_parent_id=='archive' and doc.last_seen_at==before
        assert AuditEvent.query.count()==0
    c[4].assert_not_called()


@pytest.mark.parametrize('target',['root','target','child'])
def test_restore_outside_archive_preserves_policy_and_emits_restore_only(app,action_case,target):
    c=action_case
    with app.app_context():
        actor,doc=objects(c);doc.drive_parent_id='archive';db.session.commit()
        policy=db.session.get(DocumentPolicy,'club').snapshot()
        Drive.restore_document(doc,target,actor)
        assert doc.drive_parent_id==target
        assert db.session.get(DocumentPolicy,'club').snapshot()==policy
        events=AuditEvent.query.all();assert [e.action for e in events]==[AuditAction.DOCUMENT_RESTORED]
        c[4].assert_called_once_with('club',target,'archive')


@pytest.mark.parametrize('failure',['cycle','orphan','ambiguous','transport','depth'])
def test_uncertain_restore_target_fails_without_effects(app,action_case,failure):
    c=action_case;meta=c[2]
    if failure=='cycle':meta['target']={'parents':['child']}
    if failure=='orphan':meta['target']={'parents':[]}
    if failure=='ambiguous':meta['target']={'parents':['root','archive']}
    if failure=='transport':meta['target']=RuntimeError('Synthetic transport failure')
    if failure=='depth':
        for n in range(81):meta['deep'+str(n)]={'parents':['deep'+str(n+1)] if n<80 else ['root']}
        meta['target']={'parents':['deep0']}
    with app.app_context():
        actor,doc=objects(c);doc.drive_parent_id='archive';db.session.commit()
        with pytest.raises(DriveError):Drive.restore_document(doc,'target',actor)
        assert doc.drive_parent_id=='archive' and AuditEvent.query.count()==0
    c[4].assert_not_called()
    if failure=='depth':assert len(c[3])==80


def test_nonarchive_source_still_rejected(app,action_case):
    with app.app_context():
        actor,doc=objects(action_case)
        with pytest.raises(DriveError,match='nur'):Drive.restore_document(doc,'target',actor)
        assert AuditEvent.query.count()==0
    action_case[4].assert_not_called()


def test_already_moved_live_file_reconciles_app_once_without_external_move(app,action_case):
    c=action_case;c[2]['club']['parents']=['target']
    with app.app_context():
        actor,doc=objects(c);policy=db.session.get(DocumentPolicy,'club').snapshot()
        Drive.move_document(doc,'target',actor)
        assert doc.drive_parent_id=='target' and doc.last_seen_at is not None
        first_seen=doc.last_seen_at
        events=AuditEvent.query.all();assert [e.action for e in events]==[AuditAction.DOCUMENT_AUTO_SYNCED]
        assert events[0].extra_json['from_folder_id']=='folder' and events[0].extra_json['to_folder_id']=='target'
        Drive.move_document(doc,'target',actor)
        assert doc.last_seen_at==first_seen and AuditEvent.query.count()==1
        assert db.session.get(DocumentPolicy,'club').snapshot()==policy
    c[4].assert_not_called()


def test_consistent_noop_leaves_timestamp_and_audit_untouched(app,action_case):
    c=action_case;c[2]['club']['parents']=['folder']
    with app.app_context():
        actor,doc=objects(c);before=doc.last_seen_at
        Drive.move_document(doc,'folder',actor)
        assert doc.last_seen_at==before and AuditEvent.query.count()==0
    c[4].assert_not_called()


def test_failed_reconciliation_commit_rolls_back_and_does_not_audit(app,action_case):
    c=action_case;c[2]['club']['parents']=['target']
    with app.app_context():
        actor,doc=objects(c)
        with patch.object(db.session,'commit',side_effect=SQLAlchemyError('Synthetic commit failure')):
            with pytest.raises(SQLAlchemyError):Drive.move_document(doc,'target',actor)
        assert db.session.get(Document,c[1]).drive_parent_id=='folder'
        assert AuditEvent.query.count()==0
        db.session.commit()  # Session remains usable.
    c[4].assert_not_called()


@pytest.mark.parametrize('action',['move','restore'])
def test_permission_denial_still_stops_transport(app,action_case,action):
    c=action_case
    with app.app_context():
        doc=db.session.get(Document,c[1]);actor=db.session.get(Member,c[0][1])
        with pytest.raises(DriveValidationError):
            if action=='move':Drive.move_document(doc,'target',actor)
            else:Drive.restore_document(doc,'target',actor)
        assert AuditEvent.query.count()==0
    assert not c[3];c[4].assert_not_called()


def test_real_move_retains_existing_move_audit_and_failure_contract(app,action_case):
    c=action_case;c[2]['club']['parents']=['folder']
    with app.app_context():
        actor,doc=objects(c)
        c[4].side_effect=DriveError('Synthetic move failure')
        with pytest.raises(DriveError):Drive.move_document(doc,'target',actor)
        assert doc.drive_parent_id=='folder' and AuditEvent.query.count()==0
        c[4].side_effect=None;Drive.move_document(doc,'target',actor)
        assert doc.drive_parent_id=='target'
        assert [e.action for e in AuditEvent.query.all()]==[AuditAction.DOCUMENT_MOVED]
