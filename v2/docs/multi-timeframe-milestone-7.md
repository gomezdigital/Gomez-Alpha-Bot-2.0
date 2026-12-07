# Milestone 7 — Multi-Timeframe Intelligence

## Scope

Combine stored EUR/USD closed candles across H4, H1 and M15 into explainable context. H4 is the broad context, H1 the intermediate context, and M15 the shorter-term observation. This is descriptive research, not a trade signal, forecast, recommendation, entry, or order.

## Method

- Requires at least 50 validated candles per timeframe so EMA20 and EMA50 are available.
- Reuses the deterministic Milestone 5 analysis for EMA alignment and confirmed two-left/two-right swing structure.
- A timeframe receives BULLISH or BEARISH bias only when EMA20/EMA50 alignment and swing structure agree. Otherwise it is NEUTRAL.
- H4 and H1 determine the broader context. M15 is compared with that context and may be aligned, neutral, or counter-trend.
- No confidence percentage is fabricated. Evidence and the exact observations are returned.

## Protected API

`GET /api/v1/private/multi-timeframe?limit=100`

Requires the existing `Authorization: Bearer <GOMEZ_ADMIN_TOKEN>`. Limit is bounded to 50–500. It reads stored candles from Supabase for H4, H1 and M15; it does not fetch new provider data or write to storage.

## Interpretation labels

- `ALIGNED_BULLISH` / `ALIGNED_BEARISH`: all three timeframes agree.
- `CONTEXT_BULLISH_M15_NEUTRAL` / bearish equivalent: H4 and H1 agree, M15 is neutral.
- `M15_COUNTER_TREND`: H4 and H1 agree, M15 points the other way.
- `HIGHER_TIMEFRAME_CONFLICT`: H4 and H1 do not share a confirmed directional bias.

## Limitations and safety

This first version uses only EMA alignment and basic swing structure. It does not yet implement the full ICT/SMC roadmap, news/fundamental context, session logic, support/resistance mapping, pattern confirmation, or risk calculations. A 50-candle minimum is a technical warm-up, not statistically robust evidence. Historical results must not be treated as predictive. No execution or automatic strategy changes are enabled.
