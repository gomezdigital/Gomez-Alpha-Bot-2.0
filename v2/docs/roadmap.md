# Gomez Alpha Bot 2.0 — Master Roadmap

## North-star objective

Build both:
1. A serious, evidence-led Forex research platform that continuously observes markets, studies news, records knowledge, proposes hypotheses, tests strategies, evaluates outcomes and learns from failures.
2. A validated automated trading system that may eventually operate under strict risk controls, staged approvals and ongoing monitoring.

The research platform is the foundation and governance layer for the eventual trader. Automation must earn its way through evidence; it is not the starting point.

## Operating profile and non-negotiable boundaries

- Initial instrument: EUR/USD only.
- Primary entry timeframe: M15.
- Market context: H1 and H4.
- M5 and additional instruments (including BTC) are deferred until the EUR/USD research process is robust.
- Default decision is WAIT when evidence is incomplete, conflicting or outside validated conditions.
- Research and analysis remain the active operating mode. No live orders are authorized by this roadmap.
- No martingale, grid, averaging-down, forced trades, or risk escalation to recover losses.
- No strategy is considered profitable based only on a backtest, a few wins, AI-generated reasoning, or an attractive dashboard.
- Preserve reproducibility: every dataset, strategy, model, test and promotion must be versioned.
- Build within the current zero-budget constraint where practical; do not introduce paid dependencies without an explicit cost/benefit decision.

## Current verified position

### Completed code milestones
- M32 — dashboard engine inventory and milestone synchronization merged.
- M33 — historical-data verification code hardening merged; foundation and integrity checks passed.

### M33 is still operationally incomplete
The actual Dukascopy historical dataset has not yet been populated and independently verified. The prior verified Supabase audit showed zero rows in `market_data.historical_candles`. The manual collector workflow must first run with upload disabled; its artifact must be reviewed. Upload is a separate, explicitly authorized step and requires verified storage prerequisites. Do not mark M33 complete based on code merge, CI success or a dry-run alone.

### Existing foundations and limitations
- Market Regime Detection Engine is implemented and tested, but its trading value has not been demonstrated.
- Market-data ingestion and audit infrastructure exists.
- A static GitHub Pages dashboard is not itself a continuously running backend.
- No strategy has demonstrated positive expectancy after realistic costs.
- No autonomous learning loop, live news feed or validated automated execution system should be claimed as operational until implemented and independently tested.

## Roadmap and milestone gates

### M33 — Historical data population and verification [CURRENT GATE]
Complete the bounded EUR/USD M15/H1/H4 Dukascopy collection, inspect dry-run artifacts, verify storage prerequisites, and only after explicit authorization perform a bounded upload and independently audit stored rows.
**Exit gate:** all dataset thresholds and synchronization checks pass; actual Supabase rows are verified; source limitations are documented.

### M34 — Learning and memory architecture
Create a durable research journal and structured memory for observations, hypotheses, strategy versions, test runs, outcomes, failures, evidence references and lessons.
- Store provenance, timestamps, instrument/timeframe, data version and code/strategy version.
- Distinguish facts, hypotheses, model interpretations and confirmed test results.
- Make records searchable and auditable; prevent duplicate lessons and unsupported claims.
**Exit gate:** tests prove records can be created, retrieved, linked to evidence and reproduced without inventing missing information.

### M35 — News and macroeconomic intelligence
Add a source-attributed news/economic-event pipeline for EUR/USD-relevant central-bank communications, inflation, employment, growth and scheduled releases.
- Record publication time, event time, source, URL/reference, affected currency, confidence and extraction version.
- Separate scheduled events from breaking headlines and opinion.
- Detect stale, duplicated, contradictory or unverified reports.
- Initially produce summaries and possible market-impact hypotheses only; do not convert headlines directly into trade orders.
**Exit gate:** timestamp/provenance tests, duplicate handling, source-quality rules and human-auditable event summaries pass.

### M36 — Market observation and context fusion
Connect validated candles, market sessions, volatility, regime classification and news context into a single time-aligned research snapshot.
- Keep M15 entries separate from H1/H4 context.
- Prevent look-ahead leakage: only information available at the decision timestamp may be used.
- Report missing or stale feeds and fall back to WAIT.
**Exit gate:** replay tests reproduce the same snapshot from the same point-in-time inputs.

