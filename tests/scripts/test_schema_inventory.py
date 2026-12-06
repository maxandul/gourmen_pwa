"""Catalog comparison guards: detect real differences without fabricated equality."""
from copy import deepcopy
import json
import pytest
from tests.postgresql.schema_inventory import compare_schemas, save_report


@pytest.fixture
def catalog():
    return {'server_version':'17.8','objects':{
        'columns': {'members.id': {'type':'integer','not_null':True,'default_expression':"nextval('members_id_seq'::regclass)", 'position':1}},
        'enums': {'funktion': {'labels':['MEMBER','SCHATZMEISTER']}},
        'constraints': {'members.members_pkey': {'kind':'p','definition':'PRIMARY KEY (id)'}},
        'indexes': {'members_pkey': {'unique':True,'valid':True}},
        'unsupported_objects': {},
    }}


def test_equal_copies_pass_without_mutating_input(catalog):
    actual=deepcopy(catalog)
    assert compare_schemas(catalog,actual)['passed']
    assert catalog==actual


@pytest.mark.parametrize('section,key,field,value',[
    ('columns','members.id','type','bigint'),
    ('columns','members.id','not_null',False),
    ('columns','members.id','default_expression',None),
    ('columns','members.id','position',2),
    ('enums','funktion','labels',['SCHATZMEISTER','MEMBER']),
    ('enums','funktion','labels',['MEMBER']),
    ('constraints','members.members_pkey','definition','PRIMARY KEY (other_id)'),
    ('indexes','members_pkey','unique',False),
    ('indexes','members_pkey','valid',False),
])
def test_type_nullability_default_order_enum_constraint_and_index_drift_are_not_hidden(catalog,section,key,field,value):
    actual=deepcopy(catalog);actual['objects'][section][key][field]=value
    report=compare_schemas(catalog,actual)
    assert not report['passed']
    assert report['difference_count']==1
    assert report['differences'][0]['path']==[section,key,field]


def test_missing_and_extra_names_are_retained_even_if_definition_is_equal(catalog):
    actual=deepcopy(catalog)
    actual['objects']['constraints']['members.renamed']=actual['objects']['constraints'].pop('members.members_pkey')
    report=compare_schemas(catalog,actual)
    assert report['difference_count']==2
    assert {d['kind'] for d in report['differences']}=={'missing','extra'}


def test_unsupported_equal_objects_cannot_produce_green(catalog):
    catalog['objects']['unsupported_objects']={'aggregate:custom()':{}}
    report=compare_schemas(catalog,deepcopy(catalog))
    assert report['difference_count']==0 and not report['passed']


def test_version_difference_is_not_treated_as_a_matched_catalog(catalog):
    actual=deepcopy(catalog);actual['server_version']='16.16'
    assert not compare_schemas(catalog,actual)['passed']


def test_failure_evidence_keeps_both_complete_snapshots_and_exact_differences(tmp_path,catalog):
    actual=deepcopy(catalog);actual['objects']['enums']['funktion']['labels'].append('OTHER')
    report=compare_schemas(catalog,actual)
    save_report(tmp_path,catalog,actual,report)
    assert json.loads((tmp_path/'schema-model.json').read_text())==catalog
    assert json.loads((tmp_path/'schema-migrated.json').read_text())==actual
    assert json.loads((tmp_path/'schema-comparison.json').read_text())==report
