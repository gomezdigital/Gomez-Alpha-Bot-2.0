import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, MarketDataError
from backend.gomez_alpha.market_analysis import analyze_market, _ema, _rsi


def candles_from_closes(closes):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = []
    for index, close in enumerate(closes):
        result.append(Candle(
            instrument="EURUSD", timeframe="M15",
            timestamp_utc=start + timedelta(minutes=15 * index),
            open=close - 0.0001, high=close + 0.0005,
            low=close - 0.0005, close=close,
            is_closed=True, source="unit-test",
        ))
    return result


class IndicatorTests(unittest.TestCase):
    def test_ema_returns_none_with_insufficient_history(self):
        self.assertIsNone(_ema([1.0, 2.0], 3))

    def test_ema_calculates_after_warmup(self):
        self.assertAlmostEqual(_ema([1, 2, 3], 3), 2.0)

    def test_rsi_is_100_for_only_gains(self):
        self.assertEqual(_rsi([float(i) for i in range(20)]), 100.0)


class MarketAnalysisTests(unittest.TestCase):
    def test_requires_at_least_twenty_bars(self):
        with self.assertRaises(MarketDataError):
            analyze_market(candles_from_closes([1.1] * 19))

    def test_returns_analysis_without_trade_signal(self):
        data = candles_from_closes([1.08 + i * 0.0001 for i in range(60)])
        result = analyze_market(data)
        self.assertEqual(result.instrument, "EURUSD")
        self.assertEqual(result.timeframe, "M15")
        self.assertEqual(result.candle_count, 60)
        self.assertIsNotNone(result.ema20)
        self.assertIsNotNone(result.ema50)
        self.assertIsNotNone(result.rsi14)
        self.assertIsNotNone(result.atr14)
        self.assertIn(result.structure, {"UPTREND_HH_HL", "DOWNTREND_LH_LL", "MIXED_OR_RANGE", "INSUFFICIENT_SWINGS"})
        self.assertFalse(any("SIGNAL" in item.name or "ENTRY" in item.name for item in result.observations))

    def test_rejects_out_of_order_data(self):
        data = candles_from_closes([1.08 + i * 0.0001 for i in range(20)])
        data[10], data[11] = data[11], data[10]
        with self.assertRaises(MarketDataError):
            analyze_market(data)


if __name__ == "__main__":
    unittest.main()
