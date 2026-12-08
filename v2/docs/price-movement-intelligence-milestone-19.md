# Milestone 19 — Price Movement Intelligence Engine

## Scope
Adds deterministic observations of the latest closed candle, recent volatility and short-horizon momentum. This is not a prediction or trading-signal engine.

## Outputs
- Candle anatomy: direction, body and wick proportions, close location, and descriptive pressure/rejection label.
- Volatility: ATR(14) compared with the preceding 14 true ranges; expanding, contracting or stable using explicit 1.25/0.80 ratios.
- Momentum: close-to-close change over a configurable lookback and path-efficiency ratio; direction and descriptive strength.
- Machine-readable report and interpretation.

## Integrity and limitations
- Requires at least 50 validated, strictly chronological, closed candles from one instrument and timeframe.
- Thresholds are heuristic descriptors, not statistically calibrated trading rules.
- Wick rejection describes candle shape only; it does not establish institutional activity or a reversal.
- Not yet connected to the private live-data endpoint or multi-timeframe API.
- No entries, stop-losses, take-profits, position sizing, demo orders or live execution.

## Data readiness dependency
The December 8 readiness check showed H4 50/50 but stale, H1 99/200 and M15 148/800. Provider consistency was true (Twelve Data), but analysis readiness was false. This milestone can be unit-tested offline, but cannot yet be validated against complete synchronized H4/H1/M15 history.
