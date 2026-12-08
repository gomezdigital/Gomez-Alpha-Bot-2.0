import math
import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, CandleBatch, MarketDataError
from backend.gomez_alpha.multi_timeframe import analyze_multi_timeframe


def make_batch(timeframe, minutes, direction=1, count=80):
    # count represents the raw H4 window; H1/M15 cover the same time span.
    bars = count if timeframe == "H4" else (count - 1) * (4 if timeframe == "H1" else 16) + 1
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    candles = []
    for i in range(bars):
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

    def test_higher_timeframes_are_cut_off_at_latest_closed_m15(self):
        result = analyze_multi_timeframe(three())
        cutoff = datetime.fromisoformat(result.as_of_timestamp_utc)
        durations = {"H4": 240, "H1": 60, "M15": 15}
        for context in result.timeframe_contexts:
            candle_start = datetime.fromisoformat(context.latest_timestamp_utc)
            self.assertLessEqual(
                candle_start + timedelta(minutes=durations[context.timeframe]),
                cutoff,
            )
        self.assertEqual(result.as_of_timestamp_utc,
                         (three()["M15"].candles[-1].timestamp_utc + timedelta(minutes=15)).isoformat())

    def test_future_higher_timeframe_candle_cannot_change_context(self):
        batches = three()
        baseline = analyze_multi_timeframe(batches)
        h4 = batches["H4"]
        last = h4.candles[-1]
        changed = Candle(
            last.instrument, last.timeframe, last.timestamp_utc,
            last.open, last.high + 0.05, last.low, last.close + 0.04,
            last.is_closed, last.source,
        )
        batches["H4"] = CandleBatch(
            h4.instrument, h4.timeframe, h4.source, h4.collected_at_utc,
            h4.candles[:-1] + (changed,),
        )
        revised = analyze_multi_timeframe(batches)
        self.assertEqual(baseline.timeframe_contexts, revised.timeframe_contexts)
        self.assertEqual(baseline.alignment, revised.alignment)

    def test_rejects_mixed_providers_across_timeframes(self):
        batches = three()
        h1 = batches["H1"]
        changed = tuple(
            Candle(c.instrument, c.timeframe, c.timestamp_utc, c.open, c.high,
                   c.low, c.close, c.is_closed, "other-provider")
            for c in h1.candles
        )
        batches["H1"] = CandleBatch(
            "EURUSD", "H1", "other-provider", h1.collected_at_utc, changed
        )
        with self.assertRaises(MarketDataError):
            analyze_multi_timeframe(batches)

    def test_rejects_unaligned_candle_timestamp(self):
        batches = three()
        original = batches["M15"].candles
        last = original[-1]
        shifted = Candle(
            last.instrument, last.timeframe, last.timestamp_utc + timedelta(minutes=1),
            last.open, last.high, last.low, last.close, last.is_closed, last.source,
        )
        batches["M15"] = CandleBatch(
            "EURUSD", "M15", "unit-test", datetime.now(timezone.utc),
            original[:-1] + (shifted,),
        )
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
