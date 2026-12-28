import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.audit_dukascopy_dataset import audit_dataset


class DukascopyDatasetAuditTests(unittest.TestCase):
    def make_csv(self, timeframe, count, start_ms, repeat_close=False, flat_prefix=0):
        step = {"M15": 900000, "H1": 3600000, "H4": 14400000}[timeframe]
        temp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", newline="", delete=False)
        writer = csv.writer(temp)
        writer.writerow(["timestamp", "open", "high", "low", "close"])
        for i in range(count):
            if i < flat_prefix:
                writer.writerow([start_ms + i * step, 1.1, 1.1, 1.1, 1.1])
            else:
                close = 1.15 if repeat_close else 1.15 + i * 0.00001
                writer.writerow([start_ms + i * step, 1.1, 1.2, 1.0, close])
        temp.close()
        path = Path(temp.name)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return path

    def test_reports_ready_for_sufficient_synchronized_history(self):
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 50, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start),
        }
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(report["status"], "READY_FOR_HISTORICAL_ANALYSIS")
        self.assertTrue(report["synchronized_to_latest_m15_close"])
        self.assertFalse(report["repeated_close_review_required"])

    def test_rejects_stale_higher_timeframe_history(self):
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 50, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start),
        }
        paths["H4"] = self.make_csv("H4", 50, start - 5 * 24 * 3600000)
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

    def test_long_unchanged_close_run_requires_review(self):
        start = 1704067200000
        paths = {
            "H4": self.make_csv("H4", 50, start),
            "H1": self.make_csv("H1", 200, start),
            "M15": self.make_csv("M15", 800, start, repeat_close=True),
        }
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertTrue(report["repeated_close_review_required"])
        self.assertEqual(report["repeated_close_diagnostics"]["M15"]["max_consecutive_unchanged_closes"], 800)
        self.assertEqual(report["status"], "COLLECT_OR_REVIEW_DATA")


    def test_excludes_zero_range_placeholders_but_reports_them(self):
        start = 1704067200000
        # 816 M15 bars span the same 204 hours as 204 H1 and 51 H4 bars.
        paths = {
            "H4": self.make_csv("H4", 51, start),
            "H1": self.make_csv("H1", 204, start),
            "M15": self.make_csv("M15", 816, start, flat_prefix=16),
        }
        report = audit_dataset(paths, now=datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(report["status"], "READY_FOR_HISTORICAL_ANALYSIS")
        self.assertEqual(report["timeframes"]["M15"]["candle_count"], 800)
        self.assertEqual(report["timeframes"]["M15"]["excluded_zero_range_placeholder_count"], 16)
        self.assertEqual(report["short_intraday_gap_estimates"]["M15"], 0)
        self.assertFalse(report["repeated_close_review_required"])


if __name__ == "__main__":
    unittest.main()
