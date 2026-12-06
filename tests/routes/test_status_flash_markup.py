"""Real technical/flash markup retains native controls and a named live status."""
from html.parser import HTMLParser

from flask import flash, render_template


class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.nodes = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


def test_technical_status_is_initially_hidden_with_live_region_semantics(logged_in_client):
    response = logged_in_client.get('/member/technical')
    assert response.status_code == 200
    node = next(attrs for _, attrs in Markup(response.text).nodes if attrs.get('id') == 'sw-status')
    assert 'hidden' in node and node['role'] == 'status'
    assert node['aria-live'] == 'polite' and node['aria-atomic'] == 'true'


def test_all_flash_categories_render_native_named_close_buttons_and_escaped_text(app):
    with app.test_request_context('/'):
        for category in ('message', 'info', 'success', 'warning', 'error', 'danger'):
            flash('Synthetic <script> & äöü', category)
        html = render_template('partials/_flash_messages.html')
    nodes = Markup(html).nodes
    buttons = [attrs for tag, attrs in nodes if tag == 'button']
    assert len(buttons) == 6
    assert all(b.get('type') == 'button' and b.get('aria-label') == 'Schliessen' for b in buttons)
    assert all('onclick' not in b and 'onkeydown' not in b for b in buttons)
    assert '<script>' not in html and '&lt;script&gt;' in html
    categories = [attrs['class'] for tag, attrs in nodes if tag == 'div' and attrs.get('class', '').startswith('flash-message ')]
    assert categories == ['flash-message flash-info', 'flash-message flash-info',
                          'flash-message flash-success', 'flash-message flash-warning',
                          'flash-message flash-error', 'flash-message flash-error']
