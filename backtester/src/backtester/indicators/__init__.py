from backtester.indicators.registry import compute, get_indicator, list_indicators, register  # noqa: F401

# Import submodules to trigger indicator registration
from backtester.indicators import trend  # noqa: F401
from backtester.indicators import momentum  # noqa: F401
from backtester.indicators import volatility  # noqa: F401
from backtester.indicators import custom  # noqa: F401
