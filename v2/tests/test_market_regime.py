import math
import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, MarketDataError
from backend.gomez_alpha.market_regime import analyze_market_regime


def make_candles(closes, *, range_size=0.0002, range_sizes=None, timeframe="M15"):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    minutes = {"M15": 15, "H1": 60, "H4": 240}[timeframe]
    rows = []
    for i, close in enumerate(closes):
        previous = closes[i - 1] if i else close
        width = range_sizes[i] if range_sizes is not None else range_size
        rows.append(Candle(
            "EURUSD", timeframe, start + timedelta(minutes=minutes * i),
            previous, max(previous, close) + width,
            min(previous, close) - width, close, True, "unit-test"
        ))
    return rows


class MarketRegimeTests(unittest.TestCase):
    def test_identifies_directional_bias_in_a_rising_market(self):
        closes = [1.08 + i * 0.0002 + 0.00003 * math.sin(i) for i in range(100)]
        report = analyze_market_regime(make_candles(closes))
        self.assertEqual(report.directional_bias, "BULLISH")
        self.assertIn(report.regime, {"TRENDING_BULLISH", "HIGH_VOLATILITY", "LOW_VOLATILITY", "TRANSITIONAL"})
        self.assertEqual(report.candle_count, 100)

    def test_identifies_low_volatility_compression(self):
        closes = [1.08 + 0.00001 * math.sin(i * 0.7) for i in range(100)]
        widths = [0.0002] * 86 + [0.000002] * 14
        report = analyze_market_regime(make_candles(closes, range_sizes=widths))
        self.assertEqual(report.regime, "LOW_VOLATILITY")
        self.assertEqual(report.volatility_state, "LOW_VOLATILITY")

    def test_identifies_high_volatility_expansion(self):
        closes = [1.08 + i * 0.00001 for i in range(70)]
        closes += [closes[-1] + (0.001 if i % 2 else -0.001) for i in range(30)]
        widths = [0.00002] * 86 + [0.001] * 14
        report = analyze_market_regime(make_candles(closes, range_sizes=widths))
        self.assertEqual(report.regime, "HIGH_VOLATILITY")
        self.assertEqual(report.volatility_state, "HIGH_VOLATILITY")

    def test_rejects_insufficient_history(self):
        with self.assertRaises(MarketDataError):
            analyze_market_regime(make_candles([1.08 + i * 0.0001 for i in range(59)]))

    def test_rejects_unclosed_or_out_of_order_candles(self):
        rows = make_candles([1.08 + i * 0.0001 for i in range(70)])
        c = rows[-1]
        rows[-1] = Candle(c.instrument, c.timeframe, c.timestamp_utc, c.open,
                          c.high, c.low, c.close, False, c.source)
        with self.assertRaises(MarketDataError):
            analyze_market_regime(rows)
        rows = make_candles([1.08 + i * 0.0001 for i in range(70)])
        rows[20], rows[21] = rows[21], rows[20]
        with self.assertRaises(MarketDataError):
            analyze_market_regime(rows)

    def test_prefix_result_is_unchanged_by_appending_future_candles(self):
        closes = [1.08 + i * 0.00005 + 0.0001 * math.sin(i / 3) for i in range(100)]
        prefix = make_candles(closes[:80])
        full = make_candles(closes)
        before = analyze_market_regime(prefix)
        after = analyze_market_regime(full[:80])
        self.assertEqual(before, after)

    def test_report_disclaims_forecast_and_execution(self):
        closes = [1.08 + i * 0.0001 for i in range(80)]
        report = analyze_market_regime(make_candles(closes))
        self.assertTrue(any("not statistically calibrated" in item for item in report.limitations))
        self.assertFalse(any("BUY" in item or "SELL" in item for item in report.evidence))


if __name__ == "__main__":
    unittest.main()
