# Milestone 9 — Cost-aware research backtesting foundation

## Purpose
Introduce a deterministic historical simulation so Gomez Alpha can evaluate a simple baseline strategy before any paper-trading or automation work. This is a research tool, not a recommendation or profitability claim.

## Implemented
- EUR/USD M15 only, using validated, chronological, closed candles.
- EMA 20 / EMA 50 crossover baseline.
- A crossover is known only after candle close; the simulated fill is at the next candle open.
- One position at a time. An opposite crossover closes and reverses the position.
- Each completed trade is charged the configured full spread plus slippage on both sides.
- Results include trade-level records, net pips, expectancy, win rate, profit factor and maximum drawdown.

## Default assumptions
- Pip size: 0.0001.
- Spread: 1.2 pips round trip.
- Slippage: 0.2 pips per side.
- No leverage, position sizing, commission, financing/swap, partial fills or gap/slippage distribution.
- The final open position is marked closed at the last candle close.

These are provisional placeholders, not verified broker execution costs. Replace them with the target broker's actual EUR/USD spread, commission and execution observations before interpreting results.

## Research safeguards
- No use of future candles for signal calculation or entry fills.
- No forming candles, mixed timeframes or unordered data.
- No parameter optimization or claims of out-of-sample performance in this milestone.
- The baseline is deliberately simple and may have no trading edge.
- Pips are not account-currency returns and do not include leverage or risk sizing.
- Execution and live order placement remain disabled.

## Validation
Run from the v2 directory:
python -m unittest discover -s tests -v

## Next research gate
Before considering a demo-forward trial, add chronological train/validation/test partitions, a walk-forward evaluation protocol, realistic broker-specific transaction costs, and a benchmark comparison. A strategy must beat a naive benchmark after costs on unseen data and remain stable across market regimes.
