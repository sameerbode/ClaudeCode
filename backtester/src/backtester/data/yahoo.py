from __future__ import annotations

import re
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

from backtester.core.models import TimeFrame
from backtester.data.base import DataSource
from backtester.data.normalize import normalize

# Map TimeFrame enum values to yfinance interval strings.
# yfinance accepts: 1m,2m,5m,15m,30m,60m,90m,1h,1d,5d,1wk,1mo,3mo
_TIMEFRAME_MAP: dict[str, str] = {
    TimeFrame.M1: "1m",
    TimeFrame.M5: "5m",
    TimeFrame.M15: "15m",
    TimeFrame.M30: "30m",
    TimeFrame.H1: "1h",
    TimeFrame.H4: "60m",  # yfinance has no 4h; closest usable interval
    TimeFrame.D1: "1d",
    TimeFrame.W1: "1wk",
    TimeFrame.MO: "1mo",
}

# yfinance intraday data limits (in calendar days from today)
_INTRADAY_INTERVALS = {"1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h"}
_YFINANCE_INTRADAY_MAX_DAYS = 729  # yfinance allows "within the last 730 days"


class YahooDataSource(DataSource):
    """Data source backed by Yahoo Finance via the yfinance library."""

    def fetch(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d",
    ) -> pd.DataFrame:
        """Download OHLCV data from Yahoo Finance.

        Parameters
        ----------
        symbol:
            Ticker symbol (e.g. ``"AAPL"``).
        start, end:
            Date range (inclusive start, exclusive end matches yfinance).
        timeframe:
            One of the ``TimeFrame`` enum *values* (e.g. ``"1d"``).

        Returns
        -------
        pd.DataFrame
            Normalised DataFrame with lowercase columns and DatetimeIndex.
        """
        interval = _TIMEFRAME_MAP.get(timeframe, timeframe)

        # yfinance caps intraday history at ~730 days — clamp start date
        fetch_start = start
        if interval in _INTRADAY_INTERVALS:
            earliest_allowed = datetime.now() - timedelta(days=_YFINANCE_INTRADAY_MAX_DAYS)
            if fetch_start < earliest_allowed:
                fetch_start = earliest_allowed

        df: pd.DataFrame = yf.download(
            symbol,
            start=fetch_start.strftime("%Y-%m-%d"),
            end=end.strftime("%Y-%m-%d"),
            interval=interval,
            progress=False,
            auto_adjust=True,
        )

        if df.empty:
            raise ValueError(
                f"No data returned from Yahoo Finance for {symbol} "
                f"({start.date()} to {end.date()}, interval={interval})"
            )

        # yfinance may return MultiIndex columns for single ticker; flatten.
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # Standardise column names to lowercase.
        df.columns = [c.lower() for c in df.columns]

        return normalize(df)

    def supports(self, symbol: str) -> bool:
        """Return True for strings that look like stock/ETF tickers.

        Basic heuristic: 1-5 uppercase letters, optionally followed by a dot
        and 1-2 letters (e.g. ``BRK.B``).
        """
        return bool(re.match(r"^[A-Z]{1,5}(\.[A-Z]{1,2})?$", symbol.upper()))
