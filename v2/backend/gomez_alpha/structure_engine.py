"""Causal swing-structure and close-confirmed break observations."""
from dataclasses import asdict, dataclass
from typing import Sequence
from .market_data import Candle, MarketDataError

@dataclass(frozen=True)
class ConfirmedSwing:
    index: int
    confirmed_at_index: int
    timestamp_utc: str
    confirmed_at_utc: str
    price: float
    kind: str

@dataclass(frozen=True)
class StructureEvent:
    kind: str
    direction: str
    candle_index: int
    timestamp_utc: str
    broken_swing_index: int
    level: float
    close: float

@dataclass(frozen=True)
class MarketStructureReport:
    instrument: str
    timeframe: str
    candle_count: int
    swing_count: int
    bias: str
    latest_event: str
    swings: tuple[ConfirmedSwing, ...]
    events: tuple[StructureEvent, ...]
    notes: tuple[str, ...]
    def to_dict(self) -> dict:
        return asdict(self)

def _bias(swings: Sequence[ConfirmedSwing]) -> str:
    highs=[s.price for s in swings if s.kind=="HIGH"]
    lows=[s.price for s in swings if s.kind=="LOW"]
    if len(highs)<2 or len(lows)<2: return "UNDEFINED"
    hh,hl=highs[-1]>highs[-2],lows[-1]>lows[-2]
    lh,ll=highs[-1]<highs[-2],lows[-1]<lows[-2]
    if hh and hl: return "BULLISH"
    if lh and ll: return "BEARISH"
    return "RANGE_OR_MIXED"

def analyze_market_structure(candles: Sequence[Candle], left: int=2, right: int=2) -> MarketStructureReport:
    """Detect confirmed pivots and later close-based breaks without future leakage."""
    if left<1 or right<1: raise MarketDataError("left and right pivot widths must be positive")
    if len(candles)<left+right+5: raise MarketDataError("insufficient candles for confirmed swing analysis")
    previous=None
    for c in candles:
        c.validate()
        if previous is not None and c.timestamp_utc<=previous: raise MarketDataError("structure candles must be strictly chronological")
        previous=c.timestamp_utc
    instrument,timeframe=candles[-1].instrument,candles[-1].timeframe
    if any(c.instrument!=instrument or c.timeframe!=timeframe for c in candles): raise MarketDataError("one instrument and timeframe are required")
    swings=[]; events=[]; broken=set()
    for current in range(left+right,len(candles)):
        candidate=current-right
        window=candles[candidate-left:candidate+right+1]
        pivot=candles[candidate]
        if pivot.high==max(x.high for x in window) and sum(x.high==pivot.high for x in window)==1:
            swings.append(ConfirmedSwing(candidate,current,pivot.timestamp_utc.isoformat(),candles[current].timestamp_utc.isoformat(),pivot.high,"HIGH"))
        if pivot.low==min(x.low for x in window) and sum(x.low==pivot.low for x in window)==1:
            swings.append(ConfirmedSwing(candidate,current,pivot.timestamp_utc.isoformat(),candles[current].timestamp_utc.isoformat(),pivot.low,"LOW"))
        swings.sort(key=lambda x:x.index)
        bias=_bias(swings)
        bar=candles[current]
        highs=[s for s in swings if s.kind=="HIGH" and s.index not in broken]
        lows=[s for s in swings if s.kind=="LOW" and s.index not in broken]
        # A break is recorded only after its swing has been confirmed and a later candle closes beyond it.
        candidates=[]
        if highs and bar.close>highs[-1].price: candidates.append((highs[-1],"BULLISH"))
        if lows and bar.close<lows[-1].price: candidates.append((lows[-1],"BEARISH"))
        for swing,direction in candidates:
            if swing.confirmed_at_index>current or swing.index in broken: continue
            if direction=="BULLISH": kind="BOS_BULLISH" if bias=="BULLISH" else "CHOCH_BULLISH" if bias=="BEARISH" else "STRUCTURE_BREAK_BULLISH"
            else: kind="BOS_BEARISH" if bias=="BEARISH" else "CHOCH_BEARISH" if bias=="BULLISH" else "STRUCTURE_BREAK_BEARISH"
            events.append(StructureEvent(kind,direction,current,bar.timestamp_utc.isoformat(),swing.index,swing.price,bar.close))
            broken.add(swing.index)
    final_bias=_bias(swings)
    latest=events[-1].kind if events else "NO_CONFIRMED_BREAK"
    notes=("Swing points become available only after the configured right-side confirmation candles close.",
           "A break requires a candle close beyond a previously confirmed swing; wick-only breaches are ignored.",
           "BOS and CHOCH labels depend on the latest confirmed swing sequence and are descriptive, not trade signals.",
           "The engine does not infer institutional intent or guarantee that a broken level will hold.")
    return MarketStructureReport(instrument,timeframe,len(candles),len(swings),final_bias,latest,tuple(swings),tuple(events),notes)