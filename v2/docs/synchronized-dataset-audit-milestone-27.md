# Milestone 27 — Synchronized historical dataset readiness audit

## Goal
Before a Dukascopy dataset is uploaded or used for H4/H1/M15 analysis, independently check that all three timeframes have enough fully closed candles and share a valid common cutoff.

## Requirements
- H4: at least 50 candles.
- H1: at least 200 candles.
- M15: at least 800 candles.
- Same EUR/USD Dukascopy bid source and bounded collection run.
- UTC interval alignment, OHLC integrity, duplicate rejection and incomplete-candle exclusion are validated by the collector parser.
- Latest H4/H1 candle end must not exceed the latest M15 candle close cutoff.

## Report
The collector workflow now runs `v2/scripts/audit_dukascopy_dataset.py` after CSV validation and writes `dataset-readiness.json` into the run artifact.
The report includes per-timeframe counts, required counts, date coverage, short intraday gap estimates, synchronization status, and errors.
The workflow fails closed when a timeframe is missing or has insufficient data.

## Interpretation
`READY_FOR_HISTORICAL_ANALYSIS` means only that the local files pass these structural and coverage checks. It does not mean data is fresh, broker-equivalent, predictive, or profitable. Dukascopy bid history is not a substitute for a broker's executable bid/ask feed.
