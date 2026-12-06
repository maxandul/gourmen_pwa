"""Read-only public application-schema catalog, compared on one PostgreSQL major.

No table rows, sequence counters, secrets, roles or remote DB URLs are collected.
The only excluded object is Alembic's own version table and its constraints/index.
Names and ordering are retained: no undocumented equivalence/allowlist hides drift.
"""
from collections import Counter
from pathlib import Path
import json
import re

from sqlalchemy import text


QUERIES = {
    'schemas': """
        SELECT nspname AS name FROM pg_namespace
        WHERE nspname <> 'information_schema' AND nspname NOT LIKE 'pg_%'
        ORDER BY nspname
    """,
    'relations': """
        SELECT c.relname AS name, c.relkind AS kind, c.relpersistence AS persistence,
               c.relrowsecurity AS row_security, c.relforcerowsecurity AS force_row_security,
               c.reloptions AS options, c.relispartition AS is_partition,
               CASE WHEN c.relkind='p' THEN pg_get_partkeydef(c.oid) END AS partition_key,
               pg_get_expr(c.relpartbound,c.oid) AS partition_bound
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','c')
          AND c.relname <> 'alembic_version' ORDER BY c.relname
    """,
    'columns': """
        SELECT c.relname || '.' || a.attname AS name, c.relname AS relation,
               a.attname AS column_name, a.attnum AS position,
               format_type(a.atttypid,a.atttypmod) AS type, a.attnotnull AS not_null,
               pg_get_expr(d.adbin,d.adrelid) AS default_expression,
               a.attidentity AS identity, a.attgenerated AS generated,
               co.collname AS collation
        FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace
        LEFT JOIN pg_attrdef d ON d.adrelid=c.oid AND d.adnum=a.attnum
        LEFT JOIN pg_collation co ON co.oid=a.attcollation
        WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','c')
          AND c.relname <> 'alembic_version' AND a.attnum>0 AND NOT a.attisdropped
        ORDER BY c.relname,a.attnum
    """,
    'constraints': """
        SELECT c.relname || '.' || k.conname AS name, c.relname AS relation,
               k.conname AS constraint_name, k.contype AS kind,
               pg_get_constraintdef(k.oid,true) AS definition,
               k.condeferrable AS deferrable, k.condeferred AS initially_deferred,
               k.convalidated AS validated, k.connoinherit AS no_inherit
        FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relname <> 'alembic_version'
        ORDER BY c.relname,k.conname
    """,
    'indexes': """
        SELECT i.relname AS name, t.relname AS relation, am.amname AS method,
               x.indisunique AS unique, x.indisprimary AS primary,
               x.indisvalid AS valid, x.indisready AS ready,
               x.indnullsnotdistinct AS nulls_not_distinct,
               pg_get_indexdef(i.oid) AS definition,
               pg_get_expr(x.indpred,x.indrelid) AS predicate, i.reloptions AS options
        FROM pg_index x JOIN pg_class i ON i.oid=x.indexrelid
        JOIN pg_class t ON t.oid=x.indrelid
        JOIN pg_namespace n ON n.oid=t.relnamespace
        JOIN pg_am am ON am.oid=i.relam
        WHERE n.nspname='public' AND t.relname <> 'alembic_version'
        ORDER BY i.relname
    """,
    'enums': """
        SELECT t.typname AS name, array_agg(e.enumlabel ORDER BY e.enumsortorder) AS labels
        FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace
        JOIN pg_enum e ON e.enumtypid=t.oid WHERE n.nspname='public'
        GROUP BY t.typname ORDER BY t.typname
    """,
    'sequences': """
        SELECT s.sequencename AS name, s.data_type AS type, s.start_value AS start,
               s.min_value AS min, s.max_value AS max, s.increment_by AS increment,
               s.cycle, s.cache_size AS cache,
               owner.relname AS owned_by_table, a.attname AS owned_by_column,
               d.deptype AS dependency_kind
        FROM pg_sequences s JOIN pg_namespace n ON n.nspname=s.schemaname
        JOIN pg_class seq ON seq.relnamespace=n.oid AND seq.relname=s.sequencename
        LEFT JOIN pg_depend d ON d.classid='pg_class'::regclass AND d.objid=seq.oid
             AND d.refclassid='pg_class'::regclass AND d.deptype IN ('a','i')
        LEFT JOIN pg_class owner ON owner.oid=d.refobjid
        LEFT JOIN pg_attribute a ON a.attrelid=owner.oid AND a.attnum=d.refobjsubid
        WHERE s.schemaname='public' ORDER BY s.sequencename
    """,
    'views': """
        SELECT c.relname AS name, c.relkind AS kind, pg_get_viewdef(c.oid,true) AS definition
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('v','m') ORDER BY c.relname
    """,
    'functions': """
        SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')' AS name,
               p.prokind AS kind, pg_get_functiondef(p.oid) AS definition
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname='public' AND p.prokind <> 'a' ORDER BY name
    """,
    'triggers': """
        SELECT c.relname || '.' || t.tgname AS name, t.tgenabled AS enabled,
               pg_get_triggerdef(t.oid,true) AS definition
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND NOT t.tgisinternal ORDER BY name
    """,
    'policies': """
        SELECT tablename || '.' || policyname AS name, permissive, roles, cmd, qual, with_check
        FROM pg_policies WHERE schemaname='public' ORDER BY name
    """,
    'domains': """
        SELECT t.typname AS name, format_type(t.typbasetype,t.typtypmod) AS base_type,
               t.typnotnull AS not_null, t.typdefault AS default_expression
        FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace
        WHERE n.nspname='public' AND t.typtype='d' ORDER BY t.typname
    """,
    'domain_constraints': """
        SELECT t.typname || '.' || k.conname AS name,
               pg_get_constraintdef(k.oid,true) AS definition, k.convalidated AS validated
        FROM pg_constraint k JOIN pg_type t ON t.oid=k.contypid
        JOIN pg_namespace n ON n.oid=t.typnamespace
        WHERE n.nspname='public' ORDER BY name
    """,
    'inheritance': """
        SELECT child.relname || '.' || parent.relname AS name, i.inhseqno AS position,
               pn.nspname AS parent_schema
        FROM pg_inherits i JOIN pg_class child ON child.oid=i.inhrelid
        JOIN pg_namespace cn ON cn.oid=child.relnamespace
        JOIN pg_class parent ON parent.oid=i.inhparent
        JOIN pg_namespace pn ON pn.oid=parent.relnamespace
        WHERE cn.nspname='public' ORDER BY name
    """,
    'extensions': """
        SELECT e.extname AS name, e.extversion AS version, n.nspname AS schema
        FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace ORDER BY e.extname
    """,
    'unsupported_objects': """
        SELECT 'aggregate:' || p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')' AS name
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname='public' AND p.prokind='a'
        UNION ALL
        SELECT 'range:' || t.typname AS name
        FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace
        WHERE n.nspname='public' AND t.typtype IN ('r','m')
        UNION ALL
        SELECT 'foreign-table:' || c.relname AS name FROM pg_class c
        JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='f'
        UNION ALL
        SELECT 'other-schema:' || nspname AS name FROM pg_namespace
        WHERE nspname <> 'public' AND nspname <> 'information_schema' AND nspname NOT LIKE 'pg_%'
    """,
}


