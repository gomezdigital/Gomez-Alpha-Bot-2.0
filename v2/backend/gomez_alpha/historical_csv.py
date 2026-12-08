"""Import and quality-check historical EUR/USD M15 candles from CSV.

The first historical source profile is Dukascopy bid OHLC exported by
dukascopy-node. This importer is offline: it never downloads data or executes
orders. Provider/source metadata is retained on every normalized candle.
"""
import csv
from datetime import datetime, timezone
import io
import math
from typing import Any

from .market_data import Candle, CandleBatch, MarketDataError, validate_batch


class HistoricalImportError(ValueError):
    """Raised when a historical CSV cannot be safely normalized."""


def _timestamp(value: str) -> datetime:
    raw = value.strip()
    if not raw:
        raise HistoricalImportError("timestamp is empty")
    try:
        # dukascopy-node CSV timestamps are Unix epoch milliseconds.
        if raw.isdigit():
            return datetime.fromtimestamp(int(raw) / 1000, tz=timezone.utc)
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise HistoricalImportError("ISO timestamps must include a UTC offset")
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError) as exc:
        if isinstance(exc, HistoricalImportError):
            raise
        raise HistoricalImportError("timestamp must be epoch milliseconds or ISO-8601 with UTC offset") from exc


def _field(row: dict[str, str], *names: str) -> str:
    normalized = {str(key).strip().lower(): value for key, value in row.items() if key}
    for name in names:
        value = normalized.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    raise HistoricalImportError(f"CSV is missing required column: {names[0]}")


def import_m15_csv(
    content: str, *, source: str = "Dukascopy historical CSV",
    collected_at_utc: datetime | None = None, minimum_count: int = 1,
) -> CandleBatch:
    """Parse a Dukascopy-style timestamp,open,high,low,close CSV into a batch."""
    if not isinstance(content, str) or not content.strip():
        raise HistoricalImportError("CSV content is empty")
    if not source.strip():
        raise HistoricalImportError("source must be identified")
    try:
        reader = csv.DictReader(io.StringIO(content))
        required = {"open", "high", "low", "close"}
        headers = {str(name).strip().lower() for name in (reader.fieldnames or [])}
        if not required.issubset(headers) or not ({"timestamp", "datetime", "date"} & headers):
            raise HistoricalImportError("CSV must contain timestamp and open,high,low,close columns")
        candles = []
        for line_number, row in enumerate(reader, start=2):
            try:
                stamp = _timestamp(_field(row, "timestamp", "datetime", "date"))
                # M15 bar starts must align to a UTC quarter-hour boundary.
                if stamp.second or stamp.microsecond or stamp.minute % 15:
                    raise HistoricalImportError(f"row {line_number}: timestamp is not aligned to a UTC M15 boundary")
                candles.append(Candle(
                    instrument="EURUSD", timeframe="M15", timestamp_utc=stamp,
                    open=float(_field(row, "open")), high=float(_field(row, "high")),
                    low=float(_field(row, "low")), close=float(_field(row, "close")),
                    is_closed=True, source=source,
                ))
            except (TypeError, ValueError) as exc:
                if isinstance(exc, HistoricalImportError):
                    raise
                raise HistoricalImportError(f"row {line_number}: invalid numeric OHLC value") from exc
    except csv.Error as exc:
        raise HistoricalImportError("CSV parsing failed") from exc

    candles.sort(key=lambda candle: candle.timestamp_utc)
    timestamps = [c.timestamp_utc for c in candles]
    if len(set(timestamps)) != len(timestamps):
        raise HistoricalImportError("duplicate candle timestamps found")
    try:
        return validate_batch(
            candles, source=source, timeframe="M15",
            collected_at_utc=collected_at_utc or datetime.now(timezone.utc),
            minimum_count=minimum_count,
        )
    except MarketDataError as exc:
        raise HistoricalImportError(f"historical data integrity check failed: {exc}") from exc


def assess_historical_quality(batch: CandleBatch) -> dict[str, Any]:
    """Return transparent diagnostics; potential gaps are reported, not filled."""
    batch.validate()
    candles = batch.candles
    gaps = []
    for previous, current in zip(candles, candles[1:]):
        minutes = (current.timestamp_utc - previous.timestamp_utc).total_seconds() / 60
        # Ignore long closures (weekends/holidays) rather than falsely treating
        # every closed-market interval as a missing candle.
        if minutes > 15 and minutes < 24 * 60:
            missing = max(0, int(round(minutes / 15)) - 1)
            if missing:
                gaps.append({
                    "after_utc": previous.timestamp_utc.isoformat(),
                    "before_utc": current.timestamp_utc.isoformat(),
                    "missing_intervals_estimate": missing,
                })
    ranges = [c.high - c.low for c in candles]
    returns = [
        abs(current.close - previous.close) / previous.close
        for previous, current in zip(candles, candles[1:])
    ]
    return {
        "status": "QUALITY_REVIEW_REQUIRED" if gaps else "STRUCTURAL_CHECKS_PASSED",
        "instrument": batch.instrument,
        "timeframe": batch.timeframe,
        "source": batch.source,
        "candle_count": len(candles),
        "first_timestamp_utc": candles[0].timestamp_utc.isoformat(),
        "last_timestamp_utc": candles[-1].timestamp_utc.isoformat(),
        "duplicate_timestamps": 0,
        "ohlc_relationships_valid": True,
        "timestamps_strictly_increasing": True,
        "potential_missing_intervals": gaps,
        "potential_gap_count": len(gaps),
        "largest_high_low_range": round(max(ranges), 6),
        "largest_absolute_close_return_pct": round(max(returns, default=0.0) * 100, 4),
        "limitations": [
            "Gap detection is a diagnostic, not a complete FX trading-calendar model.",
            "Weekends and closures of 24 hours or longer are not counted as missing intervals.",
            "Bid-only candles do not reproduce executable ask prices or historical spread.",
            "A structurally valid dataset is not proof that the source is suitable for live execution.",
        ],
    }
