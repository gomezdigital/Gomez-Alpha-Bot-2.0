# Milestone 24 — Historical Backfill Engine

## Objective
Fill the stored EUR/USD H4, H1 and M15 history windows using closed Twelve Data candles, without fabricating bars or overwriting existing timestamps.

## Implementation
- The Twelve Data adapter accepts the documented provider maximum of 5,000 rows per time-series request.
- A protected POST endpoint, `/api/v1/private/backfill?timeframe=M15&limit=800`, supports bounded per-timeframe caps: M15 800, H1 200, H4 50.
- The private mobile console exposes the three bounded backfill actions.
- Provider results are validated by the existing closed-candle and chronological data contracts.
- Persistence is split into batches of at most 100 rows to respect the existing Supabase ingestion function limit.
- The database primary key makes retries idempotent: existing candle timestamps are not overwritten; duplicates are counted.
- Partial storage failures report counts already stored and explicitly indicate that retry is safe.

## Credit and cost controls
Twelve Data time-series requests are charged against API credits. The Basic plan currently advertises 8 credits/minute and 800 credits/day. Each backfill action makes one time-series request; it does not automatically retry or loop provider requests. The user must explicitly trigger each timeframe backfill.

## Safety
- Only EUR/USD M15, H1 and H4.
- Only provider-returned, fully closed candles.
- No synthetic candles, no mixed-provider merging, no strategy tuning.
- No demo or live order execution; execution remains disabled.
- A completed backfill does not itself guarantee freshness or analysis readiness. Run the readiness audit again afterward.

## Operational sequence
1. Backfill M15 up to 800.
2. Backfill H1 up to 200.
3. Backfill H4 up to 50.
4. Run the readiness audit and inspect counts, source consistency, timestamps and freshness.
5. Only then run integrated market-context analysis.