def inventory(engine):
    result = {}
    with engine.connect() as conn:
        version = conn.execute(text('SHOW server_version')).scalar_one()
        for section, query in QUERIES.items():
            rows = [dict(row) for row in conn.execute(text(query)).mappings()]
            keys = [row['name'] for row in rows]
            if len(keys) != len(set(keys)):
                raise ValueError('Non-unique inventory keys: ' + section)
            result[section] = {row['name']: {k: v for k, v in row.items() if k != 'name'} for row in rows}
    return {'server_version': version, 'objects': result}


def differences(expected, actual, path=()):
    """Retain exact names, enum ordering and expressions; no silent normalizing."""
    result = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected.keys() | actual.keys()):
            here = path + (key,)
            if key not in actual:
                result.append({'path': list(here), 'kind': 'missing', 'model': expected[key], 'migration': None})
            elif key not in expected:
                result.append({'path': list(here), 'kind': 'extra', 'model': None, 'migration': actual[key]})
            else:
                result.extend(differences(expected[key], actual[key], here))
    elif expected != actual:
        result.append({'path': list(path), 'kind': 'changed', 'model': expected, 'migration': actual})
    return result



def review_drift(model, migrated, drift):
    """Explain exact differences; this review NEVER changes the strict verdict."""
    expected, actual = model['objects'], migrated['objects']
    result = {'column_positions': 0, 'missing_columns': [], 'extra_columns': [],
              'enum_labels': {}, 'sequence_reference_names': [], 'other_server_defaults': [],
              'definition_equal_name_pairs': {}, 'unmatched_definitions': {}}
    for item in drift:
        path = item['path']
        if path[0] == 'columns':
            if len(path) == 2:
                result['missing_columns' if item['kind'] == 'missing' else 'extra_columns'].append(path[1])
            elif path[2] == 'position':
                result['column_positions'] += 1
            elif path[2] == 'default_expression':
                # Only exact nextval expressions with equivalent owned sequences
                # qualify as a name difference. No expression/value normalization.
                match = [re.fullmatch(r"nextval\('([^']+)'::regclass\)", value or '')
                         for value in (item['model'], item['migration'])]
                equivalent = False
                if all(match):
                    left = expected.get('sequences', {}).get(match[0][1])
                    right = actual.get('sequences', {}).get(match[1][1])
                    equivalent = left is not None and left == right
                result['sequence_reference_names' if equivalent else 'other_server_defaults'].append(item)
        elif path[0] == 'enums' and len(path) == 3 and path[2] == 'labels':
            left, right = item['model'], item['migration']
            result['enum_labels'][path[1]] = {
                'missing': [x for x in left if x not in right],
                'extra': [x for x in right if x not in left],
                'common_order_equal': [x for x in left if x in right] == [x for x in right if x in left],
            }

    for section in ('constraints', 'indexes', 'sequences'):
        def signature(row):
            value = dict(row)
            if section == 'constraints':
                value.pop('constraint_name', None)
            if section == 'indexes' and value.get('definition'):
                value['definition'] = re.sub(
                    r'^(CREATE(?: UNIQUE)? INDEX) (?:"(?:[^"]|"")*"|[^ ]+) ON ',
                    r'\1 <name> ON ', value['definition'])
            return json.dumps(value, sort_keys=True)

        unmatched = dict(actual.get(section, {}))
        pairs, missing = [], {}
        for key, value in sorted(expected.get(section, {}).items()):
            candidates = [key] + [k for k in sorted(unmatched) if k != key]
            found = next((k for k in candidates if k in unmatched and signature(value) == signature(unmatched[k])), None)
            if found is None:
                missing[key] = value
            else:
                if found != key:
                    pairs.append({'model': key, 'migration': found})
                unmatched.pop(found)
        result['definition_equal_name_pairs'][section] = pairs
        result['unmatched_definitions'][section] = {'model': missing, 'migration': unmatched}
    return result

def compare_schemas(model, migrated):
    drift = differences(model['objects'], migrated['objects'])
    unsupported = sorted(set(model['objects']['unsupported_objects']) | set(migrated['objects']['unsupported_objects']))
    summary = dict(sorted(Counter(item['path'][0] for item in drift).items()))
    return {
        'model_version': model['server_version'], 'migration_version': migrated['server_version'],
        'review': review_drift(model,migrated,drift),
        'passed': not drift and not unsupported and model['server_version'] == migrated['server_version'],
        'versions_match': model['server_version'] == migrated['server_version'],
        'difference_count': len(drift), 'summary': summary, 'differences': drift,
        'unsupported_objects': unsupported,
        'model_counts': {k: len(v) for k, v in model['objects'].items()},
        'migration_counts': {k: len(v) for k, v in migrated['objects'].items()},
    }


def save_report(directory, model, migrated, report):
    if directory is None:
        return
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in [('schema-model.json', model), ('schema-migrated.json', migrated), ('schema-comparison.json', report)]:
        (directory / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
