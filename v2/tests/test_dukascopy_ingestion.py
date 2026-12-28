import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.ingest_dukascopy_history import read_candles, upload


class DukascopyIngestionTests(unittest.TestCase):
    def make_csv(self, rows):
        temp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", newline="", delete=False)
        writer = csv.writer(temp)
        writer.writerow(["timestamp", "open", "high", "low", "close"])
        writer.writerows(rows)
        temp.close()
        self.addCleanup(lambda: Path(temp.name).unlink(missing_ok=True))
        return Path(temp.name)

    def test_normalizes_epoch_ms_and_sorts(self):
        path = self.make_csv([
            [1796688900000, 1.1, 1.2, 1.0, 1.15],
            [1796688000000, 1.0, 1.1, 0.9, 1.05],
        ])
        candles = read_candles(path, "M15", now=datetime(2027, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(len(candles), 2)
        self.assertLess(candles[0]["timestamp_utc"], candles[1]["timestamp_utc"])

    def test_excludes_zero_range_placeholders_by_default(self):
        start = 1796688000000
        path = self.make_csv([
            [start, 1.1, 1.1, 1.1, 1.1],
            [start + 900000, 1.1, 1.2, 1.0, 1.15],
        ])
        usable = read_candles(path, "M15", now=datetime(2027, 1, 1, tzinfo=timezone.utc))
        source = read_candles(path, "M15", now=datetime(2027, 1, 1, tzinfo=timezone.utc), include_flat=True)
        self.assertEqual(len(usable), 1)
        self.assertEqual(len(source), 2)

    def test_rejects_duplicate_timestamps(self):
        path = self.make_csv([[1796688000000, 1, 1.1, .9, 1.05], [1796688000000, 1, 1.1, .9, 1.05]])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            read_candles(path, "M15", now=datetime(2027, 1, 1, tzinfo=timezone.utc))

    def test_rejects_bad_ohlc(self):
        path = self.make_csv([[1796688000000, 1, .8, .9, 1.05]])
        with self.assertRaisesRegex(ValueError, "OHLC"):
            read_candles(path, "M15", now=datetime(2027, 1, 1, tzinfo=timezone.utc))

    def test_excludes_forming_candles(self):
        path = self.make_csv([[1796688000000, 1, 1.1, .9, 1.05]])
        candles = read_candles(path, "M15", now=datetime.fromtimestamp(1796688000 + 14 * 60, tz=timezone.utc))
        self.assertEqual(candles, [])

    def test_dry_run_batches_at_most_100(self):
        start = 1704067200000
        rows = [[start + i * 900000, 1, 1.1, .9, 1.05] for i in range(205)]
        path = self.make_csv(rows)
        result = upload(path, "M15", "", "", dry_run=True)
        self.assertEqual(result["received_count"], 205)
        self.assertEqual(result["excluded_flat_candle_count"], 0)
        self.assertEqual(result["batches"], 3)
        self.assertEqual(result["status"], "DRY_RUN_VALIDATED")

    def test_smoke_cap_limits_to_one_batch(self):
        start = 1704067200000
        rows = [[start + i * 900000, 1, 1.1, .9, 1.05] for i in range(205)]
        path = self.make_csv(rows)
        result = upload(path, "M15", "", "", dry_run=True, max_candles=10)
        self.assertEqual(result["received_count"], 10)
        self.assertEqual(result["batches"], 1)
        self.assertEqual(result["max_candles_cap"], 10)

    def test_rejects_smoke_cap_above_single_batch(self):
        path = self.make_csv([[1704067200000, 1, 1.1, .9, 1.05]])
        with self.assertRaisesRegex(ValueError, "between 1 and 100"):
            upload(path, "M15", "", "", dry_run=True, max_candles=101)

    def test_dry_run_reports_and_excludes_flat_rows(self):
        start = 1704067200000
        rows = [
            [start, 1.1, 1.1, 1.1, 1.1],
            [start + 900000, 1.1, 1.2, 1.0, 1.15],
        ]
        path = self.make_csv(rows)
        result = upload(path, "M15", "", "", dry_run=True)
        self.assertEqual(result["received_count"], 1)
        self.assertEqual(result["excluded_flat_candle_count"], 1)


if __name__ == "__main__":
    unittest.main()
