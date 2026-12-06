"""Small standard-library HTTP server for the mobile-friendly v2 dashboard."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .config import Settings
from .models import build_overview
from .supabase_ingest import StorageError, persist_batch
from .twelve_data import ProviderError, fetch_candles

DASHBOARD_DIR = Path(__file__).resolve().parents[2] / "dashboard"


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "GomezAlphaDashboard/2.0"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _authorized(self) -> bool:
        expected = os.environ.get("GOMEZ_ADMIN_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        if not expected:
            self._send_json(503, {"error": "private_api_not_configured"})
            return False
        if not supplied.startswith("Bearer ") or not hmac.compare_digest(supplied[7:], expected):
            self._send_json(401, {"error": "unauthorized"})
            return False
        return True

    def _collection_params(self, raw_query: str):
        query = parse_qs(raw_query, keep_blank_values=True)
        timeframe = query.get("timeframe", ["M15"])[0].upper()
        raw_limit = query.get("limit", ["100"])[0]
        if timeframe not in {"M15", "H1", "H4"}:
            self._send_json(400, {"error": "unsupported_timeframe"})
            return None
        try:
            limit = int(raw_limit)
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return None
        if not 1 <= limit <= 100:
            self._send_json(400, {"error": "limit_out_of_range", "maximum": 100})
            return None
        return timeframe, limit

    def do_GET(self) -> None:
        request = urlsplit(self.path)
        path = request.path
        if path == "/api/v1/health":
            self._send_json(200, {"status": "ok", "service": "dashboard-api",
                                  "mode": "RESEARCH_ONLY", "execution_enabled": False})
            return
        if path == "/api/v1/overview":
            self._send_json(200, build_overview(self.server.settings).to_dict())
            return
        if path == "/api/v1/private/market-data":
            self._private_market_data(request.query)
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        entry = static_files.get(path)
        if entry is None:
            self._send_json(404, {"error": "not_found"})
            return
        filename, content_type = entry
        try:
            body = (DASHBOARD_DIR / filename).read_bytes()
        except OSError:
            self._send_json(500, {"error": "dashboard_asset_unavailable"})
            return
        self._send(200, body, content_type)

    def do_POST(self) -> None:
        request = urlsplit(self.path)
        if request.path != "/api/v1/private/collect":
            self._send_json(404, {"error": "not_found"})
            return
        if not self._authorized():
            return
        params = self._collection_params(request.query)
        if params is None:
            return
        timeframe, limit = params
        try:
            batch = fetch_candles(timeframe, outputsize=limit)
        except ProviderError:
            self._send_json(503, {"error": "market_data_unavailable"})
            return
        try:
            result = persist_batch(batch)
        except StorageError:
            self._send_json(503, {"error": "market_data_storage_unavailable"})
            return
        self._send_json(200, result)

    def _private_market_data(self, raw_query: str) -> None:
        if not self._authorized():
            return
        params = self._collection_params(raw_query)
        if params is None:
            return
        timeframe, limit = params
        try:
            batch = fetch_candles(timeframe, outputsize=limit)
        except ProviderError:
            self._send_json(503, {"error": "market_data_unavailable"})
            return
        self._send_json(200, {
            "status": "connected", "source": batch.source, "instrument": batch.instrument,
            "timeframe": batch.timeframe, "collected_at_utc": batch.collected_at_utc.isoformat(),
            "candles": [{
                "timestamp_utc": candle.timestamp_utc.isoformat(),
                "open": candle.open, "high": candle.high, "low": candle.low,
                "close": candle.close, "is_closed": candle.is_closed,
            } for candle in batch.candles],
        })

    def log_message(self, format: str, *args: object) -> None:
        return


def create_server(settings: Settings | None = None) -> ThreadingHTTPServer:
    active_settings = settings or Settings.from_env()
    active_settings.validate()
    server = ThreadingHTTPServer((active_settings.host, active_settings.port), DashboardHandler)
    server.settings = active_settings
    return server


def main() -> None:
    server = create_server()
    host, port = server.server_address[:2]
    print(f"Gomez Alpha Bot 2.0 dashboard: http://{host}:{port}")
    print("RESEARCH ONLY — private market data endpoint; execution disabled.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nStopping dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
