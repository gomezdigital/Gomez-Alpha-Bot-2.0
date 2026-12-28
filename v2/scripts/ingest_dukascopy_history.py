"""Validate and upload bounded Dukascopy OHLC CSV batches to Supabase.

No credentials are read from files or printed. The caller supplies the ingestion
token through the GOMEZ_INGEST_TOKEN environment variable.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

INTERVAL_MINUTES = {"M15": 15, "H1": 60, "H4": 240}
MAX_BATCH = 100


def parse_timestamp(value):
    value = str(value).strip()
    if value.isdigit():
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("ISO timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def read_candles(path, timeframe, now=None, include_flat=False):
    if timeframe not in INTERVAL_MINUTES:
        raise ValueError("Unsupported timeframe")
    now = now or datetime.now(timezone.utc)
    candles = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = {str(h).strip().lower() for h in (reader.fieldnames or [])}
        if not {"open", "high", "low", "close"}.issubset(headers) or not ({"timestamp", "datetime", "date"} & headers):
            raise ValueError("CSV must contain timestamp and OHLC columns")
        for number, row in enumerate(reader, start=2):
            normalized = {str(k).strip().lower(): v for k, v in row.items() if k}
            stamp_value = next((normalized.get(k) for k in ("timestamp", "datetime", "date") if normalized.get(k)), None)
            stamp = parse_timestamp(stamp_value)
            interval = INTERVAL_MINUTES[timeframe]
            if stamp.second or stamp.microsecond or stamp.minute % interval:
                raise ValueError(f"row {number}: timestamp is not aligned to {timeframe}")
            if timeframe == "H4" and stamp.hour % 4:
                raise ValueError(f"row {number}: H4 candle is not UTC four-hour aligned")
            if (stamp.timestamp() + interval * 60) > now.timestamp():
                continue
            prices = {k: float(normalized[k]) for k in ("open", "high", "low", "close")}
            if any(not (p > 0 and p < float("inf")) for p in prices.values()):
                raise ValueError(f"row {number}: OHLC values must be finite and positive")
            if prices["high"] < max(prices.values()) or prices["low"] > min(prices.values()):
                raise ValueError(f"row {number}: invalid OHLC relationship")
            if len(set(prices.values())) == 1 and not include_flat:
                continue
            candles.append({
                "timestamp_utc": stamp.isoformat().replace("+00:00", "Z"),
                **prices,
                "is_closed": True,
            })
    candles.sort(key=lambda c: c["timestamp_utc"])
    stamps = [c["timestamp_utc"] for c in candles]
    if len(stamps) != len(set(stamps)):
        raise ValueError("Duplicate candle timestamps found")
    return candles


def upload(path, timeframe, endpoint, token, dry_run=False, opener=urlopen, max_candles=None):
    if max_candles is not None and (not isinstance(max_candles, int) or not 1 <= max_candles <= MAX_BATCH):
        raise ValueError(f"max_candles must be between 1 and {MAX_BATCH}")
    source_candles = read_candles(path, timeframe, include_flat=True)
    candles = [c for c in source_candles if len({c[k] for k in ("open", "high", "low", "close")}) > 1]
    excluded_flat_count = len(source_candles) - len(candles)
    if not candles:
        raise ValueError(f"No non-flat, fully closed {timeframe} candles found")
    if max_candles is not None:
        candles = candles[:max_candles]
    totals = {"received_count": len(candles), "excluded_flat_candle_count": excluded_flat_count, "inserted_count": 0, "duplicate_count": 0, "batches": 0}
    for offset in range(0, len(candles), MAX_BATCH):
        batch = candles[offset:offset + MAX_BATCH]
        body = json.dumps({
            "instrument": "EURUSD", "source": "Dukascopy",
            "timeframe": timeframe, "candles": batch,
        }).encode("utf-8")
        if dry_run:
            totals["batches"] += 1
            continue
        request = Request(endpoint, data=body, method="POST", headers={
            "content-type": "application/json",
            "x-gomez-ingest-token": token,
        })
        try:
            with opener(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise RuntimeError(f"Ingestion endpoint returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError("Could not reach ingestion endpoint") from exc
        if (result.get("status") != "stored" or
                result.get("instrument") != "EURUSD" or
                result.get("timeframe") != timeframe or
                result.get("provider") != "dukascopy" or
                result.get("received_count") != len(batch)):
            raise RuntimeError("Ingestion endpoint returned a mismatched storage confirmation")
        inserted = result.get("inserted_count")
        duplicates = result.get("duplicate_count")
        if (not isinstance(inserted, int) or not isinstance(duplicates, int) or
                inserted < 0 or duplicates < 0 or inserted + duplicates != len(batch)):
            raise RuntimeError("Ingestion endpoint returned inconsistent insert/duplicate counts")
        totals["inserted_count"] += inserted
        totals["duplicate_count"] += duplicates
        totals["batches"] += 1
        time.sleep(0.15)
    return {
        "status": "DRY_RUN_VALIDATED" if dry_run else "UPLOAD_CONFIRMED",
        "timeframe": timeframe, **totals,
        "first_timestamp_utc": candles[0]["timestamp_utc"],
        "last_timestamp_utc": candles[-1]["timestamp_utc"],
        "price_side": "bid",
        "max_candles_cap": max_candles,
        "limitations": ["Zero-range placeholder candles are excluded from research ingestion; raw CSV artifacts are retained.", "Dukascopy bid candles are reference history, not broker execution prices."],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeframe", choices=tuple(INTERVAL_MINUTES), required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-candles", type=int, default=None,
                        help=f"Optional hard cap for this invocation (1-{MAX_BATCH}); intended for smoke tests.")
    args = parser.parse_args()
    endpoint = os.environ.get("SUPABASE_INGEST_URL", "")
    token = os.environ.get("GOMEZ_INGEST_TOKEN", "")
    if not args.dry_run and (not endpoint.startswith("https://") or not token):
        raise SystemExit("SUPABASE_INGEST_URL and GOMEZ_INGEST_TOKEN are required")
    result = upload(args.csv, args.timeframe, endpoint, token, args.dry_run, max_candles=args.max_candles)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
