# Milestone 29 — Dukascopy storage activation runbook

## Current production state (read-only preflight, 2026-12-08)
- Existing `market_data.candles`: present, 997 rows, RLS enabled.
- Existing `market_data.collection_runs`: present, 12 rows, RLS enabled.
- `market_data.historical_candles`: not present.
- Applied migration history currently contains only `20261206170810 create_private_market_data_storage`.
- Active Edge Functions: `ingest-market-data` v3 and `read-market-history` v1.
- `ingest-historical-market-data` is not deployed.
- The deployed `read-market-history` v1 still reads only `market_data.candles`; the provider-aware Dukascopy reader is in the repository but not deployed.
- Read-only privilege probe found that `service_role` currently lacks USAGE on schema `market_data` and direct SELECT/INSERT privileges on the existing Twelve Data table. The new migration therefore explicitly grants schema USAGE plus table-specific SELECT/INSERT on the new isolated table only.

## Non-destructive activation order
1. Review the SQL migration in this branch. It creates a new provider-isolated table and index; it does not modify or copy existing Twelve Data records.
2. Apply the migration once. Confirm `market_data.historical_candles` exists, RLS is enabled, and anon/authenticated have no table privileges.
3. Confirm the existing Edge Function secrets `SUPABASE_DB_URL` and `GOMEZ_INGEST_TOKEN` are configured without printing or sharing their values.
4. Deploy `ingest-historical-market-data` with custom-token authentication enabled in its handler and platform JWT verification disabled (same pattern as the existing custom-auth functions).
5. Deploy the provider-aware `read-market-history` function. Verify the deployed version routes `twelve_data` to `market_data.candles` and `dukascopy` only to `market_data.historical_candles`.
6. Add the same high-entropy `GOMEZ_INGEST_TOKEN` as a GitHub Actions repository secret. Never paste it into chat or commit it.
7. Run the collector with `upload_to_supabase=false` first. Review H4/H1/M15 counts, coverage, gaps and synchronization.
8. Only after those checks pass, enable upload for a bounded collection window. Verify inserted and duplicate counts in the returned reports and query the new table.
9. Finally, run the dashboard readiness endpoint with `provider=dukascopy`; market-context analysis is allowed only when all three timeframes meet the requested count and synchronization requirements.

## Security and rollback
- Do not grant anon or authenticated access to `market_data.historical_candles`.
- Keep RLS enabled. The service role receives only the privileges required for the isolated table.
- Do not alter the existing Twelve Data table or its conflict key.
- If the new ingestion path fails, disable the collector upload and leave the old Twelve Data path unchanged. The new table can remain empty without affecting the existing application.
- Do not drop tables or roll back existing Twelve Data data as part of troubleshooting.

## Approval boundary
This branch prepares the migration and runbook only. No production SQL migration or Edge Function deployment has been executed. Applying the migration and deploying functions are production changes and require explicit operator approval after review.
