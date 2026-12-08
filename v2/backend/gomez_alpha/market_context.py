"""Synchronized H4/H1/M15 market context built from closed-candle engines."""
from dataclasses import asdict, dataclass
from datetime import timedelta, timezone
from .market_analysis import analyze_market
from .market_data import CandleBatch, MarketDataError
from .multi_timeframe import REQUIRED_TIMEFRAMES, MINIMUM_CANDLES
from .price_movement import analyze_price_movement
from .structure_engine import analyze_market_structure

@dataclass(frozen=True)
class TimeframeMarketContext:
    timeframe: str
    latest_timestamp_utc: str
    latest_close: float
    trend_alignment: str
    swing_bias: str
    combined_bias: str
    momentum_direction: str
    momentum_strength: str
    volatility_regime: str
    latest_structure_event: str
    evidence: tuple[str, ...]

@dataclass(frozen=True)
class MarketContextReport:
    instrument: str
    status: str
    as_of_timestamp_utc: str
    overall_context: str
    directional_consensus: str
    weighted_score: int
    timeframe_contexts: tuple[TimeframeMarketContext, ...]
    explanation: str
    limitations: tuple[str, ...]
    def to_dict(self) -> dict:
        return asdict(self)

def _synchronize(batches: dict[str, CandleBatch]) -> tuple[dict[str, CandleBatch], object]:
    if set(batches) != set(REQUIRED_TIMEFRAMES): raise MarketDataError("exactly H4, H1 and M15 batches are required")
    if len({batches[t].source for t in REQUIRED_TIMEFRAMES}) != 1: raise MarketDataError("all timeframes must use the same provider")
    for tf in REQUIRED_TIMEFRAMES:
        batch=batches[tf]; batch.validate(minimum_count=MINIMUM_CANDLES)
        if batch.timeframe!=tf or batch.instrument!="EURUSD": raise MarketDataError("batch instrument or timeframe does not match its slot")
        mins={"M15":15,"H1":60,"H4":240}[tf]
        for candle in batch.candles:
            stamp=candle.timestamp_utc.astimezone(timezone.utc)
            if stamp.second or stamp.microsecond or stamp.minute%mins: raise MarketDataError(f"{tf} timestamps must align to interval boundaries")
            if tf=="H4" and stamp.hour%4: raise MarketDataError("H4 timestamps must align to UTC four-hour boundaries")
    m15_last=batches["M15"].candles[-1].timestamp_utc.astimezone(timezone.utc)
    cutoff=m15_last+timedelta(minutes=15)
    synced={"M15":batches["M15"]}
    for tf,mins in (("H1",60),("H4",240)):
        original=batches[tf]
        closed=tuple(c for c in original.candles if c.timestamp_utc.astimezone(timezone.utc)+timedelta(minutes=mins)<=cutoff)
        synced[tf]=CandleBatch(original.instrument,original.timeframe,original.source,original.collected_at_utc,closed)
        synced[tf].validate(minimum_count=MINIMUM_CANDLES)
    return synced,cutoff

def analyze_market_context(batches: dict[str, CandleBatch]) -> MarketContextReport:
    """Combine synchronized trend, swing, momentum and volatility observations; never a trade signal."""
    synced,cutoff=_synchronize(batches)
    contexts=[]; score=0; weights={"H4":3,"H1":2,"M15":1}
    for tf in REQUIRED_TIMEFRAMES:
        batch=synced[tf]; candles=batch.candles
        trend=analyze_market(candles)
        if trend.ema20 is None or trend.ema50 is None: raise MarketDataError("insufficient EMA warmup")
        ema="BULLISH" if trend.ema20>trend.ema50 else "BEARISH" if trend.ema20<trend.ema50 else "NEUTRAL"
        swing="BULLISH" if trend.structure=="UPTREND_HH_HL" else "BEARISH" if trend.structure=="DOWNTREND_LH_LL" else "NEUTRAL"
        combined=ema if ema==swing and ema in {"BULLISH","BEARISH"} else "NEUTRAL"
        movement=analyze_price_movement(candles)
        structure=analyze_market_structure(candles)
        if combined=="BULLISH": score+=weights[tf]
        elif combined=="BEARISH": score-=weights[tf]
        contexts.append(TimeframeMarketContext(tf,candles[-1].timestamp_utc.isoformat(),candles[-1].close,ema,swing,combined,movement.momentum.direction,movement.momentum.strength,movement.volatility.regime,structure.latest_event,(f"EMA alignment: {ema}; swing structure: {trend.structure}.",f"Momentum: {movement.momentum.direction}/{movement.momentum.strength}; volatility: {movement.volatility.regime}.",f"Latest confirmed structure event: {structure.latest_event}.")))
    if score>=5: consensus="BULLISH_CONSENSUS"
    elif score<=-5: consensus="BEARISH_CONSENSUS"
    elif score==0: consensus="NO_DIRECTIONAL_CONSENSUS"
    else: consensus="MIXED_EVIDENCE"
    if consensus.endswith("CONSENSUS") and consensus!="NO_DIRECTIONAL_CONSENSUS": overall=consensus.replace("_CONSENSUS","")
    elif consensus=="NO_DIRECTIONAL_CONSENSUS": overall="RANGE_OR_UNCLEAR"
    else: overall="MIXED_OR_TRANSITIONAL"
    explanation=("H4 contributes 3 points, H1 2 and M15 1; a timeframe contributes only when EMA20/EMA50 and swing structure agree. "
                 "Momentum and volatility are reported as context, not used to force directional agreement. "
                 "A weighted score is a transparent heuristic, not a probability or validated forecast.")
    limitations=("Requires at least 50 synchronized closed candles per timeframe from one provider.",
                 "Higher-timeframe candles are included only when their full interval ended by the latest closed M15 cutoff.",
                 "The weighted score and indicator thresholds are heuristic and have not been calibrated for predictive performance.",
                 "No trade signals, entries, exits, risk sizing, demo orders or live execution.")
    return MarketContextReport("EURUSD","analysis_ready",cutoff.isoformat(),overall,consensus,score,tuple(contexts),explanation,limitations)