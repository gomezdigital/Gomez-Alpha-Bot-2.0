"""Typed status contracts shared by the dashboard and future engines."""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class EngineState(str, Enum):
    NOT_CONNECTED = "NOT_CONNECTED"
    READY = "READY"
    DEGRADED = "DEGRADED"
    ERROR = "ERROR"


@dataclass(frozen=True)
class EngineStatus:
    name: str
    state: EngineState
    detail: str

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "state": self.state.value, "detail": self.detail}


@dataclass(frozen=True)
class SystemOverview:
    product: str
    version: str
    instrument: str
    entry_timeframe: str
    context_timeframes: tuple[str, ...]
    operating_mode: str
    execution_enabled: bool
    market_price: float | None
    market_data_state: str
    news_state: str
    last_market_update_utc: str | None
    engines: tuple[EngineStatus, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "product": self.product,
            "version": self.version,
            "instrument": self.instrument,
            "entry_timeframe": self.entry_timeframe,
            "context_timeframes": list(self.context_timeframes),
            "operating_mode": self.operating_mode,
            "execution_enabled": self.execution_enabled,
            "market_price": self.market_price,
            "market_data_state": self.market_data_state,
            "news_state": self.news_state,
            "last_market_update_utc": self.last_market_update_utc,
            "engines": [engine.to_dict() for engine in self.engines],
        }


def build_overview(settings: Any) -> SystemOverview:
    """Return honest initial state; integrations remain disconnected."""
    engine_names = (
        "Market Data", "Historical Memory", "Market Regime",
        "Market Structure", "ICT / SMC", "Technical Analysis",
        "Session Intelligence", "Fundamental Analysis", "News Intelligence",
        "Strategy Intelligence", "AI Decision", "Risk Management",
        "Cognitive Learning", "Trader Research",
    )
    engines = tuple(
        EngineStatus(
            name=name,
            state=EngineState.NOT_CONNECTED,
            detail="Not implemented or connected in the foundation milestone.",
        )
        for name in engine_names
    )
    return SystemOverview(
        product="Gomez Alpha Bot",
        version="2.0.0-foundation",
        instrument=settings.instrument,
        entry_timeframe=settings.entry_timeframe,
        context_timeframes=settings.context_timeframes,
        operating_mode="RESEARCH_ONLY",
        execution_enabled=False,
        market_price=None,
        market_data_state="NOT_CONNECTED",
        news_state="NOT_CONNECTED",
        last_market_update_utc=None,
        engines=engines,
    )
