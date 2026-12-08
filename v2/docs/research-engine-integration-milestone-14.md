# Milestone 14 — Research Engine Integration

## Goal

Connect the existing EURUSD M15 data-quality, technical-analysis, baseline-backtest, chronological-validation and rolling-walk-forward modules through one deterministic research pipeline.

## What is connected

The new `gomez_alpha.research_pipeline.run_research_pipeline` orchestrator accepts a validated `CandleBatch` and runs:

1. Historical candle validation and quality diagnostics.
2. Technical observations (EMA20/EMA50, RSI14, ATR14 and confirmed swing structure).
3. The fixed, cost-aware EMA20/EMA50 baseline backtest.
4. Chronological 60/20/20 train/validation/test evaluation.
5. Expanding-window rolling walk-forward evaluation.
6. A single JSON engine-chain report with per-engine state, evidence labels and limitations.

The historical runner now writes `integrated-intelligence-report.json` alongside dataset metadata, quality diagnostics and the detailed walk-forward report.

## Deliberate boundaries

- This pipeline currently integrates the historical M15 research path. It does not claim that all engines in the product roadmap are implemented.
- H1/H4 multi-timeframe analysis remains explicitly `NOT_CONNECTED` in this historical run because the downloaded dataset contains M15 candles only. The pipeline does not fabricate higher-timeframe inputs by resampling.
- News, fundamentals, session intelligence, ICT/SMC strategy rules, AI decisions, risk sizing, learning and broker execution are not connected by this milestone.
- The backtest is a fixed EMA crossover research baseline, not the complete intended trading strategy.
- Bid-only historical data and provisional transaction costs limit execution realism.
- No live or demo orders are sent. Execution remains disabled.

## Validation

Unit tests verify engine-chain completion on deterministic data, explicit H1/H4 disconnection, and honest insufficient-history handling. The GitHub Actions historical workflow runs the same integrated runner and uploads the combined JSON report as part of its research artifact.

## Next

Review the actual downloaded dataset's integrated report. Only after checking its evidence and source limitations should we add independently sourced H1/H4 candles and connect the multi-timeframe context engine.
