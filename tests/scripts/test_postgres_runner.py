"""Runner guards without PostgreSQL binaries, sockets, app factory or real DB."""
from pathlib import Path
import pytest
from scripts.run_postgres_checks import PrivateCluster, ClusterPlugin, clean_environment


def test_environment_drops_provider_and_existing_database_configuration(monkeypatch):
    for key in ['DATABASE_URL','PGHOST','PGPASSWORD','RESEND_API_KEY','CRYPTO_KEY']:
        monkeypatch.setenv(key,'synthetic-not-to-inherit')
    env=clean_environment()
    assert not any(key in env for key in ['DATABASE_URL','PGHOST','PGPASSWORD','RESEND_API_KEY','CRYPTO_KEY'])
    assert env['PYTHON_DOTENV_DISABLED']==env['PYTEST_DISABLE_PLUGIN_AUTOLOAD']=='1'


def test_missing_binary_creates_no_cluster(tmp_path):
    cluster=PrivateCluster(tmp_path/'missing',tmp_path)
    with pytest.raises(RuntimeError,match='executable missing'):
        with cluster:pytest.fail('No binaries')
    assert cluster.temp is None


def test_standalone_cannot_use_an_uninitialized_database(tmp_path):
    with pytest.raises(RuntimeError,match='own initialized private cluster'):
        PrivateCluster(tmp_path,tmp_path,standalone=True).single_sql('anything','SELECT 1;')


def test_migration_graph_has_two_preserved_bases_and_one_current_head():
    from alembic.script import ScriptDirectory
    graph=ScriptDirectory('migrations')
    assert graph.get_heads()==['d0120261206']
    assert set(graph.get_bases())=={'49b1c0a8c9b1','4b01776b2e01'}


def test_native_input_keeps_literal_linebreaks_and_uses_explicit_terminator(tmp_path,monkeypatch):
    import subprocess
    cluster=PrivateCluster(tmp_path,tmp_path,standalone=True)
    cluster.temp=object();cluster.data=tmp_path/'data'
    captured={}
    def run(command,**kwargs):
        captured.update(command=command,**kwargs)
        return subprocess.CompletedProcess(command,0,'','')
    monkeypatch.setattr(subprocess,'run',run)
    sql="SELECT 'literal\nline';"
    cluster.single_sql('synthetic',sql)
    assert captured['input']==sql+'\n\n'
    assert captured['command'][1:3]==['--single','-j']


@pytest.mark.parametrize('skipped,initial,expected',[(True,0,1),(False,0,0),(True,2,2)])
def test_private_runner_never_reports_an_unexecuted_required_check_as_success(skipped,initial,expected):
    from types import SimpleNamespace
    plugin=ClusterPlugin(SimpleNamespace())
    plugin.pytest_runtest_logreport(SimpleNamespace(skipped=skipped))
    session=SimpleNamespace(exitstatus=initial)
    plugin.pytest_sessionfinish(session,initial)
    assert session.exitstatus==expected
