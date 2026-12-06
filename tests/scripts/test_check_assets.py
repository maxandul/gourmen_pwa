"""Asset validation uses isolated temporary trees; never builds or repairs the repo."""
import hashlib
import json
from pathlib import Path
import pytest
from scripts import build_css,check_assets


def write(root,name,text):
    path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8',newline='\n');return path


def fingerprint(root,name,text):
    write(root,name,text);digest=hashlib.sha256(text.encode()).hexdigest()[:8]
    p=Path(name);target=str(p.with_name(f'{p.stem}.{digest}{p.suffix}'))
    write(root,target,text);return target


@pytest.fixture
def tree(tmp_path):
    for name in build_css.SOURCES:write(tmp_path,'static/css/'+name,'/* Synthetic '+name+' */\n')
    values={'static/css/main-v2.css':build_css.build(tmp_path/'static/css'),
            'static/css/public.css':'/* Synthetic public */\n',
            'static/icons/lucide-sprite.svg':'<svg><symbol id="test"/></svg>\n',
            'static/offline.html':'<!doctype html><p>Offline</p>\n',
            'static/js/pwa.js':"const PWA_VERSION = '1.2.3';\n"}
    mapping={name:fingerprint(tmp_path,name,text) for name,text in values.items()}
    write(tmp_path,'static/asset-manifest.json',json.dumps(mapping))
    write(tmp_path,'static/sw.js',"const VERSION = '1.2.3';\nconst STATIC_ASSETS = ["+','.join(repr('/'+t) for t in mapping.values())+"];")
    for name in ('templates/base.html','templates/events/hamburg2026.html'):
        write(tmp_path,name,'<script src="/static/js/pwa.js?v=1.2.3"></script>')
    for source,name in (('static/js/pwa.js','templates/partials/_head_deferred_scripts.html'),
                         ('static/css/main-v2.css','templates/partials/_head_stylesheets.html')):
        write(tmp_path,name,"{{ url_for('static', filename='"+mapping[source].removeprefix('static/')+"') }}")
    write(tmp_path,'static/manifest.json',json.dumps({'icons':[{'src':'/'+mapping['static/icons/lucide-sprite.svg']}]}))
    return tmp_path,mapping


def snapshot(root):return {str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}


def test_clean_tree_and_cli_success_are_read_only(tree,capsys):
    root,_=tree;before=snapshot(root)
    assert check_assets.check(root)==[]
    assert check_assets.main(['--root',str(root)])==0
    assert 'erfolgreich' in capsys.readouterr().out
    assert snapshot(root)==before


@pytest.mark.parametrize('which',['source','target'])
def test_missing_manifest_file(tree,which):
    root,m=tree;name='static/css/public.css' if which=='source' else m['static/css/public.css']
    (root/name).unlink();assert any(name in e and 'Datei fehlt' in e for e in check_assets.check(root))


def test_corrupt_target_has_hash_and_source_errors_without_repair(tree):
    root,m=tree;name=m['static/css/public.css'];write(root,name,'broken bytes')
    before=snapshot(root);errors=check_assets.check(root)
    assert any('Hashname' in e for e in errors) and any('Kopie weicht' in e for e in errors)
    assert snapshot(root)==before


def test_changed_source_is_not_silently_accepted(tree):
    root,_=tree;write(root,'static/css/public.css','changed source')
    assert any('Kopie weicht' in e for e in check_assets.check(root))


def test_crlf_named_lf_content_is_reported_not_waived(tree):
    root,m=tree;source='static/css/public.css';data=(root/source).read_bytes();old=hashlib.sha256(data.replace(b'\n',b'\r\n')).hexdigest()[:8]
    target='static/css/public.'+old+'.css';write(root,target,data.decode());m[source]=target
    write(root,'static/asset-manifest.json',json.dumps(m))
    errors=check_assets.check(root);assert any('CRLF' in e and 'Hashname' in e for e in errors)


