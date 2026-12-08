import math
import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.backtest import BacktestConfig, run_ema_crossover_backtest
from backend.gomez_alpha.market_data import Candle, CandleBatch, MarketDataError


def make_batch(closes, timeframe="M15"):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    step = 15 if timeframe == "M15" else 60
    candles = []
    previous = closes[0]
    for index, close in enumerate(closes):
        candles.append(Candle(
            "EURUSD", timeframe, start + timedelta(minutes=step * index),
            previous, max(previous, close) + 0.0002,
            min(previous, close) - 0.0002, close, True, "unit-test",
        ))
        previous = close
    return CandleBatch("EURUSD", timeframe, "unit-test",
                       datetime.now(timezone.utc), tuple(candles))


class BacktestTests(unittest.TestCase):
    def test_monotonic_rise_does_not_invent_a_crossover(self):
        batch = make_batch([1.08 + i * 0.00001 for i in range(80)])
        result = run_ema_crossover_backtest(batch)
        self.assertEqual(result.trade_count, 0)
        self.assertEqual(result.total_net_pips, 0)

    def test_costs_reduce_net_result(self):
        closes = [1.10 - i * 0.0002 for i in range(60)] + [1.088 + i * 0.00025 for i in range(80)]
        batch = make_batch(closes)
        free = run_ema_crossover_backtest(batch, BacktestConfig(spread_pips=0, slippage_pips_per_side=0))
        charged = run_ema_crossover_backtest(batch, BacktestConfig(spread_pips=1.2, slippage_pips_per_side=0.2))
        self.assertGreater(free.trade_count, 0)
        self.assertEqual(free.trade_count, charged.trade_count)
        self.assertGreater(free.total_net_pips, charged.total_net_pips)
        self.assertGreater(charged.total_costs_pips, 0)

    def test_signal_fills_after_signal_candle(self):
        closes = [1.10 - i * 0.0002 for i in range(60)] + [1.088 + i * 0.00025 for i in range(80)]
        batch = make_batch(closes)
        result = run_ema_crossover_backtest(batch)
        self.assertGreater(result.trade_count, 0)
        candle_times = [c.timestamp_utc.isoformat() for c in batch.candles]
        for trade in result.trades:
            self.assertIn(trade.entry_time_utc, candle_times)
            self.assertGreaterEqual(trade.bars_held, 1)

    def test_rejects_non_m15(self):
        closes = [1.08 + math.sin(i / 3) * 0.001 for i in range(80)]
        with self.assertRaises(MarketDataError):
            run_ema_crossover_backtest(make_batch(closes, "H1"))

    def test_rejects_insufficient_history(self):
        with self.assertRaises(MarketDataError):
            run_ema_crossover_backtest(make_batch([1.08 + i * 0.00001 for i in range(51)]))

    def test_rejects_invalid_costs(self):
        with self.assertRaises(ValueError):
            run_ema_crossover_backtest(make_batch([1.08 + i * 0.00001 for i in range(80)]),
                                       BacktestConfig(spread_pips=-1))

    def test_gross_and_net_profit_metrics_are_distinguished(self):
        closes = [1.10 - i * 0.0002 for i in range(60)] + [1.088 + i * 0.00025 for i in range(80)]
        batch = make_batch(closes)
        free = run_ema_crossover_backtest(
            batch, BacktestConfig(spread_pips=0, slippage_pips_per_side=0)
        )
        charged = run_ema_crossover_backtest(
            batch, BacktestConfig(spread_pips=1.2, slippage_pips_per_side=0.2)
        )
        self.assertAlmostEqual(
            charged.gross_profit_pips,
            sum(max(0.0, trade.gross_pips) for trade in charged.trades),
        )
        self.assertAlmostEqual(
            charged.gross_loss_pips,
            sum(-min(0.0, trade.gross_pips) for trade in charged.trades),
        )
        self.assertAlmostEqual(
            charged.net_profit_pips,
            sum(max(0.0, trade.net_pips) for trade in charged.trades),
        )
        self.assertAlmostEqual(
            charged.net_loss_pips,
            sum(-min(0.0, trade.net_pips) for trade in charged.trades),
        )
        self.assertEqual(free.gross_profit_pips, charged.gross_profit_pips)
        self.assertEqual(free.gross_loss_pips, charged.gross_loss_pips)
        self.assertLess(charged.total_net_pips, free.total_net_pips)
        expected_net_factor = (
            round(charged.net_profit_pips / charged.net_loss_pips, 3)
            if charged.net_loss_pips else (None if charged.net_profit_pips else 0.0)
        )
        self.assertEqual(charged.profit_factor, expected_net_factor)

    def test_result_is_reproducible(self):
        closes = [1.10 - i * 0.0002 for i in range(60)] + [1.088 + i * 0.00025 for i in range(80)]
        batch = make_batch(closes)
        self.assertEqual(run_ema_crossover_backtest(batch).to_dict(),
                         run_ema_crossover_backtest(batch).to_dict())


if __name__ == "__main__":
    unittest.main()
