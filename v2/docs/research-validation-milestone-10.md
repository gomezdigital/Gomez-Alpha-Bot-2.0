# Milestone 10 — Chronological strategy validation

## Purpose
Add a leakage-aware research protocol around the fixed EMA 20/50 M15 baseline. The default partition is 60% train, 20% validation and 20% test in chronological order.

## What it does
- Uses earlier candles as indicator warmup but starts trading only at each partition boundary.
- Evaluates each segment only through its own final candle; no later candle can close a validation trade.
- Uses causal EMA calculations: each EMA value depends only on closes up to that candle.
- Keeps strategy parameters fixed. No tuning on validation or test data.
- Reports partition timestamps, candle counts, trade metrics, and a minimum test-trade evidence label.
- Includes a zero-pip no-trade reference, clearly identified as a simple reference rather than a risk-matched benchmark.

## Evidence interpretation
A test partition with fewer than 30 completed trades is labelled `INSUFFICIENT_TEST_TRADES`. Meeting that count is only a sample-size gate, not proof of profitability or statistical significance. A single chronological split is not a rolling walk-forward study. No performance claims should be made until independent historical data, broker-specific spreads/commissions/slippage, and broader market-regime coverage are verified.

## Run tests
From `v2`:
```bash
python -m unittest discover -s tests -v
```

## Explicit exclusions
No parameter optimization, leverage model, position sizing, financing, broker-specific execution model, live signals, demo orders, or real-money execution are introduced. Research only.
