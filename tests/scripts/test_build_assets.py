"""Offline staged build, dependency ordering and explicit failure boundaries."""
import json
from pathlib import Path
import pytest
from scripts import build_assets as builder,check_assets,fingerprint_assets as fp
from tests.scripts.test_check_assets import tree,write,snapshot


@pytest.fixture
def prepared(tree,monkeypatch):
    root,m=tree
    monkeypatch.setattr(fp,'FILES',['css/public.css','css/v2/components.css','js/app.js','js/pwa.js','offline.html'])
    write(root,'static/js/app.js',"const dependency='/"+m['static/js/pwa.js']+"';")
    write(root,'static/js/pwa.js',"const PWA_VERSION = '1.2.3'; const css='/"+m['static/css/public.css']+"';")
    write(root,'static/offline.html','<link href="/'+m['static/css/main-v2.css']+'"><script src="/'+m['static/js/pwa.js']+'"></script>')
    return root,m


def test_dependency_build_then_repeat_is_stable(prepared):
    root,_=prepared
    assert builder.build(root)
    assert check_assets.check(root)==[]
    m=json.loads((root/'static/asset-manifest.json').read_text())
    assert '/'+m['static/js/pwa.js'] in (root/'static/js/app.js').read_text()
    assert '/'+m['static/js/pwa.js'] in (root/'static/offline.html').read_text()
    assert (root/m['static/offline.html']).read_bytes()==(root/'static/offline.html').read_bytes()
    before=snapshot(root);assert builder.build(root)==[];assert snapshot(root)==before


def test_source_and_version_change_update_all_outputs(prepared):
    root,old=prepared;builder.build(root)
    write(root,'static/css/v2/tokens.css','/* changed tokens */\n')
    write(root,'static/css/public.css','/* changed public */\n')
    assert builder.build(root,'2.3.4')
    assert check_assets.check(root)==[]
    m=json.loads((root/'static/asset-manifest.json').read_text())
    assert m['static/css/main-v2.css']!=old['static/css/main-v2.css']
    assert m['static/css/public.css']!=old['static/css/public.css']
    assert '2.3.4' in (root/'templates/events/hamburg2026.html').read_text()
    assert '/'+m['static/css/main-v2.css'] in (root/'static/offline.html').read_text()
    assert all((root/t).exists() for t in old.values())
    before=snapshot(root);assert builder.build(root,'2.3.4')==[];assert snapshot(root)==before


@pytest.mark.parametrize('bad',['x','1.2','1.2.3.4','1.2.3\n'])
def test_invalid_version_leaves_original_untouched(prepared,bad):
    root,_=prepared;before=snapshot(root)
    with pytest.raises(ValueError):builder.build(root,bad)
    assert snapshot(root)==before


@pytest.mark.parametrize('missing',['static/sw.js','static/offline.html','static/css/v2/tokens.css'])
def test_missing_inputs_do_not_publish(prepared,missing):
    root,_=prepared;(root/missing).unlink();before=snapshot(root)
    with pytest.raises((ValueError,SystemExit)):builder.build(root)
    assert snapshot(root)==before


def test_bad_manifest_and_unresolvable_reference_do_not_publish(prepared):
    root,_=prepared;write(root,'templates/bad.html','<img src="/static/unknown.12345678.png">');before=snapshot(root)
    with pytest.raises(ValueError,match='Manifestzuordnung'):builder.build(root)
    assert snapshot(root)==before
    write(root,'static/asset-manifest.json','[]');before=snapshot(root)
    with pytest.raises(ValueError,match='Manifest'):builder.build(root)
    assert snapshot(root)==before


def test_cycle_is_rejected_before_publish(prepared):
    root,_=prepared;write(root,'static/js/pwa.js',"const PWA_VERSION = '1.2.3'; const self='/static/js/app.12345678.js';")
    before=snapshot(root)
    with pytest.raises(ValueError,match='Zyklische'):builder.build(root)
    assert snapshot(root)==before


def test_external_manifest_entries_are_preserved(prepared):
    root,_=prepared;write(root,'static/owned.svg','<svg/>')
    import hashlib
    target='static/owned.'+hashlib.sha256(b'<svg/>').hexdigest()[:8]+'.svg';write(root,target,'<svg/>')
    p=root/'static/asset-manifest.json';m=json.loads(p.read_text());m['static/owned.svg']=target;write(root,'static/asset-manifest.json',json.dumps(m))
    builder.build(root);assert json.loads(p.read_text())['static/owned.svg']==target
    assert (root/target).read_bytes()==b'<svg/>'


def test_concurrent_source_change_aborts_copyback(prepared,monkeypatch):
    root,_=prepared;original=builder.staged_build;before=snapshot(root)
    def concurrent(stage,version):
        original(stage,version);write(root,'static/css/public.css','user concurrent change')
    monkeypatch.setattr(builder,'staged_build',concurrent)
    with pytest.raises(ValueError,match='während Build geändert'):builder.build(root)
    expected=dict(before);expected['static/css/public.css']=b'user concurrent change';assert snapshot(root)==expected


def test_symlink_is_rejected_without_following_it(prepared):
    root,_=prepared;(root/'static/link').symlink_to(root/'templates/base.html')
    with pytest.raises(ValueError,match='Symlink'):builder.build(root)


def test_copyback_failure_is_retryable_but_not_claimed_atomic(prepared,monkeypatch):
    root,_=prepared;original=builder.shutil.copyfile;copies=[]
    def fail(src,dst,*args,**kwargs):
        if Path(dst).is_relative_to(root):
            copies.append(dst)
            if len(copies)==2:raise OSError('Synthetic publish failure')
        return original(src,dst,*args,**kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(builder.shutil,'copyfile',fail)
        with pytest.raises(OSError,match='Synthetic'):builder.build(root)
    builder.build(root);assert check_assets.check(root)==[];assert builder.build(root)==[]


def test_cli_success_and_error(prepared,capsys):
    root,_=prepared;assert builder.main(['--root',str(root)])==0
    assert 'erfolgreich' in capsys.readouterr().out
    assert builder.main(['--root',str(root),'--version','bad'])==1
    assert 'fehlgeschlagen' in capsys.readouterr().out
