from __future__ import annotations

from datetime import datetime

import pandas as pd

from backtester.data.base import DataSource
from backtester.data.yahoo import YahooDataSource


class DataRouter(DataSource):
    """Routes data requests to the best available source.

    Priority:
      - Alpaca for stocks, ETFs, and crypto (if configured)
      - yfinance for futures (=F symbols) and as fallback
    """

    def __init__(self):
        self._yahoo = YahooDataSource()
        self._alpaca = None
        self._alpaca_checked = False

    def _get_alpaca(self):
        """Lazy-load Alpaca source only if keys are configured."""
        if not self._alpaca_checked:
            self._alpaca_checked = True
            try:
                from backtester.data.alpaca_source import AlpacaDataSource
                if AlpacaDataSource.is_configured():
                    self._alpaca = AlpacaDataSource()
            except ImportError:
                pass
        return self._alpaca

    def _is_futures(self, symbol: str) -> bool:
        return symbol.upper().endswith("=F")

    def fetch(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d",
    ) -> pd.DataFrame:
        # Futures always go to yfinance
        if self._is_futures(symbol):
            return self._yahoo.fetch(symbol, start, end, timeframe)

        # Try Alpaca first for everything else
        alpaca = self._get_alpaca()
        if alpaca is not None:
            try:
                return alpaca.fetch(symbol, start, end, timeframe)
            except Exception:
                # Fall back to yfinance on any Alpaca error
                pass

        # Fallback to yfinance
        return self._yahoo.fetch(symbol, start, end, timeframe)

    def supports(self, symbol: str) -> bool:
        return True

    @property
    def source_name(self) -> str:
        """Return which source is active for non-futures symbols."""
        alpaca = self._get_alpaca()
        if alpaca is not None:
            return "Alpaca"
        return "Yahoo Finance"
