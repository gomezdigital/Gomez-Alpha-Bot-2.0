"""Cost-aware, close-confirmed EMA crossover backtest for EURUSD research.

Signals use closed candles and fill no earlier than the following candle open.
Results are expressed in pips, not account currency.
"""
from dataclasses import asdict, dataclass
import math
from typing import Sequence

from .market_data import CandleBatch, MarketDataError


@dataclass(frozen=True)
class BacktestConfig:
    fast_period: int = 20
    slow_period: int = 50
    spread_pips: float = 1.2
    slippage_pips_per_side: float = 0.2
    pip_size: float = 0.0001

    def validate(self) -> None:
        if not (2 <= self.fast_period < self.slow_period <= 200):
            raise ValueError("EMA periods must satisfy 2 <= fast < slow <= 200")
        if not math.isfinite(self.spread_pips) or not math.isfinite(self.slippage_pips_per_side):
            raise ValueError("transaction costs must be finite")
        if self.spread_pips < 0 or self.slippage_pips_per_side < 0:
            raise ValueError("transaction costs cannot be negative")
        if not (0 < self.pip_size < 1):
            raise ValueError("pip_size must be between zero and one")


@dataclass(frozen=True)
class BacktestTrade:
    direction: str
    entry_time_utc: str
    exit_time_utc: str
    entry_price: float
    exit_price: float
    bars_held: int
    gross_pips: float
    costs_pips: float
    net_pips: float


@dataclass(frozen=True)
class BacktestResult:
    instrument: str
    timeframe: str
    candle_count: int
    config: dict
    trade_count: int
    wins: int
    losses: int
    win_rate_pct: float
    gross_profit_pips: float
    gross_loss_pips: float
    gross_profit_factor: float | None
    net_profit_pips: float
    net_loss_pips: float
    total_costs_pips: float
    total_net_pips: float
    expectancy_pips: float
    profit_factor: float | None  # net profit factor after transaction costs
    max_drawdown_pips: float
    trades: tuple[BacktestTrade, ...]
    assumptions: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _ema_series(values: Sequence[float], period: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) < period:
        return result
    current = sum(values[:period]) / period
    result[period - 1] = current
    alpha = 2.0 / (period + 1)
    for index in range(period, len(values)):
        current = alpha * values[index] + (1 - alpha) * current
        result[index] = current
    return result


def _max_drawdown(trades: Sequence[BacktestTrade]) -> float:
    equity = peak = drawdown = 0.0
    for trade in trades:
        equity += trade.net_pips
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return round(drawdown, 2)