@pytest.mark.parametrize('value',['[]','not-json','null'])
def test_invalid_manifest(tree,value):
    root,_=tree;write(root,'static/asset-manifest.json',value)
    assert any('JSON-Objekt' in e for e in check_assets.check(root))


@pytest.mark.parametrize('value',['../secret','static/../../secret','/tmp/secret','static\\secret',None,42])
def test_manifest_path_cannot_escape_static(tree,value):
    root,m=tree;m['static/css/public.css']=value;write(root,'static/asset-manifest.json',json.dumps(m))
    assert any('ungültiger Assetpfad' in e for e in check_assets.check(root))


def test_symlink_outside_static_is_rejected(tree,tmp_path):
    root,m=tree;outside=write(root,'outside.txt','DO NOT READ');link=root/'static/outside.css';link.symlink_to(outside)
    m['static/outside.css']='static/outside.12345678.css';write(root,'static/asset-manifest.json',json.dumps(m))
    assert any('ungültiger Assetpfad' in e for e in check_assets.check(root))


def test_stale_css_and_missing_css_source_are_reported(tree):
    root,_=tree;name='static/css/'+build_css.SOURCES[0];write(root,name,'changed tokens')
    assert any('Bundle veraltet' in e for e in check_assets.check(root))
    (root/name).unlink();assert any('CSS-Quelle fehlt' in e for e in check_assets.check(root))


@pytest.mark.parametrize('name,text,fragment',[
 ('static/js/pwa.js',"const PWA_VERSION = '1.2.4';",'PWA-/SW-Version'),
 ('static/sw.js',"const VERSION = '1.2.3'; const VERSION = '1.2.4';",'genau eine VERSION'),
 ('templates/base.html','<script src="/static/js/pwa.js?v=1.2.4"></script>','versionierte URLs'),
 ('templates/events/hamburg2026.html','<p>Missing versions</p>','versionierte URLs'),
 ('templates/partials/_head_deferred_scripts.html','<p>Missing PWA</p>','zentrale Referenz'),
 ('templates/partials/_head_stylesheets.html','<p>Missing CSS</p>','zentrale Referenz'),
 ('templates/other.html','<img src="/static/missing.png">','Statikziel fehlt'),
 ('static/manifest.json','{"icons":[{"src":"/static/missing.png"}]}','Statikziel fehlt')])
def test_versions_and_concrete_delivery_references(tree,name,text,fragment):
    root,_=tree;write(root,name,text);assert any(fragment in e for e in check_assets.check(root))


def test_existing_but_stale_hash_reference_is_rejected(tree):
    root,_=tree;old=fingerprint(root,'static/css/public.css','old css')
    # Restore current source; leave the old copy so existence alone would pass.
    write(root,'static/css/public.css','/* Synthetic public */\n')
    write(root,'templates/old.html',"{{ url_for('static', filename='"+old.removeprefix('static/')+"') }}")
    assert any('veraltete/nicht zugeordnete' in e for e in check_assets.check(root))


def test_precache_requires_current_core_assets(tree):
    root,_=tree;write(root,'static/sw.js',"const VERSION = '1.2.3'; const STATIC_ASSETS = [];")
    assert sum('Precache-Referenz' in e for e in check_assets.check(root))==4


def test_error_cli_is_read_only_and_nonzero(tree,capsys):
    root,_=tree;(root/'static/manifest.json').unlink();before=snapshot(root)
    assert check_assets.main(['--root',str(root)])==1
    assert 'FEHLER static/manifest.json' in capsys.readouterr().out
    assert snapshot(root)==before


def test_css_bundle_must_match_canonical_builder_bytes(tree):
    root,_=tree;bundle=root/'static/css/main-v2.css'
    bundle.write_bytes(bundle.read_bytes().replace(b'\n',b'\r\n'))
    assert any('Bundle veraltet' in e for e in check_assets.check(root))
