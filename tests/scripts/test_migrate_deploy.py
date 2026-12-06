"""Session ownership and failure cleanup; no PostgreSQL/server or provider calls."""
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from scripts import migrate_deploy as deploy


class LockConnection:
    def __init__(self, fail=None, released=True):
        self.events = []
        self.fail = fail
        self.released = released
        self.open = False
        self.commits = 0

    def __enter__(self):
        self.open = True
        self.events.append('checkout')
        return self

    def __exit__(self, *args):
        self.open = False
        self.events.append('checkin')

    def execute(self, sql, params):
        assert self.open, 'Lock connection was returned during upgrade'
        assert params == {'lock_id': deploy._MIGRATION_LOCK_ID}
        action = 'unlock' if 'pg_advisory_unlock' in str(sql) else 'lock'
        self.events.append(action)
        if self.fail == action:
            raise RuntimeError(f'{action} failed')
        return SimpleNamespace(scalar=lambda: self.released)

    def commit(self):
        self.commits += 1
        self.events.append('commit')
        if self.fail == f'commit{self.commits}':
            raise RuntimeError('commit failed')

    def invalidate(self):
        self.events.append('invalidate')


def setup_deploy(monkeypatch, connection, upgrade):
    calls = []

    def connect():
        calls.append('connect')
        return connection

    monkeypatch.setenv('DATABASE_URL', 'postgresql://synthetic.invalid/test')
    monkeypatch.setattr(deploy, 'create_app', lambda config: SimpleNamespace(app_context=nullcontext))
    monkeypatch.setattr(deploy, 'db', SimpleNamespace(engine=SimpleNamespace(connect=connect)))
    monkeypatch.setattr(deploy, 'upgrade', upgrade)
    return calls


def test_upgrade_keeps_same_session_checked_out_until_unlock(monkeypatch):
    connection = LockConnection()

    def upgrade():
        assert connection.open
        assert connection.events == ['checkout', 'lock', 'commit']
        connection.events.append('upgrade')

    calls = setup_deploy(monkeypatch, connection, upgrade)
    assert deploy.main() == 0
    assert calls == ['connect']
    assert connection.events == ['checkout', 'lock', 'commit', 'upgrade', 'unlock', 'commit', 'checkin']


def test_failed_upgrade_releases_original_session_and_retry_can_run(monkeypatch):
    connection = LockConnection()

    def fail():
        assert connection.open
        raise RuntimeError('synthetic migration failure')

    setup_deploy(monkeypatch, connection, fail)
    assert deploy.main() == 1
    assert connection.events[-3:] == ['unlock', 'commit', 'checkin']
    assert 'invalidate' not in connection.events
    retry = LockConnection()
    setup_deploy(monkeypatch, retry, lambda: None)
    assert deploy.main() == 0


@pytest.mark.parametrize('failure', ['lock', 'commit1', 'unlock', 'commit2'])
def test_uncertain_lock_or_unlock_discards_connection_and_fails(monkeypatch, failure):
    connection = LockConnection(fail=failure)
    upgrades = []
    setup_deploy(monkeypatch, connection, lambda: upgrades.append('upgrade'))
    assert deploy.main() == 1
    assert connection.events[-2:] == ['invalidate', 'checkin']
    assert upgrades == ([] if failure in ('lock', 'commit1') else ['upgrade'])


def test_missing_lock_ownership_is_not_reported_as_success(monkeypatch):
    connection = LockConnection(released=False)
    setup_deploy(monkeypatch, connection, lambda: None)
    assert deploy.main() == 1
    assert connection.events[-2:] == ['invalidate', 'checkin']


@pytest.mark.parametrize('url', ['', 'sqlite:///:memory:'])
def test_non_postgres_never_creates_app_or_runs_upgrade(monkeypatch, url):
    monkeypatch.setenv('DATABASE_URL', url)
    monkeypatch.setattr(deploy, 'create_app', lambda *a: pytest.fail('Unexpected app startup'))
    monkeypatch.setattr(deploy, 'upgrade', lambda: pytest.fail('Unexpected upgrade'))
    assert deploy.main() == 0


def test_process_interruption_releases_lock_and_remains_interruption(monkeypatch):
    connection = LockConnection()

    def interrupt():
        raise KeyboardInterrupt()

    setup_deploy(monkeypatch, connection, interrupt)
    with pytest.raises(KeyboardInterrupt):
        deploy.main()
    assert connection.events[-3:] == ['unlock', 'commit', 'checkin']
