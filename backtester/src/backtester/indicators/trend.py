import pandas as pd
import ta.trend

from backtester.indicators.registry import register


@register("sma")
def sma(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Simple Moving Average. Adds column sma_{period}."""
    period = kwargs.get("sma_period", 20)
    indicator = ta.trend.SMAIndicator(close=df["close"], window=period)
    df[f"sma_{period}"] = indicator.sma_indicator()
    return df


@register("ema")
def ema(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Exponential Moving Average. Adds column ema_{period}."""
    period = kwargs.get("ema_period", 20)
    indicator = ta.trend.EMAIndicator(close=df["close"], window=period)
    df[f"ema_{period}"] = indicator.ema_indicator()
    return df


@register("macd")
def macd(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """MACD. Adds columns macd, macd_signal, macd_hist."""
    fast = kwargs.get("macd_fast", 12)
    slow = kwargs.get("macd_slow", 26)
    signal = kwargs.get("macd_signal", 9)
    indicator = ta.trend.MACD(
        close=df["close"],
        window_fast=fast,
        window_slow=slow,
        window_sign=signal,
    )
    df["macd"] = indicator.macd()
    df["macd_signal"] = indicator.macd_signal()
    df["macd_hist"] = indicator.macd_diff()
    return df
