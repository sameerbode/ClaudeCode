from __future__ import annotations

from backtester.core.models import Bar, StrategyCondition


def rsi_below(bar: Bar, threshold: float = 30) -> bool:
    rsi = bar.indicators.get("rsi")
    if rsi is None:
        return False
    return rsi < threshold


def rsi_above(bar: Bar, threshold: float = 70) -> bool:
    rsi = bar.indicators.get("rsi")
    if rsi is None:
        return False
    return rsi > threshold


def price_above_sma(bar: Bar, period: int = 20) -> bool:
    sma = bar.indicators.get(f"sma_{period}")
    if sma is None:
        return False
    return bar.close > sma


def price_below_sma(bar: Bar, period: int = 20) -> bool:
    sma = bar.indicators.get(f"sma_{period}")
    if sma is None:
        return False
    return bar.close < sma


def ma_crossover(bar: Bar, prev_bar: Bar | None, ma_type: str, fast: int, slow: int) -> bool:
    """Check if fast MA crosses above slow MA."""
    if prev_bar is None:
        return False
    fast_now = bar.indicators.get(f"{ma_type}_{fast}")
    slow_now = bar.indicators.get(f"{ma_type}_{slow}")
    fast_prev = prev_bar.indicators.get(f"{ma_type}_{fast}")
    slow_prev = prev_bar.indicators.get(f"{ma_type}_{slow}")
    if any(v is None for v in (fast_now, slow_now, fast_prev, slow_prev)):
        return False
    return fast_prev <= slow_prev and fast_now > slow_now


def ma_crossunder(bar: Bar, prev_bar: Bar | None, ma_type: str, fast: int, slow: int) -> bool:
    """Check if fast MA crosses below slow MA."""
    if prev_bar is None:
        return False
    fast_now = bar.indicators.get(f"{ma_type}_{fast}")
    slow_now = bar.indicators.get(f"{ma_type}_{slow}")
    fast_prev = prev_bar.indicators.get(f"{ma_type}_{fast}")
    slow_prev = prev_bar.indicators.get(f"{ma_type}_{slow}")
    if any(v is None for v in (fast_now, slow_now, fast_prev, slow_prev)):
        return False
    return fast_prev >= slow_prev and fast_now < slow_now


def macd_crossover(bar: Bar, prev_bar: Bar | None) -> bool:
    if prev_bar is None:
        return False
    macd_now = bar.indicators.get("macd")
    signal_now = bar.indicators.get("macd_signal")
    macd_prev = prev_bar.indicators.get("macd")
    signal_prev = prev_bar.indicators.get("macd_signal")
    if any(v is None for v in (macd_now, signal_now, macd_prev, signal_prev)):
        return False
    return macd_prev <= signal_prev and macd_now > signal_now


def macd_crossunder(bar: Bar, prev_bar: Bar | None) -> bool:
    if prev_bar is None:
        return False
    macd_now = bar.indicators.get("macd")
    signal_now = bar.indicators.get("macd_signal")
    macd_prev = prev_bar.indicators.get("macd")
    signal_prev = prev_bar.indicators.get("macd_signal")
    if any(v is None for v in (macd_now, signal_now, macd_prev, signal_prev)):
        return False
    return macd_prev >= signal_prev and macd_now < signal_now


def bb_lower_touch(bar: Bar) -> bool:
    bb_lower = bar.indicators.get("bb_lower")
    if bb_lower is None:
        return False
    return bar.low <= bb_lower


def bb_upper_touch(bar: Bar) -> bool:
    bb_upper = bar.indicators.get("bb_upper")
    if bb_upper is None:
        return False
    return bar.high >= bb_upper


