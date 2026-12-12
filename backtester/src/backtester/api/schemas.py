from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class ConditionIn(BaseModel):
    """A single entry/exit condition."""
    indicator: str  # e.g. "ema_cross", "rsi", "bx", "w_bx"
    operator: str   # e.g. "crosses_above", "above", "below"
    value: float | str  # threshold or "8,21" for crossovers


class StrategyIn(BaseModel):
    """Strategy definition from the frontend."""
    name: str
    description: str = ""
    entry_conditions: list[ConditionIn]
    exit_conditions: list[ConditionIn]
    entry_logic: str = "AND"  # "AND" or "OR"
    exit_logic: str = "OR"


class BacktestRequest(BaseModel):
    """Full backtest request — strategy + configuration."""
    strategy: StrategyIn
    symbols: list[str]
    timeframe: str = "1d"
    start_date: str  # "YYYY-MM-DD"
    end_date: str    # "YYYY-MM-DD"
    initial_capital: float = 10000.0
    position_size_pct: float = 100.0
    commission_pct: float = 0.1
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None


class TradeOut(BaseModel):
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    quantity: float
    side: str
    pnl: float
    pnl_pct: float
    exit_reason: str
    duration_days: int


class BacktestResponse(BaseModel):
    """Backtest result returned to the frontend."""
    id: str
    strategy_name: str
    score: float
    metrics: dict[str, float]
    trades: list[TradeOut]
    equity_curve: list[float]
    equity_dates: list[str]
    config: dict


class LeaderboardEntry(BaseModel):
    rank: int
    id: str
    strategy: str
    score: float
    total_return: float
    sharpe: float
    win_rate: float
    max_drawdown: float
    total_trades: int
    symbols: str
    timeframe: str
    date: str


class IndicatorInfo(BaseModel):
    key: str
    name: str
    description: str
    operators: list[dict]  # [{"key": "above", "label": "..."}]
    value_prompt: str | None = None
    value_default: str | None = None


class MtfIndicatorInfo(BaseModel):
    key: str
    name: str
    column: str
    ask_period: bool = False
    default_period: int | None = None


class TimeframeInfo(BaseModel):
    value: str
    label: str


class FormOptionsResponse(BaseModel):
    """All the options a frontend needs to build the strategy form."""
    indicators: list[IndicatorInfo]
    mtf_indicators: list[MtfIndicatorInfo]
    timeframes: list[TimeframeInfo]