def run_ema_crossover_backtest(
    batch: CandleBatch, config: BacktestConfig | None = None,
    *, evaluation_start_index: int = 0, evaluation_end_index: int | None = None,
) -> BacktestResult:
    """Run a one-position EMA crossover simulation on closed EURUSD candles.

    A crossover is known only after candle i closes. The order fills at candle
    i+1 open. An open position is closed at the final candle close.
    """
    settings = config or BacktestConfig()
    settings.validate()
    batch.validate(minimum_count=settings.slow_period + 2)
    if batch.timeframe != "M15":
        raise MarketDataError("baseline backtest is restricted to M15")
    candles = batch.candles
    end_index = len(candles) if evaluation_end_index is None else evaluation_end_index
    if not isinstance(evaluation_start_index, int) or not isinstance(end_index, int):
        raise ValueError("evaluation boundaries must be integers")
    if evaluation_start_index < 0 or end_index > len(candles) or end_index - evaluation_start_index < 2:
        raise ValueError("evaluation window must contain at least two in-range candles")
    if evaluation_start_index and evaluation_start_index < settings.slow_period:
        raise ValueError("non-zero evaluation start requires a complete EMA warmup prefix")
    closes = [c.close for c in candles]
    fast = _ema_series(closes, settings.fast_period)
    slow = _ema_series(closes, settings.slow_period)
    round_trip_cost = settings.spread_pips + 2 * settings.slippage_pips_per_side

    trades: list[BacktestTrade] = []
    position = 0
    entry_index = -1
    entry_price = 0.0

    for signal_index in range(max(1, evaluation_start_index), end_index - 1):
        if fast[signal_index] is None or slow[signal_index] is None:
            continue
        if fast[signal_index - 1] is None or slow[signal_index - 1] is None:
            continue
        previous_gap = fast[signal_index - 1] - slow[signal_index - 1]
        current_gap = fast[signal_index] - slow[signal_index]
        desired = 1 if previous_gap <= 0 < current_gap else -1 if previous_gap >= 0 > current_gap else position
        if desired == position:
            continue

        fill_index = signal_index + 1
        fill = candles[fill_index]
        if position:
            gross = position * (fill.open - entry_price) / settings.pip_size
            net = gross - round_trip_cost
            trades.append(BacktestTrade(
                direction="LONG" if position > 0 else "SHORT",
                entry_time_utc=candles[entry_index].timestamp_utc.isoformat(),
                exit_time_utc=fill.timestamp_utc.isoformat(),
                entry_price=entry_price, exit_price=fill.open,
                bars_held=fill_index - entry_index,
                gross_pips=round(gross, 2), costs_pips=round(round_trip_cost, 2),
                net_pips=round(net, 2),
            ))
            position = 0

        if desired:
            position = desired
            entry_index = fill_index
            entry_price = fill.open

    if position:
        last_index = end_index - 1
        last = candles[last_index]
        gross = position * (last.close - entry_price) / settings.pip_size
        net = gross - round_trip_cost
        trades.append(BacktestTrade(
            direction="LONG" if position > 0 else "SHORT",
            entry_time_utc=candles[entry_index].timestamp_utc.isoformat(),
            exit_time_utc=last.timestamp_utc.isoformat(),
            entry_price=entry_price, exit_price=last.close,
            bars_held=max(1, last_index - entry_index),
            gross_pips=round(gross, 2), costs_pips=round(round_trip_cost, 2),
            net_pips=round(net, 2),
        ))

    wins = sum(trade.net_pips > 0 for trade in trades)
    losses = sum(trade.net_pips < 0 for trade in trades)
    gross_profit = sum(max(0.0, trade.gross_pips) for trade in trades)
    gross_loss = sum(-min(0.0, trade.gross_pips) for trade in trades)
    net_profit = sum(max(0.0, trade.net_pips) for trade in trades)
    net_loss = sum(-min(0.0, trade.net_pips) for trade in trades)
    total_costs = sum(trade.costs_pips for trade in trades)
    total_net = sum(trade.net_pips for trade in trades)
    count = len(trades)
    return BacktestResult(
        instrument=batch.instrument, timeframe=batch.timeframe,
        candle_count=end_index - evaluation_start_index, config=asdict(settings),
        trade_count=count, wins=wins, losses=losses,
        win_rate_pct=round(wins / count * 100, 2) if count else 0.0,
        gross_profit_pips=round(gross_profit, 2),
        gross_loss_pips=round(gross_loss, 2),
        gross_profit_factor=round(gross_profit / gross_loss, 3) if gross_loss else (None if gross_profit else 0.0),
        net_profit_pips=round(net_profit, 2),
        net_loss_pips=round(net_loss, 2),
        total_costs_pips=round(total_costs, 2),
        total_net_pips=round(total_net, 2),
        expectancy_pips=round(total_net / count, 2) if count else 0.0,
        profit_factor=round(net_profit / net_loss, 3) if net_loss else (None if net_profit else 0.0),
        max_drawdown_pips=_max_drawdown(trades),
        trades=tuple(trades),
        assumptions=(
            "Signals use closed-candle EMA values only; fills occur at the next candle open.",
            "One position at a time; reverse crossover closes and reverses the position.",
            "Each completed trade pays one full spread and two per-side slippage charges.",
            "No leverage, position sizing, financing, swap, commission, partial fills or market gaps are modelled.",
            "The final open position is closed at the final candle close.",
            "This is a baseline research simulation, not out-of-sample proof or a live-trading signal.",
        ),
    )
