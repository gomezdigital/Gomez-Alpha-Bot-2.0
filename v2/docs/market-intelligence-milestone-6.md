# Milestone 6 — Historical Market Intelligence API

## Scope

Read already-collected EUR/USD candles from the private Supabase `market_data.candles` schema, validate them again in the backend, and expose authenticated research endpoints. This milestone does not fetch fresh provider data, write to the database, create trades, or produce forecasts.

## New Supabase Edge Function

`read-market-history` reads the private table through the server-side `SUPABASE_DB_URL` environment variable. It authenticates using the existing `GOMEZ_INGEST_TOKEN` secret via the `x-gomez-history-token` header. It permits only EUR/USD and M15/H1/H4, bounds requests to 1–500 rows, supports a strict `before` timestamp for pagination, returns candles in ascending order, and never exposes database errors or credentials.

Supabase documentation confirms that Edge Functions have `SUPABASE_DB_URL` available by default and supports direct Postgres connections from server-side Edge Functions.

## Render configuration

Set the non-secret `SUPABASE_HISTORY_URL` environment variable to:

`https://hliwunnrjrzyhorekqwv.supabase.co/functions/v1/read-market-history`

The existing `GOMEZ_ADMIN_TOKEN` stays server-side on Render. It must match the existing Supabase `GOMEZ_INGEST_TOKEN` secret. Never place either token in a URL or browser code.

## Protected backend endpoints

- `GET /api/v1/private/history?timeframe=M15&limit=100`
- `GET /api/v1/private/history?timeframe=M15&limit=100&before=<oldest_timestamp_utc>`
- `GET /api/v1/private/analysis?timeframe=M15&limit=100`

All require `Authorization: Bearer <GOMEZ_ADMIN_TOKEN>`. History is validated for supported instrument/timeframe, chronological timestamps, closed candles, valid OHLC, and consistent provider metadata. The analysis endpoint applies the deterministic Milestone 5 engine to the stored history.

## Pagination

Use the oldest returned `timestamp_utc` as the next request's `before` value. The Edge Function returns ascending records and an informational `has_more` flag. Clients must stop when a page is empty; exact-page-size responses can require one final empty request.

## Acceptance and safety

- Never return secrets, raw SQL errors, or database connection details.
- No public access to the private schema.
- Every route requires the admin bearer token.
- Limit maximum 500 candles.
- No forming candles, mixed timeframes, future timestamps, duplicates, or invalid OHLC.
- Insufficient history returns an explicit 422 analysis response.
- No trading signals, orders, or automatic strategy changes.
- Unit tests use mocked network/database adapters and deterministic fixtures; no Twelve Data calls are made.
