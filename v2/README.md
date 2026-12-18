# Gomez Alpha Bot 2.0 — Foundation

AI-powered cognitive Forex intelligence, developed in controlled stages.

## Current milestone

Foundation scaffold only. This branch introduces a standard-library Python dashboard service, explicit system-state contracts, a mobile-friendly dashboard shell, tests, and research governance documents.

It does not connect to a broker, collect live prices, fetch news, train a model, generate trading signals, or execute orders. The dashboard deliberately displays unavailable/not-connected states instead of inventing market data.

## Initial operating profile

- Instrument: EURUSD (broker symbol mapping will be configurable later)
- Entry timeframe: M15
- Context timeframes: H1 and H4
- Research mode: enabled
- Automated execution: disabled
- Runtime dependencies: Python standard library only

## Run locally

From this v2 directory, run: python -m backend.gomez_alpha.app

Then open http://127.0.0.1:8765 in a browser.

Run tests with: python -m unittest discover -s tests -v

## Safety boundary

This scaffold is a status dashboard, not a trading bot. No order-placement code exists. Never treat placeholder states as live market analysis.

## Master roadmap

See [the master roadmap](docs/roadmap.md) for the unified goal: a continuously learning research platform that eventually supports a separately validated, carefully gated automated trading system.

M32 and M33 code hardening are complete. M33 historical-data population and independent Supabase verification remain the current gate. Do not treat a dry-run or passing CI as proof that the historical dataset is populated.

## Roadmap sequence

- M33 — Complete and verify historical market data (current gate).
- M34 — Learning and memory architecture.
- M35 — News and macroeconomic intelligence.
- M36 — Market observation and context fusion.
- M37 — Strategy hypothesis and research laboratory.
- M38 — Reproducible backtesting and experiment engine.
- M39 — Self-evaluation and learning loop.
- M40 — Champion/challenger strategy evolution.
- M41 — Demo / paper-trading validation.
- M42 — Automation readiness and independent safety review.
- M43 — Carefully gated automated operation (future; not authorized).
- M44 — Expansion beyond EUR/USD (future; separate market model).

No profitability claim is made. Strategy changes must be evidence-led, versioned and tested out of sample. Automated execution remains disabled unless separately authorized.
