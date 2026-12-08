"""Explainable price-movement observations from closed OHLC candles.
This engine describes candle pressure, volatility regime and recent momentum.
It does not forecast prices or generate trade signals.
"""
from dataclasses import asdict, dataclass
from typing import Sequence
from .market_data import Candle, MarketDataError

@dataclass(frozen=True)
class CandleBehaviour:
    direction: str
    body_to_range: float
    upper_wick_to_range: float
    lower_wick_to_range: float
    close_location: float
    pressure: str

@dataclass(frozen=True)
class VolatilityState:
    atr14: float
    prior_atr14: float
    expansion_ratio: float
    regime: str

@dataclass(frozen=True)
class MomentumState:
    lookback: int
    change: float
    change_pct: float
    direction: str
    efficiency_ratio: float
    strength: str

@dataclass(frozen=True)
class PriceMovementReport:
    instrument: str
    timeframe: str
    candle_count: int
    latest_timestamp_utc: str
    latest_close: float
    candle_behaviour: CandleBehaviour
    volatility: VolatilityState
    momentum: MomentumState
    interpretation: tuple[str, ...]
    def to_dict(self) -> dict:
        return asdict(self)

def _true_ranges(candles: Sequence[Candle]) -> list[float]:
    return [max(c.high-c.low, abs(c.high-candles[i-1].close), abs(c.low-candles[i-1].close)) for i,c in enumerate(candles) if i > 0]

def _candle_behaviour(c: Candle) -> CandleBehaviour:
    span=c.high-c.low
    if span <= 0: return CandleBehaviour("DOJI",0.0,0.0,0.0,0.5,"INDECISION")
    body=abs(c.close-c.open); upper=c.high-max(c.open,c.close); lower=min(c.open,c.close)-c.low
    br,ur,lr=body/span,upper/span,lower/span
    location=(c.close-c.low)/span
    direction="BULLISH" if c.close>c.open else "BEARISH" if c.close<c.open else "DOJI"
    if br>=0.60 and location>=0.75: pressure="STRONG_BULLISH_CLOSE"
    elif br>=0.60 and location<=0.25: pressure="STRONG_BEARISH_CLOSE"
    elif ur>=0.55: pressure="UPPER_REJECTION"
    elif lr>=0.55: pressure="LOWER_REJECTION"
    else: pressure="MIXED_OR_INDECISIVE"
    return CandleBehaviour(direction,br,ur,lr,location,pressure)

def analyze_price_movement(candles: Sequence[Candle], momentum_lookback: int = 5) -> PriceMovementReport:
    """Analyze a chronological window of at least 50 closed candles."""
    if len(candles)<50: raise MarketDataError("at least 50 closed candles are required")
    if momentum_lookback<2 or momentum_lookback>=len(candles): raise MarketDataError("momentum lookback must be >=2 and shorter than the candle window")
    previous=None
    for c in candles:
        c.validate()
        if previous is not None and c.timestamp_utc<=previous: raise MarketDataError("candles must be strictly chronological")
        previous=c.timestamp_utc
    instrument,timeframe=candles[-1].instrument,candles[-1].timeframe
    if any(c.instrument!=instrument or c.timeframe!=timeframe for c in candles): raise MarketDataError("one instrument and timeframe are required")
    ranges=_true_ranges(candles)
    atr=sum(ranges[-14:])/14; prior=sum(ranges[-28:-14])/14
    ratio=atr/prior if prior>0 else 1.0
    regime="EXPANDING" if ratio>=1.25 else "CONTRACTING" if ratio<=0.80 else "STABLE"
    closes=[c.close for c in candles]; start=closes[-momentum_lookback-1]
    change=closes[-1]-start; pct=change/start*100 if start else 0.0
    path=sum(abs(closes[i]-closes[i-1]) for i in range(len(closes)-momentum_lookback,len(closes)))
    efficiency=abs(change)/path if path>0 else 0.0
    direction="UP" if change>0 else "DOWN" if change<0 else "FLAT"
    strength="STRONG" if efficiency>=0.60 else "MODERATE" if efficiency>=0.30 else "WEAK"
    behaviour=_candle_behaviour(candles[-1])
    notes=(f"Latest candle pressure: {behaviour.pressure}.",f"ATR(14) volatility is {regime.lower()} versus the preceding 14 true ranges.",f"Momentum over {momentum_lookback} intervals is {direction.lower()} with {strength.lower()} path efficiency.","These are descriptive observations from closed candles, not entry or exit instructions.")
    return PriceMovementReport(instrument,timeframe,len(candles),candles[-1].timestamp_utc.isoformat(),closes[-1],behaviour,VolatilityState(atr,prior,ratio,regime),MomentumState(momentum_lookback,change,pct,direction,efficiency,strength),notes)