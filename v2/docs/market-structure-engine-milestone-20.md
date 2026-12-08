# Milestone 20 — Confirmed Market Structure Engine

## Purpose
Adds a causal swing-structure layer that identifies confirmed swing highs/lows and candle-close breaks. It complements the existing broad structure label with timestamped, auditable events.

## Rules
- A pivot requires configurable left/right candles. It is timestamped at its original candle but only becomes known after the right-side confirmation candles have closed.
- A break requires a later candle close beyond the latest unbroken confirmed swing level. Wick-only breaches do not count.
- Events are labelled BOS when aligned with the current swing bias, CHOCH when against it, or a neutral structure break when bias is undefined/mixed.
- Each swing level can trigger at most one event.

## Safeguards and limitations
- Closed, chronological, single-instrument/timeframe candles only.
- No future candle is used before its close; pivot confirmation is deliberately delayed.
- BOS/CHOCH labels are rule-based descriptions, not proof of institutional activity, reversal, or future direction.
- No entries, exits, stop-losses, take-profits, position sizing, demo orders or live execution.
- Requires sufficient quality history; the readiness report currently shows incomplete H1/M15 coverage, so multi-timeframe validation remains blocked.
