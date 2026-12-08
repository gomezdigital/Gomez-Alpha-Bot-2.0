import unittest
from datetime import datetime, timedelta, timezone
from backend.gomez_alpha.market_data import Candle, MarketDataError
from backend.gomez_alpha.price_movement import analyze_price_movement

def make_candles(closes, final_shape=None):
    start=datetime(2026,1,1,tzinfo=timezone.utc); rows=[]
    for i,close in enumerate(closes):
        op=closes[i-1] if i else close; hi=max(op,close)+0.0002; lo=min(op,close)-0.0002
        if i==len(closes)-1 and final_shape: op,hi,lo,close=final_shape
        rows.append(Candle("EURUSD","M15",start+timedelta(minutes=15*i),op,hi,lo,close,True,"unit-test"))
    return rows

class PriceMovementTests(unittest.TestCase):
    def test_reports_observations_without_trade_signal(self):
        report=analyze_price_movement(make_candles([1.08+i*0.0001 for i in range(60)])).to_dict()
        self.assertEqual(report["momentum"]["direction"],"UP")
        self.assertIn(report["volatility"]["regime"],{"EXPANDING","CONTRACTING","STABLE"})
        self.assertEqual(report["candle_behaviour"]["direction"],"BULLISH")
        self.assertFalse(any("BUY" in x or "SELL" in x for x in report["interpretation"]))
    def test_detects_upper_wick_rejection(self):
        data=make_candles([1.08+i*0.00001 for i in range(60)],(1.0806,1.0810,1.0805,1.08055))
        self.assertEqual(analyze_price_movement(data).candle_behaviour.pressure,"UPPER_REJECTION")
    def test_rejects_insufficient_history(self):
        with self.assertRaises(MarketDataError): analyze_price_movement(make_candles([1.08+i*0.0001 for i in range(49)]))
    def test_rejects_out_of_order_candles(self):
        data=make_candles([1.08+i*0.0001 for i in range(60)]); data[10],data[11]=data[11],data[10]
        with self.assertRaises(MarketDataError): analyze_price_movement(data)

if __name__=="__main__": unittest.main()