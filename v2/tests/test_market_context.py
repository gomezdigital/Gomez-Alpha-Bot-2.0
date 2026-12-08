import math, unittest
from datetime import datetime,timedelta,timezone
from backend.gomez_alpha.market_data import Candle,CandleBatch,MarketDataError
from backend.gomez_alpha.market_context import analyze_market_context

def batch(tf,mins,direction=1,n=80):
    count=n if tf=="H4" else (n-1)*(4 if tf=="H1" else 16)+1
    start=datetime(2026,1,1,tzinfo=timezone.utc); rows=[]
    for i in range(count):
        close=1.08+direction*i*.0001+.0004*math.sin(i*math.pi/2)
        rows.append(Candle("EURUSD",tf,start+timedelta(minutes=mins*i),close-.00005,close+.0002,close-.0002,close,True,"test"))
    return CandleBatch("EURUSD",tf,"test",datetime.now(timezone.utc),tuple(rows))
def three(direction=1): return {"H4":batch("H4",240,direction),"H1":batch("H1",60,direction),"M15":batch("M15",15,direction)}

class MarketContextTests(unittest.TestCase):
    def test_builds_context_for_all_timeframes(self):
        r=analyze_market_context(three())
        self.assertEqual([x.timeframe for x in r.timeframe_contexts],["H4","H1","M15"])
        self.assertEqual(r.status,"analysis_ready")
        self.assertEqual(r.directional_consensus,"BULLISH_CONSENSUS")
        self.assertEqual(r.weighted_score,6)
    def test_rejects_missing_timeframe(self):
        data=three(); data.pop("H1")
        with self.assertRaises(MarketDataError): analyze_market_context(data)
    def test_rejects_mixed_provider(self):
        data=three(); b=data["H1"]
        rows=tuple(Candle(c.instrument,c.timeframe,c.timestamp_utc,c.open,c.high,c.low,c.close,c.is_closed,"other") for c in b.candles)
        data["H1"]=CandleBatch(b.instrument,b.timeframe,"other",b.collected_at_utc,rows)
        with self.assertRaises(MarketDataError): analyze_market_context(data)
    def test_future_h4_candle_does_not_change_context(self):
        data=three(); first=analyze_market_context(data)
        b=data["H4"]; c=b.candles[-1]
        changed=Candle(c.instrument,c.timeframe,c.timestamp_utc,c.open,c.high+.1,c.low,c.close+.05,c.is_closed,c.source)
        data["H4"]=CandleBatch(b.instrument,b.timeframe,b.source,b.collected_at_utc,b.candles[:-1]+(changed,))
        second=analyze_market_context(data)
        self.assertEqual(first.timeframe_contexts,second.timeframe_contexts)
        self.assertEqual(first.directional_consensus,second.directional_consensus)
    def test_explanation_disclaims_probability(self):
        r=analyze_market_context(three())
        self.assertIn("not a probability",r.explanation)
        self.assertFalse(any("BUY" in x or "SELL" in x for x in r.limitations))

if __name__=="__main__": unittest.main()