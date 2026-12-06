# Market Data Milestone 1 — Integrity Foundation

## Goal

Accept trustworthy, closed EURUSD candles before any strategy engine is allowed to analyse them.

Initial profile remains EURUSD, M15 entries, H1/H4 context. Automated execution remains disabled.

## Implemented in this milestone

- Provider-neutral candle and batch contracts.
- Explicit source and UTC collection timestamps.
- Rejects forming candles; analysis must wait for a completed candle.
- Rejects naive/future timestamps, non-finite or non-positive prices, invalid OHLC relationships, mixed metadata, duplicate timestamps and out-of-order candles.
- No fabricated market data, predictions or trading signals.
- Automated unit tests for the integrity rules.

## Not implemented yet

- No provider API call or live feed.
- No historical storage or database writes.
- No chart rendering from market data.
- No strategy signals or order execution.

## Provider decision — licensing before code

Twelve Data currently advertises a free Basic tier with real-time forex and historical data, 8 API credits/minute and 800 credits/day. Its pricing page describes Basic as internal/non-display use, not for displaying data to customers or the public. It may be suitable for private development and evaluation, but we must not expose its key or publish its raw data through the public GitHub Pages dashboard. Confirm the current provider terms before use.

OANDA v20 offers practice-account API access and market pricing, but requires an eligible v20 account and token. Account availability must be confirmed for the user's jurisdiction before selecting it.

## Acceptance criteria for the next provider milestone

1. Provider's free access and use terms are confirmed.
2. EURUSD M15, H1 and H4 OHLC responses are fetched successfully.
3. All timestamps are normalized to UTC.
4. Only completed candles enter the analysis pipeline.
5. Raw provider payloads and normalized candles are compared and audited.
6. Duplicate, missing, stale and malformed bars are detected.
7. API credentials remain server-side and never enter GitHub Pages JavaScript or source control.
8. Feed failure is shown as unavailable/degraded, never as a zero price or a valid no-signal state.

A provider's mid-price candles are research data, not broker executable bid/ask quotes. This milestone does not authorize live trading.
