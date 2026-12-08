# Milestone 28 — Private dashboard data verification

## Goal
Bring the provider-specific H4/H1/M15 readiness and descriptive market-context checks into the main Render dashboard, rather than forcing the operator to navigate to separate consoles.

## Dashboard controls
- Provider selector: Twelve Data or Dukascopy.
- H4 history window: 50, 100 or 200 candles; H1 and M15 are scaled at 4x and 16x.
- Check readiness: calls the protected readiness endpoint and displays counts, coverage, freshness and next steps.
- Analyze market context: calls the protected market-context endpoint and displays its structured report, including insufficient-history responses.
- The admin token is held only in page memory during a request, sent in the Authorization header, and cleared immediately after. It is not stored in localStorage, cookies or URL parameters.
- Controls are responsive for mobile screens.

## API correction
The private market-context endpoint now accepts an explicit `provider=twelve_data|dukascopy` query parameter, validates it, passes it to all three history reads and reports the selected provider. Previously this endpoint defaulted silently to the Twelve Data reader even when the UI requested a Dukascopy context.

## Safety and interpretation
- Both endpoints remain protected by `GOMEZ_ADMIN_TOKEN`.
- Provider isolation is explicit; H4/H1/M15 must come from the same selected provider.
- A readiness pass means only that the requested stored history meets the structural requirements; freshness is reported separately.
- Market context is descriptive research, not a buy/sell signal, probability, or guarantee.
- No live prices, demo orders, or live orders are introduced.
