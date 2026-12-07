"""Deterministic, explainable EURUSD market observations.

This module reports descriptive features only. It does not generate trade
signals, forecasts, entries, stops, or orders. All inputs must be validated,
closed candles in chronological order.
"""
from dataclasses import dataclass, asdict
from typing import Sequence

from .market_data import Candle, MarketDataError


@dataclass(frozen=True)
class Pivot:
    index: int
    timestamp: str
    price: float
    kind: str


@dataclass(frozen=True)
class Observation:
    name: str
    direction: str
    confidence: str
    detail: str


@dataclass(frozen=True)
class MarketAnalysis:
    instrument: str
    timeframe: str
    candle_count: int
    latest_close: float
    ema20: float | None
    ema50: float | None
    rsi14: float | None
    atr14: float | None
    structure: str
    pivots: tuple[Pivot, ...]
    observations: tuple[Observation, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _ema(values: Sequence[float], period: int) -> float | None:
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1)
    value = sum(values[:period]) / period
    for price in values[period:]:
        value = alpha * price + (1 - alpha) * value
    return value


def _rsi(values: Sequence[float], period: int = 14) -> float | None:
    if len(values) <= period:
        return None
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    relative_strength = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + relative_strength))


def _atr(candles: Sequence[Candle], period: int = 14) -> float | None:
    if len(candles) <= period:
        return None
    true_ranges = []
    for index in range(1, len(candles)):
        current = candles[index]
        previous_close = candles[index - 1].close
        true_ranges.append(max(
            current.high - current.low,
            abs(current.high - previous_close),
            abs(current.low - previous_close),
        ))
    recent = true_ranges[-period:]
    return sum(recent) / period


def _pivots(candles: Sequence[Candle], left: int = 2, right: int = 2) -> tuple[Pivot, ...]:
    found = []
    for i in range(left, len(candles) - right):
        window = candles[i-left:i+right+1]
        current = candles[i]
        if current.high == max(c.high for c in window) and sum(c.high == current.high for c in window) == 1:
            found.append(Pivot(i, current.timestamp_utc.isoformat(), current.high, "HIGH"))
        if current.low == min(c.low for c in window) and sum(c.low == current.low for c in window) == 1:
            found.append(Pivot(i, current.timestamp_utc.isoformat(), current.low, "LOW"))
    return tuple(sorted(found, key=lambda p: p.index))


def _structure(pivots: Sequence[Pivot]) -> str:
    highs = [p.price for p in pivots if p.kind == "HIGH"]
    lows = [p.price for p in pivots if p.kind == "LOW"]
    if len(highs) < 2 or len(lows) < 2:
        return "INSUFFICIENT_SWINGS"
    higher_highs = highs[-1] > highs[-2]
    higher_lows = lows[-1] > lows[-2]
    lower_highs = highs[-1] < highs[-2]
    lower_lows = lows[-1] < lows[-2]
    if higher_highs and higher_lows:
        return "UPTREND_HH_HL"
    if lower_highs and lower_lows:
        return "DOWNTREND_LH_LL"
    return "MIXED_OR_RANGE"


def analyze_market(candles: Sequence[Candle]) -> MarketAnalysis:
    """Analyse a chronological closed-candle window; minimum 20 bars."""
    if len(candles) < 20:
        raise MarketDataError("at least 20 closed candles are required for analysis")
    previous = None
    for candle in candles:
        candle.validate()
        if previous is not None and candle.timestamp_utc <= previous:
            raise MarketDataError("analysis candles must be strictly chronological")
        previous = candle.timestamp_utc
    instrument, timeframe = candles[-1].instrument, candles[-1].timeframe
    if any(c.instrument != instrument or c.timeframe != timeframe for c in candles):
        raise MarketDataError("analysis window must contain one instrument and timeframe")

    closes = [c.close for c in candles]
    ema20, ema50 = _ema(closes, 20), _ema(closes, 50)
    rsi14, atr14 = _rsi(closes), _atr(candles)
    pivots = _pivots(candles)
    structure = _structure(pivots)
    observations = []

    if ema20 is not None and ema50 is not None:
        if ema20 > ema50:
            observations.append(Observation("EMA_ALIGNMENT", "BULLISH", "LOW", "EMA20 is above EMA50; this is a lagging trend filter, not an entry signal."))
        elif ema20 < ema50:
            observations.append(Observation("EMA_ALIGNMENT", "BEARISH", "LOW", "EMA20 is below EMA50; this is a lagging trend filter, not an entry signal."))
        else:
            observations.append(Observation("EMA_ALIGNMENT", "NEUTRAL", "LOW", "EMA20 and EMA50 are equal."))

    observations.append(Observation("MARKET_STRUCTURE", structure, "MEDIUM" if structure != "INSUFFICIENT_SWINGS" else "LOW",
                                    "Structure is estimated from confirmed two-left/two-right swing pivots."))

    if rsi14 is not None:
        label = "OVERBOUGHT_ZONE" if rsi14 >= 70 else "OVERSOLD_ZONE" if rsi14 <= 30 else "NEUTRAL"
        observations.append(Observation("RSI14", label, "LOW", f"RSI(14)={rsi14:.2f}; thresholds are context, not reversal guarantees."))

    if atr14 is not None:
        observations.append(Observation("ATR14", "VOLATILITY_MEASURE", "LOW", f"ATR(14)={atr14:.6f}; absolute price units."))

    # A three-candle fair-value gap is recorded only when the gap is strictly positive.
    for i in range(2, len(candles)):
        first, third = candles[i-2], candles[i]
        if third.low > first.high:
            observations.append(Observation("FAIR_VALUE_GAP", "BULLISH", "LOW", f"Three-candle gap {first.high:.6f}–{third.low:.6f} at {third.timestamp_utc.isoformat()}."))
        elif third.high < first.low:
            observations.append(Observation("FAIR_VALUE_GAP", "BEARISH", "LOW", f"Three-candle gap {third.high:.6f}–{first.low:.6f} at {third.timestamp_utc.isoformat()}."))

    # Simple recent-window range classification, not a breakout prediction.
    recent = candles[-20:]
    recent_range = max(c.high for c in recent) - min(c.low for c in recent)
    average_range = sum(c.high - c.low for c in recent) / len(recent)
    if average_range > 0 and recent_range / average_range <= 8:
        observations.append(Observation("CONSOLIDATION_CANDIDATE", "RANGE", "LOW", "The recent 20-bar range is relatively compressed; validate visually and across a larger sample."))

    return MarketAnalysis(
        instrument=instrument, timeframe=timeframe, candle_count=len(candles),
        latest_close=closes[-1], ema20=ema20, ema50=ema50, rsi14=rsi14,
        atr14=atr14, structure=structure, pivots=pivots,
        observations=tuple(observations),
    )
