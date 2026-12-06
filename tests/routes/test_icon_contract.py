"""Shared decorative icon contract and template compilation across consumers."""
from pathlib import Path
from html.parser import HTMLParser
from types import SimpleNamespace
import pytest
from flask import render_template_string
from jinja2 import nodes


class SVG(HTMLParser):
    def __init__(self,html):
        super().__init__();self.svg=[];self.use=[];self.feed(html)
    def handle_starttag(self,tag,attrs):
        if tag=='svg':self.svg.append(dict(attrs))
        if tag=='use':self.use.append(dict(attrs))


@pytest.mark.parametrize('invocation,classes',[("lucide_icon('check')",'icon'),
    ("lucide_icon('check', 'icon icon--sm')",'icon icon--sm'),
    ("lucide_icon(symbol_id='check', icon_class='icon icon--lg')",'icon icon--lg')])
def test_shared_macro_preserves_default_positional_and_keyword_contract(app,invocation,classes):
    with app.test_request_context('/'):
        html=render_template_string("{% from 'partials/_lucide_icon.html' import lucide_icon %}{{ "+invocation+" }}")
    result=SVG(html)
    assert result.svg==[{'class':classes,'viewbox':'0 0 24 24','fill':'none','stroke':'currentColor','stroke-width':'2','aria-hidden':'true'}]
    assert result.use==[{'href':'/static/icons/lucide-sprite.072ce5e4.svg#check'}]


def test_icon_parameters_are_escaped_without_extra_svg_attributes_or_markup(app):
    with app.test_request_context('/'):
        html=render_template_string("{% from 'partials/_lucide_icon.html' import lucide_icon %}{{ lucide_icon(symbol, classes) }}",
            symbol='check\"><script>alert(1)</script>',classes='icon\" onload=\"alert(1)')
    result=SVG(html)
    assert len(result.svg)==len(result.use)==1
    assert 'onload' not in result.svg[0] and '<script>' not in html
    assert '&lt;script&gt;' in html


def test_all_templates_compile_and_only_shared_source_defines_the_macro(app):
    definitions=[];consumers=[]
    root=(Path(app.root_path)/app.template_folder).resolve()
    for path in sorted(root.rglob('*.html')):
        relative=path.relative_to(root).as_posix()
        ast=app.jinja_env.parse(path.read_text())
        app.jinja_env.get_template(relative)
        if any(n.name=='lucide_icon' for n in ast.find_all(nodes.Macro)):definitions.append(relative)
        if any(n.template.value=='partials/_lucide_icon.html' for n in ast.find_all(nodes.FromImport) if isinstance(n.template,nodes.Const)):
            consumers.append(relative)
    assert definitions==['partials/_lucide_icon.html']
    assert {'events/detail.html','accounting/index.html','admin/create_event.html','public/landing.html',
            'member/profile.html','errors/403.html','ggl/index.html'}<=set(consumers)


@pytest.mark.parametrize('name',['events/detail.html','events/index.html','events/cleanup.html'])
def test_event_type_macro_can_call_imported_icon_without_page_context(app,name):
    ast=app.jinja_env.parse(app.jinja_env.loader.get_source(app.jinja_env,name)[0])
    ast.body=[n for n in ast.body if isinstance(n,(nodes.Macro,nodes.FromImport))]
    with app.test_request_context('/'):
        template=app.jinja_env.template_class.from_code(app.jinja_env,app.jinja_env.compile(ast),app.jinja_env.globals,None)
        module=template.make_module()
        result=SVG(str(module.event_type_icon(SimpleNamespace(value='MONATSESSEN'))))
    assert len(result.svg)==1 and result.use[0]['href'].endswith('#utensils')
