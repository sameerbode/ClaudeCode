from __future__ import annotations

import pandas as pd

from backtester.core.models import Bar, Signal, SignalType
from backtester.strategies.base import Strategy
from backtester.strategies.registry import register


@register("rsi_mean_reversion")
class RSIMeanReversion(Strategy):
    """RSI Mean Reversion strategy.

    Buys when RSI drops below the oversold threshold (default 30),
    sells when RSI rises above the overbought threshold (default 70),
    and holds otherwise.
    """

    def __init__(self, oversold: float = 30, overbought: float = 70, **kwargs):
        super().__init__(**kwargs)
        self.oversold = oversold
        self.overbought = overbought

    def init(self, df: pd.DataFrame) -> list[str]:
        """Requires RSI indicator."""
        return ["rsi"]

    def next(self, bar: Bar, history: list[Bar]) -> Signal:
        """Generate signal based on RSI levels."""
        rsi = bar.indicators.get("rsi")

        if rsi is not None and rsi < self.oversold:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.BUY,
                price=bar.close,
                reason=f"RSI oversold ({rsi:.1f} < {self.oversold})",
            )

        if rsi is not None and rsi > self.overbought:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.SELL,
                price=bar.close,
                reason=f"RSI overbought ({rsi:.1f} > {self.overbought})",
            )

        return Signal(
            timestamp=bar.timestamp,
            signal_type=SignalType.HOLD,
            price=bar.close,
        )
