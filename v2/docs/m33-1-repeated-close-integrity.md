# M33.1 — Repeated-close integrity investigation

## Why this follow-up exists
The reviewed dry-run artifact showed long consecutive runs of unchanged closing prices in EUR/USD M15, H1 and H4 data. A successful structural CSV validation alone does not establish that these observations are trustworthy.

## Change in this review
- Add a diagnostic that measures consecutive identical closing prices only when timestamps are exactly one expected timeframe apart. Weekend/session gaps break the run.
- Add conservative review triggers: H4 8 bars, H1 24 bars, M15 48 bars.
- A dataset that reaches any trigger is marked `COLLECT_OR_REVIEW_DATA`, not ready for historical analysis.
- Preserve all original rows. The audit flags data for investigation; it does not delete or alter prices.
- Add regression coverage for a long unchanged-close run and for ordinary varying closes.

## Important interpretation
A repeated close is not proof of corrupt data. It may reflect source behavior, illiquidity, rounding, or a collection issue. The thresholds are explicit review triggers, not statistical proof of bad data. Before any upload, compare flagged timestamps and OHLC values against an independent trusted source or a fresh Dukascopy download.

## Safe next steps
1. Run the historical collector with `upload_to_supabase=false`.
2. Inspect the new `dataset-readiness.json` report and raw CSVs.
3. If a repeated-close review is triggered, compare the affected time ranges against a second independent data source; do not silently remove or interpolate candles.
4. Keep Supabase upload disabled until the investigation is resolved and storage prerequisites are independently confirmed.

## Scope boundary
This change improves local quality screening only. It does not prove executable broker prices, historical spread, strategy performance, or trading readiness. Research-only mode remains in force.
