# Milestone 31 — Intelligent Market Regime Detection

## Purpose
Add a deterministic, explainable EUR/USD market-regime classifier that describes the current environment before a strategy evaluates a setup. This is a research observation, not a forecast or trade signal.

## Regimes
- `TRENDING_BULLISH` / `TRENDING_BEARISH`: EMA20/EMA50 direction agrees with confirmed swing structure, path efficiency is at least 0.35, and EMA separation is at least 0.20 ATR.
- `RANGE_BOUND`: path efficiency is at most 0.25 and EMA separation is at most 0.15 ATR.
- `HIGH_VOLATILITY`: latest ATR14 is at least 1.50 times the preceding ATR14.
- `LOW_VOLATILITY`: latest ATR14 is at most 0.65 times the preceding ATR14.
- `TRANSITIONAL`: evidence does not satisfy the other classifications.

Volatility regimes take precedence in the primary label. Directional bias remains separately reported so volatility expansion does not erase directional evidence.

## Inputs and calculations
- At least 60 strictly chronological, validated, closed candles for one instrument/timeframe.
- EMA20 and EMA50 computed over supplied closes.
- ATR14 from the latest 14 true ranges compared with the preceding 14.
- Twenty-interval path efficiency: absolute net displacement divided by the sum of absolute close-to-close changes.
- Confirmed swing structure from the existing market-analysis engine.

## Causality and safeguards
Only candles supplied to the function are accessed; no future candle is read. Prefix-invariance tests verify that a report for a historical prefix is unchanged when later candles are appended outside that prefix. Forming, invalid, mixed-instrument/timeframe, and out-of-order candles are rejected.

## Limitations
Thresholds are transparent initial heuristics, not calibrated or proven predictive boundaries. A regime can change as new candles close. No probability, forecast, entries, exits, risk sizing, demo orders, or live execution is produced. This milestone does not connect or consume any market-data API.
