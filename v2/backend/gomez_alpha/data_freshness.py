"""Freshness assessment for stored closed-candle market data."""
from datetime import datetime, timezone

MAX_AGE_MINUTES = {"H4": 480, "H1": 180, "M15": 45}


def assess_freshness(contexts, now=None):
    """Return per-timeframe age and freshness; never suppress historical analysis."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    current = current.astimezone(timezone.utc)
    results = []
    for context in contexts:
        timestamp = datetime.fromisoformat(context.latest_timestamp_utc.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError("candle timestamp must be timezone-aware")
        age_minutes = max(0.0, (current - timestamp.astimezone(timezone.utc)).total_seconds() / 60)
        threshold = MAX_AGE_MINUTES[context.timeframe]
        results.append({"timeframe": context.timeframe, "latest_candle_utc": timestamp.astimezone(timezone.utc).isoformat(), "age_minutes": round(age_minutes, 1), "max_age_minutes": threshold, "status": "FRESH" if age_minutes <= threshold else "STALE"})
    overall = "FRESH" if results and all(x["status"] == "FRESH" for x in results) else "STALE"
    return {"status": overall, "policy": "H4<=480m; H1<=180m; M15<=45m; age only, not market-session detection", "timeframes": results, "warning": None if overall == "FRESH" else "One or more stored candle sets are older than the display freshness threshold. Please refresh collection before relying on current context."}
