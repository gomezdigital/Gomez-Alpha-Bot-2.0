# Milestone 12 — Real Market Data Intelligence Pipeline (Phase 1)

## Objective

Introduce a reproducible, provider-labelled path for importing historical EUR/USD M15 data, rejecting malformed records, reporting data-quality risks, and preparing a validated batch for the existing walk-forward evaluator.

## Initial free historical source candidate

Dukascopy's public historical feed is the first source candidate. The community-maintained `dukascopy-node` downloader documents EUR/USD M15 history, UTC epoch-millisecond timestamps, OHLC output, and bid/ask selection. This repository does not embed that downloader or automatically fetch its data. Obtain an export separately and retain its source, timeframe, price side, and date range.

- Source overview: https://www.dukascopy.com/
- Downloader documentation: https://www.dukascopy-node.app/instrument/eurusd
- CSV format and UTC timestamp notes: https://www.dukascopy-node.app/quick-start

Free access is not a blanket grant for redistribution or commercial use. Check the source's current terms before any redistribution or commercial deployment.

## Phase 1 delivered

- Offline CSV importer for `timestamp,open,high,low,close` (epoch milliseconds or ISO-8601 with explicit UTC offset).
- EUR/USD M15-only normalization with UTC quarter-hour alignment.
- Chronological sorting and duplicate rejection.
- Existing strict candle checks still reject invalid OHLC, non-finite/non-positive prices, future timestamps, and malformed batches.
- Quality report identifies potential short intraday gaps without fabricating candles; long closures are not automatically treated as missing.
- No provider credentials, paid API, or runtime dependency required.

## Important source limitations

Dukascopy bid candles are not the same as a broker's executable bid/ask stream. This phase does not claim broker parity, true traded volume, verified spread, or live data. Do not use these candles to claim live-trading readiness. The backtest's current spread/slippage assumptions remain provisional.

## Next phase acceptance criteria

1. Obtain an actual EUR/USD M15 export and preserve its source/price-side metadata.
2. Run the importer and review all quality diagnostics.
3. Confirm enough clean history for multiple walk-forward folds (default 500 training + 2 x 100 test candles, with any merged tail handled transparently).
4. Run the fixed baseline on the imported real dataset and label results as source-specific historical research.
5. Compare a sample against a second independent feed or broker export before drawing conclusions.

No signal execution or real-money trading is enabled.
