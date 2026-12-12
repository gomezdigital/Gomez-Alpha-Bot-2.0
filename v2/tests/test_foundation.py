import json
import threading
import os
from unittest.mock import patch
import unittest
from http.client import HTTPConnection

from backend.gomez_alpha.config import Settings
from backend.gomez_alpha.models import EngineState, build_overview
from backend.gomez_alpha.app import create_server


class ConfigurationTests(unittest.TestCase):
    def test_initial_trading_profile_is_locked(self):
        settings = Settings()
        settings.validate()
        self.assertEqual(settings.instrument, "EURUSD")
        self.assertEqual(settings.entry_timeframe, "M15")
        self.assertEqual(settings.context_timeframes, ("H1", "H4"))
        self.assertTrue(settings.research_only)
        self.assertFalse(settings.execution_enabled)

    def test_execution_cannot_be_enabled_in_foundation(self):
        with self.assertRaises(ValueError):
            Settings(execution_enabled=True).validate()

    def test_invalid_port_is_rejected(self):
        with self.assertRaises(ValueError):
            Settings(port=70000).validate()

    def test_render_environment_uses_platform_host_and_port(self):
        with patch.dict(os.environ, {"RENDER": "true", "PORT": "10000"}, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.host, "0.0.0.0")
        self.assertEqual(settings.port, 10000)

    def test_local_environment_keeps_loopback_default(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.host, "127.0.0.1")
        self.assertEqual(settings.port, 8765)


class OverviewTests(unittest.TestCase):
    def test_no_market_or_news_data_is_fabricated(self):
        payload = build_overview(Settings()).to_dict()
        self.assertIsNone(payload["market_price"])
        self.assertIsNone(payload["last_market_update_utc"])
        self.assertEqual(payload["market_data_state"], "STORED_HISTORY_ONLY")
        self.assertEqual(payload["news_state"], "NOT_CONNECTED")
        self.assertFalse(payload["execution_enabled"])
        states = {engine["state"] for engine in payload["engines"]}
        self.assertIn(EngineState.IMPLEMENTED.value, states)
        self.assertIn(EngineState.NOT_CONNECTED.value, states)
        self.assertIn(EngineState.NOT_IMPLEMENTED.value, states)
        self.assertEqual(payload["milestones"][-1]["id"], "32")\n        self.assertEqual(payload["milestones"][-1]["state"], "IN_PROGRESS")\n        self.assertTrue(any(engine["name"] == "Market Regime Detection Engine"\n                            and engine["state"] == EngineState.IMPLEMENTED.value\n                            for engine in payload["engines"]))\n        self.assertTrue(any(engine["name"] == "Dukascopy Isolated History"\n                            and "zero Dukascopy candle rows" in engine["detail"]\n                            for engine in payload["engines"]))
        self.assertTrue(any(engine["name"] == "Rolling Walk-Forward Engine"
                            for engine in payload["engines"]))


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        self.server = create_server(Settings(host="127.0.0.1", port=0))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def get_json(self, path):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response.status, json.loads(body.decode("utf-8"))

    def test_health_endpoint_reports_research_only(self):
        status, payload = self.get_json("/api/v1/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["mode"], "RESEARCH_ONLY")
        self.assertFalse(payload["execution_enabled"])

    def test_overview_endpoint_returns_safe_defaults(self):
        status, payload = self.get_json("/api/v1/overview")
        self.assertEqual(status, 200)
        self.assertEqual(payload["instrument"], "EURUSD")
        self.assertEqual(payload["entry_timeframe"], "M15")
        self.assertEqual(payload["context_timeframes"], ["H1", "H4"])
        self.assertIsNone(payload["market_price"])

    def test_unknown_api_route_returns_404(self):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", "/api/v1/does-not-exist")
        response = connection.getresponse()
        self.assertEqual(response.status, 404)
        response.read()
        connection.close()


if __name__ == "__main__":
    unittest.main()
