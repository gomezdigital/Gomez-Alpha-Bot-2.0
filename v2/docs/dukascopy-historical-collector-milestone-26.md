# Milestone 26 — Dukascopy historical collector

## Goal
Provide a free, manually triggered path to collect EUR/USD bid candles on M15, H1 and H4 and optionally ingest them into the provider-isolated historical table.

## Collector
- Workflow: `.github/workflows/dukascopy-historical-collector.yml`.
- Source: Dukascopy public historical feed through pinned `dukascopy-node@1.52.0`.
- Timeframes: M15, H1, H4; bid OHLC only.
- Manual `workflow_dispatch`; no schedule and no recurring data downloads.
- Default window is the latest 14 UTC calendar days; each run is capped at 31 days.
- End date is exclusive. All three timeframes use the same date range.
- Python validation sorts chronologically, rejects duplicates, validates OHLC and UTC timeframe alignment, and excludes candles that have not fully closed.
- Uploads are split into batches of no more than 100 candles and duplicate inserts are reported by the ingestion endpoint.
- Raw CSV and JSON validation/upload reports are retained as a GitHub artifact for 30 days.

## Safe operating modes
1. Leave `upload_to_supabase=false` for download and validation only. No database credentials are needed.
2. Set `upload_to_supabase=true` only after the Milestone 25 SQL migration has been reviewed and applied, and `ingest-historical-market-data` has been deployed with the same `GOMEZ_INGEST_TOKEN` stored as a GitHub Actions repository secret.
3. Never paste tokens into workflow inputs, source files, logs, or chat. The workflow reads the token from GitHub Actions secrets and the helper never prints it.
4. The workflow intentionally does not deploy database migrations or Edge Functions.

## Limitations
- Dukascopy bid OHLC is historical reference data, not broker-specific executable pricing and not an ask/bid spread history.
- A successful upload proves storage only; it does not prove market-context accuracy or strategy profitability.
- Do not combine Dukascopy and Twelve Data records in one analysis. Request `provider=dukascopy` explicitly after the Milestone 25 read path is deployed.
- This is a research-data collector only. No demo or live orders are submitted.

## Verification boundary
Unit tests cover timestamp normalization, chronological sorting, duplicate rejection, OHLC validation, incomplete-candle exclusion and 100-candle dry-run batching. GitHub Actions must pass before considering the collector ready. A dry-run is not proof of successful database ingestion; a real upload requires the deployment prerequisites above.
