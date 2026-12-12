import pandas as pd
import ta.momentum
import ta.trend

from backtester.indicators.registry import register


@register("bx")
def bx_trender(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """BX Trender. Adds column bx.

    Formula: rsi(ema(close, 5) - ema(close, 20), 5) - 50
    Oscillates between -50 and +50. Above 0 = bullish, below 0 = bearish.
    """
    ema_fast = ta.trend.EMAIndicator(close=df["close"], window=5).ema_indicator()
    ema_slow = ta.trend.EMAIndicator(close=df["close"], window=20).ema_indicator()
    diff = ema_fast - ema_slow
    rsi_of_diff = ta.momentum.RSIIndicator(close=diff, window=5).rsi()
    df["bx"] = rsi_of_diff - 50
    return df
