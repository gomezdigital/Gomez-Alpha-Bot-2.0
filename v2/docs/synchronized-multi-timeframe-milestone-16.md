# Milestone 16 — Synchronized H4/H1/M15 Context

## Objective

Connect the existing descriptive H4, H1 and M15 context analysis to historical storage without allowing higher-timeframe candles that had not closed at the M15 analysis cutoff to leak into the result.

This milestone does not create trade entries, stop-losses, take-profits, forecasts or orders.

## Changes

- Added paginated historical retrieval over the private Supabase history endpoint. Each database page remains within its 500-row limit.
- Pagination walks backward using the oldest timestamp from the previous page, restores oldest-to-newest ordering, preserves the actual provider label, and rejects short, duplicate, out-of-order or mixed-provider windows.
- The private multi-timeframe endpoint now requests equal historical spans:
  - H4: requested number of bars.
  - H1: 4 times the H4 count.
  - M15: 16 times the H4 count.
- The default window is 50 H4 bars, 200 H1 bars and 800 M15 bars (approximately the same 200-hour span).
- The latest closed M15 candle defines the analysis cutoff. H1 and H4 candles are included only when their entire interval ended at or before that cutoff.
- Candle timestamps must align to their UTC interval boundaries; H4 candles must also align to UTC 00:00, 04:00, 08:00, 12:00, 16:00 or 20:00 starts.
- The response reports the UTC analysis cutoff, synchronized timeframe candle counts, directional context, and per-timeframe freshness.
- Requests are rejected if the stored database does not contain the full requested history window. The system does not silently shrink the sample.

## Endpoint

Authenticated endpoint:

`GET /api/v1/private/multi-timeframe?limit=50`

The `limit` is the H4 candle count and must be between 50 and 250. The corresponding H1 and M15 windows are scaled automatically. The endpoint reads historical candles already stored in Supabase; it does not trigger provider downloads or collection.

## Look-ahead safeguards

- The latest M15 candle is the reference cutoff.
- Higher-timeframe bars must be fully closed by that cutoff.
- A regression test changes the excluded, not-yet-closed H4 candle and verifies that the result does not change.
- Unaligned timestamps and insufficient synchronized H4/H1 history are rejected.
- All timeframe inputs must be validated closed candles, oldest first, from one provider per window.

## Operational requirement

The endpoint can only return a complete analysis once the database contains enough stored candles across all three timeframes. The initial default requires at least 50 H4, 200 H1 and 800 M15 candles, with timestamps covering approximately the same period. A short or uneven dataset returns an error instead of fabricating context.

## Safety and limitations

- EUR/USD only.
- Descriptive EMA20/EMA50 and confirmed swing-structure alignment.
- Neutral or conflicting conditions remain explicit; agreement is not a trade recommendation.
- Freshness thresholds are display warnings, not market-session detection.
- No broker execution, demo orders, position sizing or financial advice.
- This does not establish a profitable strategy. The EMA baseline remains a weak negative result in the first 2024 historical test.

## Validation

The milestone adds tests for pagination order, short history, mixed provider labels, equal-span retrieval, interval alignment, closed-candle synchronization and future-candle invariance. GitHub Actions must pass before merge.
