"""Validated, environment-driven configuration for the v2 foundation."""
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    instrument: str = "EURUSD"
    entry_timeframe: str = "M15"
    context_timeframes: tuple[str, ...] = ("H1", "H4")
    host: str = "127.0.0.1"
    port: int = 8765
    research_only: bool = True
    execution_enabled: bool = False

    def validate(self) -> None:
        if not self.instrument or not self.instrument.isalnum():
            raise ValueError("instrument must be a non-empty alphanumeric symbol")
        if self.entry_timeframe != "M15":
            raise ValueError("initial v2 entry timeframe must remain M15")
        if self.context_timeframes != ("H1", "H4"):
            raise ValueError("initial v2 context timeframes must remain H1 and H4")
        if not 0 <= self.port <= 65535:
            raise ValueError("port must be between 0 and 65535 (0 selects an ephemeral local test port)")
        if not self.research_only:
            raise ValueError("research_only must remain enabled during foundation development")
        if self.execution_enabled:
            raise ValueError("execution must remain disabled during foundation development")

    @classmethod
    def from_env(cls) -> "Settings":
        # Render supplies PORT and requires public web services to bind to 0.0.0.0.
        # Local development remains bound to localhost by default.
        raw_port = os.environ.get("PORT", os.environ.get("GOMEZ_DASHBOARD_PORT", "8765"))
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValueError("PORT/GOMEZ_DASHBOARD_PORT must be an integer") from exc

        default_host = "0.0.0.0" if os.environ.get("RENDER") else "127.0.0.1"
        settings = cls(
            instrument=os.environ.get("GOMEZ_INSTRUMENT", "EURUSD"),
            host=os.environ.get("GOMEZ_DASHBOARD_HOST", default_host),
            port=port,
        )
        settings.validate()
        return settings
