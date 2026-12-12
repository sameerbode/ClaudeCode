from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from backtester.core.models import Bar, Signal, SignalType, StrategyDefinition


class Strategy(ABC):
    """Base class for all strategies."""

    def __init__(self, definition: StrategyDefinition | None = None):
        self.definition = definition
        self._indicators_data: dict[str, float] = {}

    @abstractmethod
    def init(self, df: pd.DataFrame) -> list[str]:
        """Initialize strategy. Return list of required indicator names."""
        ...

    @abstractmethod
    def next(self, bar: Bar, history: list[Bar]) -> Signal:
        """Process next bar and return signal."""
        ...

    @property
    def name(self) -> str:
        if self.definition:
            return self.definition.name
        return self.__class__.__name__
