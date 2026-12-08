# Milestone 15 — Backtest Accounting Integrity

## Why this correction was necessary

Review of the first real-data integrated report exposed a metric-labeling defect in the baseline backtester. The fields named `gross_profit_pips` and `gross_loss_pips` were being calculated from trade net P/L after costs. The resulting `profit_factor` was therefore a net-of-costs profit factor, not a gross one. This did not change individual trade P/L, total net P/L, expectancy, or drawdown, but it made the gross fields misleading.

## Changes

- `gross_profit_pips` and `gross_loss_pips` now sum positive and negative trade gross P/L before transaction costs.
- Added `gross_profit_factor` calculated before transaction costs.
- Added `net_profit_pips` and `net_loss_pips` calculated after transaction costs.
- Kept `profit_factor` as the net-of-costs profit factor for continuity, and documented that meaning in the result model.
- The integrated report's metric summary now exposes both gross and net fields.
- Added a regression test proving that gross P/L is invariant to spread/slippage settings while net P/L changes.

## Validation required

The full test suite and GitHub Actions checks must pass before merging. The historical workflow must then be rerun so the saved report uses the corrected accounting fields.

## Interpretation

The prior 2024 report's total net P/L, expectancy, trade count and drawdown remain valid under the existing cost model. The previously labeled gross profit/loss fields and reported profit factor need to be treated as mislabeled net-based calculations; they should not be compared as gross metrics. The new run will provide correctly separated values.

This milestone does not change strategy rules, tune parameters, or enable demo/live execution.
