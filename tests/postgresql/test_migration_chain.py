"""Original Alembic chain to the current head, including both historical bases."""
from flask_migrate import upgrade
from sqlalchemy import inspect,text
from backend.extensions import db
from tests.postgresql.schema_inventory import inventory, compare_schemas, save_report


def test_original_chain_reaches_head_and_keeps_registered_tables(pgapp):
    with pgapp.app_context():
        upgrade()
        assert db.session.execute(text('SELECT version_num FROM alembic_version')).scalar()=='d0120261206'
        assert set(db.metadata.tables) <= set(inspect(db.engine).get_table_names())
        indexes=inspect(db.engine).get_indexes('members')
        assert any(i['name']=='uq_members_google_email_normalized' and i['unique'] for i in indexes)


def test_complete_application_schema_matches_models(pgapp,pgmodel_reference,request):
    with pgapp.app_context():
        upgrade()
        assert db.session.execute(text('SHOW server_version_num')).scalar_one()[:2]=='17'
        migrated=inventory(db.engine)
    with pgmodel_reference.app_context():
        model=inventory(db.engine)
    report=compare_schemas(model,migrated)
    save_report(getattr(request.config,'_gourmen_pg_evidence_dir',None),model,migrated,report)
    assert report['passed'], f"Schema drift: {report['difference_count']} differences {report['summary']}; unsupported={report['unsupported_objects']}. See schema-comparison.json"
