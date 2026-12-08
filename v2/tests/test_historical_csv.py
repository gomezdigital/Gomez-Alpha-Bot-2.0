import unittest
from datetime import datetime, timezone

from backend.gomez_alpha.historical_csv import (
    HistoricalImportError, assess_historical_quality, import_m15_csv,
)


CSV = """timestamp,open,high,low,close
1796688000000,1.0800,1.0810,1.0790,1.0805
1796688900000,1.0805,1.0820,1.0800,1.0815
"""


class HistoricalCsvImportTests(unittest.TestCase):
    def test_imports_epoch_millisecond_rows_oldest_first(self):
        batch = import_m15_csv(CSV)
        self.assertEqual(len(batch.candles), 2)
        self.assertEqual(batch.candles[0].timeframe, "M15")
        self.assertEqual(batch.candles[0].source, "Dukascopy historical CSV")

    def test_sorts_rows_chronologically(self):
        rows = "\n".join(CSV.strip().splitlines()[0:1] + list(reversed(CSV.strip().splitlines()[1:]))) + "\n"
        batch = import_m15_csv(rows)
        self.assertLess(batch.candles[0].timestamp_utc, batch.candles[1].timestamp_utc)

    def test_rejects_duplicate_timestamps(self):
        rows = CSV + "1796688000000,1.08,1.081,1.079,1.0805\n"
        with self.assertRaisesRegex(HistoricalImportError, "duplicate"):
            import_m15_csv(rows)

    def test_rejects_missing_columns(self):
        with self.assertRaises(HistoricalImportError):
            import_m15_csv("timestamp,open,close\n1796688000000,1.08,1.08")

    def test_rejects_non_quarter_hour_timestamp(self):
        with self.assertRaisesRegex(HistoricalImportError, "aligned"):
            import_m15_csv("timestamp,open,high,low,close\n1796102460000,1.08,1.081,1.079,1.08")

    def test_rejects_invalid_ohlc(self):
        with self.assertRaises(HistoricalImportError):
            import_m15_csv("timestamp,open,high,low,close\n1796688000000,1.08,1.07,1.079,1.08")

    def test_quality_report_counts_short_gaps(self):
        rows = "timestamp,open,high,low,close\n1796688000000,1.08,1.081,1.079,1.0805\n1796689800000,1.0805,1.082,1.08,1.0815\n"
        report = assess_historical_quality(import_m15_csv(rows))
        self.assertEqual(report["potential_gap_count"], 1)
        self.assertEqual(report["potential_missing_intervals"][0]["missing_intervals_estimate"], 1)

    def test_weekend_sized_closure_is_not_flagged_as_intraday_gap(self):
        rows = "timestamp,open,high,low,close\n1796688000000,1.08,1.081,1.079,1.0805\n1796778000000,1.0805,1.082,1.08,1.0815\n"
        report = assess_historical_quality(import_m15_csv(rows))
        self.assertEqual(report["potential_gap_count"], 0)


if __name__ == "__main__":
    unittest.main()
