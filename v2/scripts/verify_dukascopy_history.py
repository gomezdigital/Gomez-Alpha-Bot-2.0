"""Read back a small Dukascopy batch and compare it with its source CSV."""
import argparse
import json
import os
from math import isclose
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from scripts.ingest_dukascopy_history import read_candles


def verify(path, timeframe, endpoint, token, expected_count=10, opener=urlopen):
    if not endpoint.startswith("https://") or not token:
        raise ValueError("SUPABASE_READ_URL and GOMEZ_INGEST_TOKEN are required")
    source = read_candles(path, timeframe)
    if len(source) < expected_count:
        raise ValueError(f"Source contains only {len(source)} usable candles; expected {expected_count}")
    expected = source[:expected_count]
    url = endpoint + "?" + urlencode({
        "provider": "dukascopy", "timeframe": timeframe, "limit": str(expected_count)
    })
    request = Request(url, headers={"x-gomez-history-token": token})
    try:
        with opener(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"History endpoint returned HTTP {exc.code}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("Could not reach history endpoint") from exc

    candles = result.get("candles", [])
    if (result.get("status") != "ok" or result.get("instrument") != "EURUSD" or
            result.get("timeframe") != timeframe or result.get("provider") != "dukascopy" or
            result.get("count") != expected_count or len(candles) != expected_count):
        raise RuntimeError("History endpoint returned an unexpected dataset identity or count")

    for index, (source_candle, stored_candle) in enumerate(zip(expected, candles), start=1):
        if source_candle["timestamp_utc"] != stored_candle.get("timestamp_utc"):
            raise RuntimeError(f"Timestamp mismatch at candle {index}")
        for field in ("open", "high", "low", "close"):
            if not isclose(source_candle[field], float(stored_candle[field]), rel_tol=0, abs_tol=1e-8):
                raise RuntimeError(f"{field} mismatch at candle {index}")
        if stored_candle.get("is_closed") is not True:
            raise RuntimeError(f"Stored candle {index} is not marked closed")

    return {
        "status": "READBACK_VERIFIED",
        "instrument": "EURUSD",
        "provider": "dukascopy",
        "timeframe": timeframe,
        "verified_count": expected_count,
        "first_timestamp_utc": expected[0]["timestamp_utc"],
        "last_timestamp_utc": expected[-1]["timestamp_utc"],
        "ohlc_comparison": "exact within 1e-8",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeframe", choices=("M15", "H1", "H4"), required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--expected-count", type=int, default=10)
    args = parser.parse_args()
    result = verify(
        args.csv, args.timeframe,
        os.environ.get("SUPABASE_READ_URL", ""),
        os.environ.get("GOMEZ_INGEST_TOKEN", ""),
        args.expected_count,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
