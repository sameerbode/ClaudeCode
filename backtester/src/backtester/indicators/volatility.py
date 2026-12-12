import pandas as pd
import ta.volatility

from backtester.indicators.registry import register


@register("bollinger")
def bollinger(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Bollinger Bands. Adds columns bb_upper, bb_middle, bb_lower."""
    period = kwargs.get("bollinger_period", 20)
    std = kwargs.get("bollinger_std", 2)
    indicator = ta.volatility.BollingerBands(
        close=df["close"],
        window=period,
        window_dev=std,
    )
    df["bb_upper"] = indicator.bollinger_hband()
    df["bb_middle"] = indicator.bollinger_mavg()
    df["bb_lower"] = indicator.bollinger_lband()
    return df


@register("atr")
def atr(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Average True Range. Adds column atr."""
    period = kwargs.get("atr_period", 14)
    indicator = ta.volatility.AverageTrueRange(
        high=df["high"],
        low=df["low"],
        close=df["close"],
        window=period,
    )
    df["atr"] = indicator.average_true_range()
    return df
