"""Deterministic multi-timeframe EURUSD context; descriptive, never a trade signal."""
from dataclasses import asdict, dataclass

from .market_analysis import MarketAnalysis, analyze_market
from .market_data import CandleBatch, MarketDataError


REQUIRED_TIMEFRAMES = ("H4", "H1", "M15")
MINIMUM_CANDLES = 50


@dataclass(frozen=True)
class TimeframeContext:
    timeframe: str
    candle_count: int
    latest_timestamp_utc: str
    latest_close: float
    ema_alignment: str
    structure: str
    bias: str
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class MultiTimeframeAnalysis:
    instrument: str
    status: str
    alignment: str
    context_bias: str
    timeframe_contexts: tuple[TimeframeContext, ...]
    explanation: str

    def to_dict(self) -> dict:
        return asdict(self)


def _context(analysis: MarketAnalysis) -> TimeframeContext:
    if analysis.ema20 is None or analysis.ema50 is None:
        raise MarketDataError("50 candles are required for EMA20/EMA50 context")
    ema = "BULLISH" if analysis.ema20 > analysis.ema50 else "BEARISH" if analysis.ema20 < analysis.ema50 else "NEUTRAL"
    structure = analysis.structure
    structure_bias = (
        "BULLISH" if structure == "UPTREND_HH_HL"
        else "BEARISH" if structure == "DOWNTREND_LH_LL"
        else "NEUTRAL"
    )
    bias = ema if ema == structure_bias and ema in {"BULLISH", "BEARISH"} else "NEUTRAL"
    evidence = (
        f"EMA20={analysis.ema20:.6f}; EMA50={analysis.ema50:.6f}; EMA alignment={ema}.",
        f"Confirmed swing structure={structure}; structure direction={structure_bias}.",
        "Directional bias is assigned only when EMA alignment and swing structure agree.",
    )
    return TimeframeContext(
        timeframe=analysis.timeframe,
        candle_count=analysis.candle_count,
        latest_timestamp_utc=analysis.pivots[-1].timestamp if False else "",
        latest_close=analysis.latest_close,
        ema_alignment=ema,
        structure=structure,
        bias=bias,
        evidence=evidence,
    )


def analyze_multi_timeframe(batches: dict[str, CandleBatch]) -> MultiTimeframeAnalysis:
    """Require validated H4/H1/M15 batches with at least 50 closed candles each."""
    if set(batches) != set(REQUIRED_TIMEFRAMES):
        raise MarketDataError("exactly H4, H1 and M15 batches are required")

    contexts = []
    for timeframe in REQUIRED_TIMEFRAMES:
        batch = batches[timeframe]
        batch.validate(minimum_count=MINIMUM_CANDLES)
        if batch.timeframe != timeframe or batch.instrument != "EURUSD":
            raise MarketDataError("batch instrument or timeframe does not match its slot")
        result = analyze_market(batch.candles)
        if result.ema20 is None or result.ema50 is None:
            raise MarketDataError("insufficient indicator warmup")
        context = _context(result)
        context = TimeframeContext(
            timeframe=context.timeframe,
            candle_count=context.candle_count,
            latest_timestamp_utc=batch.candles[-1].timestamp_utc.isoformat(),
            latest_close=context.latest_close,
            ema_alignment=context.ema_alignment,
            structure=context.structure,
            bias=context.bias,
            evidence=context.evidence,
        )
        contexts.append(context)

    h4, h1, m15 = contexts
    if h4.bias == h1.bias and h4.bias in {"BULLISH", "BEARISH"}:
        context_bias = h4.bias
        if m15.bias == context_bias:
            alignment = f"ALIGNED_{context_bias}"
            explanation = "H4 and H1 context agree, and M15 observations point in the same direction."
        elif m15.bias in {"BULLISH", "BEARISH"}:
            alignment = "M15_COUNTER_TREND"
            explanation = "H4 and H1 agree, but M15 currently points the other way. This is context conflict, not an entry."
        else:
            alignment = f"CONTEXT_{context_bias}_M15_NEUTRAL"
            explanation = "H4 and H1 agree; M15 has no confirmed directional agreement."
    else:
        context_bias = "UNCLEAR"
        alignment = "HIGHER_TIMEFRAME_CONFLICT"
        explanation = "H4 and H1 do not share a confirmed directional bias; avoid forcing a single market direction."

    return MultiTimeframeAnalysis(
        instrument="EURUSD",
        status="analysis_ready",
        alignment=alignment,
        context_bias=context_bias,
        timeframe_contexts=tuple(contexts),
        explanation=explanation,
    )
