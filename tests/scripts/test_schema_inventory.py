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


def test_name_and_layout_review_never_turns_exact_drift_into_green(catalog):
    actual=deepcopy(catalog)
    actual['objects']['columns']['members.id']['position']=8
    actual['objects']['constraints']['members.renamed']=actual['objects']['constraints'].pop('members.members_pkey')
    report=compare_schemas(catalog,actual)
    assert not report['passed'] and report['difference_count']==3
    assert report['review']['column_positions']==1
    assert report['review']['definition_equal_name_pairs']['constraints']==[
        {'model':'members.members_pkey','migration':'members.renamed'}]


def test_sequence_default_is_name_only_only_if_owned_definition_is_equal(catalog):
    row={'owned_by_table':'members','owned_by_column':'id','increment':1}
    catalog['objects']['sequences']={'members_id_seq':row}
    actual=deepcopy(catalog)
    actual['objects']['sequences']={'old_id_seq':deepcopy(row)}
    actual['objects']['columns']['members.id']['default_expression']="nextval('old_id_seq'::regclass)"
    report=compare_schemas(catalog,actual)
    assert len(report['review']['sequence_reference_names'])==1 and not report['passed']
    actual['objects']['sequences']['old_id_seq']['owned_by_table']='other'
    report=compare_schemas(catalog,actual)
    assert not report['review']['sequence_reference_names']
    assert len(report['review']['other_server_defaults'])==1


def test_index_name_review_preserves_the_actual_definition(catalog):
    catalog['objects']['indexes']['members_pkey']['definition']='CREATE UNIQUE INDEX "old name" ON public.members USING btree (id)'
    actual=deepcopy(catalog)
    row=actual['objects']['indexes'].pop('members_pkey')
    row['definition']='CREATE UNIQUE INDEX new_name ON public.members USING btree (id)'
    actual['objects']['indexes']['new_name']=row
    report=compare_schemas(catalog,actual)
    assert report['review']['definition_equal_name_pairs']['indexes']==[
        {'model':'members_pkey','migration':'new_name'}]
    assert not report['passed']
    actual['objects']['indexes']['new_name']['definition']+=' WHERE id > 0'
    report=compare_schemas(catalog,actual)
    assert not report['review']['definition_equal_name_pairs']['indexes']
