"""A-132: real page states and A-131 privacy-filtered multipage transport."""
from unittest.mock import Mock
import pytest
from backend.services.document_browser import DocumentBrowserService as Browser
from backend.services.drive_storage import DriveStorageService as Drive, DriveError, SearchResults, SearchHit
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import visibility_data, login
from tests.services.test_document_search import transport, file
from tests.routes.test_field_errors import Nodes

original_search = Drive.search_files


@pytest.mark.parametrize('surface', ['/docs/', '/docs/folder/folder'])
@pytest.mark.parametrize('state', ['idle','short','error','empty','limited-empty','found','limited-found'])
def test_search_states_are_distinct_and_preserve_query(app, client, document_case, monkeypatch, surface, state):
    members,_=document_case;login(client,members[1])
    hits=SearchResults(limited=state.startswith('limited'))
    if state.endswith('found'):hits.append(SearchHit('club','<b>Visible & safe</b>','application/pdf','folder',[]))
    search=Mock(return_value=hits)
    if state=='error':search.side_effect=DriveError('PRIVATE-TRANSPORT-DETAIL')
    monkeypatch.setattr(Browser,'search',search)
    query='' if state=='idle' else 'x' if state=='short' else '<b>query</b>'
    response=client.get(surface,query_string={'q':query})
    assert response.status_code==200 and response.headers['Cache-Control']=='private, no-store'
    inputs=[a for tag,a in Nodes(response.text).nodes if tag=='input' and a.get('name')=='q']
    assert inputs[0]['value']==query
    assert ('Bitte gib mindestens zwei Zeichen' in response.text)==(state=='short')
    assert ('Die Suche konnte gerade nicht' in response.text)==(state=='error')
    assert ('Die Suche wurde begrenzt.' in response.text)==state.startswith('limited')
    assert ('Keine Treffer' in response.text)==(state=='empty')
    assert 'PRIVATE-TRANSPORT-DETAIL' not in response.text
    assert ('&lt;b&gt;Visible &amp; safe&lt;/b&gt;' in response.text)==state.endswith('found')
    if state in ['idle','short']:search.assert_not_called()
    else:
        search.assert_called_once()
        assert search.call_args.kwargs['scope_folder_id']==(None if surface=='/docs/' else 'folder')
    if state!='idle':assert 'Zurücksetzen' in response.text


@pytest.mark.parametrize('surface', ['/docs/', '/docs/folder/folder'])
def test_later_visible_result_survives_first_fifty_hidden_candidates(app, client, document_case, transport, monkeypatch, surface):
    members,_=document_case;login(client,members[1])
    monkeypatch.setattr(Drive,'search_files',original_search)
    transport.pages[None]=dict(files=[file('unclassified'+str(n),'secret-folder') for n in range(50)],nextPageToken='p2')
    transport.pages['p2']=dict(files=[file('club')])
    response=client.get(surface,query_string={'q':'File'})
    assert response.status_code==200 and 'File club' in response.text
    assert 'unclassified' not in response.text and 'secret-folder' not in response.text
    assert transport.gets==['folder'] and len(transport.lists)==2
    assert 'Die Suche wurde begrenzt.' not in response.text


def test_scope_denial_and_login_stop_transport(app, client, document_case, transport, monkeypatch):
    members,_=document_case;monkeypatch.setattr(Drive,'search_files',original_search)
    assert client.get('/docs/?q=test').status_code==302
    login(client,members[1])
    assert client.get('/docs/folder/secret-folder?q=test').status_code==403
    assert not transport.lists and not transport.gets


def test_event_bound_and_board_hits_remain_hidden_in_actual_transport(app, client, document_case, transport, monkeypatch):
    members,_=document_case;login(client,members[1]);monkeypatch.setattr(Drive,'search_files',original_search)
    transport.pages[None]=dict(files=[file('board'),file('event'),file('unknown'),file('club')])
    response=client.get('/docs/?q=test')
    assert 'File club' in response.text
    for marker in ['File board','File event','File unknown']:assert marker not in response.text
    assert transport.gets==['folder']
