# Milestone 32 — Dashboard and Engine Synchronization

## Objective
Make the dashboard's engine registry and milestone tracker reflect the actual repository implementation and deployed infrastructure without claiming that code is connected to live data or operationally ready.

## Changes
- Updated the backend overview inventory to include the implemented and tested Market Regime Detection Engine.
- Corrected the Dukascopy infrastructure status: schema and Edge Functions are deployed, but deployment does not mean historical data has been populated.
- Updated the milestone tracker through M31 and marked M32 as in progress until CI and deployment verification pass.
- Updated the static dashboard fallback so an unavailable backend does not display the older, contradictory M25–27 pending state.
- Added regression assertions for the regime engine, Dukascopy zero-row caveat, and M32 state.
- Preserved research-only mode, no fabricated market prices, and disabled execution.

## Evidence checked during implementation
- GitHub main branch contains `v2/backend/gomez_alpha/market_regime.py` and the M31 specification.
- Supabase project `gomez-alpha-bot-2` was ACTIVE_HEALTHY.
- Supabase Edge Functions `read-market-history`, `ingest-historical-market-data`, and `ingest-market-data` were ACTIVE.
- Database tables `market_data.candles`, `market_data.historical_candles`, and `market_data.collection_runs` exist.
- Read-only row-count check: 997 rows in `candles`, 0 rows in `historical_candles`, and 12 collection-run records.
- Supabase security, performance, and health checks completed with no warning findings at the time checked.

## Important distinction
The market-regime engine is implemented in code, but this milestone does not connect it to fresh market data or add a dashboard analysis action. Dukascopy ingestion infrastructure is deployed, but its historical table is empty. Both facts remain explicit in the dashboard inventory.

## Acceptance criteria
- [ ] CI compiles the backend and runs the full unittest suite successfully.
- [ ] Overview API reports the regime engine as IMPLEMENTED.
- [ ] Overview API reports M32 as IN_PROGRESS until deployment is verified.
- [ ] Static fallback includes the same latest engine and milestone states.
- [ ] No market price, news, strategy performance, or execution capability is fabricated.
- [ ] Main-branch deployment is verified after merge.

## Safety
Research-only remains enforced. Demo and live execution remain disabled.
