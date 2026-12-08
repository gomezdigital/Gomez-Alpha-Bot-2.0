"""Small standard-library HTTP server for the mobile-friendly v2 dashboard."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

from .config import Settings
from .models import build_overview
from .market_analysis import analyze_market
from .multi_timeframe import analyze_multi_timeframe
from .data_freshness import assess_freshness, MAX_AGE_MINUTES
from .private_console import intelligence_console_html
from .history import HistoryError, fetch_history, fetch_history_window
from .supabase_ingest import StorageError, persist_batch
from .twelve_data import ProviderError, fetch_candles
from .market_context import analyze_market_context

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
        if path == "/collect":
            self._collection_console()
            return
        if path == "/intelligence":
            page = intelligence_console_html()
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
            return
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
        if path == "/api/v1/private/history":
            self._private_history(request.query)
            return
        if path == "/api/v1/private/analysis":
            self._private_analysis(request.query)
            return
        if path == "/api/v1/private/multi-timeframe/readiness":
            self._private_multi_timeframe_readiness(request.query)
            return
        if path == "/api/v1/private/multi-timeframe":
            self._private_multi_timeframe(request.query)
            return
        if path == "/api/v1/private/market-context":
            self._private_market_context(request.query)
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


    def _collection_console(self) -> None:
        page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Gomez Alpha | Private Data Collection</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0b1118;color:#f3f0e8;font:16px system-ui,sans-serif;min-height:100vh;display:grid;place-items:center;padding:20px}
main{width:min(100%,520px);background:#121d28;border:1px solid #344352;border-radius:18px;padding:24px;box-shadow:0 20px 70px #0008}h1{font-size:25px;margin:5px 0 8px}.eyebrow{color:#d8ad55;font-size:12px;letter-spacing:2px;font-weight:700}.muted{color:#aab7c4;line-height:1.5}label{display:block;margin:18px 0 7px;font-weight:600}input,select,button{width:100%;padding:13px;border-radius:10px;border:1px solid #46596b;background:#0b1118;color:#fff;font:inherit}button{margin-top:18px;background:#d8ad55;color:#16120a;border:0;font-weight:800;cursor:pointer}button:disabled{opacity:.55}#result{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1118;border-radius:10px;padding:12px;margin-top:16px;min-height:48px}.warning{font-size:13px;color:#e5c982}
</style></head><body><main><div class="eyebrow">GOMEZ ALPHA BOT 2.0</div><h1>Private data collection</h1>
<p class="muted">Fetch closed EUR/USD candles from Twelve Data and store them in the private Supabase database.</p>
<label for="token">Private admin token</label><input id="token" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Enter your Render GOMEZ_ADMIN_TOKEN">
<label for="tf">Timeframe</label><select id="tf"><option>M15</option><option>H1</option><option>H4</option></select>
<label for="limit">Maximum candles</label><select id="limit"><option>25</option><option>50</option><option selected>100</option></select>
<button id="run">Collect latest candles</button><div id="result" role="status" aria-live="polite">Ready. No data has been collected yet.</div>
<label for="backfillTf">Historical backfill timeframe</label><select id="backfillTf"><option>M15</option><option>H1</option><option>H4</option></select><label for="backfillLimit">Maximum closed candles to backfill</label><select id="backfillLimit"><option value="800" selected>800 (M15)</option><option value="200">200 (H1)</option><option value="50">50 (H4)</option></select><button id="backfill" type="button">Backfill historical candles</button><div id="backfillResult" role="status" aria-live="polite">Backfill missing history in bounded batches. Existing candles are not overwritten.</div><label for="h4window">H4 history window</label><select id="h4window"><option selected>50</option><option>100</option><option>150</option><option>200</option><option>250</option></select>
<button id="readiness" type="button">Check H4/H1/M15 data readiness</button><div id="readinessResult" role="status" aria-live="polite">Check whether enough synchronized history is stored before analysis.</div>
<label>Integrated market context</label><button id="analyzeContext" type="button">Analyze H4/H1/M15 market context</button><div id="contextResult" role="status" aria-live="polite">Analysis runs only when all required closed-candle history is available.</div>
<p class="warning">Security: use this only over HTTPS. The token is held temporarily in this page's memory, sent in an Authorization header, and cleared after the request. It is not saved in local storage.</p>
</main><script>
const token=document.getElementById("token"),backfillButton=document.getElementById("backfill"),backfillResult=document.getElementById("backfillResult"),button=document.getElementById("run"),result=document.getElementById("result"),readinessButton=document.getElementById("readiness"),readinessResult=document.getElementById("readinessResult"),contextButton=document.getElementById("analyzeContext"),contextResult=document.getElementById("contextResult");
button.addEventListener("click",async()=>{const secret=token.value.trim();if(!secret){result.textContent="Enter your private token first.";return}
button.disabled=true;result.textContent="Requesting live candles and saving to Supabase…";
try{const response=await fetch("/api/v1/private/collect?timeframe="+encodeURIComponent(document.getElementById("tf").value)+"&limit="+encodeURIComponent(document.getElementById("limit").value),{method:"POST",headers:{"Authorization":"Bearer "+secret,"Accept":"application/json"}});
let data={};try{data=await response.json()}catch{};result.textContent=response.ok?JSON.stringify(data,null,2):"Request failed ("+response.status+"): "+(data.error||"unknown_error");
}catch(e){result.textContent="Network error. Check connection and try again."}
finally{token.value="";button.disabled=false}
});

backfillButton.addEventListener("click",async()=>{const secret=token.value.trim();if(!secret){backfillResult.textContent="Enter your private token first.";return}const tf=document.getElementById("backfillTf").value;const limit=tf==="M15"?"800":tf==="H1"?"200":"50";if(!confirm("Fetch up to "+limit+" closed "+tf+" candles from Twelve Data and store them? This uses API credits."))return;backfillButton.disabled=true;button.disabled=true;readinessButton.disabled=true;contextButton.disabled=true;backfillResult.textContent="Fetching historical "+tf+" candles and storing in safe batches…";try{const response=await fetch("/api/v1/private/backfill?timeframe="+encodeURIComponent(tf)+"&limit="+limit,{method:"POST",headers:{"Authorization":"Bearer "+secret,"Accept":"application/json"}});let data={};try{data=await response.json()}catch{}backfillResult.textContent=JSON.stringify(data,null,2)}catch(e){backfillResult.textContent="Network error. Check connection and retry; completed inserts are safe to retry."}finally{token.value="";backfillButton.disabled=false;button.disabled=false;readinessButton.disabled=false;contextButton.disabled=false}});document.getElementById("backfillTf").addEventListener("change",()=>{const tf=document.getElementById("backfillTf").value;document.getElementById("backfillLimit").value=tf==="M15"?"800":tf==="H1"?"200":"50"});
readinessButton.addEventListener("click",async()=>{const secret=token.value.trim();if(!secret){readinessResult.textContent="Enter your private token first.";return}
readinessButton.disabled=true;button.disabled=true;readinessResult.textContent="Checking stored H4, H1 and M15 history…";
try{const size=document.getElementById("h4window").value;const response=await fetch("/api/v1/private/multi-timeframe/readiness?limit="+encodeURIComponent(size),{method:"GET",headers:{"Authorization":"Bearer "+secret,"Accept":"application/json"}});
let data={};try{data=await response.json()}catch{};readinessResult.textContent=response.ok?JSON.stringify(data,null,2):"Readiness check failed ("+response.status+"): "+(data.error||"unknown_error");
}catch(e){readinessResult.textContent="Network error. Check connection and try again."}
finally{token.value="";readinessButton.disabled=false;button.disabled=false}
});

contextButton.addEventListener("click",async()=>{const secret=token.value.trim();if(!secret){contextResult.textContent="Enter your private token first.";return}
contextButton.disabled=true;button.disabled=true;readinessButton.disabled=true;contextResult.textContent="Loading stored H4/H1/M15 candles and running the market intelligence engines…";
try{const size=document.getElementById("h4window").value;const response=await fetch("/api/v1/private/market-context?limit="+encodeURIComponent(size),{method:"GET",headers:{"Authorization":"Bearer "+secret,"Accept":"application/json"}});
let data={};try{data=await response.json()}catch{};contextResult.textContent=JSON.stringify(data,null,2);
}catch(e){contextResult.textContent="Network error. Check connection and try again."}
finally{token.value="";contextButton.disabled=false;button.disabled=false;readinessButton.disabled=false}
});
</script></body></html>"""
        self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self) -> None:
        request = urlsplit(self.path)
        if request.path == "/api/v1/private/backfill":
            if not self._authorized():
                return
            self._private_backfill(request.query)
            return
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


    def _history_params(self, raw_query: str):
        query = parse_qs(raw_query, keep_blank_values=True)
        timeframe = query.get("timeframe", ["M15"])[0].upper()
        raw_limit = query.get("limit", ["100"])[0]
        before = query.get("before", [None])[0]
        if timeframe not in {"M15", "H1", "H4"}:
            self._send_json(400, {"error": "unsupported_timeframe"})
            return None
        try:
            limit = int(raw_limit)
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return None
        if not 1 <= limit <= 500:
            self._send_json(400, {"error": "limit_out_of_range", "maximum": 500})
            return None
        return timeframe, limit, before


    def _private_backfill(self, raw_query: str) -> None:
        """Fetch a bounded closed-candle history window and persist in batches of at most 100."""
        query = parse_qs(raw_query, keep_blank_values=True)
        timeframe = query.get("timeframe", ["M15"])[0].upper()
        raw_limit = query.get("limit", ["800"])[0]
        if timeframe not in {"M15", "H1", "H4"}:
            self._send_json(400, {"error": "unsupported_timeframe"})
            return
        try:
            limit = int(raw_limit)
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return
        caps = {"M15": 800, "H1": 200, "H4": 50}
        if not 1 <= limit <= caps[timeframe]:
            self._send_json(400, {"error": "limit_out_of_range", "maximum": caps[timeframe]})
            return
        try:
            batch = fetch_candles(timeframe, outputsize=limit)
        except ProviderError:
            self._send_json(503, {"error": "market_data_unavailable"})
            return
        inserted = duplicate = 0
        try:
            for start in range(0, len(batch.candles), 100):
                chunk = batch.candles[start:start + 100]
                chunk_batch = type(batch)(instrument=batch.instrument, timeframe=batch.timeframe,
                    source=batch.source, collected_at_utc=batch.collected_at_utc, candles=tuple(chunk))
                result = persist_batch(chunk_batch)
                inserted += int(result.get("inserted_count", 0))
                duplicate += int(result.get("duplicate_count", 0))
        except (StorageError, TypeError, ValueError):
            self._send_json(503, {"error": "backfill_storage_incomplete",
                "inserted_count_before_error": inserted, "duplicate_count_before_error": duplicate,
                "received_count": len(batch.candles), "retry_safe": True})
            return
        self._send_json(200, {"status": "backfill_completed", "instrument": batch.instrument,
            "timeframe": timeframe, "provider": batch.source, "requested_count": limit,
            "received_closed_count": len(batch.candles), "inserted_count": inserted,
            "duplicate_count": duplicate, "oldest_candle_utc": batch.candles[0].timestamp_utc.isoformat(),
            "latest_candle_utc": batch.candles[-1].timestamp_utc.isoformat(),
            "storage_batches": (len(batch.candles) + 99) // 100, "execution_enabled": False,
            "note": "Existing timestamps are preserved; duplicate candles are not overwritten."})

    def _private_history(self, raw_query: str) -> None:
        if not self._authorized():
            return
        params = self._history_params(raw_query)
        if params is None:
            return
        timeframe, limit, before = params
        try:
            batch = fetch_history(timeframe, limit, before)
        except HistoryError:
            self._send_json(503, {"error": "historical_data_unavailable"})
            return
        self._send_json(200, {
            "status": "ok", "instrument": batch.instrument, "timeframe": batch.timeframe,
            "count": len(batch.candles),
            "oldest_timestamp_utc": batch.candles[0].timestamp_utc.isoformat(),
            "newest_timestamp_utc": batch.candles[-1].timestamp_utc.isoformat(),
            "candles": [{
                "timestamp_utc": c.timestamp_utc.isoformat(), "open": c.open,
                "high": c.high, "low": c.low, "close": c.close,
                "is_closed": c.is_closed,
            } for c in batch.candles],
        })

    def _private_analysis(self, raw_query: str) -> None:
        if not self._authorized():
            return
        params = self._history_params(raw_query)
        if params is None:
            return
        timeframe, limit, before = params
        try:
            batch = fetch_history(timeframe, limit, before)
            analysis = analyze_market(batch.candles)
        except HistoryError:
            self._send_json(503, {"error": "historical_data_unavailable"})
            return
        except ValueError:
            self._send_json(422, {"error": "insufficient_or_invalid_history"})
            return
        self._send_json(200, {
            "status": "analysis_ready", "data_source": "Supabase historical candles",
            "analysis": analysis.to_dict(),
        })


    def _private_multi_timeframe_readiness(self, raw_query: str) -> None:
        if not self._authorized():
            return
        query = parse_qs(raw_query, keep_blank_values=True)
        provider = query.get("provider", ["twelve_data"])[0].lower()
        if provider not in {"twelve_data", "dukascopy"}:
            self._send_json(400, {"error": "unsupported_provider"})
            return
        try:
            h4_count = int(query.get("limit", ["50"])[0])
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return
        if not 50 <= h4_count <= 250:
            self._send_json(400, {"error": "limit_out_of_range", "minimum": 50, "maximum": 250})
            return

        required = {"H4": h4_count, "H1": h4_count * 4, "M15": h4_count * 16}
        now = datetime.now(timezone.utc)
        timeframe_results = []
        sources = set()
        all_sufficient = True
        all_fresh = True
        for timeframe in ("H4", "H1", "M15"):
            try:
                batch = fetch_history_window(
                    timeframe, required[timeframe], require_complete=False, provider=provider
                )
                count = len(batch.candles)
                sources.add(batch.source)
                oldest = batch.candles[0].timestamp_utc.astimezone(timezone.utc)
                latest = batch.candles[-1].timestamp_utc.astimezone(timezone.utc)
                age_minutes = max(0.0, (now - latest).total_seconds() / 60)
                fresh = age_minutes <= MAX_AGE_MINUTES[timeframe]
                sufficient = count >= required[timeframe]
                all_sufficient = all_sufficient and sufficient
                all_fresh = all_fresh and fresh
                timeframe_results.append({
                    "timeframe": timeframe,
                    "stored_candles": count,
                    "required_candles": required[timeframe],
                    "history_status": "SUFFICIENT" if sufficient else "INSUFFICIENT",
                    "oldest_candle_utc": oldest.isoformat(),
                    "latest_candle_utc": latest.isoformat(),
                    "coverage_hours": round((latest - oldest).total_seconds() / 3600, 2),
                    "age_minutes": round(age_minutes, 1),
                    "freshness_status": "FRESH" if fresh else "STALE",
                    "provider": batch.source,
                })
            except HistoryError:
                all_sufficient = False
                all_fresh = False
                timeframe_results.append({
                    "timeframe": timeframe,
                    "stored_candles": 0,
                    "required_candles": required[timeframe],
                    "history_status": "UNAVAILABLE",
                    "freshness_status": "UNKNOWN",
                    "provider": None,
                })

        source_consistent = len(sources) <= 1
        if not source_consistent:
            status = "MIXED_PROVIDER"
        elif all_sufficient:
            status = "READY_FOR_HISTORICAL_ANALYSIS"
        else:
            status = "COLLECT_MORE_HISTORY"
        self._send_json(200, {
            "status": status,
            "provider_requested": provider,
            "analysis_available": status == "READY_FOR_HISTORICAL_ANALYSIS",
            "source_consistent": source_consistent,
            "freshness_status": "FRESH" if all_fresh else "STALE_OR_UNKNOWN",
            "expected_span_hours": h4_count * 4,
            "requirements": required,
            "timeframes": timeframe_results,
            "execution_enabled": False,
            "next_step": (
                "Run the synchronized multi-timeframe analysis endpoint."
                if status == "READY_FOR_HISTORICAL_ANALYSIS"
                else "Collect more closed candles for the deficient timeframe(s), then check readiness again."
                if status == "COLLECT_MORE_HISTORY"
                else "Use one consistent market-data provider across H4, H1 and M15 before analysis."
            ),
        })

    def _private_multi_timeframe(self, raw_query: str) -> None:
        if not self._authorized():
            return
        query = parse_qs(raw_query, keep_blank_values=True)
        raw_limit = query.get("limit", ["50"])[0]
        provider = query.get("provider", ["twelve_data"])[0].lower()
        if provider not in {"twelve_data", "dukascopy"}:
            self._send_json(400, {"error": "unsupported_provider"})
            return
        try:
            limit = int(raw_limit)
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return
        if not 50 <= limit <= 250:
            self._send_json(400, {"error": "limit_out_of_range", "minimum": 50, "maximum": 250,
                                  "meaning": "H4 candles; H1 and M15 windows are scaled to the same historical span"})
            return
        # Equal historical coverage: 1 H4 bar = 4 H1 bars = 16 M15 bars.
        # Pagination keeps each database request at or below the 500-row cap.
        try:
            batches = {
                "H4": fetch_history_window("H4", limit, provider=provider),
                "H1": fetch_history_window("H1", limit * 4, provider=provider),
                "M15": fetch_history_window("M15", limit * 16, provider=provider),
            }
            result = analyze_multi_timeframe(batches)
        except HistoryError:
            self._send_json(503, {"error": "historical_data_unavailable"})
            return
        except ValueError:
            self._send_json(422, {"error": "insufficient_or_invalid_multi_timeframe_history"})
            return
        self._send_json(200, {
            "status": "analysis_ready",
            "data_source": "Supabase provider-isolated historical candles",
            "provider": provider,
            "method": "EMA20/EMA50 alignment plus confirmed swing structure",
            "window_policy": {"H4": limit, "H1": limit * 4, "M15": limit * 16},
            "research_only": True,
            "execution_enabled": False,
            "freshness": assess_freshness(result.timeframe_contexts),
            "analysis": result.to_dict(),
        })

    def _private_market_context(self, raw_query: str) -> None:
        """Return integrated descriptive context only when all requested history is present."""
        if not self._authorized():
            return
        query = parse_qs(raw_query, keep_blank_values=True)
        provider = query.get("provider", ["twelve_data"])[0].lower()
        if provider not in {"twelve_data", "dukascopy"}:
            self._send_json(400, {"error": "unsupported_provider"})
            return
        try:
            h4_count = int(query.get("limit", ["50"])[0])
        except ValueError:
            self._send_json(400, {"error": "limit_must_be_integer"})
            return
        if not 50 <= h4_count <= 250:
            self._send_json(400, {"error": "limit_out_of_range", "minimum": 50, "maximum": 250})
            return
        required = {"H4": h4_count, "H1": h4_count * 4, "M15": h4_count * 16}
        try:
            batches = {
                timeframe: fetch_history_window(timeframe, count, require_complete=False, provider=provider)
                for timeframe, count in required.items()
            }
        except HistoryError:
            self._send_json(503, {"error": "historical_data_unavailable"})
            return
        actual = {timeframe: len(batch.candles) for timeframe, batch in batches.items()}
        if any(actual[timeframe] < required[timeframe] for timeframe in required):
            self._send_json(409, {
                "status": "COLLECT_MORE_HISTORY",
                "analysis_available": False,
                "required_candles": required,
                "stored_candles": actual,
                "execution_enabled": False,
                "next_step": "Collect the missing closed candles, then retry market context analysis.",
            })
            return
        try:
            result = analyze_market_context(batches)
        except ValueError:
            self._send_json(422, {"error": "invalid_or_unsynchronized_market_history"})
            return
        self._send_json(200, {
            "status": "analysis_ready",
            "data_source": "Supabase provider-isolated historical candles",
            "provider": provider,
            "window_policy": required,
            "research_only": True,
            "execution_enabled": False,
            "freshness": assess_freshness(result.timeframe_contexts),
            "analysis": result.to_dict(),
        })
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
