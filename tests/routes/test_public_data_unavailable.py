"""Public database errors preserve the requested search and do not publish counts."""
from html import unescape
import re
from urllib.parse import parse_qs, urlsplit
from unittest.mock import Mock

import pytest

from backend.routes import public


@pytest.mark.parametrize("surface", ["landing", "hitlist"])
def test_public_data_error_is_visible_and_retry_keeps_context(client, monkeypatch, caplog, surface):
    failure = Mock(side_effect=RuntimeError("Sensitive diagnostic marker"))
    monkeypatch.setattr(public, "get_landing_restaurant_table", failure)
    url = "/?show=1" if surface == "landing" else "/restaurants?q=Bistro%20%26%20Bar&sort=name&page=2"
    response = client.get(url)
    assert response.status_code == 503
    assert response.headers["Cache-Control"] == "no-store"
    assert "Die Gourmen-Hitlist ist derzeit nicht verfügbar." in response.text
    assert "Keine Treffer für diese Suche." not in response.text
    assert "Noch keine Einträge" not in response.text
    assert "Sensitive diagnostic marker" not in response.text + caplog.text
    assert "RuntimeError" in caplog.text
    if surface == "landing":
        assert "Kennzahlen und nächster Termin sind derzeit nicht verfügbar." in response.text
        assert "metrics-spotlight__metric-value" not in response.text
    else:
        assert 'value="Bistro &amp; Bar"' in response.text
        assert 'value="name" selected' in response.text
    retry_link = re.search(r'href="([^"]+)"[^>]*>Erneut laden</a>', response.text).group(1)
    assert parse_qs(urlsplit(unescape(retry_link)).query) == parse_qs(urlsplit(url).query)
    failure.side_effect = None
    failure.return_value = ([], 0, 1, 1, 0)
    recovered = client.get(unescape(retry_link))
    assert recovered.status_code == 200
    assert "derzeit nicht verfügbar" not in recovered.text
    if surface == "hitlist":
        assert "Keine Treffer für diese Suche." in recovered.text
        assert failure.call_args.kwargs == dict(page=2, per_page=10, query="Bistro & Bar", sort="name")
    else:
        assert "Noch keine Einträge" in recovered.text
