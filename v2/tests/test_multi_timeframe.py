import math
import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, CandleBatch, MarketDataError
from backend.gomez_alpha.multi_timeframe import analyze_multi_timeframe


def make_batch(timeframe, minutes, direction=1, count=80):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    candles = []
    for i in range(count):
        close = 1.08 + direction * i * 0.0001 + 0.0004 * math.sin(i * math.pi / 2)
        candles.append(Candle(
            "EURUSD", timeframe, start + timedelta(minutes=minutes * i),
            close - 0.00005, close + 0.0002, close - 0.0002, close,
            True, "unit-test",
        ))
    return CandleBatch("EURUSD", timeframe, "unit-test", datetime.now(timezone.utc), tuple(candles))


def three(direction=1, count=80):
    return {
        "H4": make_batch("H4", 240, direction, count),
        "H1": make_batch("H1", 60, direction, count),
        "M15": make_batch("M15", 15, direction, count),
    }


class MultiTimeframeTests(unittest.TestCase):
    def test_aligned_uptrend_is_descriptive_only(self):
        result = analyze_multi_timeframe(three(1))
        self.assertEqual(result.alignment, "ALIGNED_BULLISH")
        self.assertEqual(result.context_bias, "BULLISH")
        self.assertEqual([x.timeframe for x in result.timeframe_contexts], ["H4", "H1", "M15"])
        self.assertNotIn("signal", str(result.to_dict()).lower())
        self.assertNotIn("entry", str(result.to_dict()).lower())

    def test_aligned_downtrend(self):
        result = analyze_multi_timeframe(three(-1))
        self.assertEqual(result.alignment, "ALIGNED_BEARISH")

    def test_requires_all_timeframes(self):
        with self.assertRaises(MarketDataError):
            analyze_multi_timeframe({"H4": three()["H4"], "H1": three()["H1"]})

    def test_requires_at_least_fifty_candles(self):
        with self.assertRaises(MarketDataError):
            analyze_multi_timeframe(three(count=49))

    def test_rejects_wrong_timeframe_slot(self):
        batches = three()
        batches["H4"] = make_batch("H1", 60)
        with self.assertRaises(MarketDataError):
            analyze_multi_timeframe(batches)

    def test_rejects_forming_or_invalid_candle(self):
        batches = three()
        original = batches["M15"].candles
        bad = Candle("EURUSD", "M15", original[-1].timestamp_utc + timedelta(minutes=15),
                     1.08, 1.09, 1.07, 1.085, False, "unit-test")
        batches["M15"] = CandleBatch("EURUSD", "M15", "unit-test",
                                    datetime.now(timezone.utc), original[:-1] + (bad,))
        with self.assertRaises(MarketDataError):
            analyze_multi_timeframe(batches)


if __name__ == "__main__":
    unittest.main()
