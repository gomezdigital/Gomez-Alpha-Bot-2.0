# Milestone 23 — Mobile Market Context Console

## User interface
Extends the existing HTTPS `/collect` private page with an integrated H4/H1/M15 market-context action.

## Behaviour
- Uses the existing private admin token field and sends the token only in the Authorization header.
- Uses the selected H4 history window (50–250); H1/M15 windows scale by 4x/16x.
- Displays the complete JSON response, including per-timeframe trend, structure, momentum, volatility, weighted context and freshness when analysis is ready.
- If history is incomplete, displays the API's `COLLECT_MORE_HISTORY` response and exact stored/required candle counts.
- Token is cleared after the request; no local storage or URL token use.

## Safety
Read-only analysis of stored Supabase candles. Research only; execution remains disabled. No demo or live orders are placed.
