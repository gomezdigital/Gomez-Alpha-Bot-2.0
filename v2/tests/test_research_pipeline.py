import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.research_pipeline import run_research_pipeline


def make_batch(count=900):
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candles = []
    previous = 1.10
    for i in range(count):
        # Deterministic alternating trends create crossover opportunities.
        phase = (i // 75) % 2
        slope = 0.00012 if phase == 0 else -0.00012
        close = previous + slope
        candles.append(Candle(
            "EURUSD", "M15", start + timedelta(minutes=15 * i),
            previous, max(previous, close) + 0.00005,
            min(previous, close) - 0.00005, close, True, "pipeline-test",
        ))
        previous = close
    return CandleBatch(
        "EURUSD", "M15", "pipeline-test", datetime.now(timezone.utc),
        tuple(candles),
    )


class ResearchPipelineTests(unittest.TestCase):
    def test_pipeline_connects_existing_engines(self):
        report = run_research_pipeline(
            make_batch(), initial_train_candles=500,
            test_window_candles=100, minimum_test_trades_per_fold=1,
            minimum_chronological_test_trades=1,
        )
        self.assertEqual(report["status"], "COMPLETED")
        names = {engine["name"] for engine in report["engine_chain"]}
        self.assertIn("Historical Market Data", names)
        self.assertIn("Technical Market Analysis", names)
        self.assertIn("Baseline Backtester", names)
        self.assertIn("Chronological Validation", names)
        self.assertIn("Rolling Walk-Forward", names)
        self.assertEqual(report["walk_forward"]["status"], "COMPLETED")
        self.assertIn("total_net_pips", report["walk_forward"]["aggregate_out_of_sample"])

    def test_pipeline_does_not_fabricate_higher_timeframe_data(self):
        report = run_research_pipeline(
            make_batch(), initial_train_candles=500,
            test_window_candles=100, minimum_test_trades_per_fold=1,
        )
        higher = next(
            engine for engine in report["engine_chain"]
            if engine["name"] == "H1/H4 Multi-Timeframe Context"
        )
        self.assertEqual(higher["state"], "NOT_CONNECTED")
        self.assertEqual(report["baseline_backtest"]["config"]["spread_pips"], 1.2)

    def test_short_history_degrades_walk_forward_without_fake_results(self):
        report = run_research_pipeline(
            make_batch(300), initial_train_candles=500,
            test_window_candles=100,
        )
        self.assertEqual(report["walk_forward"]["status"], "INSUFFICIENT_HISTORY")
        self.assertEqual(report["walk_forward"]["fold_count"], 0)
        self.assertEqual(report["status"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
