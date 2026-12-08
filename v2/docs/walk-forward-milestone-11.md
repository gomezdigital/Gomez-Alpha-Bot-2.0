# Milestone 11 — Rolling walk-forward intelligence

## Purpose
Move beyond one 60/20/20 holdout into repeated expanding-window evaluation of the fixed EURUSD M15 EMA 20/50 baseline.

## Protocol
- Start with a configurable chronological training history (default 500 candles).
- Evaluate the next non-overlapping test block (default 100 candles).
- Expand the available training history as time advances, then evaluate the next test block.
- Repeat until the dataset ends. A tiny final tail is merged into the preceding test block.
- Keep strategy parameters fixed throughout; this milestone does not optimize or retune them.
- Report each fold separately and aggregate out-of-sample trades chronologically.

## Leakage safeguards
The backtest calculates causal EMAs and accepts explicit evaluation boundaries. A fold may use earlier candles as indicator history, but trades are opened only after its test boundary and are closed no later than its test end. Test blocks do not overlap. Earlier fold metrics must remain unchanged if later test candles are altered.

## Evidence interpretation
Each fold is labelled when it has fewer than the configured minimum completed trades (default 10). The aggregate report is not a guarantee of future performance. Trade count alone does not establish statistical significance. A robust assessment still requires sufficient independent historical coverage, realistic broker-specific costs, regime analysis and sensitivity checks.

## Running tests
From `v2`:
```bash
python -m unittest discover -s tests -v
```

## Exclusions
No parameter search, leverage or position sizing model, financing, broker execution calibration, live signals, demo orders, or real-money execution is added. Research only.
