"""/health darf nie am Rate-Limit scheitern (Vorfall 17.12.2026).

Railway prueft /health laufend von einer einzigen internen Adresse. Mit den
Standard-Limits (50 pro Stunde, 200 pro Tag) antwortete die Route mit 429 und
neue Deployments wurden nie «healthy».
"""
import pytest

from backend import config as app_config
from backend.app import create_app
from backend.extensions import db


@pytest.fixture
def client_rl(monkeypatch):
    # Routen-Module binden den Limiter beim ersten Import. Zuerst eine App ohne
    # Rate-Limit bauen, damit diese Datei auch als erste im Lauf keine aktiven
    # Login-Limits in spaetere Tests traegt.
    create_app("testing")
    monkeypatch.setattr(app_config.TestingConfig, "RATELIMIT_ENABLED", True)
    monkeypatch.setattr(app_config.TestingConfig, "REDIS_URL", None)
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    yield app.test_client()
    with app.app_context():
        db.drop_all()


def test_health_is_exempt_from_default_rate_limit(client_rl):
    statuses = {client_rl.get('/health').status_code for _ in range(60)}
    assert statuses == {200}


def test_default_rate_limit_still_applies_elsewhere(client_rl):
    # Gegenprobe: dieselbe App begrenzt andere Routen weiterhin (50 pro Stunde).
    statuses = [client_rl.get('/test').status_code for _ in range(55)]
    assert statuses[0] == 200
    assert statuses[-1] == 429
