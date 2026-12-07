# Milestone 8 — Private Intelligence Console and Freshness

## Private console
- `/intelligence` serves a noindex, no-store mobile page.
- The user enters the existing Render admin token locally; it is held in page memory only, sent in the Authorization header, and cleared after the request.
- The page calls `GET /api/v1/private/multi-timeframe?limit=100` and renders H4/H1/M15 context and freshness.
- The token is never embedded in HTML, source control, localStorage, or sent to this chat.

## Freshness policy
Age thresholds are conservative display warnings, not market-session detection: H4 480 minutes, H1 180 minutes, M15 45 minutes. A stale label does not erase historical analysis, but the console warns the user to refresh collection before relying on current context. Weekend and holiday closures can produce stale labels; this version deliberately does not infer market-open status.

## Safety
Research only; no order execution, trade signal, or strategy mutation. Existing Bearer admin-token authentication remains. The console is noindex and does not persist credentials. Use HTTPS and avoid shared devices.
