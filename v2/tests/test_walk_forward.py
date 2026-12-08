import unittest
from datetime import datetime, timedelta, timezone

from backend.gomez_alpha.market_data import Candle, CandleBatch
from backend.gomez_alpha.walk_forward import (
    build_walk_forward_windows, evaluate_walk_forward,
)


def make_batch(count=360):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    candles = []
    previous = 1.10
    for i in range(count):
        # Several deterministic trend changes to exercise repeated folds.
        phase = (i // 60) % 2
        slope = 0.00012 if phase == 0 else -0.00012
        close = previous + slope
        candles.append(Candle(
            "EURUSD", "M15", start + timedelta(minutes=15 * i),
            previous, max(previous, close) + 0.00005,
            min(previous, close) - 0.00005, close, True, "unit-test",
        ))
        previous = close
    return CandleBatch("EURUSD", "M15", "unit-test",
                       datetime.now(timezone.utc), tuple(candles))


class WalkForwardTests(unittest.TestCase):
    def test_windows_expand_training_and_do_not_overlap(self):
        windows = build_walk_forward_windows(
            360, initial_train_candles=120, test_window_candles=60,
        )
        self.assertGreaterEqual(len(windows), 2)
        for index, fold in enumerate(windows):
            self.assertEqual(fold["train_end_index_exclusive"], fold["test_start_index"])
            if index:
                self.assertEqual(windows[index - 1]["test_end_index_exclusive"],
                                 fold["test_start_index"])
                self.assertGreater(fold["train_end_index_exclusive"],
                                   windows[index - 1]["train_end_index_exclusive"])
        self.assertEqual(windows[-1]["test_end_index_exclusive"], 360)

    def test_small_tail_is_merged_into_previous_fold(self):
        windows = build_walk_forward_windows(
            315, initial_train_candles=120, test_window_candles=60,
            minimum_test_candles=20,
        )
        self.assertEqual(windows[-1]["test_end_index_exclusive"], 315)
        self.assertGreaterEqual(
            windows[-1]["test_end_index_exclusive"] - windows[-1]["test_start_index"], 20
        )

    def test_rejects_insufficient_history_and_invalid_settings(self):
        with self.assertRaises(ValueError):
            build_walk_forward_windows(130, initial_train_candles=120,
                                       test_window_candles=60)
        with self.assertRaises(ValueError):
            build_walk_forward_windows(360, initial_train_candles=120,
                                       test_window_candles=10,
                                       minimum_test_candles=20)

    def test_future_changes_do_not_change_earlier_fold_metrics(self):
        original = make_batch()
        changed = list(original.candles)
        # Change only the last test block; prior fold outputs must be invariant.
        for i in range(300, len(changed)):
            old = changed[i]
            changed[i] = Candle(
                old.instrument, old.timeframe, old.timestamp_utc,
                old.open, old.high + 0.03, old.low, old.close + 0.03,
                old.is_closed, old.source,
            )
        altered = CandleBatch(original.instrument, original.timeframe,
                              original.source, original.collected_at_utc,
                              tuple(changed))
        first = evaluate_walk_forward(
            original, initial_train_candles=120, test_window_candles=60,
            minimum_test_trades_per_fold=1,
        )
        second = evaluate_walk_forward(
            altered, initial_train_candles=120, test_window_candles=60,
            minimum_test_trades_per_fold=1,
        )
        self.assertEqual(first["folds"][:-1], second["folds"][:-1])

    def test_report_has_multiple_folds_and_aggregate_metrics(self):
        report = evaluate_walk_forward(
            make_batch(), initial_train_candles=120, test_window_candles=60,
            minimum_test_trades_per_fold=1,
        )
        self.assertGreaterEqual(report["fold_count"], 2)
        self.assertIn("total_net_pips", report["aggregate_out_of_sample"])
        self.assertEqual(report["method"], "expanding_window_rolling_walk_forward")

    def test_each_fold_trades_only_inside_its_test_boundaries(self):
        batch = make_batch()
        report = evaluate_walk_forward(
            batch, initial_train_candles=120, test_window_candles=60,
            minimum_test_trades_per_fold=1,
        )
        for fold in report["folds"]:
            start = batch.candles[fold["test_start_index"]].timestamp_utc.isoformat()
            end = batch.candles[fold["test_end_index_exclusive"] - 1].timestamp_utc.isoformat()
            for trade in fold["metrics"]["trades"]:
                self.assertGreaterEqual(trade["entry_time_utc"], start)
                self.assertLessEqual(trade["exit_time_utc"], end)


if __name__ == "__main__":
    unittest.main()
