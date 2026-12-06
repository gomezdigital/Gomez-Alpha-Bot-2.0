import json
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.supabase_ingest import StorageError, persist_batch


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


class SupabaseIngestTests(unittest.TestCase):
    def setUp(self):
        self.batch = CandleBatch(
            "EURUSD", "M15", "Twelve Data", datetime.now(timezone.utc),
            (Candle("EURUSD", "M15", datetime(2026, 1, 1, tzinfo=timezone.utc),
                    1.08, 1.09, 1.07, 1.085, True, "Twelve Data"),),
        )

    def test_requires_endpoint_and_token(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(StorageError):
                persist_batch(self.batch)

    def test_posts_normalized_closed_candle_and_secret_header(self):
        with patch.dict(os.environ, {
            "SUPABASE_INGEST_URL": "https://example.supabase.co/functions/v1/ingest-market-data",
            "GOMEZ_ADMIN_TOKEN": "private-token",
        }), patch("backend.gomez_alpha.supabase_ingest.urlopen",
                 return_value=FakeResponse({"status": "stored", "received_count": 1})) as call:
            result = persist_batch(self.batch)
        request = call.call_args.args[0]
        self.assertEqual(request.get_header("X-gomez-ingest-token"), "private-token")
        sent = json.loads(request.data.decode())
        self.assertEqual(sent["instrument"], "EURUSD")
        self.assertTrue(sent["candles"][0]["is_closed"])
        self.assertEqual(result["status"], "stored")


if __name__ == "__main__":
    unittest.main()
