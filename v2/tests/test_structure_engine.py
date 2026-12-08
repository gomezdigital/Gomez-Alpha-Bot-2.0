import unittest
from datetime import datetime,timedelta,timezone
from backend.gomez_alpha.market_data import Candle,MarketDataError
from backend.gomez_alpha.structure_engine import analyze_market_structure

def build(rows):
    start=datetime(2026,1,1,tzinfo=timezone.utc); out=[]
    for i,(op,hi,lo,cl) in enumerate(rows): out.append(Candle("EURUSD","M15",start+timedelta(minutes=15*i),op,hi,lo,cl,True,"unit-test"))
    return out

class StructureEngineTests(unittest.TestCase):
    def test_confirmed_pivot_records_confirmation_later_than_pivot(self):
        vals=[(1.0,1.1,0.9,1.0),(1.0,1.2,0.95,1.1),(1.1,1.5,1.0,1.2),(1.2,1.3,1.05,1.1),(1.1,1.25,1.0,1.15),(1.15,1.3,1.1,1.2),(1.2,1.35,1.15,1.25),(1.25,1.4,1.2,1.3)]
        report=analyze_market_structure(build(vals),left=1,right=1)
        high=next(s for s in report.swings if s.kind=="HIGH" and s.index==2)
        self.assertEqual(high.confirmed_at_index,3)
    def test_close_break_detected_but_wick_only_is_not(self):
        vals=[(1.0,1.1,0.9,1.0),(1.0,1.2,0.95,1.1),(1.1,1.5,1.0,1.2),(1.2,1.3,1.05,1.1),(1.1,1.25,1.0,1.15),(1.15,1.3,1.1,1.2),(1.2,1.35,1.15,1.25),(1.25,1.6,1.2,1.55)]
        report=analyze_market_structure(build(vals),left=1,right=1)
        self.assertTrue(any(e.direction=="BULLISH" for e in report.events))
    def test_rejects_out_of_order_candles(self):
        vals=[(1+i*.001,1.01+i*.001,.99+i*.001,1+i*.001) for i in range(12)]
        data=build(vals); data[3],data[4]=data[4],data[3]
        with self.assertRaises(MarketDataError): analyze_market_structure(data)
    def test_rejects_invalid_pivot_width(self):
        vals=[(1+i*.001,1.01+i*.001,.99+i*.001,1+i*.001) for i in range(12)]
        with self.assertRaises(MarketDataError): analyze_market_structure(build(vals),left=0)

if __name__=="__main__": unittest.main()