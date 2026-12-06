"""Private runner-only databases; never accept an inherited DATABASE_URL."""
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
import pytest
import psycopg
from psycopg import sql
from flask import Flask
from flask_migrate import Migrate
from sqlalchemy import URL
from backend.extensions import db
import backend.models


@contextmanager
def private_app(socket_dir):
    name='audit_'+uuid4().hex
    connection=dict(host=str(socket_dir),user='audit_owner',port=5432,connect_timeout=3,
                    options='-c statement_timeout=15000 -c lock_timeout=10000')
    with psycopg.connect(dbname='postgres',autocommit=True,**connection) as admin:
        admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    app=Flask('synthetic-private-postgres')
    app.config.update(TESTING=True,SECRET_KEY='synthetic-test-only',SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={'connect_args': {
            'connect_timeout': 3,
            'options': '-c statement_timeout=15000 -c lock_timeout=10000 -c idle_in_transaction_session_timeout=20000',
        }},
        SQLALCHEMY_DATABASE_URI=URL.create('postgresql+psycopg',username='audit_owner',database=name,
            query={'host':str(socket_dir),'port':'5432'}))
    db.init_app(app);Migrate(app,db,directory=str(Path('migrations').resolve()))
    try:yield app
    finally:
        with app.app_context():db.session.remove();db.engine.dispose()
        with psycopg.connect(dbname='postgres',autocommit=True,**connection) as admin:
            admin.execute('SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname=%s',(name,))
            admin.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(name)))


def required_socket(request):
    socket_dir=getattr(request.config,'_gourmen_pg_socket',None)
    if socket_dir is None:pytest.skip('Requires disposable private PostgreSQL runner')
    return socket_dir


@pytest.fixture
def pgapp(request):
    with private_app(required_socket(request)) as app:
        yield app


@pytest.fixture
def pgmodel_reference(request):
    with private_app(required_socket(request)) as app:
        with app.app_context():db.create_all()
        yield app


@pytest.fixture
def pgmodels(pgapp):
    with pgapp.app_context():db.create_all()
    return pgapp


@pytest.fixture
def pgstandalone(request):
    cluster=getattr(request.config,'_gourmen_pg_standalone',None)
    if cluster is None:pytest.skip('Requires native private PostgreSQL --single-user runner')
    name='audit_'+uuid4().hex
    cluster.single_sql('postgres',f'CREATE DATABASE {name};')
    return lambda statement:cluster.single_sql(name,statement)
