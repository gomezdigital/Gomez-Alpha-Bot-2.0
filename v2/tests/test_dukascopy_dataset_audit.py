import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.audit_dukascopy_dataset import audit_dataset


class DukascopyDatasetAuditTests(unittest.TestCase):
    def make_csv(self, timeframe, count, start_ms):
        step = {"M15": 900000, "H1": 3600000, "H4": 14400000}[timeframe]
        temp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", newline="", delete=False)
        writer = csv.writer(temp)
        writer.writerow(["timestamp", "open", "high", "low", "close"])
        for i in range(count):
            writer.writerow([start_ms + i * step, 1.1, 1.2, 1.0, 1.15])
        temp.close()
        path = Path(temp.name)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return path

    def test_reports_ready_for_sufficient_synchronized_history(self):
        # Start all frames at the same UTC origin; final candle end aligns.
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 50, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start),
        }
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(report["status"], "READY_FOR_HISTORICAL_ANALYSIS")
        self.assertTrue(report["synchronized_to_latest_m15_close"])

    def test_rejects_stale_higher_timeframe_history(self):
        # M15 reaches 13:30 UTC; the latest H4 candle ends at 08:00,
        # which is more than one full H4 interval behind the M15 cutoff.
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 50, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start),
        }
        # Make the H4 series old while keeping the other frames recent.
        old_h4 = self.make_csv("H4", 50, start - 5 * 24 * 3600000)
        paths["H4"] = old_h4
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertFalse(report["synchronized_to_latest_m15_close"])
        self.assertEqual(report["status"], "COLLECT_OR_REVIEW_DATA")

    def test_reports_collect_more_when_history_is_short(self):
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 49, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start),
        }
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(report["status"], "COLLECT_OR_REVIEW_DATA")
        self.assertEqual(report["timeframes"]["H4"]["count_status"], "COLLECT_MORE")

    def test_missing_file_fails_closed(self):
        report = audit_dataset({"H4": "/not/here", "H1": "/not/here", "M15": "/not/here"})
        self.assertEqual(report["status"], "COLLECT_OR_REVIEW_DATA")
        self.assertEqual(len(report["errors"]), 3)


if __name__ == "__main__":
    unittest.main()
