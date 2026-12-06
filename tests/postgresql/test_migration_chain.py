"""Original Alembic chain to the current head, including both historical bases."""
from flask_migrate import upgrade
from sqlalchemy import inspect,text
from backend.extensions import db


def test_original_chain_reaches_head_and_keeps_registered_tables(pgapp):
    with pgapp.app_context():
        upgrade()
        assert db.session.execute(text('SELECT version_num FROM alembic_version')).scalar()=='d0120261206'
        assert set(db.metadata.tables) <= set(inspect(db.engine).get_table_names())
        indexes=inspect(db.engine).get_indexes('members')
        assert any(i['name']=='uq_members_google_email_normalized' and i['unique'] for i in indexes)
