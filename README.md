# Gomez Alpha Bot 2.0

Research-first cognitive Forex intelligence project.

## Project vision
Build a disciplined, evidence-led Forex research and analysis system. Initial scope is EURUSD, M15 entry analysis with H1/H4 context. Strategy research, market data, news, risk controls and learning are developed as separately testable components.

## Safety boundary
- Research-only foundation.
- Automated execution is disabled.
- No live market feed or news provider is connected in this milestone.
- GitHub Pages hosts a static dashboard preview only; it does not run the Python backend.
- Run the Python backend locally from `v2/` using `python -m backend.gomez_alpha.app`.

## Repository structure
- `v2/backend/` — standard-library Python status API.
- `v2/dashboard/` — dashboard assets used by the local Python service.
- `v2/tests/` — automated foundation tests.
- `v2/docs/` — architecture, research governance, trader evidence and data-source plans.
- Root `index.html`, `styles.css`, `app.js` — GitHub Pages static preview.
- `.github/workflows/` — automated tests and Pages deployment.

## Validation
Run locally from `v2/`: `python -m unittest discover -s tests -v`

No profitability claim is made. A strategy must pass chronological out-of-sample testing, realistic transaction-cost modelling and demo forward testing before any later approval.
