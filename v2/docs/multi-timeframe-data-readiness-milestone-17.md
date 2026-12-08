# Milestone 17 — Multi-Timeframe Data Readiness Audit

## Objective

Before running multi-timeframe analysis, show whether the private historical database actually contains the required H4, H1 and M15 candle windows. This avoids confusing an implemented engine with an operationally ready dataset.

## Readiness endpoint

Authenticated:

`GET /api/v1/private/multi-timeframe/readiness?limit=50`

The limit represents H4 bars (50–250). The default requirements are:

- H4: 50 closed candles.
- H1: 200 closed candles.
- M15: 800 closed candles.

These windows represent approximately the same 200-hour historical span. The endpoint pages through the database in requests no larger than 500 records and reports the number actually available, oldest/latest timestamps, coverage hours, provider and freshness status.

## Readiness states

- `READY_FOR_HISTORICAL_ANALYSIS`: all three windows are complete and provider-consistent.
- `COLLECT_MORE_HISTORY`: one or more timeframes have fewer candles than required or no stored data.
- `MIXED_PROVIDER`: stored timeframe windows come from different providers and should not be combined.

Freshness is reported separately. Historical analysis may be possible with stale data, but stale data must not be mistaken for current market context.

## Integrity safeguard

The multi-timeframe analysis engine now rejects a combination where H4, H1 and M15 were sourced from different providers. Consistent source provenance is required for a coherent comparison.

## Important boundary

The readiness endpoint only inspects Supabase storage. It does not download candles, consume provider API quota, or claim that live data is connected. If the database is short, the next task is to collect/backfill the missing timeframe history.

## Validation

Tests cover partial history inspection, readiness thresholds, missing M15 history, endpoint authorization and provider consistency. GitHub Actions must pass before merge.
