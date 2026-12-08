# Milestone 25 — Provider-isolated historical storage

## Goal
Add a free Dukascopy historical-data path without overwriting or colliding with the existing Twelve Data candles.

## Changes
- New `market_data.historical_candles` table, keyed by instrument, timeframe, timestamp and provider.
- Existing `market_data.candles` and its 997 existing Twelve Data records are untouched.
- New `ingest-historical-market-data` Edge Function accepts only authenticated Dukascopy batches of at most 100 closed candles.
- UTC interval alignment and OHLC checks run before insertion.
- Duplicate inserts are idempotent and provider-specific.

## Deployment boundary
This PR contains source and a proposed SQL migration only. It does not apply the migration to the production database or deploy the new Edge Function. Review and deploy the migration first, then set the existing `GOMEZ_INGEST_TOKEN` and `SUPABASE_DB_URL` secrets for the new function and deploy it. Never place secrets in the repository or browser.

## Data caveats
Dukascopy candles are historical reference data, not a broker execution feed. Bid/ask choice and spread modelling must be recorded in research metadata. Do not mix Dukascopy and Twelve Data candles in a single H4/H1/M15 analysis. This milestone does not enable trading or make predictions.

## Verification
The migration is non-destructive and the ingestion function is idempotent. Integration verification requires a deployed table and function; neither is performed by this PR.