def evaluate_condition(
    condition: StrategyCondition,
    bar: Bar,
    prev_bar: Bar | None = None,
) -> bool:
    """Evaluate a single StrategyCondition against a bar."""
    indicator = condition.indicator.lower()
    operator = condition.operator.lower()
    value = condition.value

    # --- EMA crossover (indicator="ema_cross", value="8,21") ---
    if indicator == "ema_cross":
        parts = str(value).split(",")
        if len(parts) == 2:
            fast, slow = int(parts[0]), int(parts[1])
            if operator in ("crosses_above", "crossover"):
                return ma_crossover(bar, prev_bar, "ema", fast, slow)
            if operator in ("crosses_below", "crossunder"):
                return ma_crossunder(bar, prev_bar, "ema", fast, slow)
        return False

    # --- EMA compare (indicator="ema_compare", value="8,21") ---
    if indicator == "ema_compare":
        parts = str(value).split(",")
        if len(parts) == 2:
            fast, slow = int(parts[0]), int(parts[1])
            fast_val = bar.indicators.get(f"ema_{fast}")
            slow_val = bar.indicators.get(f"ema_{slow}")
            if fast_val is None or slow_val is None:
                return False
            if operator == "above":
                return fast_val > slow_val
            if operator == "below":
                return fast_val < slow_val
        return False

    # --- SMA compare (indicator="sma_compare", value="50,200") ---
    if indicator == "sma_compare":
        parts = str(value).split(",")
        if len(parts) == 2:
            fast, slow = int(parts[0]), int(parts[1])
            fast_val = bar.indicators.get(f"sma_{fast}")
            slow_val = bar.indicators.get(f"sma_{slow}")
            if fast_val is None or slow_val is None:
                return False
            if operator == "above":
                return fast_val > slow_val
            if operator == "below":
                return fast_val < slow_val
        return False

    # --- SMA crossover (indicator="sma_cross", value="20,50") ---
    if indicator == "sma_cross":
        parts = str(value).split(",")
        if len(parts) == 2:
            fast, slow = int(parts[0]), int(parts[1])
            if operator in ("crosses_above", "crossover"):
                return ma_crossover(bar, prev_bar, "sma", fast, slow)
            if operator in ("crosses_below", "crossunder"):
                return ma_crossunder(bar, prev_bar, "sma", fast, slow)
        return False

    # --- RSI ---
    if indicator == "rsi":
        if operator == "below":
            return rsi_below(bar, threshold=float(value))
        if operator == "above":
            return rsi_above(bar, threshold=float(value))

    # --- Price vs literal value ---
    if indicator == "price":
        try:
            threshold = float(value)
        except (ValueError, TypeError):
            threshold = 0
        if operator == "above":
            return bar.close > threshold
        if operator == "below":
            return bar.close < threshold

    # --- SMA (price vs SMA) ---
    if indicator == "sma":
        period = int(value) if isinstance(value, (int, float)) else 20
        if operator == "above":
            return price_above_sma(bar, period=period)
        if operator == "below":
            return price_below_sma(bar, period=period)

    # --- EMA (price vs EMA) ---
    if indicator == "ema":
        period = int(value) if isinstance(value, (int, float)) else 20
        ema_val = bar.indicators.get(f"ema_{period}")
        if ema_val is None:
            return False
        if operator == "above":
            return bar.close > ema_val
        if operator == "below":
            return bar.close < ema_val

    # --- Stochastic ---
    if indicator == "stochastic":
        stoch_k = bar.indicators.get("stoch_k")
        if stoch_k is None:
            return False
        try:
            threshold = float(value)
        except (ValueError, TypeError):
            return False
        if operator == "below":
            return stoch_k < threshold
        if operator == "above":
            return stoch_k > threshold

    # --- ATR ---
    if indicator == "atr":
        atr_val = bar.indicators.get("atr")
        if atr_val is None:
            return False
        try:
            threshold = float(value)
        except (ValueError, TypeError):
            return False
        if operator == "above":
            return atr_val > threshold
        if operator == "below":
            return atr_val < threshold

    # --- MACD ---
    if indicator == "macd":
        if operator in ("crosses_above", "crossover"):
            return macd_crossover(bar, prev_bar)
        if operator in ("crosses_below", "crossunder"):
            return macd_crossunder(bar, prev_bar)

    # --- BX Trender ---
    if indicator == "bx":
        bx_val = bar.indicators.get("bx")
        if bx_val is None:
            return False
        try:
            threshold = float(value)
        except (ValueError, TypeError):
            return False
        if operator == "above":
            return bx_val > threshold
        if operator == "below":
            return bx_val < threshold

    # --- Bollinger Bands ---
    if indicator in ("bb", "bollinger"):
        if operator in ("touches_lower", "below_lower"):
            return bb_lower_touch(bar)
        if operator in ("touches_upper", "above_upper"):
            return bb_upper_touch(bar)

    # --- Generic fallback (any indicator column) ---
    ind_value = bar.indicators.get(indicator)
    if ind_value is not None:
        try:
            threshold = float(value)
        except (ValueError, TypeError):
            return False
        if operator == "below":
            return ind_value < threshold
        if operator == "above":
            return ind_value > threshold

    return False
