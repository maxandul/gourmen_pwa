"""UX-1b-3: Seitenkoepfe kommen nur aus dem Makro partials/_page_header.html."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
# Fehlerseiten zeigen zusaetzlich den Fehlercode im Kopf; das Makro selbst
# erzeugt das div.
ALLOWED = {"partials/_page_header.html", "errors/403.html", "errors/404.html", "errors/500.html"}


def test_no_hand_built_page_headers():
    offenders = []
    for path in TEMPLATES.rglob("*.html"):
        rel = path.relative_to(TEMPLATES).as_posix()
        if rel in ALLOWED:
            continue
        if 'class="page-header"' in path.read_text(encoding="utf-8"):
            offenders.append(rel)
    assert offenders == [], f"Seitenkopf ueber page_header-Makro bauen: {offenders}"


def _render(app, source):
    with app.test_request_context("/"):
        return app.jinja_env.from_string(source).render()


def test_empty_action_block_renders_no_action_area(app):
    html = _render(
        app,
        "{% from 'partials/_page_header.html' import page_header %}"
        "{% call page_header('Titel', icon='calendar') %}{% if false %}<a>x</a>{% endif %}{% endcall %}",
    )
    assert "page-header--with-action" not in html
    assert "page-actions" not in html
    assert 'class="page-header__title">' in html


def test_action_and_back_link_and_status(app):
    html = _render(
        app,
        "{% from 'partials/_page_header.html' import page_header %}"
        "{% call page_header('Meine Belege', icon='receipt', back_url='/member/', "
        "back_label='Zurück zu Verein', status='2 offen', heading_id='h') %}"
        "<a class=\"btn btn--primary\" href=\"/neu\">Beleg einreichen</a>{% endcall %}",
    )
    assert "page-header--with-action" in html
    assert 'href="/member/"' in html and "Zurück zu Verein" in html
    assert '<p class="page-header__status">2 offen</p>' in html
    assert 'id="h"' in html
    assert "#receipt" in html
    assert "Meine Belege</h1>" in html
    assert html.index("Meine Belege") < html.index("Beleg einreichen")
