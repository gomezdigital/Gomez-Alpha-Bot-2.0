import json
import os
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from unittest.mock import patch

from backend.gomez_alpha.config import Settings
from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.history import HistoryError, fetch_history
from backend.gomez_alpha.app import create_server


class HistoryAdapterTests(unittest.TestCase):
    @patch.dict(os.environ, {"SUPABASE_HISTORY_URL": "https://example.test/history", "GOMEZ_ADMIN_TOKEN": "secret"})
    @patch("backend.gomez_alpha.history.urlopen")
    def test_fetch_history_validates_and_returns_closed_candles(self, mocked):
        now = datetime.now(timezone.utc) - timedelta(minutes=30)
        payload = {
            "status": "ok", "instrument": "EURUSD",
            "candles": [{
                "timestamp_utc": now.isoformat(), "open": 1.08, "high": 1.09,
                "low": 1.07, "close": 1.085, "provider": "twelve_data", "is_closed": True
            }]
        }
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        mocked.return_value = Response()
        batch = fetch_history("M15", 100)
        self.assertEqual(batch.instrument, "EURUSD")
        self.assertEqual(len(batch.candles), 1)
        self.assertTrue(batch.candles[0].is_closed)

    def test_rejects_unsupported_timeframe_before_network(self):
        with self.assertRaises(HistoryError):
            fetch_history("M5", 10)


class PrivateHistoryApiTests(unittest.TestCase):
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
        return response.status, json.loads(body.decode())

    def test_history_requires_authentication(self):
        status, payload = self.request("/api/v1/private/history")
        self.assertEqual(status, 401)
        self.assertEqual(payload["error"], "unauthorized")

    def test_history_limit_is_bounded(self):
        with patch("backend.gomez_alpha.app.fetch_history") as fetch:
            status, payload = self.request("/api/v1/private/history?limit=501", "test-admin-token")
        self.assertEqual(status, 400)
        fetch.assert_not_called()

    def test_history_returns_database_candles(self):
        now = datetime.now(timezone.utc) - timedelta(minutes=30)
        candle = Candle("EURUSD", "M15", now, 1.08, 1.09, 1.07, 1.085, True, "twelve_data")
        batch = CandleBatch("EURUSD", "M15", "twelve_data", datetime.now(timezone.utc), (candle,))
        with patch("backend.gomez_alpha.app.fetch_history", return_value=batch):
            status, payload = self.request("/api/v1/private/history?timeframe=M15&limit=100", "test-admin-token")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["count"], 1)

    def test_analysis_rejects_insufficient_history(self):
        now = datetime.now(timezone.utc) - timedelta(hours=2)
        candle = Candle("EURUSD", "M15", now, 1.08, 1.09, 1.07, 1.085, True, "twelve_data")
        batch = CandleBatch("EURUSD", "M15", "twelve_data", datetime.now(timezone.utc), (candle,))
        with patch("backend.gomez_alpha.app.fetch_history", return_value=batch):
            status, payload = self.request("/api/v1/private/analysis?timeframe=M15&limit=100", "test-admin-token")
        self.assertEqual(status, 422)
        self.assertEqual(payload["error"], "insufficient_or_invalid_history")


if __name__ == "__main__":
    unittest.main()
