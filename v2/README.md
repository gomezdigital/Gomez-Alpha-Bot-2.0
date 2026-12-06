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

## Next milestones

1. Confirm the foundation and CI checks.
2. Specify and test market-data contracts.
3. Connect a permitted EURUSD data source and validate timestamps/candles.
4. Build M15 structure analysis with H1/H4 context.
5. Add individually tested strategy modules.
6. Add economic calendar/news ingestion with source timestamps.
7. Add risk calculations and demo-only execution only after independent validation.
8. Add controlled learning, versioning and a real dashboard feed.