### M37 — Strategy hypothesis and research laboratory
Turn trading ideas (including SMC/ICT concepts) into precise, falsifiable rules before coding them as strategies.
- Define entry, invalidation, stop, target, time/session filters and no-trade conditions.
- Maintain a hypothesis registry with rationale and measurable expected effect.
- Compare against simple baselines; reject vague or untestable concepts.
**Exit gate:** each candidate has a written specification, test plan and predeclared evaluation metrics.

### M38 — Backtesting and experiment engine
Build reproducible historical simulation with chronological splits and realistic transaction costs.
- Model spread, commission, slippage, execution timing and rejected/missed fills where data permits.
- Prevent look-ahead, survivorship and data leakage.
- Include baseline comparisons, sensitivity checks and sample-size reporting.
- Keep a true untouched holdout dataset.
**Exit gate:** deterministic replay tests pass and reports disclose assumptions, limitations and uncertainty.

### M39 — Self-evaluation and learning loop
Review every prediction and simulated trade against what actually happened.
- Measure expectancy after costs, profit factor, drawdown, win/loss distribution, trade count and performance by regime/session.
- Identify drift, unstable parameters, failure clusters and when WAIT was correct.
- Store lessons with evidence; AI may explain and propose follow-up tests, but cannot declare itself successful.
**Exit gate:** the system can identify deliberately injected failures and produce reproducible, evidence-linked evaluation reports.

### M40 — Champion/challenger strategy evolution
Introduce controlled strategy evolution.
- Champion = currently approved research/demo candidate.
- Challenger = proposed change or new strategy.
- Evaluate challengers on unseen chronological data and against predeclared criteria.
- Reject failed challengers; retain prior versions and rollback capability.
- No automatic promotion from an in-sample result or AI confidence score.
**Exit gate:** promotion/rollback tests prove that weak candidates cannot replace the champion.

### M41 — Demo / paper-trading validation
Forward-test the approved candidate without risking real funds.
- Use broker/demo execution assumptions and log every signal, skipped trade and operational error.
- Compare forward results with backtest expectations.
- Monitor latency, data gaps, spread, slippage, risk limits and strategy drift.
**Exit gate:** a predeclared observation period and performance/risk criteria are met; discrepancies are explained.

### M42 — Automation readiness and independent safety review
Review system reliability, credentials handling, kill switches, maximum exposure, daily loss limits, order idempotency, outage recovery, audit logs and human override.
- Execution remains disabled unless the user explicitly authorizes a separate implementation and deployment step.
- No live trading is enabled merely because earlier milestones pass.
**Exit gate:** documented safety review, demo evidence, failure-injection tests and explicit user approval.

### M43 — Carefully gated automated operation [FUTURE, NOT AUTHORIZED]
Only after M42, and only with separate explicit authorization, consider limited automated operation under strict capital, exposure and loss limits, monitoring, kill switch and immediate rollback.
This milestone is a future possibility, not a promise, current capability or authorization.

### M44 — Expansion beyond EUR/USD [FUTURE]
Only after EUR/USD research and demo validation are robust, assess another instrument such as BTC as a separate market model with its own data, venue, trading hours, liquidity, spread, fees and risk assumptions. Do not assume EUR/USD strategies transfer.

## Daily self-improvement cycle — intended target

1. Observe: ingest and validate new market data and relevant news.
2. Contextualize: build a point-in-time market/news snapshot.
3. Hypothesize: generate clearly labelled, testable research questions.
4. Test: run reproducible experiments against baselines and unseen data.
5. Evaluate: compare results after costs and by market regime.
6. Remember: store evidence, failures, outcomes and version links.
7. Govern: keep, reject or send a challenger to the next validation stage.
8. Report: explain what changed, what did not, why, and what remains uncertain.

The system should learn continuously, but it must not change live trading behaviour continuously. Research can be autonomous; strategy promotion and any future live execution are gated.

## Success definition

Success is not the number of engines, indicators, AI agents or dashboard animations. Success means:
- trustworthy, time-aligned data;
- testable and reproducible hypotheses;
- robust out-of-sample performance after realistic costs;
- transparent uncertainty and honest failure reporting;
- stable demo forward performance;
- controlled strategy versioning and rollback;
- enforceable risk limits and human override.

No profitability or "best bot" guarantee is made. A strategy may stop working, and the system must be able to detect that and stand aside.

## Immediate next action

Finish M33 first: run the existing manual Dukascopy collector with upload disabled, inspect the CSV/JSON artifacts, and report the actual result. Do not start M34 implementation until the M33 dataset gate is resolved or the user explicitly reprioritizes it.
