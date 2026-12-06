"""Provider-neutral market-data contracts and strict candle validation.

This module deliberately does not fetch data or create trading signals.
Provider adapters must normalize their responses into these contracts.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from typing import Iterable


SUPPORTED_TIMEFRAMES = {"M15", "H1", "H4"}


class MarketDataError(ValueError):
    """Raised when a provider payload fails integrity checks."""


@dataclass(frozen=True)
class Candle:
    instrument: str
    timeframe: str
    timestamp_utc: datetime
    open: float
    high: float
    low: float
    close: float
    is_closed: bool
    source: str

    def validate(self) -> None:
        if self.instrument != "EURUSD":
            raise MarketDataError("only EURUSD is enabled in the initial profile")
        if self.timeframe not in SUPPORTED_TIMEFRAMES:
            raise MarketDataError("unsupported timeframe")
        if self.timestamp_utc.tzinfo is None:
            raise MarketDataError("candle timestamp must be timezone-aware")
        if self.timestamp_utc.utcoffset() is None:
            raise MarketDataError("candle timestamp must include a UTC offset")
        if self.timestamp_utc.astimezone(timezone.utc) > datetime.now(timezone.utc):
            raise MarketDataError("candle timestamp cannot be in the future")
        if not self.source.strip():
            raise MarketDataError("data source must be identified")
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(value) and value > 0 for value in prices):
            raise MarketDataError("OHLC prices must be finite positive numbers")
        if self.high < max(self.open, self.close, self.low):
            raise MarketDataError("high must be at least as large as open, close and low")
        if self.low > min(self.open, self.close, self.high):
            raise MarketDataError("low must be at most as small as open, close and high")
        if not self.is_closed:
            raise MarketDataError("forming candles are not accepted for analysis")


@dataclass(frozen=True)
class CandleBatch:
    instrument: str
    timeframe: str
    source: str
    collected_at_utc: datetime
    candles: tuple[Candle, ...]

    def validate(self, minimum_count: int = 1) -> None:
        if self.instrument != "EURUSD":
            raise MarketDataError("batch instrument does not match initial profile")
        if self.timeframe not in SUPPORTED_TIMEFRAMES:
            raise MarketDataError("unsupported batch timeframe")
        if self.collected_at_utc.tzinfo is None:
            raise MarketDataError("collection timestamp must be timezone-aware")
        if not self.source.strip():
            raise MarketDataError("batch source must be identified")
        if len(self.candles) < minimum_count:
            raise MarketDataError(f"at least {minimum_count} closed candles are required")

        previous = None
        for candle in self.candles:
            candle.validate()
            if candle.instrument != self.instrument or candle.timeframe != self.timeframe:
                raise MarketDataError("candle metadata does not match its batch")
            if candle.source != self.source:
                raise MarketDataError("candle source does not match its batch")
            current = candle.timestamp_utc.astimezone(timezone.utc)
            if previous is not None and current <= previous:
                raise MarketDataError("candles must be strictly ordered oldest to newest")
            previous = current


def validate_batch(candles: Iterable[Candle], *, source: str,
                   timeframe: str, collected_at_utc: datetime,
                   minimum_count: int = 1) -> CandleBatch:
    """Build and validate an immutable EURUSD candle batch."""
    batch = CandleBatch(
        instrument="EURUSD",
        timeframe=timeframe,
        source=source,
        collected_at_utc=collected_at_utc,
        candles=tuple(candles),
    )
    batch.validate(minimum_count=minimum_count)
    return batch
