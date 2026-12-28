"""Audit whether Dukascopy M15/H1/H4 history is ready for analysis."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

try:
    from .ingest_dukascopy_history import read_candles
except ImportError:  # Direct script execution from v2/scripts.
    from ingest_dukascopy_history import read_candles

REQUIREMENTS = {"H4": 50, "H1": 200, "M15": 800}
MINUTES = {"H4": 240, "H1": 60, "M15": 15}
# Long runs of unchanged closes deserve manual source/data review. These are
# review triggers, not claims that every flat market print is invalid.
REPEATED_CLOSE_REVIEW_LIMITS = {"H4": 8, "H1": 24, "M15": 48}


def repeated_close_diagnostics(rows, timeframe):
    """Measure consecutive equal closes only across adjacent expected bars."""
    step = MINUTES[timeframe] * 60
    max_run = 1 if rows else 0
    run = 1 if rows else 0
    previous = None
    for current in rows:
        stamp = datetime.fromisoformat(current["timestamp_utc"].replace("Z", "+00:00")).timestamp()
        if previous is not None:
            previous_stamp = datetime.fromisoformat(previous["timestamp_utc"].replace("Z", "+00:00")).timestamp()
            if stamp - previous_stamp == step and current["close"] == previous["close"]:
                run += 1
            else:
                run = 1
            max_run = max(max_run, run)
        previous = current
    limit = REPEATED_CLOSE_REVIEW_LIMITS[timeframe]
    return {
        "max_consecutive_unchanged_closes": max_run,
        "review_limit": limit,
        "review_required": max_run >= limit,
    }


def audit_dataset(paths, now=None):
    now = now or datetime.now(timezone.utc)
    candles_by_tf = {}
    source_candles_by_tf = {}
    errors = []
    for timeframe in ("H4", "H1", "M15"):
        path = paths.get(timeframe)
        if not path or not Path(path).is_file():
            errors.append(f"{timeframe}: CSV file missing")
            candles_by_tf[timeframe] = []
            source_candles_by_tf[timeframe] = []
            continue
        try:
            source_candles_by_tf[timeframe] = read_candles(path, timeframe, now=now, include_flat=True)
            candles_by_tf[timeframe] = [
                candle for candle in source_candles_by_tf[timeframe]
                if len({candle[k] for k in ("open", "high", "low", "close")}) > 1
            ]
        except (ValueError, OSError) as exc:
            errors.append(f"{timeframe}: {exc}")
            candles_by_tf[timeframe] = []
            source_candles_by_tf[timeframe] = []

    counts = {tf: len(rows) for tf, rows in candles_by_tf.items()}
    flat_counts = {tf: len(source_candles_by_tf[tf]) - counts[tf] for tf in candles_by_tf}
    sufficient = all(counts[tf] >= REQUIREMENTS[tf] for tf in REQUIREMENTS)
    ranges = {}
    for tf, rows in candles_by_tf.items():
        if rows:
            ranges[tf] = {
                "first_timestamp_utc": rows[0]["timestamp_utc"],
                "last_timestamp_utc": rows[-1]["timestamp_utc"],
            }

    latest_m15 = candles_by_tf["M15"][-1] if candles_by_tf["M15"] else None
    cutoff = None
    if latest_m15:
        stamp = datetime.fromisoformat(latest_m15["timestamp_utc"].replace("Z", "+00:00"))
        cutoff = stamp.timestamp() + MINUTES["M15"] * 60

    synchronized = bool(cutoff)
    if cutoff:
        for tf, rows in candles_by_tf.items():
            if not rows:
                synchronized = False
                continue
            last = datetime.fromisoformat(rows[-1]["timestamp_utc"].replace("Z", "+00:00"))
            candle_end = last.timestamp() + MINUTES[tf] * 60
            if candle_end > cutoff or (cutoff - candle_end) >= MINUTES[tf] * 60:
                synchronized = False

    gap_counts = {}
    for tf, rows in source_candles_by_tf.items():
        gaps = 0
        step = MINUTES[tf] * 60
        for previous, current in zip(rows, rows[1:]):
            a = datetime.fromisoformat(previous["timestamp_utc"].replace("Z", "+00:00")).timestamp()
            b = datetime.fromisoformat(current["timestamp_utc"].replace("Z", "+00:00")).timestamp()
            delta = b - a
            if step < delta < 86400:
                gaps += max(1, round(delta / step) - 1)
        gap_counts[tf] = gaps

    repeated_closes = {
        tf: repeated_close_diagnostics(rows, tf)
        for tf, rows in candles_by_tf.items()
    }
    repeated_close_review = any(item["review_required"] for item in repeated_closes.values())
    ready = sufficient and synchronized and not errors and not repeated_close_review
    limitations = [
        "This is a local dataset audit, not a broker-feed freshness check.",
        "Gap estimates ignore closures of 24 hours or longer and do not model the full FX calendar.",
        "Dukascopy bid candles are not broker-specific executable prices.",
        "Passing this audit does not establish strategy profitability or predictive accuracy.",
        "Zero-range OHLC placeholders are excluded from usable research candles; original downloaded CSVs are retained as artifacts.",
        "Repeated-close review thresholds apply to usable non-flat candles, not zero-range placeholders.",
    ]
    return {
        "status": "READY_FOR_HISTORICAL_ANALYSIS" if ready else "COLLECT_OR_REVIEW_DATA",
        "provider": "dukascopy",
        "instrument": "EUR/USD",
        "price_side": "bid",
        "timeframes": {
            tf: {"candle_count": counts[tf], "excluded_zero_range_placeholder_count": flat_counts[tf],
                 "required_count": REQUIREMENTS[tf],
                 "count_status": "SUFFICIENT" if counts[tf] >= REQUIREMENTS[tf] else "COLLECT_MORE",
                 **ranges.get(tf, {})}
            for tf in ("H4", "H1", "M15")
        },
        "short_intraday_gap_estimates": gap_counts,
        "repeated_close_diagnostics": repeated_closes,
        "repeated_close_review_required": repeated_close_review,
        "synchronized_to_latest_m15_close": synchronized,
        "latest_m15_close_cutoff_epoch": cutoff,
        "errors": errors,
        "limitations": limitations,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--h4", required=True, type=Path)
    parser.add_argument("--h1", required=True, type=Path)
    parser.add_argument("--m15", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("dataset-readiness.json"))
    args = parser.parse_args()
    report = audit_dataset({"H4": args.h4, "H1": args.h1, "M15": args.m15})
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["status"] != "READY_FOR_HISTORICAL_ANALYSIS":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
