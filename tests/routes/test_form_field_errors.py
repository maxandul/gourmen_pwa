"""Feldfehler tragen eine ID, die app.js mit dem Feld verknuepft (UX-1b-1, A-018)."""
from types import SimpleNamespace


def test_field_errors_macro_renders_error_id(app):
    with app.test_request_context():
        macros = app.jinja_env.get_template('partials/_form_macros.html').module
        field = SimpleNamespace(id='email', errors=['Ungueltige Adresse'])
        html = str(macros.field_errors(field))
    assert 'id="email-error"' in html
    assert 'Ungueltige Adresse' in html


def test_field_errors_macro_renders_nothing_without_errors(app):
    with app.test_request_context():
        macros = app.jinja_env.get_template('partials/_form_macros.html').module
        field = SimpleNamespace(id='email', errors=[])
        assert str(macros.field_errors(field)).strip() == ''
