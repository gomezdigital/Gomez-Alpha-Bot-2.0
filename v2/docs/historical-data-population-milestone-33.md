# Milestone 33 — Historical data population and verification

## Objective
Populate a provider-isolated EUR/USD historical dataset from free Dukascopy bid OHLC data, then verify that M15, H1 and H4 histories are structurally sound and aligned before any research engine consumes them.

## Current implementation in this milestone branch
- Tighten the H4/H1/M15 synchronization audit: every timeframe must end at or before the latest closed M15 cutoff and be less than one complete timeframe behind that cutoff.
- Tighten ingestion confirmation handling: an upload is counted only when the response confirms the expected instrument, timeframe, provider, received batch size, and internally consistent inserted/duplicate totals.
- Add a regression test proving stale higher-timeframe history cannot pass the synchronization audit.

## Safe collection procedure
1. Run the existing manual GitHub Actions workflow with its default bounded 14-day UTC window and `upload_to_supabase=false`.
2. Review the three CSV downloads and JSON validation reports.
3. Require the audit to report `READY_FOR_HISTORICAL_ANALYSIS`; otherwise inspect counts, gaps, and synchronization and collect a new bounded window.
4. Keep upload disabled until the production migration, ingestion Edge Function, and matching GitHub secret have been explicitly verified.
5. Only after storage prerequisites are ready, perform a bounded upload and verify actual row counts in `market_data.historical_candles`.

## Dataset thresholds
- H4: at least 50 fully closed candles.
- H1: at least 200 fully closed candles.
- M15: at least 800 fully closed candles.
- All bars must be bid OHLC, EUR/USD, unique, chronological, timeframe-aligned, positive and OHLC-consistent.
- Higher-timeframe candles must not be newer than the latest M15 close or lag it by one full timeframe or more.
- Short intraday gaps are reported; weekend/holiday closures are not naively filled.

## Verification boundary
A dry-run proves only that the downloaded CSVs pass local validation and batching. It does not populate Supabase. A successful HTTP upload confirmation is not enough on its own: the stored row counts and provider separation must be queried independently.

## Current blockers / limitations
- The production history table was previously verified to contain zero Dukascopy rows.
- The production migration and historical ingestion Edge Function were not confirmed deployed in the last verified preflight.
- No upload credential is assumed to exist. Never enable upload or request/print a secret as part of the dry-run.
- Dukascopy bid candles are reference history, not broker-specific executable prices or historical spread.
- Passing structural checks does not prove strategy profitability or predictive accuracy.
- No trades are placed; research-only operation remains in force.

## Completion criteria
M33 is complete only when a real dry-run artifact is reviewed, storage prerequisites are verified, a bounded upload is independently confirmed in Supabase, and all three timeframes pass the dataset audit. Code changes and passing unit tests alone do not complete data population.
