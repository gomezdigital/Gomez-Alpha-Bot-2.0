"""Orchestrate the existing EURUSD research engines through one typed pipeline.

This is an offline, research-only integration. It does not fetch live quotes,
create trade orders, tune parameters, or claim that historical results predict
future performance.
"""
from dataclasses import asdict
from typing import Any

from .backtest import BacktestConfig, run_ema_crossover_backtest
from .historical_csv import assess_historical_quality
from .market_analysis import analyze_market
from .market_data import CandleBatch, MarketDataError
from .research_validation import evaluate_chronologically
from .walk_forward import evaluate_walk_forward


def _metric_summary(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "trade_count", "wins", "losses", "win_rate_pct",
        "gross_profit_pips", "gross_loss_pips", "gross_profit_factor",
        "net_profit_pips", "net_loss_pips", "total_costs_pips",
        "total_net_pips", "expectancy_pips", "profit_factor",
        "max_drawdown_pips",
    )
    return {key: metrics.get(key) for key in keys}


def _engine(name: str, state: str, detail: str) -> dict[str, str]:
    return {"name": name, "state": state, "detail": detail}


def run_research_pipeline(
    batch: CandleBatch,
    config: BacktestConfig | None = None,
    *,
    initial_train_candles: int = 500,
    test_window_candles: int = 100,
    minimum_test_trades_per_fold: int = 10,
    minimum_chronological_test_trades: int = 30,
) -> dict[str, Any]:
    """Connect data quality, market analysis, backtest and validation engines.

    The M15 dataset is intentionally not resampled into H1/H4 context. Genuine
    higher-timeframe candles must be sourced and validated independently.
    """
    settings = config or BacktestConfig()
    settings.validate()
    batch.validate(minimum_count=max(settings.slow_period + 2, 20))
    if batch.timeframe != "M15":
        raise MarketDataError("integrated baseline pipeline currently requires M15")

    quality = assess_historical_quality(batch)
    analysis = analyze_market(batch.candles)
    backtest = run_ema_crossover_backtest(batch, settings)

    chronological: dict[str, Any]
    try:
        raw_validation = evaluate_chronologically(
            batch, settings, minimum_test_trades=minimum_chronological_test_trades,
        )
        chronological = {
            "status": "COMPLETED",
            "method": raw_validation["method"],
            "evidence_status": raw_validation["evidence_status"],
            "minimum_test_trades": raw_validation["minimum_test_trades"],
            "test_trade_count": raw_validation["test_trade_count"],
            "partitions": {
                name: {
                    "start_time_utc": part["start_time_utc"],
                    "end_time_utc": part["end_time_utc"],
                    "evaluation_candles": part["evaluation_candles"],
                    "metrics": _metric_summary(part["metrics"]),
                }
                for name, part in raw_validation["partitions"].items()
            },
            "benchmark": raw_validation["benchmark"],
        }
    except (ValueError, MarketDataError) as exc:
        chronological = {
            "status": "INSUFFICIENT_HISTORY",
            "detail": str(exc),
            "evidence_status": "NOT_EVALUATED",
        }

    walk_forward_full: dict[str, Any] | None = None
    try:
        walk_forward_full = evaluate_walk_forward(
            batch, settings,
            initial_train_candles=initial_train_candles,
            test_window_candles=test_window_candles,
            minimum_test_trades_per_fold=minimum_test_trades_per_fold,
        )
        walk_forward = {
            "status": "COMPLETED",
            "method": walk_forward_full["method"],
            "fold_count": walk_forward_full["fold_count"],
            "evidence_status": walk_forward_full["evidence_status"],
            "minimum_test_trades_per_fold": minimum_test_trades_per_fold,
            "folds": [
                {
                    "fold": fold["fold"],
                    "training_candles": fold["training_candles"],
                    "test_candles": fold["test_candles"],
                    "test_start_time_utc": fold["test_start_time_utc"],
                    "test_end_time_utc": fold["test_end_time_utc"],
                    "evidence_status": fold["evidence_status"],
                    "metrics": _metric_summary(fold["metrics"]),
                }
                for fold in walk_forward_full["folds"]
            ],
            "aggregate_out_of_sample": walk_forward_full["aggregate_out_of_sample"],
        }
    except (ValueError, MarketDataError) as exc:
        walk_forward = {
            "status": "INSUFFICIENT_HISTORY",
            "detail": str(exc),
            "evidence_status": "NOT_EVALUATED",
            "fold_count": 0,
        }

    backtest_summary = _metric_summary(backtest.to_dict())
    engines = [
        _engine("Historical Market Data", "READY", "Validated closed EURUSD M15 candles supplied to the pipeline."),
        _engine("Data Quality", "REVIEW" if quality["potential_gap_count"] else "READY",
                f"{quality['potential_gap_count']} potential intraday gap(s); no candles were fabricated."),
        _engine("Technical Market Analysis", "READY", "EMA20/EMA50, RSI14, ATR14 and confirmed swing structure calculated."),
        _engine("Baseline Backtester", "READY", "Fixed EMA crossover simulation with provisional spread and slippage assumptions."),
        _engine("Chronological Validation", "READY" if chronological["status"] == "COMPLETED" else "DEGRADED",
                chronological.get("evidence_status", chronological["status"])),
        _engine("Rolling Walk-Forward", "READY" if walk_forward["status"] == "COMPLETED" else "DEGRADED",
                walk_forward.get("evidence_status", walk_forward["status"])),
        _engine("H1/H4 Multi-Timeframe Context", "NOT_CONNECTED",
                "This run contains M15 only; higher-timeframe candles are not fabricated or inferred by resampling."),
        _engine("Execution", "DISABLED", "Research-only pipeline; no demo or live orders can be sent."),
    ]

    return {
        "schema_version": "1.0",
        "pipeline": "gomez_alpha_research_engine_chain",
        "status": "COMPLETED" if walk_forward["status"] == "COMPLETED" else "PARTIAL",
        "instrument": batch.instrument,
        "timeframe": batch.timeframe,
        "source": batch.source,
        "dataset": {
            "candle_count": len(batch.candles),
            "first_timestamp_utc": batch.candles[0].timestamp_utc.isoformat(),
            "last_timestamp_utc": batch.candles[-1].timestamp_utc.isoformat(),
            "collected_at_utc": batch.collected_at_utc.isoformat(),
        },
        "engine_chain": engines,
        "data_quality": quality,
        "market_analysis": {
            "latest_close": analysis.latest_close,
            "ema20": analysis.ema20,
            "ema50": analysis.ema50,
            "rsi14": analysis.rsi14,
            "atr14": analysis.atr14,
            "structure": analysis.structure,
            "recent_pivots": [asdict(pivot) for pivot in analysis.pivots[-10:]],
            "observations": [asdict(item) for item in analysis.observations[-20:]],
        },
        "baseline_backtest": {
            "config": asdict(settings),
            "metrics": backtest_summary,
            "assumptions": list(backtest.assumptions),
        },
        "chronological_validation": chronological,
        "walk_forward": walk_forward,
        "walk_forward_detail": walk_forward_full,
        "report_files": {
            "full_walk_forward_detail": "walk-forward-report.json",
            "dataset_metadata": "dataset-metadata.json",
            "quality_report": "quality-report.json",
        },
        "safety_and_interpretation": [
            "This is historical research, not a live trading system or financial advice.",
            "A completed backtest or minimum trade-count threshold does not prove profitability or statistical significance.",
            "Dukascopy bid-only candles are not broker-specific executable bid/ask history.",
            "Spread and slippage assumptions remain provisional; no commission, swap, financing, leverage or position sizing is modelled.",
            "The EMA crossover parameters are fixed; this pipeline does not optimize them.",
            "H1/H4 context remains disconnected until independently sourced closed candles are integrated.",
            "Execution is disabled; no demo or live orders are sent.",
        ],
    }
