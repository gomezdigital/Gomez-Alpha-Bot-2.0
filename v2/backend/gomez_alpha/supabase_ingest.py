"""Authenticated adapter for persisting normalized candles via Supabase Edge Function."""
from datetime import timezone
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .market_data import CandleBatch


class StorageError(RuntimeError):
    """Raised when normalized candle persistence is unavailable."""


def persist_batch(batch: CandleBatch, timeout: int = 20) -> dict:
    batch.validate(minimum_count=1)
    endpoint = os.environ.get("SUPABASE_INGEST_URL", "").strip()
    token = os.environ.get("GOMEZ_ADMIN_TOKEN", "")
    if not endpoint or not token:
        raise StorageError("Supabase ingestion is not configured")
    payload = {
        "instrument": batch.instrument,
        "timeframe": batch.timeframe,
        "source": batch.source,
        "collected_at_utc": batch.collected_at_utc.astimezone(timezone.utc).isoformat(),
        "candles": [{
            "timestamp_utc": candle.timestamp_utc.astimezone(timezone.utc).isoformat(),
            "open": candle.open, "high": candle.high, "low": candle.low,
            "close": candle.close, "is_closed": candle.is_closed,
        } for candle in batch.candles],
    }
    request = Request(
        endpoint,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-gomez-ingest-token": token,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise StorageError(f"Supabase ingestion HTTP {exc.code}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        raise StorageError(f"Supabase ingestion failed: {type(exc).__name__}") from exc
    if not isinstance(result, dict) or result.get("status") != "stored":
        raise StorageError("Supabase returned an invalid ingestion response")
    return result
