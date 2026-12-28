# M33.1 — Repeated-close integrity investigation

## Why this follow-up exists
The first reviewed dry-run artifact showed long consecutive runs of unchanged closing prices in EUR/USD M15, H1 and H4 data. Inspection of the actual CSVs showed that the runs were composed of zero-range OHLC rows (open = high = low = close), concentrated in weekend and holiday market-closure periods. The earlier audit treated these provider placeholders as ordinary tradable candles and incorrectly escalated them as suspicious repeated closes.

## Corrected handling
- Preserve the original downloaded CSV files in the workflow artifact for auditability.
- Exclude zero-range OHLC placeholder rows from the usable research candle series and from future database ingestion.
- Report the excluded placeholder count separately for each timeframe.
- Calculate missing-timestamp diagnostics against the complete provider sequence, so excluded placeholders are not misreported as missing downloads.
- Run repeated-close diagnostics on usable, non-flat candles. A long run of equal closes among non-flat, adjacent candles still triggers review.
- Keep the existing minimum usable-history thresholds and timeframe synchronization checks.
- Never synthesize, interpolate, or silently rewrite candle prices.

## Evidence from the failed run
The 2026-12-28 dry-run downloaded all three CSVs and passed the CSV ingestion validation. The audit then found long zero-range sequences in the source files. The failed run raw files and JSON reports are retained in GitHub Actions artifact gomez-alpha-dukascopy-2026-12-14-2026-12-28.

## Safe next steps
1. Run the collector with upload_to_supabase=false.
2. Review usable candle counts and excluded zero-range placeholder counts in dataset-readiness.json.
3. Require sufficient usable counts, no unresolved repeated-close trigger, and synchronized timeframe cutoffs.
4. Keep Supabase upload disabled until the production migration, ingestion Edge Function, and matching GitHub secret have been independently verified.
5. If the next dry-run still fails, inspect the new report rather than weakening thresholds or forcing a ready status.

## Scope boundary
This correction distinguishes zero-range placeholders from usable market candles; it does not establish that all remaining observations are free of source errors. It does not prove executable broker prices, historical spread, strategy performance, or trading readiness. Research-only operation remains in force.
