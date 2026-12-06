"""Canonical text fingerprints across checkouts, preserving binary/source bytes."""
import hashlib
import json
from pathlib import Path
import pytest
from scripts import asset_bytes,fingerprint_assets as fp,check_assets
from tests.scripts.test_check_assets import tree,write,snapshot


@pytest.mark.parametrize('suffix',['.css','.js','.html','.svg','.CSS'])
def test_text_lf_crlf_equivalence_and_byte_contract(suffix,tmp_path):
    name=tmp_path/('asset'+suffix)
    raw=b'\xef\xbb\xbf <x> \r\nutf8 \xc3\xa4\r\nlast\rbare  '
    expected=b'\xef\xbb\xbf <x> \nutf8 \xc3\xa4\nlast\rbare  '
    assert asset_bytes.canonical_bytes(name,raw)==expected
    assert asset_bytes.canonical_bytes(name,expected)==expected
    name.write_bytes(raw);assert fp.hash_file(name)==hashlib.sha256(expected).hexdigest()[:8]
    assert name.read_bytes()==raw


@pytest.mark.parametrize('suffix',['.png','.ico','.webp','.jpg','.bin','.json',''])
def test_all_other_suffixes_are_byte_exact(suffix,tmp_path):
    name=tmp_path/('binary'+suffix);raw=b'\x00\xff\r\n\r\r\n\xef\xbb\xbf'
    name.write_bytes(raw)
    assert asset_bytes.canonical_bytes(name,raw)==raw
    assert fp.hash_file(name)==hashlib.sha256(raw).hexdigest()[:8]


def prepare(root,crlf):
    sources={'js/example.js':b'const text = "\xc3\xa4";\n// no trim  \n',
             'css/example.css':b'body { color: red; }\n',
             'offline.html':b'<!doctype html>\n<p>Offline</p>',
             'image.svg':b'<svg>\n</svg>\n',
             'image.png':b'\x89PNG\r\n\x00\xff'}
    for name,data in sources.items():
        path=root/'static'/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data.replace(b'\n',b'\r\n') if crlf and name!='image.png' else data)
    write(root,'static/owned.css','/* another builder */')
    write(root,'static/keep.old.css','old fingerprint')
    mapping={'static/owned.css':'static/keep.old.css'}
    write(root,'static/asset-manifest.json',json.dumps(mapping))
    return sources


def test_full_runs_are_checkout_independent_idempotent_and_keep_other_builders(tmp_path,monkeypatch):
    roots=[tmp_path/'lf',tmp_path/'crlf'];out=[]
    for root,crlf in zip(roots,[False,True]):
        sources=prepare(root,crlf);monkeypatch.setattr(fp,'FILES',list(sources))
        original={name:(root/'static'/name).read_bytes() for name in sources}
        fp.main(root);first=snapshot(root);fp.main(root);assert snapshot(root)==first
        mapping=json.loads((root/'static/asset-manifest.json').read_text())
        assert mapping['static/owned.css']=='static/keep.old.css'
        assert (root/'static/keep.old.css').read_bytes()==b'old fingerprint'
        assert all((root/'static'/name).read_bytes()==raw for name,raw in original.items())
        for name in sources:
            target=root/mapping['static/'+name];data=target.read_bytes()
            assert hashlib.sha256(data).hexdigest()[:8] in target.name
            assert data==asset_bytes.canonical_bytes(Path(name),original[name])
        out.append({key:(root/value).read_bytes() for key,value in mapping.items()})
        out.append(mapping)
    assert out[0]==out[2] and out[1]==out[3]


def test_missing_optional_asset_keeps_existing_mapping(tmp_path,monkeypatch):
    prepare(tmp_path,False);monkeypatch.setattr(fp,'FILES',['not-present.png'])
    before=json.loads((tmp_path/'static/asset-manifest.json').read_text());fp.main(tmp_path)
    assert json.loads((tmp_path/'static/asset-manifest.json').read_text())==before


def test_failed_write_keeps_old_manifest_and_retry_repairs_partial_new_copy(tmp_path,monkeypatch):
    sources=prepare(tmp_path,False);monkeypatch.setattr(fp,'FILES',['js/example.js','css/example.css'])
    fp.main(tmp_path);manifest=tmp_path/'static/asset-manifest.json';before=manifest.read_bytes()
    old=json.loads(before)
    for name in fp.FILES:(tmp_path/'static'/name).write_bytes(b'new content\r\n')
    original_write=Path.write_bytes
    def fail(path,data):
        if path.name.startswith('example.') and path.suffix=='.css' and path.name!='example.css':
            original_write(path,data[:3]);raise OSError('Synthetic disk write failure')
        return original_write(path,data)
    with monkeypatch.context() as patch:
        patch.setattr(Path,'write_bytes',fail)
        with pytest.raises(OSError,match='Synthetic'):fp.main(tmp_path)
    assert manifest.read_bytes()==before
    fp.main(tmp_path);mapping=json.loads(manifest.read_text())
    for name in fp.FILES:
        assert (tmp_path/mapping['static/'+name]).read_bytes()==b'new content\n'
        assert (tmp_path/old['static/'+name]).exists()
    after=snapshot(tmp_path);fp.main(tmp_path);assert snapshot(tmp_path)==after


@pytest.mark.parametrize('source',['static/css/public.css','static/js/pwa.js','static/icons/lucide-sprite.svg'])
def test_checker_accepts_crlf_source_with_canonical_lf_copy(tree,source):
    root,_=tree;path=root/source;path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
    before=snapshot(root);assert check_assets.check(root)==[];assert snapshot(root)==before


def test_checker_rejects_crlf_copy_even_with_matching_raw_hash(tree):
    root,m=tree;source='static/css/public.css';data=(root/source).read_bytes().replace(b'\n',b'\r\n')
    digest=hashlib.sha256(data).hexdigest()[:8];target='static/css/public.'+digest+'.css'
    (root/source).write_bytes(data);(root/target).write_bytes(data);m[source]=target
    write(root,'static/asset-manifest.json',json.dumps(m))
    errors=check_assets.check(root)
    assert any('nicht kanonisch' in e for e in errors) and any('Kopie weicht' in e for e in errors)
    assert not any('Hashname passt nicht' in e for e in errors)


@pytest.mark.parametrize('bad',['not-json','[]','{"static/a.css":null}'])
def test_invalid_manifest_fails_before_writing_any_copies(tmp_path,monkeypatch,bad):
    sources=prepare(tmp_path,False);monkeypatch.setattr(fp,'FILES',list(sources))
    write(tmp_path,'static/asset-manifest.json',bad);before=snapshot(tmp_path)
    with pytest.raises(ValueError):fp.main(tmp_path)
    assert snapshot(tmp_path)==before
