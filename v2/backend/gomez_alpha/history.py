"""Authenticated historical candle retrieval from the private Supabase Edge Function."""
from datetime import datetime, timezone
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .market_data import Candle, CandleBatch, MarketDataError


class HistoryError(RuntimeError):
    """Raised when historical market data cannot be retrieved or validated."""


def fetch_history(timeframe: str, limit: int = 100, before: str | None = None, timeout: int = 20) -> CandleBatch:
    if timeframe not in {"M15", "H1", "H4"}:
        raise HistoryError("unsupported timeframe")
    if not 1 <= limit <= 500:
        raise HistoryError("limit out of range")
    endpoint = os.environ.get("SUPABASE_HISTORY_URL", "").strip()
    token = os.environ.get("GOMEZ_ADMIN_TOKEN", "")
    if not endpoint or not token:
        raise HistoryError("historical storage is not configured")
    params = {"timeframe": timeframe, "limit": str(limit)}
    if before:
        params["before"] = before
    request = Request(
        endpoint + "?" + urlencode(params),
        headers={"Accept": "application/json", "x-gomez-history-token": token},
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise HistoryError(f"history HTTP {exc.code}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        raise HistoryError(f"history request failed: {type(exc).__name__}") from exc
    if not isinstance(payload, dict) or payload.get("status") != "ok" or payload.get("instrument") != "EURUSD":
        raise HistoryError("invalid history response")
    try:
        candles = tuple(Candle(
            instrument="EURUSD", timeframe=timeframe,
            timestamp_utc=datetime.fromisoformat(row["timestamp_utc"].replace("Z", "+00:00")),
            open=float(row["open"]), high=float(row["high"]), low=float(row["low"]),
            close=float(row["close"]), is_closed=row["is_closed"] is True,
            source=str(row["provider"]),
        ) for row in payload["candles"])
        batch = CandleBatch(
            instrument="EURUSD", timeframe=timeframe, source="twelve_data",
            collected_at_utc=datetime.now(timezone.utc), candles=candles,
        )
        batch.validate(minimum_count=1)
    except (KeyError, TypeError, ValueError, MarketDataError) as exc:
        raise HistoryError("historical candle validation failed") from exc
    return batch
