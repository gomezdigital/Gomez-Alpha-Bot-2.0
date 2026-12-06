# Research and Validation Policy

## Trading timeframe

Initial profile: M15 entry analysis, H1/H4 context, EURUSD only. M5 is a later research candidate, not part of the initial release.

## Strategy research

Each strategy must have:
- A precise written definition.
- Deterministic entry and exit rules.
- Instrument/timeframe scope.
- Invalidation conditions.
- Stop-loss logic.
- Position-sizing and risk assumptions.
- Transaction-cost assumptions.
- A labelled test dataset.
- Baseline and out-of-sample results.
- A version identifier.

ICT/SMC terms are not universally standardised. An order block or breaker block must have an explicit algorithmic definition and a labelled example set before implementation. A model must not freely reinterpret terms from one chart to another.

## Evaluation

Report at minimum:
- Net expectancy after costs.
- Profit factor.
- Maximum equity drawdown.
- Win rate and average win/loss.
- Trade count and exposure.
- Sharpe/Sortino where sample size and return assumptions justify them.
- Performance by session and market regime.
- Spread, commission, swap and slippage assumptions.

Do not rank systems by win rate or total gain alone. Extreme returns paired with near-total drawdown are not a safe model.

## Data-splitting and leakage controls

- Use chronological splits, never random shuffling of time series.
- Keep a final holdout untouched during strategy development.
- Use walk-forward testing.
- Prevent look-ahead bias in swing/pivot labels, FVG detection, news events and higher-timeframe candles.
- Include realistic spread, commission, swaps, latency and slippage.
- Track every experiment to limit repeated parameter mining.
- Compare candidates against a simple baseline and a no-trade baseline.

## Learning governance

The learning engine may discover and propose. It cannot silently replace an approved strategy. Promotion requires a documented experiment, out-of-sample validation, demo forward test, risk review and explicit version approval. Keep rollback capability.

## Trader/educator research

Educational methods and trading performance are separate evidence tracks. A creator's course/video can be useful for extracting a hypothesis, but it does not establish profitability. Screenshots, testimonials, challenge payouts and a verified badge alone are insufficient. Record whether evidence is real-money or demo, broker-connected or self-reported, the observation period, withdrawals, leverage, risk, max drawdown and whether losing periods are visible.

Research register: trader-evidence-register.md.
