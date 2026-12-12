from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

_DEFAULT_CACHE_DIR = Path.home() / ".backtester" / "cache"


class ParquetCache:
    """Parquet-based local cache for OHLCV DataFrames.

    Cached files are stored under ``~/.backtester/cache/`` by default, with
    filenames derived from the query parameters so that repeated fetches for
    the same symbol / timeframe / date range are served from disk.
    """

    def __init__(self, cache_dir: str | Path | None = None) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else _DEFAULT_CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame | None:
        """Return cached DataFrame or ``None`` if not found."""
        path = self._path(symbol, timeframe, start, end)
        if not path.exists():
            return None
        try:
            return pd.read_parquet(path)
        except Exception:
            # Corrupted file -- remove and treat as cache miss.
            path.unlink(missing_ok=True)
            return None

    def put(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        df: pd.DataFrame,
    ) -> None:
        """Write *df* to the cache."""
        path = self._path(symbol, timeframe, start, end)
        df.to_parquet(path, engine="pyarrow")

    def clear(self) -> None:
        """Delete every file in the cache directory."""
        if self.cache_dir.exists():
            shutil.rmtree(self.cache_dir)
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _cache_key(
        symbol: str, timeframe: str, start: datetime, end: datetime
    ) -> str:
        start_str = start.strftime("%Y%m%d")
        end_str = end.strftime("%Y%m%d")
        return f"{symbol}_{timeframe}_{start_str}_{end_str}.parquet"

    def _path(
        self, symbol: str, timeframe: str, start: datetime, end: datetime
    ) -> Path:
        return self.cache_dir / self._cache_key(symbol, timeframe, start, end)
