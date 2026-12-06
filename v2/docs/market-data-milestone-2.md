# Milestone 2 — Protected Market Data API

## Purpose
Wire the Twelve Data adapter into the backend through a private, authenticated API route. This milestone is for private research and internal development only.

## Route
GET /api/v1/private/market-data?timeframe=M15&limit=100

Supported timeframes: M15, H1, H4. Limit is capped at 100 candles per request.

Authentication: Authorization: Bearer <GOMEZ_ADMIN_TOKEN>.

## Required Render secrets
- TWELVE_DATA_API_KEY: Twelve Data credential (already configured).
- GOMEZ_ADMIN_TOKEN: a separate, strong private access token. Never commit either value to GitHub or put either in dashboard JavaScript.

The endpoint returns candles only to a caller with the admin bearer token. It is not called by the public dashboard. Provider errors return an unavailable response; the API never substitutes fabricated prices.

## Safety
- Research-only. Order execution remains disabled.
- Private endpoint is for internal development, not customer/public use.
- Do not publish raw Twelve Data candles to GitHub Pages or other public interfaces under a non-display provider plan.
- This endpoint fetches on demand; do not poll it continuously. Provider credits and rate limits still apply.
- Candle values are provider mid-price research data, not executable broker bid/ask quotes.

## Not included
No persistent historical database, automatic polling, chart display, signal generation, or trading execution.
