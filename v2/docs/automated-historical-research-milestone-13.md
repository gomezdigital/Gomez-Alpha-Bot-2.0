# Milestone 13 — Automated Historical Data Acquisition and Research Run

## What this adds

A manually triggered GitHub Actions workflow downloads a user-selected UTC date range of EUR/USD M15 bid candles from the Dukascopy public historical feed using the pinned `dukascopy-node@1.52.0` downloader. It then runs the Milestone 12 CSV integrity importer, produces a quality report, and runs the fixed expanding-window walk-forward evaluator when sufficient history exists.

## How to run it

1. Open the repository's Actions tab.
2. Select **Gomez Alpha historical EURUSD M15 research**.
3. Select **Run workflow**.
4. Keep the default range (2024-01-01 through 2025-01-01) for the first full-year test, or choose a valid UTC date range.
5. Open the completed workflow run and download its artifact.

The artifact contains the downloaded raw CSV plus:
- `dataset-metadata.json` — source, price side, time range, file hash and candle count.
- `quality-report.json` — structural checks and potential missing intervals.
- `walk-forward-report.json` — chronological out-of-sample fold results, if the data has enough candles.

Artifacts are retained for 30 days. The workflow is manual only; it does not run continuously or place orders.

## Evidence threshold

The default walk-forward configuration needs at least 700 candles for two test folds: 500 initial training candles plus two 100-candle test windows. If the selected range is shorter, the workflow reports insufficient history and does not manufacture a result.

Each fold is separately labelled if it has fewer than 10 trades. Passing a minimum trade-count threshold is not statistical significance.

## Data and execution limitations

- The downloader requests bid-side OHLC candles. This is not both sides of the quote and does not provide historical broker execution prices.
- Spread and slippage settings in the baseline remain provisional, not verified broker costs.
- Potential gap detection is diagnostic; it does not synthesize missing candles or fully model the FX holiday calendar.
- Dukascopy's public feed is distinct from any broker's execution stream.
- The workflow does not deploy an execution bot, connect a trading account, or send orders.
- GitHub Actions artifacts are temporary research outputs, not a permanent database.

## Free-source reference

The downloader documents the free EUR/USD historical M15 feed, UTC epoch-millisecond timestamps, CSV output and bid/ask selection:
https://www.dukascopy-node.app/instrument/eurusd
https://www.dukascopy-node.app/quick-start

The `dukascopy-node` project states that it is not affiliated with or endorsed by Dukascopy Bank SA. Source access and redistribution terms should be checked before commercial use.
