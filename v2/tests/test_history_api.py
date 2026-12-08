import json
import os
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from unittest.mock import patch

from backend.gomez_alpha.config import Settings
from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.history import HistoryError, fetch_history, fetch_history_window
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
        self.assertIn("provider=twelve_data", mocked.call_args.args[0].full_url)

    def test_paginated_window_is_chronological_and_complete(self):
        candles = [
            Candle("EURUSD", "M15", datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=15 * i),
                   1.08, 1.09, 1.07, 1.085, True, "Twelve Data")
            for i in range(5)
        ]
        pages = [candles[3:5], candles[1:3], candles[0:1]]
        def page_side_effect(timeframe, limit, before=None, provider="twelve_data"):
            self.assertEqual(provider, "dukascopy")
            selected = pages.pop(0)
            return CandleBatch(
                "EURUSD", timeframe, "Twelve Data", datetime.now(timezone.utc), tuple(selected)
            )
        with patch("backend.gomez_alpha.history.fetch_history", side_effect=page_side_effect) as fetch:
            batch = fetch_history_window("M15", total_limit=5, page_size=2, provider="dukascopy")
        self.assertEqual(len(batch.candles), 5)
        self.assertEqual([c.timestamp_utc for c in batch.candles],
                         [c.timestamp_utc for c in candles])
        self.assertEqual(batch.source, "Twelve Data")
        self.assertEqual(fetch.call_count, 3)

    def test_readiness_mode_returns_partial_history_window(self):
        candle = Candle("EURUSD", "M15", datetime(2026, 1, 1, tzinfo=timezone.utc),
                        1.08, 1.09, 1.07, 1.085, True, "Twelve Data")
        page = CandleBatch("EURUSD", "M15", "Twelve Data", datetime.now(timezone.utc), (candle,))
        with patch("backend.gomez_alpha.history.fetch_history", return_value=page):
            batch = fetch_history_window(
                "M15", total_limit=2, page_size=2, require_complete=False
            )
        self.assertEqual(len(batch.candles), 1)

    def test_paginated_window_rejects_short_history(self):
        candle = Candle("EURUSD", "M15", datetime(2026, 1, 1, tzinfo=timezone.utc),
                        1.08, 1.09, 1.07, 1.085, True, "Twelve Data")
        page = CandleBatch("EURUSD", "M15", "Twelve Data", datetime.now(timezone.utc), (candle,))
        with patch("backend.gomez_alpha.history.fetch_history", return_value=page):
            with self.assertRaises(HistoryError):
                fetch_history_window("M15", total_limit=2, page_size=2)

    def test_paginated_window_rejects_mixed_provider_labels(self):
        first = Candle("EURUSD", "M15", datetime(2026, 1, 1, tzinfo=timezone.utc),
                       1.08, 1.09, 1.07, 1.085, True, "Provider A")
        second = Candle("EURUSD", "M15", datetime(2026, 1, 1, 0, 15, tzinfo=timezone.utc),
                        1.08, 1.09, 1.07, 1.085, True, "Provider B")
        pages = [
            CandleBatch("EURUSD", "M15", "Provider A", datetime.now(timezone.utc), (second,)),
            CandleBatch("EURUSD", "M15", "Provider A", datetime.now(timezone.utc), (first,)),
        ]
        with patch("backend.gomez_alpha.history.fetch_history", side_effect=pages):
            with self.assertRaises(HistoryError):
                fetch_history_window("M15", total_limit=2, page_size=1)


    def test_rejects_unknown_provider_before_network(self):
        with self.assertRaises(HistoryError):
            fetch_history("M15", 10, provider="mixed")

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

    def test_collection_console_exposes_mobile_readiness_check(self):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", "/collect")
        response = connection.getresponse()
        body = response.read().decode()
        connection.close()
        self.assertEqual(response.status, 200)
        self.assertIn("Check H4/H1/M15 data readiness", body)
        self.assertIn("/api/v1/private/multi-timeframe/readiness", body)
        self.assertIn("Analyze H4/H1/M15 market context", body)
        self.assertIn("/api/v1/private/market-context", body)

    def test_backfill_fetches_and_persists_in_batches_of_100(self):
        from backend.gomez_alpha.market_data import CandleBatch
        now = datetime.now(timezone.utc) - timedelta(hours=2)
        candles = tuple(Candle("EURUSD", "M15", now + timedelta(minutes=15*i),
            1.08, 1.09, 1.07, 1.085, True, "Twelve Data") for i in range(101))
        batch = CandleBatch("EURUSD", "M15", "Twelve Data", datetime.now(timezone.utc), candles)
        stored = [{"status":"stored","inserted_count":100,"duplicate_count":0},
                  {"status":"stored","inserted_count":1,"duplicate_count":0}]
        with patch("backend.gomez_alpha.app.fetch_candles", return_value=batch) as fetch, \
             patch("backend.gomez_alpha.app.persist_batch", side_effect=stored) as persist:
            connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
            connection.request("POST", "/api/v1/private/backfill?timeframe=M15&limit=800",
                headers={"Authorization":"Bearer test-admin-token"})
            response = connection.getresponse()
            payload = json.loads(response.read().decode())
            connection.close()
        self.assertEqual(response.status, 200)
        self.assertEqual(payload["inserted_count"], 101)
        self.assertEqual(payload["storage_batches"], 2)
        self.assertEqual([len(c.args[0].candles) for c in persist.call_args_list], [100,1])
        fetch.assert_called_once_with("M15", outputsize=800)

    def test_backfill_rejects_limit_above_timeframe_cap(self):
        with patch("backend.gomez_alpha.app.fetch_candles") as fetch:
            connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
            connection.request("POST", "/api/v1/private/backfill?timeframe=H1&limit=800",
                headers={"Authorization":"Bearer test-admin-token"})
            response = connection.getresponse()
            payload = json.loads(response.read().decode())
            connection.close()
        self.assertEqual(response.status, 400)
        self.assertEqual(payload["maximum"], 200)
        fetch.assert_not_called()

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

    def test_multi_timeframe_requests_equal_span_windows(self):
        from types import SimpleNamespace
        now = datetime.now(timezone.utc)
        contexts = tuple(
            SimpleNamespace(timeframe=tf, latest_timestamp_utc=(now - timedelta(minutes=15)).isoformat())
            for tf in ("H4", "H1", "M15")
        )
        result = SimpleNamespace(timeframe_contexts=contexts, to_dict=lambda: {"alignment": "ALIGNED_BULLISH"})
        with patch("backend.gomez_alpha.app.fetch_history_window") as history, \
             patch("backend.gomez_alpha.app.analyze_multi_timeframe", return_value=result):
            history.side_effect = [object(), object(), object()]
            status, payload = self.request(
                "/api/v1/private/multi-timeframe?limit=50", "test-admin-token"
            )
        self.assertEqual(status, 200)
        self.assertEqual(payload["window_policy"], {"H4": 50, "H1": 200, "M15": 800})
        self.assertEqual(
            [(call.args[0], call.args[1], call.kwargs["provider"]) for call in history.call_args_list],
            [("H4", 50, "twelve_data"), ("H1", 200, "twelve_data"), ("M15", 800, "twelve_data")],
        )

    def test_multi_timeframe_readiness_reports_required_coverage(self):
        from types import SimpleNamespace
        now = datetime.now(timezone.utc) - timedelta(minutes=15)
        def batch(count):
            return SimpleNamespace(
                source="Twelve Data",
                candles=tuple(SimpleNamespace(timestamp_utc=now) for _ in range(count)),
            )
        with patch("backend.gomez_alpha.app.fetch_history_window",
                   side_effect=[batch(50), batch(200), batch(800)]) as history:
            status, payload = self.request(
                "/api/v1/private/multi-timeframe/readiness?limit=50", "test-admin-token"
            )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "READY_FOR_HISTORICAL_ANALYSIS")
        self.assertTrue(payload["analysis_available"])
        self.assertTrue(payload["source_consistent"])
        self.assertEqual([x["history_status"] for x in payload["timeframes"]],
                         ["SUFFICIENT", "SUFFICIENT", "SUFFICIENT"])
        self.assertEqual([call.kwargs["require_complete"] for call in history.call_args_list],
                         [False, False, False])

    def test_multi_timeframe_readiness_identifies_missing_m15_history(self):
        from types import SimpleNamespace
        now = datetime.now(timezone.utc) - timedelta(minutes=15)
        def batch(count):
            return SimpleNamespace(
                source="Twelve Data",
                candles=tuple(SimpleNamespace(timestamp_utc=now) for _ in range(count)),
            )
        with patch("backend.gomez_alpha.app.fetch_history_window",
                   side_effect=[batch(50), batch(200), batch(799)]):
            status, payload = self.request(
                "/api/v1/private/multi-timeframe/readiness?limit=50", "test-admin-token"
            )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "COLLECT_MORE_HISTORY")
        self.assertFalse(payload["analysis_available"])
        self.assertEqual(payload["timeframes"][2]["history_status"], "INSUFFICIENT")

    def test_multi_timeframe_rejects_excessive_window_before_fetch(self):
        with patch("backend.gomez_alpha.app.fetch_history_window") as history:
            status, payload = self.request(
                "/api/v1/private/multi-timeframe?limit=251", "test-admin-token"
            )
        self.assertEqual(status, 400)
        history.assert_not_called()

    def test_analysis_rejects_insufficient_history(self):
        now = datetime.now(timezone.utc) - timedelta(hours=2)
        candle = Candle("EURUSD", "M15", now, 1.08, 1.09, 1.07, 1.085, True, "twelve_data")
        batch = CandleBatch("EURUSD", "M15", "twelve_data", datetime.now(timezone.utc), (candle,))
        with patch("backend.gomez_alpha.app.fetch_history", return_value=batch):
            status, payload = self.request("/api/v1/private/analysis?timeframe=M15&limit=100", "test-admin-token")
        self.assertEqual(status, 422)
        self.assertEqual(payload["error"], "insufficient_or_invalid_history")



    def test_market_context_endpoint_requires_authentication(self):
        status, payload = self.request("/api/v1/private/market-context")
        self.assertEqual(status, 401)
        self.assertEqual(payload["error"], "unauthorized")

    def test_market_context_returns_missing_history_counts_without_analysis(self):
        from types import SimpleNamespace
        now = datetime.now(timezone.utc)
        def batch(count):
            return SimpleNamespace(candles=tuple(SimpleNamespace(timestamp_utc=now) for _ in range(count)))
        with patch("backend.gomez_alpha.app.fetch_history_window", side_effect=[batch(50), batch(99), batch(148)]) as history, patch("backend.gomez_alpha.app.analyze_market_context") as analyze:
            status, payload = self.request("/api/v1/private/market-context?limit=50", "test-admin-token")
        self.assertEqual(status, 409)
        self.assertEqual(payload["status"], "COLLECT_MORE_HISTORY")
        self.assertEqual(payload["stored_candles"], {"H4": 50, "H1": 99, "M15": 148})
        self.assertFalse(payload["analysis_available"])
        analyze.assert_not_called()
        self.assertEqual([call.args[:2] for call in history.call_args_list], [("H4",50),("H1",200),("M15",800)])

    def test_market_context_returns_integrated_analysis_when_history_complete(self):
        from types import SimpleNamespace
        now = datetime.now(timezone.utc)
        def batch(tf, count):
            return SimpleNamespace(timeframe=tf, candles=tuple(SimpleNamespace(timestamp_utc=now) for _ in range(count)))
        fake = SimpleNamespace(timeframe_contexts=(), to_dict=lambda: {"overall_context":"BULLISH"})
        with patch("backend.gomez_alpha.app.fetch_history_window", side_effect=[batch("H4",50),batch("H1",200),batch("M15",800)]), patch("backend.gomez_alpha.app.analyze_market_context", return_value=fake) as analyze:
            status, payload = self.request("/api/v1/private/market-context?limit=50", "test-admin-token")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "analysis_ready")
        self.assertFalse(payload["execution_enabled"])
        self.assertEqual(payload["analysis"]["overall_context"], "BULLISH")
        analyze.assert_called_once()

    def test_market_context_rejects_invalid_window_before_fetch(self):
        with patch("backend.gomez_alpha.app.fetch_history_window") as history:
            status, payload = self.request("/api/v1/private/market-context?limit=20", "test-admin-token")
        self.assertEqual(status, 400)
        history.assert_not_called()

if __name__ == "__main__":
    unittest.main()
