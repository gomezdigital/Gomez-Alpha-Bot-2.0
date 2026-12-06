# Gomez Alpha Bot 2.0 — Foundation Architecture

## Agreed trading profile

- One instrument: EURUSD (broker symbol alias to be configured per broker).
- M15 is the planned entry-analysis timeframe.
- H1 and H4 provide context.
- M5 is deferred until the M15/H1/H4 process is validated.
- The initial application is research-only. Execution is disabled.

## Runtime boundaries

1. MT5 adapter (future): broker-specific symbol, ticks, rates, server time and account metadata. It must not be coupled directly to strategy logic.
2. Market-data normaliser (future): validates timestamps, OHLC invariants, gaps, duplicates, spread and candle completion.
3. Analysis domain: deterministic calculations for regime, structure, liquidity, ICT/SMC and technical observations.
4. Strategy layer: independently versioned strategy modules consuming validated observations.
5. Decision/risk layer: applies explicit rules and account constraints. A model cannot bypass risk gates.
6. Learning/research layer: stores observations, labels outcomes, evaluates hypotheses and validates model/strategy candidates offline.
7. News/fundamental layer: timestamped calendar and news events, with source provenance and release-time handling.
8. API/dashboard: read-only view of real engine state. It must not invent prices or signals.
9. Execution adapter (future, gated): separate interface; disabled until demo acceptance criteria and explicit project approval.

## Time and candle rules

- Store all event times in UTC.
- Preserve original broker/server timestamp and timezone metadata.
- Convert to Africa/Gaborone only for display.
- M15 analysis uses completed candles only; H1/H4 are also completed-candle context unless a feature explicitly documents otherwise.
- A candle must be marked complete only after its timeframe boundary and source confirmation.
- News features must use only information published by the decision timestamp.

## Engine communication

Use typed, versioned data contracts rather than free-form AI text:
- MarketBar
- MarketTick
- MarketSnapshot
- MarketStructure
- LiquidityEvent
- PatternObservation
- NewsEvent
- StrategyCandidate
- DecisionProposal
- RiskAssessment
- TradeOutcome
- ModelVersion

Every record should include instrument, timeframe where relevant, UTC timestamp, source, schema version and quality status.

## Fail-safe rules

- Missing/stale/invalid market data => no actionable signal.
- Conflicting timestamps or incomplete candles => reject the affected observation.
- News source outage => mark news unavailable; do not silently treat it as no news.
- Risk calculation failure => reject the proposed trade.
- Learning process failure => preserve the last approved model.
- Dashboard/API failure must never cause order execution.
- Execution stays disabled in this milestone.

## Dashboard delivery

The dashboard is a responsive read-only web interface. Its current status API is local and reports disconnected integrations honestly. A public deployment is postponed until repository visibility, hosting constraints, authentication and secret handling are decided.
