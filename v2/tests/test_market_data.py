import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import (
    Candle, MarketDataError, validate_batch,
)


NOW = datetime.now(timezone.utc)


def candle(minutes_ago=15, **overrides):
    values = {
        "instrument": "EURUSD",
        "timeframe": "M15",
        "timestamp_utc": NOW - timedelta(minutes=minutes_ago),
        "open": 1.0800,
        "high": 1.0820,
        "low": 1.0790,
        "close": 1.0810,
        "is_closed": True,
        "source": "test-fixture",
    }
    values.update(overrides)
    return Candle(**values)


class CandleValidationTests(unittest.TestCase):
    def test_valid_closed_candle_passes(self):
        candle().validate()

    def test_rejects_forming_candle(self):
        with self.assertRaises(MarketDataError):
            candle(is_closed=False).validate()

    def test_rejects_bad_ohlc_relationship(self):
        with self.assertRaises(MarketDataError):
            candle(high=1.0700).validate()

    def test_rejects_non_finite_price(self):
        with self.assertRaises(MarketDataError):
            candle(close=float("nan")).validate()

    def test_rejects_naive_timestamp(self):
        with self.assertRaises(MarketDataError):
            candle(timestamp_utc=datetime.now()).validate()

    def test_rejects_future_timestamp(self):
        with self.assertRaises(MarketDataError):
            candle(timestamp_utc=NOW + timedelta(minutes=1)).validate()


class BatchValidationTests(unittest.TestCase):
    def test_accepts_oldest_to_newest_closed_candles(self):
        batch = validate_batch(
            [candle(30), candle(15)],
            source="test-fixture",
            timeframe="M15",
            collected_at_utc=NOW,
            minimum_count=2,
        )
        self.assertEqual(len(batch.candles), 2)

    def test_rejects_duplicate_or_reversed_timestamps(self):
        with self.assertRaises(MarketDataError):
            validate_batch(
                [candle(15), candle(15)],
                source="test-fixture",
                timeframe="M15",
                collected_at_utc=NOW,
            )

    def test_rejects_mixed_source(self):
        with self.assertRaises(MarketDataError):
            validate_batch(
                [candle(source="other-provider")],
                source="test-fixture",
                timeframe="M15",
                collected_at_utc=NOW,
            )

    def test_rejects_wrong_instrument(self):
        with self.assertRaises(MarketDataError):
            validate_batch(
                [candle(instrument="GBPUSD")],
                source="test-fixture",
                timeframe="M15",
                collected_at_utc=NOW,
            )

    def test_rejects_insufficient_history(self):
        with self.assertRaises(MarketDataError):
            validate_batch(
                [candle()],
                source="test-fixture",
                timeframe="M15",
                collected_at_utc=NOW,
                minimum_count=100,
            )


if __name__ == "__main__":
    unittest.main()
