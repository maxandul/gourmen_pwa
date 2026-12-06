"""Thread/timeout/cleanup guards with fake connections; no PostgreSQL evidence."""
from contextlib import nullcontext
from types import SimpleNamespace
import threading
from unittest.mock import Mock

import pytest

from tests.postgresql import race_helpers as races


class FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar_one(self):
        return self.value


class FakeConnection:
    def __init__(self, engine, pid=0):
        self.engine, self.pid, self.name = engine, pid, None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute(self, sql, params):
        if 'set_config' in str(sql):
            self.name = params['name']
            return FakeResult(self.name)
        self.engine.observed.append((str(sql), params))
        return FakeResult(self.engine.waiting.is_set()
                          and params['blocker'] == 101
                          and params['name'] == self.engine.waiter_name)

    def exec_driver_sql(self, sql):
        assert sql == 'SELECT pg_backend_pid()'
        return FakeResult(self.pid)


class FakeEngine:
    def __init__(self):
        self.callbacks = {}
        self.lock = threading.Lock()
        self.waiting = threading.Event()
        self.waiter_name = None
        self.observed = []

    def connect(self):
        return FakeConnection(self)

    def statement(self, connection, sql, *, locked=False):
        self.callbacks['before_cursor_execute'](connection, None, sql)
        if locked:
            if connection.pid == 202:
                self.waiter_name = connection.name
                self.waiting.set()
            assert self.lock.acquire(timeout=10), 'Fake server lock timed out'
        try:
            self.callbacks['after_cursor_execute'](connection, None, sql)
        except BaseException:
            if locked:
                self.lock.release()
            raise


@pytest.fixture
def harness(monkeypatch):
    engine = FakeEngine()
    session = SimpleNamespace(remove=Mock())
    monkeypatch.setattr(races, 'db', SimpleNamespace(engine=engine, session=session))
    monkeypatch.setattr(races.event, 'listen', lambda target, name, callback: engine.callbacks.__setitem__(name, callback))
    monkeypatch.setattr(races.event, 'remove', lambda target, name, callback: engine.callbacks.pop(name))
    return SimpleNamespace(app_context=nullcontext), engine, session


def synthetic_operation(engine, *, rendezvous=False, fail_second=False):
    def operation(which):
        conn = FakeConnection(engine, 101 if which == 'first' else 202)
        if rendezvous:
            engine.statement(conn, 'SELECT original_precheck')
        engine.statement(conn, 'UPDATE  synthetic_lock SET value=1', locked=True)
        try:
            if which == 'second' and fail_second:
                raise ValueError('Synthetic worker failure')
            return which
        finally:
            engine.lock.release()
    return operation


def hold(sql):
    return sql.startswith('update synthetic_lock ')


@pytest.mark.parametrize('rendezvous', [False, True])
def test_exact_blocker_is_observed_and_threads_and_listeners_clean_up(harness, rendezvous):
    app, engine, session = harness
    result = races.run_contended(
        app, synthetic_operation(engine, rendezvous=rendezvous), hold,
        synchronize_sql=(lambda sql: sql == 'select original_precheck') if rendezvous else None,
    )
    assert result == ('first', 'second')
    assert engine.observed
    assert all('pg_blocking_pids(pid)' in sql for sql, params in engine.observed)
    assert all(params['blocker'] == 101 for sql, params in engine.observed)
    assert not engine.callbacks and not engine.lock.locked()
    assert session.remove.call_count == 2


def test_failed_lock_observation_releases_waiting_worker_and_removes_listeners(harness, monkeypatch):
    app, engine, session = harness

    def fail_observation(*args):
        raise AssertionError('Synthetic observation failure')

    monkeypatch.setattr(races, 'wait_for_blocker', fail_observation)
    with pytest.raises(AssertionError, match='Synthetic observation failure'):
        races.run_contended(app, synthetic_operation(engine), hold)
    assert not engine.callbacks and not engine.lock.locked()
    assert session.remove.call_count == 2


def test_second_worker_failure_propagates_after_cleanup(harness):
    app, engine, session = harness
    with pytest.raises(ValueError, match='Synthetic worker failure'):
        races.run_contended(app, synthetic_operation(engine, fail_second=True), hold)
    assert not engine.callbacks and not engine.lock.locked()
    assert session.remove.call_count == 2


def test_expired_observation_fails_instead_of_accepting_a_serial_run(harness):
    _, engine, _ = harness
    with pytest.raises(AssertionError, match='not observed waiting'):
        races.wait_for_blocker(engine, 'synthetic-worker', 101, timeout=0)
    assert not engine.observed


def test_an_unrelated_blocker_does_not_count_as_success(harness, monkeypatch):
    _, engine, _ = harness
    engine.waiting.set()
    engine.waiter_name = 'synthetic-worker'
    ticks = iter([0, 0, 2])
    monkeypatch.setattr(races.time, 'monotonic', lambda: next(ticks))
    monkeypatch.setattr(races.time, 'sleep', lambda seconds: None)
    with pytest.raises(AssertionError, match='not observed waiting'):
        races.wait_for_blocker(engine, 'synthetic-worker', 999, timeout=1)
    assert engine.observed[0][1] == {'name': 'synthetic-worker', 'blocker': 999}
