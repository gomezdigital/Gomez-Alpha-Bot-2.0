import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.gomez_alpha.data_freshness import assess_freshness

class FreshnessTests(unittest.TestCase):
    def setUp(self): self.now=datetime(2026,12,8,12,0,tzinfo=timezone.utc)
    def context(self,tf,minutes): return SimpleNamespace(timeframe=tf,latest_timestamp_utc=(self.now-timedelta(minutes=minutes)).isoformat())
    def test_fresh(self):
        r=assess_freshness([self.context("H4",120),self.context("H1",60),self.context("M15",15)],self.now)
        self.assertEqual(r["status"],"FRESH")
    def test_stale_m15(self):
        r=assess_freshness([self.context("H4",120),self.context("H1",60),self.context("M15",46)],self.now)
        self.assertEqual(r["status"],"STALE"); self.assertIn("refresh collection",r["warning"])
    def test_future_age_clamped(self):
        r=assess_freshness([self.context("M15",-5)],self.now)
        self.assertEqual(r["timeframes"][0]["age_minutes"],0)
    def test_naive_now_rejected(self):
        with self.assertRaises(ValueError): assess_freshness([self.context("M15",10)],datetime(2026,12,8,12))

if __name__=="__main__": unittest.main()
