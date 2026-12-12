from __future__ import annotations

import os
import re
from datetime import datetime, timezone

import pandas as pd

from backtester.core.models import TimeFrame
from backtester.data.base import DataSource
from backtester.data.normalize import normalize

# Map our TimeFrame values to Alpaca TimeFrame objects.
# Built lazily to avoid import errors if alpaca-py isn't installed.
_TIMEFRAME_MAP: dict[str, tuple[int, str]] = {
    TimeFrame.M1: (1, "Minute"),
    TimeFrame.M5: (5, "Minute"),
    TimeFrame.M15: (15, "Minute"),
    TimeFrame.M30: (30, "Minute"),
    TimeFrame.H1: (1, "Hour"),
    TimeFrame.H4: (4, "Hour"),
    TimeFrame.D1: (1, "Day"),
    TimeFrame.W1: (1, "Week"),
    TimeFrame.MO: (1, "Month"),
}

# Futures symbols use yfinance (=F suffix), not Alpaca
_FUTURES_RE = re.compile(r"^[A-Z]{1,4}=F$", re.IGNORECASE)


def _is_futures(symbol: str) -> bool:
    return bool(_FUTURES_RE.match(symbol))


def _is_crypto(symbol: str) -> bool:
    """Alpaca crypto pairs use slash format like BTC/USD."""
    return "/" in symbol


class AlpacaDataSource(DataSource):
    """Data source backed by Alpaca Markets API.

    Uses the free tier (IEX feed) for stocks/ETFs and the crypto feed
    for crypto pairs.  Falls back to ``None`` for futures symbols
    (caller should use YahooDataSource instead).

    Requires environment variables:
        ALPACA_API_KEY
        ALPACA_API_SECRET
    """

    def __init__(self):
        self._api_key = os.environ.get("ALPACA_API_KEY", "")
        self._api_secret = os.environ.get("ALPACA_API_SECRET", "")
        self._stock_client = None
        self._crypto_client = None

    def _get_stock_client(self):
        if self._stock_client is None:
            from alpaca.data.historical import StockHistoricalDataClient
            self._stock_client = StockHistoricalDataClient(
                self._api_key, self._api_secret
            )
        return self._stock_client

    def _get_crypto_client(self):
        if self._crypto_client is None:
            from alpaca.data.historical import CryptoHistoricalDataClient
            # Crypto data doesn't require auth
            self._crypto_client = CryptoHistoricalDataClient()
        return self._crypto_client

    def _make_timeframe(self, timeframe: str):
        from alpaca.data.timeframe import TimeFrame as AlpacaTF, TimeFrameUnit
        amount, unit_name = _TIMEFRAME_MAP.get(timeframe, (1, "Day"))
        unit = getattr(TimeFrameUnit, unit_name)
        return AlpacaTF(amount, unit)

    def fetch(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d",
    ) -> pd.DataFrame:
        if _is_futures(symbol):
            raise ValueError(
                f"Alpaca does not support futures ({symbol}). Use YahooDataSource."
            )

        # Ensure timezone-aware for Alpaca API
        start_utc = start.replace(tzinfo=timezone.utc) if start.tzinfo is None else start
        end_utc = end.replace(tzinfo=timezone.utc) if end.tzinfo is None else end
        tf = self._make_timeframe(timeframe)

        if _is_crypto(symbol):
            df = self._fetch_crypto(symbol, start_utc, end_utc, tf)
        else:
            df = self._fetch_stock(symbol, start_utc, end_utc, tf)

        if df.empty:
            raise ValueError(
                f"No data returned from Alpaca for {symbol} "
                f"({start.date()} to {end.date()}, tf={timeframe})"
            )

        return normalize(df)

    def _fetch_stock(self, symbol: str, start, end, tf) -> pd.DataFrame:
        from alpaca.data.requests import StockBarsRequest

        request = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=tf,
            start=start,
            end=end,
        )
        bars = self._get_stock_client().get_stock_bars(request)
        df = bars.df

        # Alpaca returns MultiIndex (symbol, timestamp) — drop symbol level
        if isinstance(df.index, pd.MultiIndex):
            df = df.droplevel("symbol")

        # Rename columns to match our OHLCV schema
        col_map = {
            "open": "open",
            "high": "high",
            "low": "low",
            "close": "close",
            "volume": "volume",
            "trade_count": "trade_count",
            "vwap": "vwap",
        }
        df = df.rename(columns=col_map)
        return df

    def _fetch_crypto(self, symbol: str, start, end, tf) -> pd.DataFrame:
        from alpaca.data.requests import CryptoBarsRequest

        request = CryptoBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=tf,
            start=start,
            end=end,
        )
        bars = self._get_crypto_client().get_crypto_bars(request)
        df = bars.df

        if isinstance(df.index, pd.MultiIndex):
            df = df.droplevel("symbol")

        return df

    def supports(self, symbol: str) -> bool:
        """Alpaca supports stocks, ETFs, and crypto — not futures."""
        if _is_futures(symbol):
            return False
        return True

    @staticmethod
    def is_configured() -> bool:
        """Check if Alpaca API keys are set."""
        return bool(
            os.environ.get("ALPACA_API_KEY")
            and os.environ.get("ALPACA_API_SECRET")
        )
