"""Causal market-regime classification from validated closed EURUSD candles.

The engine describes the current environment; it does not forecast prices or
produce trade signals. Thresholds are transparent research heuristics.
"""
from dataclasses import asdict, dataclass
from typing import Sequence

from .market_analysis import analyze_market
from .market_data import Candle, MarketDataError


@dataclass(frozen=True)
class MarketRegimeReport:
    instrument: str
    timeframe: str
    candle_count: int
    as_of_timestamp_utc: str
    latest_close: float
    regime: str
    directional_bias: str
    trend_strength_atr: float
    path_efficiency: float
    volatility_ratio: float
    volatility_state: str
    structure: str
    evidence: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _ema(values: Sequence[float], period: int) -> float:
    alpha = 2.0 / (period + 1)
    value = sum(values[:period]) / period
    for price in values[period:]:
        value = alpha * price + (1 - alpha) * value
    return value


def _true_ranges(candles: Sequence[Candle]) -> list[float]:
    return [
        max(c.high - c.low,
            abs(c.high - candles[i - 1].close),
            abs(c.low - candles[i - 1].close))
        for i, c in enumerate(candles) if i > 0
    ]


def analyze_market_regime(candles: Sequence[Candle]) -> MarketRegimeReport:
    """Classify a chronological window of at least 60 closed candles.

    The current volatility ratio compares the latest 14 true ranges with the
    preceding 14. Trend strength is EMA20/EMA50 separation divided by ATR14.
    Efficiency is net displacement divided by the absolute close-to-close path
    over the latest 20 intervals. No future candles are accessed.
    """
    if len(candles) < 60:
        raise MarketDataError("at least 60 closed candles are required for regime detection")
    previous = None
    for candle in candles:
        candle.validate()
        if previous is not None and candle.timestamp_utc <= previous:
            raise MarketDataError("regime candles must be strictly chronological")
        previous = candle.timestamp_utc

    instrument, timeframe = candles[-1].instrument, candles[-1].timeframe
    if any(c.instrument != instrument or c.timeframe != timeframe for c in candles):
        raise MarketDataError("regime window must contain one instrument and timeframe")

    closes = [c.close for c in candles]
    ema20, ema50 = _ema(closes, 20), _ema(closes, 50)
    ranges = _true_ranges(candles)
    atr = sum(ranges[-14:]) / 14
    prior_atr = sum(ranges[-28:-14]) / 14
    volatility_ratio = atr / prior_atr if prior_atr > 0 else 1.0
    trend_strength = abs(ema20 - ema50) / atr if atr > 0 else 0.0

    lookback = 20
    change = closes[-1] - closes[-lookback - 1]
    path = sum(abs(closes[i] - closes[i - 1])
               for i in range(len(closes) - lookback, len(closes)))
    efficiency = abs(change) / path if path > 0 else 0.0
    bias = "BULLISH" if ema20 > ema50 else "BEARISH" if ema20 < ema50 else "NEUTRAL"

    structure = analyze_market(candles).structure
    volatility_state = (
        "HIGH_VOLATILITY" if volatility_ratio >= 1.50 else
        "LOW_VOLATILITY" if volatility_ratio <= 0.65 else
        "NORMAL_VOLATILITY"
    )

    aligned_structure = (
        (bias == "BULLISH" and structure == "UPTREND_HH_HL") or
        (bias == "BEARISH" and structure == "DOWNTREND_LH_LL")
    )
    if volatility_state == "HIGH_VOLATILITY":
        regime = "HIGH_VOLATILITY"
    elif volatility_state == "LOW_VOLATILITY":
        regime = "LOW_VOLATILITY"
    elif aligned_structure and efficiency >= 0.35 and trend_strength >= 0.20:
        regime = "TRENDING_BULLISH" if bias == "BULLISH" else "TRENDING_BEARISH"
    elif efficiency <= 0.25 and trend_strength <= 0.15:
        regime = "RANGE_BOUND"
    else:
        regime = "TRANSITIONAL"

    evidence = (
        f"EMA20/EMA50 directional bias: {bias}.",
        f"EMA separation is {trend_strength:.3f} ATR; path efficiency is {efficiency:.3f}.",
        f"ATR14 versus prior ATR14 ratio is {volatility_ratio:.3f} ({volatility_state}).",
        f"Confirmed swing structure: {structure}.",
        "Classification uses only the supplied closed-candle history."
    )
    limitations = (
        "Regime thresholds are heuristic starting points, not statistically calibrated boundaries.",
        "High/low volatility takes precedence over directional trend labels; directional bias remains reported separately.",
        "A regime label describes the supplied historical window and may change as new candles close.",
        "No probabilities, forecasts, trade entries, exits, position sizing, demo orders or live execution."
    )
    return MarketRegimeReport(
        instrument, timeframe, len(candles), candles[-1].timestamp_utc.isoformat(),
        closes[-1], regime, bias, trend_strength, efficiency, volatility_ratio,
        volatility_state, structure, evidence, limitations
    )
