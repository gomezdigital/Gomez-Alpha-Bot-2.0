"""Chronological out-of-sample evaluation with strict temporal boundaries.

This module deliberately does not optimize parameters. EMA values are causal:
each value uses only closes at or before its own candle. Earlier candles are
retained as indicator warmup, but trades are counted only inside each segment.
"""
from dataclasses import asdict, dataclass
from typing import Any

from .backtest import BacktestConfig, run_ema_crossover_backtest
from .market_data import CandleBatch, MarketDataError


@dataclass(frozen=True)
class ChronologicalSplit:
    train_end_index: int
    validation_end_index: int
    total_candles: int


def build_chronological_split(
    total_candles: int, *, train_ratio: float = 0.60,
    validation_ratio: float = 0.20, minimum_segment_candles: int = 10,
) -> ChronologicalSplit:
    """Create ordered train/validation/test boundaries without shuffling."""
    if total_candles < 1:
        raise ValueError("total_candles must be positive")
    if not (0 < train_ratio < 1 and 0 < validation_ratio < 1
            and train_ratio + validation_ratio < 1):
        raise ValueError("train and validation ratios must be positive and sum to less than one")
    if minimum_segment_candles < 2:
        raise ValueError("minimum_segment_candles must be at least two")
    train_end = int(total_candles * train_ratio)
    validation_end = train_end + int(total_candles * validation_ratio)
    test_count = total_candles - validation_end
    if min(train_end, validation_end - train_end, test_count) < minimum_segment_candles:
        raise ValueError("history is too short for the requested chronological partitions")
    return ChronologicalSplit(train_end, validation_end, total_candles)


def evaluate_chronologically(
    batch: CandleBatch, config: BacktestConfig | None = None, *,
    train_ratio: float = 0.60, validation_ratio: float = 0.20,
    minimum_segment_candles: int = 10, minimum_test_trades: int = 30,
) -> dict[str, Any]:
    """Evaluate one fixed strategy across chronological train/validation/test.

    All segments receive only their own evaluation window. Earlier candles
    remain available for EMA warmup, but no trade can be opened before the
    segment boundary or closed using a candle beyond that segment.
    """
    settings = config or BacktestConfig()
    settings.validate()
    batch.validate(minimum_count=settings.slow_period + 2)
    if batch.timeframe != "M15":
        raise MarketDataError("chronological baseline evaluation is restricted to M15")
    split = build_chronological_split(
        len(batch.candles), train_ratio=train_ratio,
        validation_ratio=validation_ratio,
        minimum_segment_candles=minimum_segment_candles,
    )
    if split.train_end_index <= settings.slow_period:
        raise ValueError("training partition must be longer than the slow EMA warmup")

    ranges = {
        "train": (0, split.train_end_index),
        "validation": (split.train_end_index, split.validation_end_index),
        "test": (split.validation_end_index, split.total_candles),
    }
    segments: dict[str, Any] = {}
    for name, (start, end) in ranges.items():
        if start and start < settings.slow_period:
            raise ValueError(f"{name} partition begins before the EMA warmup requirement")
        result = run_ema_crossover_backtest(
            batch, settings, evaluation_start_index=start,
            evaluation_end_index=end,
        )
        segments[name] = {
            "start_index": start,
            "end_index_exclusive": end,
            "start_time_utc": batch.candles[start].timestamp_utc.isoformat(),
            "end_time_utc": batch.candles[end - 1].timestamp_utc.isoformat(),
            "evaluation_candles": end - start,
            "metrics": result.to_dict(),
        }

    test_trades = segments["test"]["metrics"]["trade_count"]
    return {
        "method": "single_chronological_train_validation_test",
        "instrument": batch.instrument,
        "timeframe": batch.timeframe,
        "total_candles": len(batch.candles),
        "config": asdict(settings),
        "partitions": segments,
        "benchmark": {
            "name": "no_trade_cash_baseline",
            "net_pips": 0.0,
            "note": "Zero-pip reference only; not a risk-matched investable benchmark.",
        },
        "evidence_status": (
            "INSUFFICIENT_TEST_TRADES"
            if test_trades < minimum_test_trades else "TEST_SAMPLE_THRESHOLD_MET"
        ),
        "minimum_test_trades": minimum_test_trades,
        "test_trade_count": test_trades,
        "safeguards": [
            "Chronological partitions; no random shuffling.",
            "EMA values are causal and use no future candle closes.",
            "Earlier candles are indicator warmup only; no trades are opened before each partition.",
            "Each partition is evaluated only through its own final candle.",
            "Strategy parameters are fixed; this milestone performs no parameter tuning.",
            "The no-trade benchmark is a zero-pip reference, not a risk-matched market benchmark.",
            "A threshold-met sample is not proof of profitability or statistical significance.",
            "Broker costs are provisional until verified against actual broker observations.",
            "Research only; no live or demo order execution is enabled.",
        ],
    }
