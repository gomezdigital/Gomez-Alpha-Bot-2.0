"""Twelve Data REST adapter. API keys are read only from the server environment."""
from datetime import datetime, timezone
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from .market_data import Candle, CandleBatch, MarketDataError, validate_batch


INTERVALS = {"M15": "15min", "H1": "1h", "H4": "4h"}
BASE_URL = "https://api.twelvedata.com"


class ProviderError(RuntimeError):
    pass


def fetch_candles(timeframe: str, outputsize: int = 100, api_key: str | None = None,
                  timeout: int = 15) -> CandleBatch:
    """Fetch closed EUR/USD bars; does not persist or publish raw provider data."""
    key = api_key or os.environ.get("TWELVE_DATA_API_KEY")
    if not key:
        raise ProviderError("TWELVE_DATA_API_KEY is not configured on the server")
    if timeframe not in INTERVALS:
        raise ProviderError("timeframe must be M15, H1 or H4")
    if not 1 <= outputsize <= 5000:
        raise ProviderError("outputsize must be between 1 and 5000")

    query = urlencode({
        "symbol": "EUR/USD",
        "interval": INTERVALS[timeframe],
        "outputsize": outputsize,
        "timezone": "UTC",
        "format": "JSON",
    })
    request = Request(
        f"{BASE_URL}/time_series?{query}",
        headers={"Authorization": f"apikey {key}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise ProviderError(f"Twelve Data HTTP error: {exc.code}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ProviderError(f"Twelve Data request failed: {type(exc).__name__}") from exc

    if not isinstance(payload, dict) or payload.get("status") == "error" or "values" not in payload:
        message = payload.get("message", "unexpected provider response") if isinstance(payload, dict) else "invalid JSON response"
        raise ProviderError(f"Twelve Data rejected request: {message}")

    meta = payload.get("meta", {})
    if meta.get("symbol") and meta["symbol"].replace("/", "").upper() != "EURUSD":
        raise ProviderError("provider returned a symbol other than EUR/USD")

    parsed = []
    now = datetime.now(timezone.utc)
    for row in reversed(payload["values"]):
        try:
            stamp = datetime.strptime(row["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            parsed.append(Candle(
                instrument="EURUSD",
                timeframe=timeframe,
                timestamp_utc=stamp,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                is_closed=True,
                source="Twelve Data",
            ))
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError("provider returned a malformed candle") from exc

    # Provider returns newest-first. Exclude the current interval conservatively:
    # candle timestamp marks interval start; it must have fully elapsed.
    seconds = {"M15": 900, "H1": 3600, "H4": 14400}[timeframe]
    completed = [c for c in parsed if (now - c.timestamp_utc).total_seconds() >= seconds]
    if not completed:
        raise ProviderError("no fully closed candles returned; retry after the interval closes")

    try:
        return validate_batch(
            completed,
            source="Twelve Data",
            timeframe=timeframe,
            collected_at_utc=now,
            minimum_count=1,
        )
    except MarketDataError as exc:
        raise ProviderError(f"market data integrity check failed: {exc}") from exc
