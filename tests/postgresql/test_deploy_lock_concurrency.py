"""Real session advisory-lock contention, including release after upgrade error."""
import pytest
from backend.extensions import db
from scripts.migrate_deploy import migration_lock
from tests.postgresql.race_helpers import run_contended


@pytest.mark.parametrize('first_fails', [False, True])
def test_deploy_waits_on_exact_lock_owner_then_can_continue(pgapp, first_fails):
    app = pgapp
    work = []

    def deploy(which):
        try:
            with migration_lock(db.engine):
                work.append(which)
                if which == 'first' and first_fails:
                    raise ValueError('Synthetic upgrade failure')
            return 'ok'
        except ValueError:
            return 'upgrade_failed'

    assert run_contended(app, deploy, lambda sql: 'pg_advisory_lock(' in sql) == (
        'upgrade_failed' if first_fails else 'ok', 'ok',
    )
    assert work == ['first', 'second']
    # Both sessions released ownership; another upgrade can acquire the same key.
    with app.app_context():
        with migration_lock(db.engine):
            pass
