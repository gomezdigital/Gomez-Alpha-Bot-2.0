"""Small standard-library HTTP server for the mobile-friendly v2 dashboard."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from .config import Settings
from .models import build_overview

DASHBOARD_DIR = Path(__file__).resolve().parents[2] / "dashboard"


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "GomezAlphaDashboard/2.0"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def do_GET(self) -> None:
        if self.path == "/api/v1/health":
            self._send_json(200, {
                "status": "ok",
                "service": "dashboard-api",
                "mode": "RESEARCH_ONLY",
                "execution_enabled": False,
            })
            return

        if self.path == "/api/v1/overview":
            settings = self.server.settings
            self._send_json(200, build_overview(settings).to_dict())
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        entry = static_files.get(self.path)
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

    def log_message(self, format: str, *args: object) -> None:
        return


def create_server(settings: Settings | None = None) -> ThreadingHTTPServer:
    active_settings = settings or Settings.from_env()
    active_settings.validate()
    server = ThreadingHTTPServer(
        (active_settings.host, active_settings.port),
        DashboardHandler,
    )
    server.settings = active_settings
    return server


def main() -> None:
    server = create_server()
    host, port = server.server_address[:2]
    print(f"Gomez Alpha Bot 2.0 dashboard: http://{host}:{port}")
    print("RESEARCH ONLY — market feeds disconnected; execution disabled.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
