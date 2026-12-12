from abc import ABC, abstractmethod
from datetime import datetime

import pandas as pd


class DataSource(ABC):
    """Abstract base for data sources."""

    @abstractmethod
    def fetch(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d",
    ) -> pd.DataFrame:
        """Fetch OHLCV data.

        Must return a DataFrame with columns: open, high, low, close, volume
        and a DatetimeIndex.
        """
        ...

    @abstractmethod
    def supports(self, symbol: str) -> bool:
        """Check if this source supports the given symbol."""
        ...
