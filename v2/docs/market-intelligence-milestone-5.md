# Milestone 5 — Market Intelligence Foundation

## Purpose

Turn validated, closed EUR/USD candles into transparent, reproducible market observations. This is an analysis foundation, not an autonomous trader. It does not issue buy/sell calls, forecast prices, place orders, or promise profitability.

## Initial instrument and timeframes

- Instrument: EUR/USD only.
- Entry-analysis timeframe: M15.
- Higher-timeframe context: H1 and H4.
- Only closed candles are accepted.
- Every observation must be traceable to its input candles and calculation.

## Implemented in this milestone

The deterministic analysis module currently calculates:
- EMA 20 and EMA 50 alignment.
- RSI 14.
- ATR 14.
- Confirmed swing highs and lows (two bars left and right).
- Basic HH/HL, LH/LL market-structure classification.
- Three-candle bullish and bearish fair-value gaps.
- A conservative recent-range consolidation candidate.
- Explicit warm-up and data-order validation.

The engine emits descriptive observations with a confidence label and explanation. Confidence is not a probability of profit.

## Concept catalogue from the supplied beginner reference

The following concepts are part of the planned Gomez Alpha vocabulary. Their presence in this catalogue does not mean every detector is implemented yet.

1. Support and resistance.
2. Trendlines.
3. Supply and demand zones.
4. Break of structure (BOS).
5. Change of character (CHoCH).
6. Fair value gap (FVG).
7. Order block.
8. Liquidity sweep.
9. Inducement.
10. Premium versus discount.
11. Market structure.
12. Risk-to-reward calculation.
13. Stop-loss and take-profit planning.
14. Breakout and retest.
15. Fakeout / trap.
16. Higher highs and higher lows.
17. Lower highs and lower lows.
18. Consolidation / range.
19. Volume spike (requires a trustworthy volume feed; spot-FX tick volume must be labelled as such).
20. Fibonacci retracement.

## Chart-pattern catalogue from the supplied reference

1. Head and shoulders.
2. Inverse head and shoulders.
3. Double top.
4. Double bottom.
5. Triple top.
6. Triple bottom.
7. Ascending triangle.
8. Descending triangle.
9. Symmetrical triangle.
10. Rising wedge.
11. Falling wedge.
12. Bullish flag.
13. Bearish flag.
14. Bullish pennant.
15. Bearish pennant.
16. Cup and handle.
17. Inverted cup and handle.
18. Rectangle.
19. Rounding bottom.
20. Rounding top.
21. Diamond top.
22. Diamond bottom.
23. Broadening wedge.
24. Megaphone / broadening formation.
25. Channel.

## Important interpretation rules

- A pattern is a hypothesis about price behaviour, not a guaranteed outcome.
- A pattern detector must return its measured boundaries, timeframe, formation window, invalidation condition, and confidence rationale.
- No pattern may be labelled confirmed before the required candle close.
- Similar-looking formations can be ambiguous; the engine must be allowed to return UNKNOWN / INSUFFICIENT_DATA.
- BOS and CHoCH require explicit swing definitions and a close-based confirmation rule.
- Order blocks, inducement, supply/demand zones and liquidity sweeps need precise, testable definitions before implementation. Avoid hindsight-only labels.
- Spot FX volume is fragmented. Do not claim centralized traded volume unless the provider actually supplies it.
- Support/resistance and trendlines are zones/estimates, not exact magical prices.
- Risk/reward is arithmetic only; it does not establish that a trade has an edge.

## Not implemented yet

- Persistent-history read API and paginated retrieval.
- Full 20-concept detection.
- All 25 chart-pattern detectors.
- Multi-timeframe confluence.
- News/fundamental calendar.
- Strategy scoring, backtesting or adaptive learning.
- Automated collection schedule.
- Live execution (must remain disabled).

## Acceptance tests for this milestone

1. Indicators match hand-calculated fixtures.
2. Invalid, forming, future, mixed-timeframe or out-of-order candles are rejected.
3. Insufficient history produces explicit unavailable values, never fabricated values.
4. Every observation includes a plain-language explanation.
5. The engine does not emit a trade signal.
6. All tests run offline with deterministic fixtures and no provider calls.
