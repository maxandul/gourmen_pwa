"""A-126/A-128: all actual picker consumers render the accessible loading shell."""
import pytest
from tests.routes.test_document_access import document_case
from tests.routes.test_event_visibility import visibility_data, login
from tests.routes.test_field_errors import Nodes


@pytest.mark.parametrize('surface', ['index', 'folder', 'detail'])
def test_picker_shell_on_every_consumer(app, client, document_case, surface):
    members, documents = document_case
    login(client, members[1])
    path = {'index': '/docs/', 'folder': '/docs/folder/folder',
            'detail': f'/docs/file/{documents[0]}'}[surface]
    response = client.get(path)
    assert response.status_code == 200
    nodes = Nodes(response.text).nodes
    dialog = [attrs for tag, attrs in nodes if tag == 'dialog' and attrs.get('id') == 'docs-folder-picker-dialog']
    assert len(dialog) == 1 and dialog[0]['aria-labelledby'] == 'docs-folder-picker-title'
    status = [attrs for tag, attrs in nodes if 'data-docs-folder-picker-status' in attrs]
    assert len(status) == 1 and status[0]['role'] == 'status' and status[0]['aria-atomic'] == 'true'
    retry = [attrs for tag, attrs in nodes if 'data-docs-folder-picker-retry' in attrs]
    assert len(retry) == 1 and retry[0]['type'] == 'button' and 'hidden' in retry[0]
    assert len([attrs for tag, attrs in nodes if 'data-docs-folder-picker-tree' in attrs]) == 1
    scripts = [attrs['src'] for tag, attrs in nodes if tag == 'script' and 'docs-folder-picker.js' in attrs.get('src', '')]
    assert len(scripts) == 1 and scripts[0].endswith('?v=3.16.85')
