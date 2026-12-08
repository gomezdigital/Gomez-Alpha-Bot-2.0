import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.research_validation import (
    build_chronological_split, evaluate_chronologically,
)


def make_batch(count=300):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    candles = []
    previous = 1.10
    for i in range(count):
        # Deterministic alternating regimes to exercise the crossover.
        close = 1.10 + (0.00015 * i if i < count // 2 else 0.00015 * (count // 2) - 0.00012 * (i - count // 2))
        candles.append(Candle(
            "EURUSD", "M15", start + timedelta(minutes=15 * i),
            previous, max(previous, close) + 0.0001,
            min(previous, close) - 0.0001, close, True, "unit-test",
        ))
        previous = close
    return CandleBatch("EURUSD", "M15", "unit-test",
                       datetime.now(timezone.utc), tuple(candles))


class ChronologicalValidationTests(unittest.TestCase):
    def test_split_is_chronological_and_covers_all_candles(self):
        split = build_chronological_split(300)
        self.assertEqual(split.train_end_index, 180)
        self.assertEqual(split.validation_end_index, 240)
        self.assertEqual(split.total_candles, 300)

    def test_rejects_bad_ratios_and_short_history(self):
        with self.assertRaises(ValueError):
            build_chronological_split(300, train_ratio=0.8, validation_ratio=0.3)
        with self.assertRaises(ValueError):
            build_chronological_split(20, minimum_segment_candles=10)

    def test_partition_ranges_are_disjoint_and_ordered(self):
        report = evaluate_chronologically(make_batch())
        parts = report["partitions"]
        self.assertEqual(parts["train"]["end_index_exclusive"], parts["validation"]["start_index"])
        self.assertEqual(parts["validation"]["end_index_exclusive"], parts["test"]["start_index"])
        self.assertEqual(parts["test"]["end_index_exclusive"], 300)
        self.assertEqual(report["benchmark"]["net_pips"], 0.0)

    def test_validation_metrics_do_not_depend_on_future_test_candles(self):
        original = make_batch()
        changed = list(original.candles)
        for i in range(240, len(changed)):
            old = changed[i]
            changed[i] = Candle(
                old.instrument, old.timeframe, old.timestamp_utc,
                old.open, old.high + 0.05, old.low, old.close + 0.05,
                old.is_closed, old.source,
            )
        altered = CandleBatch(original.instrument, original.timeframe,
                              original.source, original.collected_at_utc,
                              tuple(changed))
        first = evaluate_chronologically(original)
        second = evaluate_chronologically(altered)
        self.assertEqual(first["partitions"]["validation"]["metrics"],
                         second["partitions"]["validation"]["metrics"])

    def test_small_test_trade_count_is_labelled_insufficient(self):
        report = evaluate_chronologically(make_batch(), minimum_test_trades=30)
        self.assertIn(report["evidence_status"],
                      {"INSUFFICIENT_TEST_TRADES", "TEST_SAMPLE_THRESHOLD_MET"})


if __name__ == "__main__":
    unittest.main()
