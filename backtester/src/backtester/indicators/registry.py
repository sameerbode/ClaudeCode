from typing import Callable
import pandas as pd

# Registry maps indicator names to functions
# Each function takes (df: pd.DataFrame, **params) -> pd.DataFrame (adds columns to df)
_REGISTRY: dict[str, Callable] = {}


def register(name: str):
    """Decorator to register an indicator function."""
    def wrapper(func):
        _REGISTRY[name] = func
        return func
    return wrapper


def get_indicator(name: str) -> Callable:
    """Get indicator function by name."""
    if name not in _REGISTRY:
        raise KeyError(f"Unknown indicator: {name}. Available: {list(_REGISTRY.keys())}")
    return _REGISTRY[name]


def list_indicators() -> list[str]:
    """List all registered indicator names."""
    return sorted(_REGISTRY.keys())


def compute(df: pd.DataFrame, indicators: list[str], params: dict | None = None) -> pd.DataFrame:
    """Compute multiple indicators on a DataFrame.

    Supports multi-period indicators via params like:
        {"ema_periods": [8, 21]} -> computes ema_8 and ema_21
        {"sma_periods": [20, 50]} -> computes sma_20 and sma_50
    Also supports single-period via:
        {"ema_period": 20} -> computes ema_20
    """
    params = params or {}
    df = df.copy()
    for name in indicators:
        func = get_indicator(name)
        indicator_params = {k: v for k, v in params.items() if k.startswith(name)}

        # Check for multi-period specification (e.g. ema_periods: [8, 21])
        periods_key = f"{name}_periods"
        if periods_key in indicator_params:
            periods = indicator_params.pop(periods_key)
            for period in periods:
                single_params = dict(indicator_params)
                single_params[f"{name}_period"] = period
                df = func(df, **single_params)
        else:
            df = func(df, **indicator_params)
    return df
