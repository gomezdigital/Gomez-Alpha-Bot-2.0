import json
import os
import threading
import unittest
from datetime import datetime, timezone
from http.client import HTTPConnection
from unittest.mock import patch

from backend.gomez_alpha.config import Settings
from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.twelve_data import ProviderError
from backend.gomez_alpha.app import create_server


class PrivateMarketDataApiTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"GOMEZ_ADMIN_TOKEN": "test-admin-token"})
        self.env.start()
        self.server = create_server(Settings(host="127.0.0.1", port=0))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.env.stop()

    def request(self, path, token=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response.status, json.loads(body.decode("utf-8"))

    def test_market_data_requires_bearer_token(self):
        status, payload = self.request("/api/v1/private/market-data")
        self.assertEqual(status, 401)
        self.assertEqual(payload["error"], "unauthorized")

    def test_invalid_timeframe_is_rejected_before_provider_call(self):
        with patch("backend.gomez_alpha.app.fetch_candles") as fetch:
            status, payload = self.request(
                "/api/v1/private/market-data?timeframe=M5", token="test-admin-token"
            )
        self.assertEqual(status, 400)
        fetch.assert_not_called()

    def test_limit_is_bounded(self):
        with patch("backend.gomez_alpha.app.fetch_candles") as fetch:
            status, payload = self.request(
                "/api/v1/private/market-data?limit=500", token="test-admin-token"
            )
        self.assertEqual(status, 400)
        fetch.assert_not_called()

    def test_authorized_request_returns_closed_candles(self):
        now = datetime.now(timezone.utc)
        item = Candle("EURUSD", "M15", now, 1.08, 1.09, 1.07, 1.085, True, "Twelve Data")
        batch = CandleBatch("EURUSD", "M15", "Twelve Data", now, (item,))
        with patch("backend.gomez_alpha.app.fetch_candles", return_value=batch) as fetch:
            status, payload = self.request(
                "/api/v1/private/market-data?timeframe=M15&limit=1",
                token="test-admin-token",
            )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "connected")
        self.assertEqual(payload["instrument"], "EURUSD")
        self.assertTrue(payload["candles"][0]["is_closed"])
        fetch.assert_called_once_with("M15", outputsize=1)

    def test_provider_error_details_are_not_exposed(self):
        secret_detail = "upstream failure containing sensitive provider diagnostics"
        with patch(
            "backend.gomez_alpha.app.fetch_candles",
            side_effect=ProviderError(secret_detail),
        ):
            status, payload = self.request(
                "/api/v1/private/market-data?timeframe=M15&limit=1",
                token="test-admin-token",
            )
        self.assertEqual(status, 503)
        self.assertEqual(payload, {"error": "market_data_unavailable"})
        self.assertNotIn(secret_detail, json.dumps(payload))



    def test_market_context_forwards_explicit_dukascopy_provider(self):
        from types import SimpleNamespace
        batches = {
            "H4": SimpleNamespace(candles=[None] * 50, source="Dukascopy"),
            "H1": SimpleNamespace(candles=[None] * 200, source="Dukascopy"),
            "M15": SimpleNamespace(candles=[None] * 800, source="Dukascopy"),
        }
        report = SimpleNamespace(timeframe_contexts=(), to_dict=lambda: {"overall_context": "MIXED_OR_TRANSITIONAL"})
        with patch("backend.gomez_alpha.app.fetch_history_window", side_effect=lambda tf, count, **kwargs: batches[tf]) as fetch, \
             patch("backend.gomez_alpha.app.analyze_market_context", return_value=report), \
             patch("backend.gomez_alpha.app.assess_freshness", return_value={"status": "UNKNOWN"}):
            status, payload = self.request(
                "/api/v1/private/market-context?limit=50&provider=dukascopy",
                token="test-admin-token",
            )
        self.assertEqual(status, 200)
        self.assertEqual(payload["provider"], "dukascopy")
        self.assertEqual(payload["analysis"]["overall_context"], "MIXED_OR_TRANSITIONAL")
        self.assertEqual(fetch.call_count, 3)
        self.assertTrue(all(call.kwargs["provider"] == "dukascopy" for call in fetch.call_args_list))

    def test_market_context_rejects_unknown_provider(self):
        with patch("backend.gomez_alpha.app.fetch_history_window") as fetch:
            status, payload = self.request(
                "/api/v1/private/market-context?provider=unknown",
                token="test-admin-token",
            )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "unsupported_provider")
        fetch.assert_not_called()

if __name__ == "__main__":
    unittest.main()
