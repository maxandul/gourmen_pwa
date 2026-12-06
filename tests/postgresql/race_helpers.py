"""Bounded real-server races, with the exact blocking backend observed."""
from concurrent.futures import ThreadPoolExecutor
import threading
import time
from uuid import uuid4

from sqlalchemy import event, text

from backend.extensions import db


def wait_for_blocker(engine, application_name, blocker_pid, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with engine.connect() as observer:
            waiting = observer.execute(text(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE application_name=:name AND wait_event_type='Lock' "
                "AND :blocker = ANY(pg_blocking_pids(pid))"
            ), {'name': application_name, 'blocker': blocker_pid}).scalar_one()
        if waiting:
            return
        time.sleep(.02)
    raise AssertionError('Second backend was not observed waiting for the first backend')


def run_contended(app, operation, hold_sql, *, synchronize_sql=None):
    """Run the real operation twice; never replace its locks or conflict checks.

    SQL predicates receive whitespace-normalized lowercase statements. Optional
    rendezvous ensures both original prechecks completed before either writer.
    The first backend holds its real lock until pg_blocking_pids confirms that
    the second backend waits on precisely that backend.
    """
    with app.app_context():
        engine = db.engine
    prefix = 'audit-race-' + uuid4().hex[:12]
    first_name, second_name = prefix + '-first', prefix + '-second'
    acquired, release = threading.Event(), threading.Event()
    rendezvous = threading.Barrier(2)
    state = {}

    def before_cursor(conn, cursor, statement, *args):
        name = threading.current_thread().name
        normalized = ' '.join(statement.lower().split())
        if name not in (first_name, second_name) or not hold_sql(normalized):
            return
        # This connection can belong to a dedicated deploy lock, not the ORM.
        conn.execute(text("SELECT set_config('application_name', :name, true)"), {'name': name})
        if name == second_name and not acquired.wait(5):
            raise AssertionError('First backend did not acquire the expected lock')

    def after_cursor(conn, cursor, statement, *args):
        name = threading.current_thread().name
        if name not in (first_name, second_name):
            return
        normalized = ' '.join(statement.lower().split())
        if synchronize_sql and synchronize_sql(normalized):
            rendezvous.wait(5)
        if name == first_name and hold_sql(normalized) and not acquired.is_set():
            state['blocker_pid'] = conn.exec_driver_sql('SELECT pg_backend_pid()').scalar_one()
            acquired.set()
            if not release.wait(10):
                raise AssertionError('Timed out holding the first synthetic lock')

    def worker(which):
        threading.current_thread().name = first_name if which == 'first' else second_name
        with app.app_context():
            try:
                return operation(which)
            finally:
                db.session.remove()

    event.listen(engine, 'before_cursor_execute', before_cursor)
    event.listen(engine, 'after_cursor_execute', after_cursor)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(worker, 'first')
            second = pool.submit(worker, 'second')
            try:
                if not acquired.wait(5):
                    if first.done():
                        first.result()
                    raise AssertionError('First backend did not reach the expected lock')
                wait_for_blocker(engine, second_name, state['blocker_pid'])
            finally:
                release.set()
                rendezvous.abort()
            return first.result(15), second.result(15)
    finally:
        release.set()
        rendezvous.abort()
        event.remove(engine, 'before_cursor_execute', before_cursor)
        event.remove(engine, 'after_cursor_execute', after_cursor)
