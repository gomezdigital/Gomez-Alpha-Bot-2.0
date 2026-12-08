"""Expanding-window rolling walk-forward evaluation for fixed research strategies.

The strategy configuration is fixed across folds. Each fold uses all earlier
candles as training/warmup history and evaluates only the next non-overlapping
test block. No parameter search or live execution occurs here.
"""
from dataclasses import asdict
from typing import Any

from .backtest import BacktestConfig, run_ema_crossover_backtest
from .market_data import CandleBatch, MarketDataError


def _positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


def build_walk_forward_windows(
    total_candles: int, *, initial_train_candles: int,
    test_window_candles: int, minimum_test_candles: int = 20,
    minimum_folds: int = 2,
) -> list[dict[str, int]]:
    """Build expanding-history folds with contiguous, non-overlapping tests."""
    _positive_int(total_candles, "total_candles")
    _positive_int(initial_train_candles, "initial_train_candles")
    _positive_int(test_window_candles, "test_window_candles")
    _positive_int(minimum_test_candles, "minimum_test_candles")
    _positive_int(minimum_folds, "minimum_folds")
    if minimum_test_candles > test_window_candles:
        raise ValueError("minimum_test_candles cannot exceed test_window_candles")
    if initial_train_candles >= total_candles:
        raise ValueError("initial training window must leave candles for testing")

    windows: list[dict[str, int]] = []
    start = initial_train_candles
    while start < total_candles:
        end = min(start + test_window_candles, total_candles)
        windows.append({
            "fold": len(windows) + 1,
            "train_start_index": 0,
            "train_end_index_exclusive": start,
            "test_start_index": start,
            "test_end_index_exclusive": end,
        })
        start = end

    # Avoid reporting a tiny final tail as a standalone test. Extend the
    # preceding test block instead; folds remain ordered and non-overlapping.
    if len(windows) > 1:
        tail_size = windows[-1]["test_end_index_exclusive"] - windows[-1]["test_start_index"]
        if tail_size < minimum_test_candles:
            windows[-2]["test_end_index_exclusive"] = total_candles
            windows.pop()

    if len(windows) < minimum_folds:
        raise ValueError("history does not provide enough complete walk-forward folds")
    return windows


def _aggregate_metrics(fold_results: list[dict[str, Any]]) -> dict[str, Any]:
    trades = [trade for fold in fold_results for trade in fold["metrics"]["trades"]]
    count = len(trades)
    wins = sum(trade["net_pips"] > 0 for trade in trades)
    losses = sum(trade["net_pips"] < 0 for trade in trades)
    gross_profit = sum(max(0.0, trade["net_pips"]) for trade in trades)
    gross_loss = sum(-min(0.0, trade["net_pips"]) for trade in trades)
    equity = peak = max_drawdown = 0.0
    for trade in trades:
        equity += trade["net_pips"]
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
    net = sum(trade["net_pips"] for trade in trades)
    return {
        "trade_count": count,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": round(wins / count * 100, 2) if count else 0.0,
        "total_net_pips": round(net, 2),
        "expectancy_pips": round(net / count, 2) if count else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 3) if gross_loss else (None if gross_profit else 0.0),
        "max_drawdown_pips": round(max_drawdown, 2),
        "total_costs_pips": round(sum(trade["costs_pips"] for trade in trades), 2),
    }


def evaluate_walk_forward(
    batch: CandleBatch, config: BacktestConfig | None = None, *,
    initial_train_candles: int = 500, test_window_candles: int = 100,
    minimum_test_candles: int = 20, minimum_test_trades_per_fold: int = 10,
) -> dict[str, Any]:
    """Evaluate a fixed strategy across expanding-history, unseen test blocks."""
    settings = config or BacktestConfig()
    settings.validate()
    _positive_int(minimum_test_trades_per_fold, "minimum_test_trades_per_fold")
    batch.validate(minimum_count=max(settings.slow_period + 2, initial_train_candles + 2))
    if batch.timeframe != "M15":
        raise MarketDataError("walk-forward baseline evaluation is restricted to M15")
    if initial_train_candles <= settings.slow_period:
        raise ValueError("initial training history must exceed the slow EMA period")

    windows = build_walk_forward_windows(
        len(batch.candles), initial_train_candles=initial_train_candles,
        test_window_candles=test_window_candles,
        minimum_test_candles=minimum_test_candles,
    )
    folds: list[dict[str, Any]] = []
    for window in windows:
        start = window["test_start_index"]
        end = window["test_end_index_exclusive"]
        result = run_ema_crossover_backtest(
            batch, settings, evaluation_start_index=start,
            evaluation_end_index=end,
        )
        metrics = result.to_dict()
        folds.append({
            **window,
            "training_candles": start,
            "test_candles": end - start,
            "test_start_time_utc": batch.candles[start].timestamp_utc.isoformat(),
            "test_end_time_utc": batch.candles[end - 1].timestamp_utc.isoformat(),
            "evidence_status": (
                "INSUFFICIENT_TRADES"
                if result.trade_count < minimum_test_trades_per_fold
                else "MINIMUM_TRADE_COUNT_MET"
            ),
            "metrics": metrics,
        })

    all_trades = sum(fold["metrics"]["trade_count"] for fold in folds)
    return {
        "method": "expanding_window_rolling_walk_forward",
        "instrument": batch.instrument,
        "timeframe": batch.timeframe,
        "total_candles": len(batch.candles),
        "config": asdict(settings),
        "initial_train_candles": initial_train_candles,
        "test_window_candles": test_window_candles,
        "minimum_test_trades_per_fold": minimum_test_trades_per_fold,
        "fold_count": len(folds),
        "folds": folds,
        "aggregate_out_of_sample": _aggregate_metrics(folds),
        "evidence_status": (
            "INSUFFICIENT_FOLD_TRADE_EVIDENCE"
            if any(fold["evidence_status"] == "INSUFFICIENT_TRADES" for fold in folds)
            else "ALL_FOLDS_MET_MINIMUM_TRADE_COUNT"
        ),
        "safeguards": [
            "Training history expands chronologically from the beginning of the dataset.",
            "Test folds are contiguous, non-overlapping and evaluated only within their own boundaries.",
            "Each test fold is unseen by earlier folds; no future candle can close an earlier fold trade.",
            "EMA calculations are causal and use only current or earlier closes.",
            "Strategy parameters remain fixed; no fold uses test outcomes for tuning.",
            "Aggregate metrics concatenate out-of-sample trades in chronological order.",
            "Minimum trade counts are evidence screens, not proof of statistical significance.",
            "Transaction costs remain provisional until verified against broker observations.",
            "Research only; no live or demo order execution is enabled.",
        ],
    }
