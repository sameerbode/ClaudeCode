from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ["open", "high", "low", "close", "volume"]
OHLC_COLUMNS = ["open", "high", "low", "close"]


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Enforce the standard OHLCV schema on *df*.

    Steps
    -----
    1. Lowercase all column names.
    2. Ensure the index is a DatetimeIndex.
    3. Sort by date ascending.
    4. Drop rows where any OHLC value is NaN.
    5. Validate that no prices are negative (raises ``ValueError``).
    6. Keep only the five standard columns.

    Returns
    -------
    pd.DataFrame
        A clean DataFrame ready for backtesting.
    """
    df = df.copy()

    # 1. Lowercase columns
    df.columns = [c.lower().strip() for c in df.columns]

    # Check that all required columns are present.
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Keep only standard columns.
    df = df[REQUIRED_COLUMNS]

    # 2. Ensure DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    # Strip timezone info so all timestamps are naive (matches config dates)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    # 3. Sort ascending by date
    df.sort_index(inplace=True)

    # 4. Drop rows with NaN in OHLC columns
    df.dropna(subset=OHLC_COLUMNS, inplace=True)

    # 5. Validate no negative prices
    for col in OHLC_COLUMNS:
        if (df[col] < 0).any():
            raise ValueError(f"Negative prices found in column '{col}'")

    return df


def validate_ohlcv(df: pd.DataFrame) -> list[str]:
    """Return a list of issues found in *df*.

    This is a non-destructive check -- it never modifies the data.  An empty
    list means the DataFrame is valid.
    """
    issues: list[str] = []

    # Column names (case-insensitive check)
    lower_cols = [c.lower().strip() for c in df.columns]
    for col in REQUIRED_COLUMNS:
        if col not in lower_cols:
            issues.append(f"Missing column: {col}")

    # Index type
    if not isinstance(df.index, pd.DatetimeIndex):
        try:
            pd.to_datetime(df.index)
        except Exception:
            issues.append("Index cannot be converted to DatetimeIndex")

    # Sort order
    if isinstance(df.index, pd.DatetimeIndex) and not df.index.is_monotonic_increasing:
        issues.append("Index is not sorted in ascending order")

    # NaN values in OHLC columns
    for col in OHLC_COLUMNS:
        if col in lower_cols and df[col].isna().any():
            n = int(df[col].isna().sum())
            issues.append(f"Column '{col}' has {n} NaN value(s)")

    # Negative prices
    for col in OHLC_COLUMNS:
        if col in lower_cols:
            try:
                if (df[col] < 0).any():
                    issues.append(f"Column '{col}' contains negative prices")
            except TypeError:
                issues.append(f"Column '{col}' contains non-numeric data")

    # Volume check
    if "volume" in lower_cols:
        if df["volume"].isna().all():
            issues.append("Volume column is entirely NaN")

    return issues
