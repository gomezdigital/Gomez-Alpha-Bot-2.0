# Milestone 21 — Multi-Timeframe Market Context Engine

## Purpose
Combines the existing trend/EMA and swing analysis with the price-movement and confirmed-structure engines across synchronized H4, H1 and M15 candles.

## Context rules
- Require at least 50 closed candles per timeframe and one common provider.
- The latest closed M15 candle defines the as-of cutoff. H1/H4 bars are included only when their entire interval has closed by that cutoff.
- A timeframe contributes directional weight only when EMA20/EMA50 alignment and swing-structure direction agree.
- Transparent heuristic weights: H4=3, H1=2, M15=1. Scores >=5 or <=-5 label directional consensus; other scores remain mixed/unclear.
- Momentum, volatility and latest confirmed structure event are shown independently and do not override disagreement.

## Safeguards
- No future higher-timeframe candle leakage; no forming candles; no mixed providers.
- Weighted score is not a probability and has no demonstrated predictive performance.
- This module is an offline analysis function; it is not yet exposed as a private HTTP endpoint or connected to live stored history.
- No trade signals, entries, exits, risk sizing, demo orders or live execution.
- Current readiness check shows incomplete H1/M15 history, so production data validation remains blocked until sufficient history is stored.
