import pandas as pd
import ta.momentum

from backtester.indicators.registry import register


@register("rsi")
def rsi(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """RSI. Adds column rsi."""
    period = kwargs.get("rsi_period", 14)
    indicator = ta.momentum.RSIIndicator(close=df["close"], window=period)
    df["rsi"] = indicator.rsi()
    return df


@register("stochastic")
def stochastic(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Stochastic Oscillator. Adds columns stoch_k, stoch_d."""
    k = kwargs.get("stochastic_k", 14)
    d = kwargs.get("stochastic_d", 3)
    indicator = ta.momentum.StochasticOscillator(
        high=df["high"],
        low=df["low"],
        close=df["close"],
        window=k,
        smooth_window=d,
    )
    df["stoch_k"] = indicator.stoch()
    df["stoch_d"] = indicator.stoch_signal()
    return df
