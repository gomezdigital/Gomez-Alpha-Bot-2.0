"""Deterministic multi-timeframe EURUSD context; descriptive, never a trade signal."""
from dataclasses import asdict, dataclass
from datetime import timedelta, timezone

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
    as_of_timestamp_utc: str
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
        latest_timestamp_utc="",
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

    sources = {batches[timeframe].source for timeframe in REQUIRED_TIMEFRAMES}
    if len(sources) != 1:
        raise MarketDataError("all timeframes must use the same market-data provider")

    for timeframe in REQUIRED_TIMEFRAMES:
        batch = batches[timeframe]
        batch.validate(minimum_count=MINIMUM_CANDLES)
        if batch.timeframe != timeframe or batch.instrument != "EURUSD":
            raise MarketDataError("batch instrument or timeframe does not match its slot")
        interval_minutes = {"M15": 15, "H1": 60, "H4": 240}[timeframe]
        for candle in batch.candles:
            stamp = candle.timestamp_utc.astimezone(timezone.utc)
            if stamp.second or stamp.microsecond or stamp.minute % interval_minutes:
                raise MarketDataError(f"{timeframe} candle timestamps must align to interval boundaries")
            if timeframe == "H4" and stamp.hour % 4:
                raise MarketDataError("H4 candle timestamps must align to UTC four-hour boundaries")

    # Latest M15 candle defines the cutoff; higher-timeframe bars must be fully closed.
    m15_latest = batches["M15"].candles[-1].timestamp_utc.astimezone(timezone.utc)
    as_of = m15_latest + timedelta(minutes=15)
    synchronized = {"M15": batches["M15"]}
    for timeframe, minutes in (("H1", 60), ("H4", 240)):
        source_batch = batches[timeframe]
        closed_by_cutoff = tuple(
            candle for candle in source_batch.candles
            if candle.timestamp_utc.astimezone(timezone.utc) + timedelta(minutes=minutes) <= as_of
        )
        synchronized[timeframe] = CandleBatch(
            instrument=source_batch.instrument,
            timeframe=source_batch.timeframe,
            source=source_batch.source,
            collected_at_utc=source_batch.collected_at_utc,
            candles=closed_by_cutoff,
        )
        synchronized[timeframe].validate(minimum_count=MINIMUM_CANDLES)

    contexts = []
    for timeframe in REQUIRED_TIMEFRAMES:
        batch = synchronized[timeframe]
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
        as_of_timestamp_utc=as_of.isoformat(),
        alignment=alignment,
        context_bias=context_bias,
        timeframe_contexts=tuple(contexts),
        explanation=explanation + " All timeframe candles are synchronized to the latest closed M15 candle; higher-timeframe candles that had not fully closed by that cutoff are excluded.",
    )
