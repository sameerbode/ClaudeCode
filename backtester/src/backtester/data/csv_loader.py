from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from backtester.data.base import DataSource
from backtester.data.normalize import normalize

# Common aliases for each standard column (all lowercase for matching).
_COLUMN_ALIASES: dict[str, list[str]] = {
    "open": ["open", "o", "open_price"],
    "high": ["high", "h", "high_price"],
    "low": ["low", "l", "low_price"],
    "close": ["close", "c", "close_price", "adj close", "adj_close"],
    "volume": ["volume", "vol", "v"],
}

_DATE_ALIASES: list[str] = [
    "date",
    "datetime",
    "timestamp",
    "time",
    "dt",
    "trade_date",
]


def _find_column(columns: list[str], aliases: list[str]) -> str | None:
    """Return the first column name matching any alias (case-insensitive)."""
    lower_map = {c.lower().strip(): c for c in columns}
    for alias in aliases:
        if alias in lower_map:
            return lower_map[alias]
    return None


class CsvDataSource(DataSource):
    """Load OHLCV data from CSV files stored in a directory.

    The constructor takes a directory path.  For a given *symbol*, it expects
    a file named ``{symbol}.csv`` inside that directory.
    """

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        if not self.directory.is_dir():
            raise NotADirectoryError(
                f"CSV directory does not exist: {self.directory}"
            )

    # ------------------------------------------------------------------
    # DataSource interface
    # ------------------------------------------------------------------

    def fetch(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d",
    ) -> pd.DataFrame:
        """Read the CSV for *symbol*, filter to the date range, and normalise.

        Parameters
        ----------
        symbol:
            Used to locate ``{symbol}.csv`` in the configured directory.
        start, end:
            Date range filter (inclusive on both sides).
        timeframe:
            Ignored for CSV sources (data is whatever the file contains).

        Returns
        -------
        pd.DataFrame
            Normalised DataFrame with lowercase OHLCV columns and
            DatetimeIndex.
        """
        path = self._csv_path(symbol)
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {path}")

        df = pd.read_csv(path)

        # --- Detect and set the date index ---
        date_col = _find_column(list(df.columns), _DATE_ALIASES)
        if date_col is not None:
            df[date_col] = pd.to_datetime(df[date_col], utc=False)
            df.set_index(date_col, inplace=True)
        else:
            # Fall back: try parsing the existing index as dates.
            df.index = pd.to_datetime(df.index)

        df.index.name = None  # normalise index name

        # --- Map columns to standard names ---
        rename_map: dict[str, str] = {}
        for target, aliases in _COLUMN_ALIASES.items():
            source = _find_column(list(df.columns), aliases)
            if source is not None and source != target:
                rename_map[source] = target
        if rename_map:
            df.rename(columns=rename_map, inplace=True)

        # --- Filter to requested date range ---
        df = df.loc[
            (df.index >= pd.Timestamp(start))
            & (df.index <= pd.Timestamp(end))
        ]

        return normalize(df)

    def supports(self, symbol: str) -> bool:
        """Return True if a CSV file exists for *symbol*."""
        return self._csv_path(symbol).exists()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _csv_path(self, symbol: str) -> Path:
        return self.directory / f"{symbol}.csv"
