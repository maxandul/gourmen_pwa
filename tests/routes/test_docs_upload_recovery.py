"""A-127: request-local upload correction, real CSRF/permission gates, no Drive."""
from datetime import datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from flask import session
from flask_wtf.csrf import generate_csrf
from backend.extensions import db
from backend.models.event import Event, EventType, EventAudience
from backend.models.member_area_grant import MemberAreaGrant
from backend.services.drive_storage import DriveStorageService as Drive, DriveError, DriveValidationError, DriveQuotaExceededError
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import visibility_data, login
from tests.routes.test_field_errors import Nodes


@pytest.fixture
def upload_case(app, client, document_case, visibility_data, monkeypatch):
    members, docs = document_case
    with app.app_context():
        db.session.add(MemberAreaGrant(member_id=members[1], scope='documents_manage', granted_by=members[3]))
        db.session.commit()
    login(client, members[1])
    with app.test_request_context():
        token = generate_csrf(); raw = session['csrf_token']
    with client.session_transaction() as state:
        state['csrf_token'] = raw
    monkeypatch.setattr(Drive, '_build_drive', lambda: pytest.fail('Unexpected Drive transport'))
    service = Mock()
    monkeypatch.setattr(Drive, 'upload_document', service)
    return dict(members=members, events=visibility_data[1], token=token, service=service)


def values(case, **extra):
    return dict(csrf_token=case['token'], title='  Äpfel <b> & "Test"  ', drive_folder_id='folder',
                drive_folder_label='Ablage <b> & "Ordner"', event_id=str(case['events'][0]), **extra)


def attributes(response, tag, key, value):
    return [attrs for name, attrs in Nodes(response.text).nodes if name == tag and attrs.get(key) == value]


def assert_recovery(response, case, *, folder='folder', status=422):
    assert response.status_code == status and 'Location' not in response.headers
    assert response.headers['Cache-Control'] == 'private, no-store'
    assert attributes(response, 'dialog', 'id', 'docs-upload-modal')[0]['data-reopen'] == 'true'
    assert attributes(response, 'input', 'name', 'title')[0]['value'] == '  Äpfel <b> & "Test"  '
    assert attributes(response, 'input', 'name', 'drive_folder_id')[0]['value'] == folder
    selected = attributes(response, 'option', 'value', str(case['events'][0]))
    assert len(selected) == 1 and 'selected' in selected[0]
    assert 'Wähle die Datei erneut aus' in response.text
    file_attrs = attributes(response, 'input', 'id', 'docs-upload-file')[0]
    assert 'value' not in file_attrs and file_attrs['aria-describedby'] == 'docs-upload-error docs-upload-reselect'
    assert '&lt;b&gt;' in response.text
    assert attributes(response, 'p', 'id', 'docs-upload-error')[0]['role'] == 'alert'
    assert attributes(response, 'input', 'name', 'csrf_token')[0]['value']


@pytest.mark.parametrize('empty_part', [False, True])
def test_missing_file_keeps_values_and_has_no_transport_or_session_draft(app, client, upload_case, empty_part):
    case = upload_case; data = values(case)
    if empty_part: data['file'] = (BytesIO(b''), '')
    response = client.post('/docs/upload', data=data)
    assert_recovery(response, case)
    assert attributes(response, 'input', 'id', 'docs-upload-file')[0]['aria-invalid'] == 'true'
    assert attributes(response, 'input', 'name', 'drive_folder_label')[0]['value'] == data['drive_folder_label']
    case['service'].assert_not_called()
    with client.session_transaction() as state:
        text = str(dict(state)); assert data['title'] not in text and data['drive_folder_label'] not in text


def test_missing_folder_keeps_other_values_without_replacing_it_with_root(client, upload_case):
    case = upload_case; data = values(case); data.update(drive_folder_id='', file=(BytesIO(b'synthetic'), 'test.pdf'))
    response = client.post('/docs/upload', data=data)
    assert_recovery(response, case, folder='')
    assert 'Kein Zielordner gewählt.' in response.text
    assert attributes(response, 'dialog', 'id', 'docs-upload-modal')[0]['data-default-folder-id'] == ''
    case['service'].assert_not_called()


