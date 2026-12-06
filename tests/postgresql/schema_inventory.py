"""Read-only public application-schema catalog, compared on one PostgreSQL major.

No table rows, sequence counters, secrets, roles or remote DB URLs are collected.
The only excluded object is Alembic's own version table and its constraints/index.
Names and ordering are retained: no undocumented equivalence/allowlist hides drift.
"""
from collections import Counter
from pathlib import Path
import json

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
               CASE WHEN c.relkind='p' THEN pg_get_partkeydef(c.oid) END AS partition_key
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


def compare_schemas(model, migrated):
    drift = differences(model['objects'], migrated['objects'])
    unsupported = sorted(set(model['objects']['unsupported_objects']) | set(migrated['objects']['unsupported_objects']))
    summary = dict(sorted(Counter(item['path'][0] for item in drift).items()))
    return {
        'model_version': model['server_version'], 'migration_version': migrated['server_version'],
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
