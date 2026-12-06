"""A-131/A-133: bounded fake Drive pages, actual scope and per-search path reuse."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from backend.services.drive_storage import DriveStorageService as Drive, DriveError


def file(fid, parent='folder', **extra):
    return dict(id=fid, name=f'File {fid}', parents=[parent] if parent else [], mimeType='application/pdf', **extra)


@pytest.fixture
def transport(monkeypatch):
    lists = []; gets = []; pages = {}; folders = {'folder': dict(id='folder', name='Folder', parents=['root'])}
    def listing(**kwargs):
        lists.append(kwargs)
        def execute():
            value = pages[kwargs['pageToken']]
            if isinstance(value, Exception): raise value
            return value
        return SimpleNamespace(execute=execute)
    def get(**kwargs):
        gets.append(kwargs['fileId'])
        def execute():
            value = folders[kwargs['fileId']]
            if isinstance(value, Exception): raise value
            return value
        return SimpleNamespace(execute=execute)
    client = SimpleNamespace(files=lambda: SimpleNamespace(list=listing, get=get))
    monkeypatch.setattr(Drive, '_build_drive', lambda: client)
    monkeypatch.setattr(Drive, '_get_drive_id', lambda: 'root')
    return SimpleNamespace(lists=lists, gets=gets, pages=pages, folders=folders)


def test_scope_results_after_first_fifty_global_candidates(transport):
    t=transport
    t.folders['outside']=dict(id='outside', name='Outside', parents=['root'])
    t.folders['deep']=dict(id='deep', name='Deep', parents=['folder'])
    t.pages[None]=dict(files=[file(str(i),'outside') for i in range(50)], nextPageToken='p2')
    t.pages['p2']=dict(files=[file('inside','deep')])
    hits=Drive.search_files('test',scope_folder_id='folder')
    assert [hit.drive_file_id for hit in hits]==['inside'] and not hits.limited
    assert [seg.id for seg in hits[0].breadcrumb]==['folder','deep']
    assert t.gets==['outside','deep','folder'] and len(t.lists)==2


def test_reader_filter_precedes_limit_and_skips_private_paths(transport):
    t=transport
    t.pages[None]=dict(files=[file('hidden'+str(i),'private') for i in range(50)],nextPageToken='p2')
    t.pages['p2']=dict(files=[file('allowed')])
    calls=[]
    def can_read(fid,parent): calls.append((fid,parent)); return fid=='allowed'
    hits=Drive.search_files('test',can_read=can_read)
    assert [hit.drive_file_id for hit in hits]==['allowed']
    assert len(calls)==51 and t.gets==['folder'] and not hits.limited


def test_sibling_paths_reuse_ancestors_and_reset_on_next_search(transport):
    t=transport
    t.folders.update({key:dict(id=key,name=key,parents=['folder']) for key in ['a','b']})
    t.pages[None]=dict(files=[file(str(i),'a' if i%2 else 'b') for i in range(40)])
    hits=Drive.search_files("O'Brien\\path")
    assert len(hits)==40 and len(t.gets)==3
    assert len(t.lists)==1 and t.lists[0]['pageSize']==50
    assert "O\\'Brien" in t.lists[0]['q']
    hits[0].breadcrumb.clear(); assert hits[2].breadcrumb
    Drive.search_files('test'); assert len(t.gets)==6


@pytest.mark.parametrize('scope',[None,'root'])
def test_exactly_fifty_complete_hits_and_nested_root_scope(transport,scope):
    t=transport; t.pages[None]=dict(files=[file(str(i)) for i in range(50)])
    hits=Drive.search_files('test',scope_folder_id=scope)
    assert len(hits)==50 and not hits.limited and t.gets==['folder']


def test_result_cap_marks_more_candidates_incomplete_and_deduplicates(transport):
    t=transport
    t.pages[None]=dict(files=[file(str(i)) for i in range(49)],nextPageToken='p2')
    t.pages['p2']=dict(files=[file('0'),file('49'),file('50')])
    hits=Drive.search_files('test')
    assert len(hits)==50 and hits.limited and len({hit.drive_file_id for hit in hits})==50


def test_page_budget_marks_even_zero_visible_hits_incomplete(transport):
    t=transport
    for n in range(10):t.pages[None if n==0 else str(n)]=dict(files=[file('private'+str(n))],nextPageToken=str(n+1))
    hits=Drive.search_files('test',can_read=lambda *args:False)
    assert not hits and hits.limited and len(t.lists)==10 and not t.gets


def test_metadata_budget_and_reused_depth_still_bound(transport,monkeypatch):
    t=transport
    monkeypatch.setattr(Drive,'SEARCH_PATH_BUDGET',2)
    for key in ['a','b','c']:t.folders[key]=dict(id=key,name=key,parents=['root'])
    t.pages[None]=dict(files=[file(key,key) for key in ['a','b','c']])
    hits=Drive.search_files('test'); assert len(hits)==2 and hits.limited and len(t.gets)==2
    monkeypatch.setattr(Drive,'SEARCH_PATH_BUDGET',200);monkeypatch.setattr(Drive,'SEARCH_MAX_DEPTH',2)
    t.folders.update(a=dict(id='a',parents=['root']),b=dict(id='b',parents=['a']),c=dict(id='c',parents=['b']))
    t.pages[None]=dict(files=[file('first','b'),file('too-deep','c')])
    hits=Drive.search_files('test'); assert len(hits)==1 and hits.limited


def test_uncached_depth_budget_and_cycle(transport,monkeypatch):
    t=transport;monkeypatch.setattr(Drive,'SEARCH_MAX_DEPTH',2)
    t.folders.update(a=dict(id='a',parents=['b']),b=dict(id='b',parents=['c']),c=dict(id='c',parents=['root']))
    t.pages[None]=dict(files=[file('deep','a')])
    hits=Drive.search_files('test'); assert not hits and hits.limited and t.gets==['a','b']
    monkeypatch.setattr(Drive,'SEARCH_MAX_DEPTH',80); t.folders['b']['parents']=['a']
    with pytest.raises(DriveError):Drive.search_files('test')


@pytest.mark.parametrize('fault',['list','path','token','shape','file','metadata'])
def test_transport_and_schema_errors_are_not_false_empty_results(transport,fault):
    t=transport;t.pages[None]=dict(files=[file('one')])
    if fault=='list':t.pages[None]=RuntimeError('PRIVATE-DETAIL')
    if fault=='path':t.folders['folder']=RuntimeError('PRIVATE-DETAIL')
    if fault=='token':
        t.pages[None]=dict(files=[],nextPageToken='same');t.pages['same']=dict(files=[],nextPageToken='same')
    if fault=='shape':t.pages[None]=dict(files={})
    if fault=='file':t.pages[None]=dict(files=[{}])
    if fault=='metadata':t.pages[None]=dict(files=[file('one',name_bad=4)]);t.folders['folder']=dict(id='wrong',parents=['root'])
    with pytest.raises(DriveError) as error:Drive.search_files('test')
    assert 'PRIVATE-DETAIL' not in str(error.value)


@pytest.mark.parametrize('query',['',' ','x'])
def test_short_queries_do_no_transport(monkeypatch,query):
    build=Mock(side_effect=AssertionError('Transport'));monkeypatch.setattr(Drive,'_build_drive',build)
    assert Drive.search_files(query)==[];build.assert_not_called()


def test_measured_original_path_reads_versus_shared_search_cache(transport):
    t=transport
    for key in ['a','b']:t.folders[key]=dict(id=key,name=key,parents=['folder'])
    items=[file(str(n),'a' if n%2 else 'b') for n in range(40)]
    # Exact original per-hit helper remains available for other consumers.
    for item in items:Drive.get_folder_breadcrumb(item['parents'][0])
    assert len(t.gets)==80
    t.gets.clear();t.pages[None]=dict(files=items)
    assert len(Drive.search_files('test'))==40 and len(t.gets)==3


def test_actual_two_hundred_metadata_limit_is_enforced(transport):
    t=transport
    for n in range(201):t.folders['f'+str(n)]=dict(id='f'+str(n),parents=['root'])
    for page in range(5):
        start=page*50
        t.pages[None if page==0 else str(page)]=dict(
            files=[file(str(n),'f'+str(n)) for n in range(start,min(start+50,201))],
            **({'nextPageToken':str(page+1)} if page<4 else {}))
    hits=Drive.search_files('test',scope_folder_id='wanted')
    assert not hits and hits.limited and len(t.gets)==200 and len(t.lists)==5
