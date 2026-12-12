from __future__ import annotations

import pandas as pd

from backtester.core.models import Bar, Signal, SignalType
from backtester.strategies.base import Strategy
from backtester.strategies.registry import register


@register("ma_crossover")
class MACrossover(Strategy):
    """Moving Average Crossover strategy.

    Uses two SMAs (fast and slow). Buys when the fast SMA crosses above
    the slow SMA, sells when it crosses below, and holds otherwise.
    """

    def __init__(self, fast_period: int = 20, slow_period: int = 50, **kwargs):
        super().__init__(**kwargs)
        self.fast_period = fast_period
        self.slow_period = slow_period

    def init(self, df: pd.DataFrame) -> list[str]:
        """Requires SMA indicator (two periods)."""
        return ["sma"]

    def next(self, bar: Bar, history: list[Bar]) -> Signal:
        """Generate signal based on SMA crossover."""
        fast_key = f"sma_{self.fast_period}"
        slow_key = f"sma_{self.slow_period}"

        fast_now = bar.indicators.get(fast_key)
        slow_now = bar.indicators.get(slow_key)

        if fast_now is None or slow_now is None:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.HOLD,
                price=bar.close,
            )

        # Need previous bar for crossover detection
        if not history:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.HOLD,
                price=bar.close,
            )

        prev = history[-1]
        fast_prev = prev.indicators.get(fast_key)
        slow_prev = prev.indicators.get(slow_key)

        if fast_prev is None or slow_prev is None:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.HOLD,
                price=bar.close,
            )

        # Bullish crossover: fast crosses above slow
        if fast_prev <= slow_prev and fast_now > slow_now:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.BUY,
                price=bar.close,
                reason=(
                    f"SMA {self.fast_period} crossed above "
                    f"SMA {self.slow_period}"
                ),
            )

        # Bearish crossover: fast crosses below slow
        if fast_prev >= slow_prev and fast_now < slow_now:
            return Signal(
                timestamp=bar.timestamp,
                signal_type=SignalType.SELL,
                price=bar.close,
                reason=(
                    f"SMA {self.fast_period} crossed below "
                    f"SMA {self.slow_period}"
                ),
            )

        return Signal(
            timestamp=bar.timestamp,
            signal_type=SignalType.HOLD,
            price=bar.close,
        )
