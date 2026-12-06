# Milestone 4 — Supabase candle ingestion

## Architecture

Render runs the private Python API. A protected POST request fetches completed EURUSD candles from Twelve Data and sends normalized OHLC data to the Supabase Edge Function `ingest-market-data`. The function authenticates a dedicated shared secret, validates the batch again, and writes directly to the private `market_data` schema over the project's server-side Postgres connection. The schema remains unexposed to the Data API.

The service-role key remains inside Supabase Edge Functions. The shared ingestion token is never committed to GitHub or sent to the browser. The existing Render `GOMEZ_ADMIN_TOKEN` is reused as the caller token; configure the same value as `GOMEZ_INGEST_TOKEN` in Supabase Edge Function secrets.

## Render configuration

Set:

- `SUPABASE_INGEST_URL=https://hliwunnrjrzyhorekqwv.supabase.co/functions/v1/ingest-market-data`
- Keep existing `GOMEZ_ADMIN_TOKEN` and `TWELVE_DATA_API_KEY`.

## Supabase secret — required manual action

In Supabase Dashboard for project `gomez-alpha-bot-2`, open **Edge Functions → Secrets** and add:

- Name: `GOMEZ_INGEST_TOKEN`
- Value: the exact existing value of Render's `GOMEZ_ADMIN_TOKEN`

Do not send the value in chat, GitHub, screenshots, or source code. Supabase's built-in `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are read only inside the Edge Function.

## Collect endpoint

After both sides have the secret configured, call:

`POST /api/v1/private/collect?timeframe=M15&limit=100`

with `Authorization: Bearer <GOMEZ_ADMIN_TOKEN>`.

Only EURUSD M15/H1/H4 completed candles are accepted. The operation is idempotent on (instrument, timeframe, candle_time). It writes a collection run for auditability. The existing public GitHub Pages site does not receive provider data or secrets.

## Important limits

- The endpoint is manual/on-demand; no scheduler is installed in this milestone.
- A successful HTTP response must still be followed by a database query to confirm persisted rows.
- Twelve Data free-plan licensing and daily/minute quotas still apply. Keep data private and do not redistribute it through the public dashboard.
- No strategy signals, predictions, or trading execution are enabled.
