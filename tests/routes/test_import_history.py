"""A-123: full filenames and native review/delete actions in the import table."""
from html import unescape
import re

import pytest

from backend.extensions import db
from backend.models.accounting import BankStatementImport
from tests.routes.test_booking_values import setup, create
from tests.routes.test_field_errors import Nodes


@pytest.mark.parametrize('filename', [
    'Kontoauszug_' + 'x' * 230 + '.csv',
    'ZKB Kontoauszug mit langen Wörtern und mehreren Abständen.csv',
    'Konto <img src=x> & "Auszug".csv',
])
def test_import_history_keeps_full_name_actions_and_other_tables(app, client, setup, filename):
    with app.app_context():
        create(setup)
        statement = BankStatementImport(fiscal_year_id=setup[1], imported_by=setup[0],
                                       filename=filename, new_count=7, duplicate_count=2)
        db.session.add(statement)
        db.session.commit()
        import_id = statement.id
    response = client.get(f'/accounting/?year={setup[1]}&tab=import')
    assert response.status_code == 200
    # Parse the real consumer, not a copied fragment. No filename truncation/injected tags.
    table = response.text.split('aria-label="Import-Historie"', 1)[1].split('</table>', 1)[0]
    nodes = Nodes(table).nodes
    assert not any(tag == 'img' for tag, attrs in nodes)
    label = re.search(r'<span class="data-table__link-label">(.*?)</span>', table, re.S)
    assert unescape(label[1]) == filename
    classes = next(attrs['class'].split() for tag, attrs in nodes if tag == 'table')
    assert 'accounting-budget-table' in classes and 'data-table--sticky-first' not in classes
    review = next(attrs for tag, attrs in nodes if tag == 'a')
    assert review['href'] == f'/accounting/import/{import_id}/review'
    assert review['aria-label'] == f'Import {filename} prüfen'
    assert 'data-table__link--wrap' in review['class'].split()
    form = next(attrs for tag, attrs in nodes if tag == 'form')
    assert form['method'] == 'POST' and form['action'] == f'/accounting/import/{import_id}/delete'
    assert any(tag == 'input' and attrs.get('name') == 'csrf_token' for tag, attrs in nodes)
    assert '<td>7</td>' in table and '<td>2</td>' in table
    # A populated journal retains its sticky contract.
    assert response.text.count('data-table data-table--sticky-first') == 1


def test_empty_import_history_still_offers_upload_without_table(app, client, setup):
    response = client.get(f'/accounting/?year={setup[1]}&tab=import')
    assert response.status_code == 200
    assert 'Noch keine Kontoauszüge importiert.' in response.text
    assert 'aria-label="Import-Historie"' not in response.text
    assert any(tag == 'input' and attrs.get('id') == 'bank-import-file'
               for tag, attrs in Nodes(response.text).nodes)