@pytest.mark.parametrize('error', [DriveValidationError('Synthetic validation'), DriveQuotaExceededError('Synthetic quota'), DriveError('PRIVATE-TRANSPORT-DETAIL')])
def test_known_service_failure_keeps_form_and_manual_retry_succeeds(client, upload_case, error):
    case = upload_case; data = values(case); data['file'] = (BytesIO(b'synthetic-one'), 'test.pdf')
    case['service'].side_effect = error
    response = client.post('/docs/upload', data=data)
    assert_recovery(response, case, status=422 if isinstance(error, DriveValidationError) else 503)
    assert 'PRIVATE-TRANSPORT-DETAIL' not in response.text
    assert case['service'].call_count == 1
    case['service'].side_effect = None
    case['service'].return_value = SimpleNamespace(drive_file_id='synthetic-result')
    data = values(case); data['file'] = (BytesIO(b'synthetic-two'), 'test.pdf')
    response = client.post('/docs/upload', data=data)
    assert response.status_code == 302 and response.location == '/docs/folder/folder'
    assert case['service'].call_count == 2
    call = case['service'].call_args.kwargs
    assert call['filename_stem'] == 'Äpfel <b> & "Test"'
    assert call['file_stream'].read() == b'synthetic-two'
    assert call['event_id'] == case['events'][0] and call['drive_folder_id'] == 'folder'


@pytest.mark.parametrize('missing_file', [False, True])
@pytest.mark.parametrize('denial', ['folder', 'event'])
def test_forbidden_folder_or_event_never_echoes_or_transports(client, upload_case, missing_file, denial):
    case = upload_case; data = values(case)
    if not missing_file: data['file'] = (BytesIO(b'x'), 'test.pdf')
    if denial == 'folder': data['drive_folder_id'] = 'secret-folder'
    else: data['event_id'] = str(case['events'][2])
    response = client.post('/docs/upload', data=data)
    assert response.status_code == 403 and 'data-reopen="true"' not in response.text
    assert data['title'] not in response.text
    case['service'].assert_not_called()


@pytest.mark.parametrize('event', ['abc', '-1', '²', '9'*40, '9'*5000])
def test_invalid_event_stays_a_controlled_bad_request(client, upload_case, event):
    data = values(upload_case); data['event_id'] = event
    assert client.post('/docs/upload', data=data).status_code == 400
    upload_case['service'].assert_not_called()


@pytest.mark.parametrize('gate', ['csrf', 'login', 'feature'])
def test_original_gates_precede_recovery(app, client, upload_case, gate):
    data = values(upload_case)
    if gate == 'csrf': data.pop('csrf_token')
    if gate == 'login':
        with client.session_transaction() as state: state.clear()
    if gate == 'feature': app.config['DRIVE_FEATURE_ENABLED'] = False
    response = client.post('/docs/upload', data=data)
    assert response.status_code == {'csrf': 403, 'login': 302, 'feature': 404}[gate]
    assert 'data-reopen="true"' not in response.text
    upload_case['service'].assert_not_called()


def test_selected_older_event_is_kept_beyond_the_normal_fifty_options(app, client, upload_case):
    case = upload_case
    with app.app_context():
        original = db.session.get(Event, case['events'][0]); original.datum = datetime(2000, 1, 1)
        for n in range(55):
            db.session.add(Event(organisator_id=case['members'][0], datum=datetime(2026, 1, 1)+timedelta(days=n),
                season=2026, event_typ=EventType.MONATSESSEN, audience=EventAudience.ALL, published=True))
        db.session.commit()
    response = client.post('/docs/upload', data=values(case))
    assert_recovery(response, case)
    assert len(attributes(response, 'option', 'value', str(case['events'][0]))) == 1
    assert 'board-past-private-marker' not in response.text


def test_empty_title_still_uses_filename_on_success(client, upload_case):
    data = values(upload_case); data.update(title='', event_id='', file=(BytesIO(b'x'), 'Test.pdf'))
    upload_case['service'].return_value = SimpleNamespace(drive_file_id='synthetic-result')
    response = client.post('/docs/upload', data=data)
    assert response.status_code == 302
    assert upload_case['service'].call_args.kwargs['filename_stem'] == 'Test'
    assert upload_case['service'].call_args.kwargs['event_id'] is None
