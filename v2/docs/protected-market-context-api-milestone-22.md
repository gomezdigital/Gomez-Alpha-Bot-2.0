# Milestone 22 — Protected Market Context API

## Endpoint
`GET /api/v1/private/market-context?limit=50`

Requires the existing `Authorization: Bearer <GOMEZ_ADMIN_TOKEN>` header. The endpoint reads stored Supabase history only; it does not call Twelve Data or mutate the database.

## Behaviour
- `limit` is H4 candles (50–250); H1 and M15 requirements scale by 4x and 16x.
- Retrieves partial history windows to diagnose coverage without pretending incomplete data is complete.
- Returns HTTP 409 with exact stored/required candle counts and `COLLECT_MORE_HISTORY` when any timeframe is short. The analysis engine is not called in that case.
- When all windows are complete, runs the integrated H4/H1/M15 context engine and returns analysis plus freshness metadata.
- Invalid or unsynchronized candle data fails closed with HTTP 422.

## Safeguards
- Private endpoint; no token in query string.
- Historical Supabase reads only; no provider calls or data writes.
- `research_only=true`, `execution_enabled=false`.
- Does not place demo or live orders and does not generate trade instructions.

## Current data dependency
The last observed readiness result had H4 50/50, H1 99/200 and M15 148/800. With that dataset the endpoint should return HTTP 409 and the exact deficits, not an analysis. Collect missing closed candles and retry only after readiness is satisfied.
