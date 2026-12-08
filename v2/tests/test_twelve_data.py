import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
import json

from backend.gomez_alpha import twelve_data


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


class TwelveDataAdapterTests(unittest.TestCase):
    def test_requires_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(twelve_data.ProviderError):
                twelve_data.fetch_candles("M15")

    def test_rejects_unknown_timeframe(self):
        with self.assertRaises(twelve_data.ProviderError):
            twelve_data.fetch_candles("M5", api_key="not-a-real-key")

    def test_parses_closed_candles_oldest_first(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        older = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
        payload = {"meta":{"symbol":"EUR/USD"},"values":[
            {"datetime":old,"open":"1.0800","high":"1.0820","low":"1.0790","close":"1.0810"},
            {"datetime":older,"open":"1.0780","high":"1.0810","low":"1.0770","close":"1.0800"}
        ]}
        with patch.object(twelve_data, "urlopen", return_value=FakeResponse(payload)):
            batch = twelve_data.fetch_candles("M15", api_key="test-key")
        self.assertEqual(len(batch.candles), 2)
        self.assertLess(batch.candles[0].timestamp_utc, batch.candles[1].timestamp_utc)
        self.assertTrue(all(c.is_closed for c in batch.candles))

    def test_historical_outputsize_accepts_provider_maximum(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        payload = {"meta":{"symbol":"EUR/USD"},"values":[
            {"datetime":old,"open":"1.0800","high":"1.0820","low":"1.0790","close":"1.0810"}
        ]}
        with patch.object(twelve_data, "urlopen", return_value=FakeResponse(payload)) as call:
            batch = twelve_data.fetch_candles("M15", outputsize=5000, api_key="test-key")
        self.assertEqual(len(batch.candles), 1)
        self.assertIn("outputsize=5000", call.call_args.args[0].full_url)

    def test_rejects_outputsize_above_provider_maximum(self):
        with self.assertRaises(twelve_data.ProviderError):
            twelve_data.fetch_candles("M15", outputsize=5001, api_key="test-key")

    def test_provider_error_payload_is_not_accepted(self):
        payload = {"status":"error","message":"Invalid API key"}
        with patch.object(twelve_data, "urlopen", return_value=FakeResponse(payload)):
            with self.assertRaises(twelve_data.ProviderError):
                twelve_data.fetch_candles("M15", api_key="bad-key")


if __name__ == "__main__":
    unittest.main()
