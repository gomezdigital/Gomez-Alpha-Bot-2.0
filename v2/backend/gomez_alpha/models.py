"""Typed overview contracts and evidence-based engine inventory for the dashboard."""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class EngineState(str, Enum):
    IMPLEMENTED = "IMPLEMENTED"
    CONNECTED = "CONNECTED"
    PENDING_DEPLOYMENT = "PENDING_DEPLOYMENT"
    DEGRADED = "DEGRADED"
    NOT_CONNECTED = "NOT_CONNECTED"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"


@dataclass(frozen=True)
class EngineStatus:
    name: str
    state: EngineState
    detail: str
    category: str = "INTELLIGENCE"

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "state": self.state.value,
                "detail": self.detail, "category": self.category}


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
    milestones: tuple[dict[str, str], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "product": self.product, "version": self.version,
            "instrument": self.instrument, "entry_timeframe": self.entry_timeframe,
            "context_timeframes": list(self.context_timeframes),
            "operating_mode": self.operating_mode,
            "execution_enabled": self.execution_enabled,
            "market_price": self.market_price,
            "market_data_state": self.market_data_state,
            "news_state": self.news_state,
            "last_market_update_utc": self.last_market_update_utc,
            "engines": [engine.to_dict() for engine in self.engines],
            "milestones": list(self.milestones),
        }


def build_overview(settings: Any) -> SystemOverview:
    """Expose implemented code separately from connected data and live readiness."""
    engines = (
        EngineStatus("Historical CSV Import & Validation", EngineState.IMPLEMENTED,
                     "UTC parsing, OHLC validation, duplicate rejection and gap diagnostics.", "DATA"),
        EngineStatus("Twelve Data Provider Adapter", EngineState.IMPLEMENTED,
                     "Provider adapter and bounded ingestion path exist; account quota and freshness are external.", "DATA"),
        EngineStatus("Supabase Candle Storage", EngineState.IMPLEMENTED,
                     "Twelve Data candle storage and ingestion path are implemented; stored history must still pass readiness checks.", "DATA"),
        EngineStatus("Dukascopy Isolated History", EngineState.IMPLEMENTED,
                     "Provider-isolated schema and Supabase history functions are deployed. Latest audit found zero Dukascopy candle rows; populated history is not yet verified.", "DATA"),
        EngineStatus("H4 / H1 / M15 History Reader", EngineState.IMPLEMENTED,
                     "Provider-aware paginated history retrieval and closed-candle cutoff checks.", "DATA"),
        EngineStatus("Multi-Timeframe Readiness Audit", EngineState.IMPLEMENTED,
                     "Checks history counts, provider consistency, coverage and freshness separately.", "DATA"),
        EngineStatus("Technical Analysis Engine", EngineState.IMPLEMENTED,
                     "EMA20/EMA50, RSI14, ATR14 and confirmed swing-structure observations on validated candle history.", "ANALYSIS"),
        EngineStatus("Market Structure Engine", EngineState.IMPLEMENTED,
                     "Confirmed swing highs/lows and structural observations; research context only.", "ANALYSIS"),
        EngineStatus("H4 / H1 / M15 Context Engine", EngineState.IMPLEMENTED,
                     "Weighted trend, structure, momentum and volatility context; heuristic scores are not probabilities.", "ANALYSIS"),
        EngineStatus("Market Regime Detection Engine", EngineState.IMPLEMENTED,
                     "Causal, explainable trending/ranging/volatility/transitional classifier is implemented and tested; a dashboard analysis action and live feed are not yet connected.", "ANALYSIS"),
        EngineStatus("Cost-Aware Baseline Backtester", EngineState.IMPLEMENTED,
                     "Fixed EMA crossover baseline with spread and slippage assumptions; prior tests showed weak results.", "RESEARCH"),
        EngineStatus("Chronological Validation", EngineState.IMPLEMENTED,
                     "Chronological train/validation/test split with minimum-trade evidence labels.", "RESEARCH"),
        EngineStatus("Rolling Walk-Forward Engine", EngineState.IMPLEMENTED,
                     "Expanding training windows and contiguous out-of-sample folds.", "RESEARCH"),
        EngineStatus("Integrated Research Pipeline", EngineState.IMPLEMENTED,
                     "Connects data quality, technical analysis, baseline backtest and validation reports.", "RESEARCH"),
        EngineStatus("Dukascopy Collector & Dataset Audit", EngineState.IMPLEMENTED,
                     "Collector, provider-isolated ingestion and dataset-audit code are present; deployed storage currently reports zero Dukascopy candle rows.", "DATA"),
        EngineStatus("Private Market Context API", EngineState.IMPLEMENTED,
                     "Protected endpoint reads stored history; provider-specific availability depends on populated candles and freshness.", "API"),
        EngineStatus("Mobile Collection & Intelligence Consoles", EngineState.IMPLEMENTED,
                     "Private token-based consoles; token is sent in Authorization header and cleared after use.", "DASHBOARD"),
        EngineStatus("News & Economic Calendar", EngineState.NOT_CONNECTED,
                     "No permitted timestamped news/calendar source is connected.", "INTELLIGENCE"),
        EngineStatus("AI Decision & Strategy Engine", EngineState.NOT_IMPLEMENTED,
                     "No validated AI trade-decision model or production strategy is implemented.", "INTELLIGENCE"),
        EngineStatus("Risk Sizing & Execution", EngineState.NOT_CONNECTED,
                     "Risk sizing, broker integration, demo execution and live execution are disabled.", "SAFETY"),
        EngineStatus("Cognitive Learning & Trader Research", EngineState.NOT_IMPLEMENTED,
                     "No autonomous learning loop or evidence-verified trader research engine is implemented.", "INTELLIGENCE"),
    )
    milestones = (
        {"id": "09–15", "name": "Research & validation foundation", "state": "MERGED",
         "detail": "Backtesting, chronological validation, walk-forward research, historical import and integrated reports."},
        {"id": "16–18", "name": "Synchronized history & mobile readiness", "state": "MERGED",
         "detail": "H4/H1/M15 history reader, readiness audit and private mobile console."},
        {"id": "19–24", "name": "Context intelligence & bounded backfill", "state": "MERGED",
         "detail": "Market-context engine/API, dashboard console and bounded Twelve Data backfill."},
        {"id": "25–27", "name": "Dukascopy provider isolation & collector", "state": "MERGED",
         "detail": "Provider-isolated storage, ingestion functions, history reader, collector and dataset-audit code are present. Stored Dukascopy candle count is currently zero."},
        {"id": "28–31", "name": "Dashboard data verification & market-regime foundation", "state": "MERGED",
         "detail": "Private dashboard verification, deployed history-function checks and tested causal market-regime classifier. Dukascopy history population remains outstanding."},
        {"id": "32", "name": "Dashboard and engine synchronization", "state": "IN_PROGRESS",
         "detail": "Synchronizing the live dashboard inventory with verified repository and deployed-service evidence; final deployment verification is pending."},
    )
    return SystemOverview(
        product="Gomez Alpha Bot", version="2.0.0-m32",
        instrument=settings.instrument, entry_timeframe=settings.entry_timeframe,
        context_timeframes=settings.context_timeframes, operating_mode="RESEARCH_ONLY",
        execution_enabled=False, market_price=None,
        market_data_state="STORED_HISTORY_ONLY", news_state="NOT_CONNECTED",
        last_market_update_utc=None, engines=engines, milestones=milestones,
    )
