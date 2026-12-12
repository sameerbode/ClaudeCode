"""
strategy.py — The ONLY file the autoresearch agent modifies.

Contains:
  - Strategy parameters (thresholds, filters, risk management)
  - Signal generation logic (when to go long/short/flat)
  - Position sizing rules

Each strategy function takes a MOXIE signals DataFrame (from prepare.py)
and returns it with an added 'signal' column: 1=long, -1=short, 0=flat.
"""

import numpy as np
import pandas as pd


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY PARAMETERS (tune these)
# ═══════════════════════════════════════════════════════════════════════════

PARAMS = {
    # MOXIE thresholds
    "moxie_entry_threshold": 0.0,       # Minimum moxie value for long entry
    "moxie_exit_threshold": 0.0,        # Exit long when moxie drops below this

    # SMA filter
    "use_sma_filter": True,             # Only long when price > SMA50
    "sma_period": 50,

    # Trigger window
    "use_trigger_window": True,         # Only enter within N bars of zero-cross
    "trigger_window_bars": 5,           # Max bars after zero-cross to enter

    # Risk management
    "stop_loss_pct": 5.0,              # Stop loss percentage
    "take_profit_pct": 15.0,           # Take profit percentage
    "trailing_stop_pct": 0.0,          # Trailing stop (0=disabled)

    # 15m-specific (PowerDots)
    "use_power_dots": False,            # Require PowerDots for entry (15m only)
    "use_dual_line_confirm": False,     # Require both moxie lines rising (15m only)

    # Direction
    "allow_long": True,
    "allow_short": True,
}


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY 1: Zero-Cross Momentum
# The baseline strategy — enter on zero-cross, exit on reverse cross
# Works on ALL timeframes (single moxie line)
# ═══════════════════════════════════════════════════════════════════════════

def strategy_zero_cross(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    Long when MOXIE crosses above zero, flat/short when crosses below.

    Signals:
      - LONG: moxie crosses above zero (within trigger window if enabled)
      - EXIT: moxie crosses below zero
      - SHORT: moxie crosses below zero (if shorts allowed)
      - SMA filter: optionally require price > SMA50 for longs
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    above_sma = result["price_above_sma50"].values
    bars_since_up = result["bars_since_cross_up"].values
    bars_since_down = result["bars_since_cross_down"].values

    position = 0  # current position: 1=long, -1=short, 0=flat
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            # Stop loss
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Take profit
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Moxie exit: crosses below zero
            if not above_zero[i]:
                position = -1 if p["allow_short"] else 0
                entry_price = close[i] if position == -1 else 0
                signals[i] = position
                continue
            # Stay long
            signals[i] = 1
            continue

        if position == -1:
            # Stop loss on short
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Take profit on short
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Moxie exit: crosses above zero
            if above_zero[i]:
                position = 1 if p["allow_long"] else 0
                entry_price = close[i] if position == 1 else 0
                signals[i] = position
                continue
            # Stay short
            signals[i] = -1
            continue

        # ─── Entry logic (position == 0) ───
        # Long entry
        if p["allow_long"] and above_zero[i]:
            if p["use_trigger_window"] and bars_since_up[i] > p["trigger_window_bars"]:
                signals[i] = 0
                continue
            if p["use_sma_filter"] and not above_sma[i]:
                signals[i] = 0
                continue
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        # Short entry
        if p["allow_short"] and not above_zero[i]:
            if p["use_trigger_window"] and bars_since_down[i] > p["trigger_window_bars"]:
                signals[i] = 0
                continue
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY 2: Momentum + SMA Confluence
# Stricter entry — requires moxie direction + price/SMA alignment
# Works on ALL timeframes
# ═══════════════════════════════════════════════════════════════════════════

def strategy_momentum_sma(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    Long when MOXIE above zero AND rising AND price above SMA50.
    Short when MOXIE below zero AND falling AND price below SMA50.

    More selective than zero-cross — waits for full alignment.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when momentum fades: moxie below zero OR falling below SMA
            if not above_zero[i] or not above_sma[i]:
                position = 0
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when momentum shifts
            if above_zero[i] or above_sma[i]:
                position = 0
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Full bullish alignment
        if p["allow_long"] and above_zero[i] and rising[i] and above_sma[i]:
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        # Full bearish alignment
        if p["allow_short"] and not above_zero[i] and not rising[i] and not above_sma[i]:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY 3: PowerDots Confluence (15-min ONLY)
# Uses dual moxie lines + PowerDots for high-conviction entries
# ═══════════════════════════════════════════════════════════════════════════

def strategy_power_dots(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    15-min only strategy using PowerDots confluence.

    Long when: PowerDots active + both moxie lines above zero + both rising
    Short when: PowerDots active + both moxie lines below zero + both falling

    This is the highest-conviction strategy — fewer trades but higher quality.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    power_dots = result["power_dots"].values
    moxie_alt = result["moxie_alt"].values
    alt_rising = result["moxie_alt_rising"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]) or np.isnan(moxie_alt[i]):
            signals[i] = 0
            continue

        alt_above_zero = moxie_alt[i] > 0

        # ─── Exit logic ───
        if position == 1:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when EITHER moxie line goes below zero
            if not above_zero[i] or not alt_above_zero:
                position = 0
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if above_zero[i] or alt_above_zero:
                position = 0
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic — requires PowerDots confluence ───
        if p["allow_long"] and power_dots[i] and above_zero[i] and alt_above_zero and rising[i] and alt_rising[i]:
            if p["use_sma_filter"] and not above_sma[i]:
                signals[i] = 0
                continue
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        if p["allow_short"] and power_dots[i] and not above_zero[i] and not alt_above_zero and not rising[i] and not alt_rising[i]:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S6: Dual-Line Confluence (15m ONLY)
# Both moxie lines agree on direction — less strict than PowerDots
# Long: both > 0 and both rising.  Short: both < 0 and both falling.
# No convergence/proximity required (that's what separates S6 from S7).
# ═══════════════════════════════════════════════════════════════════════════

def strategy_dual_line(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    15m only: both MOXIE lines must agree on direction.
    More trades than PowerDots (S7) since no convergence gate.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    moxie_alt = result["moxie_alt"].values
    alt_rising = result["moxie_alt_rising"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0
    highest_since_entry = 0.0
    lowest_since_entry = 999999.0

    for i in range(1, n):
        if np.isnan(moxie[i]) or np.isnan(moxie_alt[i]):
            signals[i] = 0
            continue

        alt_above_zero = moxie_alt[i] > 0

        # ─── Exit logic ───
        if position == 1:
            highest_since_entry = max(highest_since_entry, close[i])
            # Stop loss
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Take profit
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Trailing stop
            if p["trailing_stop_pct"] > 0 and close[i] <= highest_since_entry * (1 - p["trailing_stop_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when either line goes bearish (below zero)
            if not above_zero[i] or not alt_above_zero:
                position = 0
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            lowest_since_entry = min(lowest_since_entry, close[i])
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["trailing_stop_pct"] > 0 and close[i] >= lowest_since_entry * (1 + p["trailing_stop_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when either line goes bullish
            if above_zero[i] or alt_above_zero:
                position = 0
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic — both lines must agree ───
        if p["allow_long"] and above_zero[i] and alt_above_zero and rising[i] and alt_rising[i]:
            if p["use_sma_filter"] and not above_sma[i]:
                signals[i] = 0
                continue
            position = 1
            entry_price = close[i]
            highest_since_entry = close[i]
            signals[i] = 1
            continue

        if p["allow_short"] and not above_zero[i] and not alt_above_zero and not rising[i] and not alt_rising[i]:
            position = -1
            entry_price = close[i]
            lowest_since_entry = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S1: Regime Filter
# Simplest possible — long when MOXIE > 0, flat when < 0
# Tests the raw value of MOXIE as a directional filter
# ═══════════════════════════════════════════════════════════════════════════

def strategy_regime_filter(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S1: Pure regime following.
    Long when MOXIE > 0, short (or flat) when MOXIE < 0.
    No stop loss, no take profit — just follows the regime.
    This establishes whether MOXIE as a filter alone has edge vs buy-and-hold.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        if above_zero[i]:
            signals[i] = 1  # Long in bullish regime
        elif p["allow_short"]:
            signals[i] = -1  # Short in bearish regime
        else:
            signals[i] = 0  # Flat in bearish regime

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S1 v1.2: Regime Filter with Dual-TF Exit
# Enter on HTF MOXIE > 0, exit on lower TF MOXIE < 0
# ═══════════════════════════════════════════════════════════════════════════

def strategy_regime_dual_exit(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S1 v1.2: Dual-TF regime filter.

    Entry: HTF MOXIE > 0 (Weekly for daily chart)
    Exit: LTF MOXIE < 0 (Daily for daily chart) — faster exit detection
    Re-entry: HTF MOXIE still > 0 AND LTF MOXIE crosses back above 0

    This should reduce drawdowns by exiting on faster momentum loss
    while still using the bigger trend for direction.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    moxie = result["moxie"].values  # HTF MOXIE (entry)
    above_zero = result["moxie_above_zero"].values
    exit_moxie = result["moxie_exit"].values  # LTF MOXIE (exit)
    exit_above_zero = result["moxie_exit_above_zero"].values

    has_exit_tf = not np.all(np.isnan(exit_moxie))

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        if has_exit_tf and np.isnan(exit_moxie[i]):
            signals[i] = signals[i - 1] if i > 0 else 0  # Hold previous
            continue

        # LONG LOGIC
        if p["allow_long"]:
            htf_bullish = above_zero[i]
            ltf_bullish = exit_above_zero[i] if has_exit_tf else True

            if htf_bullish and ltf_bullish:
                signals[i] = 1  # Both agree: full long
            elif htf_bullish and not ltf_bullish:
                signals[i] = 0  # HTF says long but LTF warns: go flat (exit)
            elif not htf_bullish and p["allow_short"]:
                signals[i] = -1  # HTF bearish: short
            else:
                signals[i] = 0  # Flat

        # SHORT LOGIC (if enabled)
        elif p["allow_short"]:
            htf_bearish = not above_zero[i]
            ltf_bearish = not exit_above_zero[i] if has_exit_tf else True

            if htf_bearish and ltf_bearish:
                signals[i] = -1
            else:
                signals[i] = 0
        else:
            signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S3: Color Change (Early Warning)
# Enter BEFORE zero-cross — when momentum direction flips
# Earlier entries than zero-cross but higher risk
# ═══════════════════════════════════════════════════════════════════════════

def strategy_color_change(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S3: Enter on MOXIE color flip (direction change).

    Long entry: MOXIE below zero but flips from falling to rising
                (red→green below zero = selling exhaustion, early reversal)
    Long exit:  MOXIE above zero and flips from rising to falling
                (green→red above zero = momentum fading)

    This enters EARLIER than zero-cross, catching the turn.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    color_to_green = result["color_flip_to_green"].values
    color_to_red = result["color_flip_to_red"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            # Stop loss
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Take profit
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit: above zero and momentum starts fading (green → red)
            if above_zero[i] and color_to_red[i]:
                position = 0
                signals[i] = 0
                continue
            # Also exit if moxie goes deeply negative and still falling
            if not above_zero[i] and not rising[i]:
                position = 0
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit short: below zero and momentum starts recovering (red → green)
            if not above_zero[i] and color_to_green[i]:
                position = 0
                signals[i] = 0
                continue
            if above_zero[i] and rising[i]:
                position = 0
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Long: below zero + color flips to green (early reversal signal)
        if p["allow_long"] and not above_zero[i] and color_to_green[i]:
            if p["use_sma_filter"] and not above_sma[i]:
                signals[i] = 0
                continue
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        # Short: above zero + color flips to red (early topping signal)
        if p["allow_short"] and above_zero[i] and color_to_red[i]:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S8: Slope/Steepness (Momentum Strength)
# Only enter when MOXIE is accelerating — avoids choppy flat periods
# ═══════════════════════════════════════════════════════════════════════════

def strategy_slope_strength(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S8: Trade only when MOXIE momentum is accelerating.

    Long: MOXIE above zero + positive slope + slope above threshold
    Short: MOXIE below zero + negative slope + slope below -threshold
    Exit: Slope flattens (reverses direction) or crosses zero

    The slope threshold filters out weak, choppy MOXIE movements.
    """
    p = {**PARAMS, **(params or {})}
    # Slope-specific params
    slope_threshold = p.get("slope_threshold", 0.1)

    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    slope = result["moxie_slope"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]) or np.isnan(slope[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when moxie goes below zero OR slope turns negative (decelerating)
            if not above_zero[i] or slope[i] < 0:
                position = 0
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                signals[i] = 0
                continue
            # Exit when moxie goes above zero OR slope turns positive
            if above_zero[i] or slope[i] > 0:
                position = 0
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Long: above zero + slope accelerating above threshold
        if p["allow_long"] and above_zero[i] and slope[i] > slope_threshold:
            if p["use_sma_filter"] and not above_sma[i]:
                signals[i] = 0
                continue
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        # Short: below zero + slope decelerating below -threshold
        if p["allow_short"] and not above_zero[i] and slope[i] < -slope_threshold:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S4: Divergence
# Counter-trend — enter when price and MOXIE disagree
# ═══════════════════════════════════════════════════════════════════════════

def strategy_divergence(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S4: Trade price/MOXIE divergences.

    Bullish div: Price makes lower low + MOXIE makes higher low (below zero)
    -> Selling pressure weakening, potential reversal up

    Bearish div: Price makes higher high + MOXIE makes lower high (above zero)
    -> Buying pressure weakening, potential reversal down

    Counter-trend = tighter risk management needed.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    bullish_div = result["bullish_div"].values
    bearish_div = result["bearish_div"].values
    above_sma = result["price_above_sma50"].values

    position = 0
    entry_price = 0.0
    bars_in_trade = 0
    max_hold_bars = p.get("max_hold_bars", 30)  # Time-based exit for counter-trend

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            bars_in_trade += 1
            # Stop loss (tighter for counter-trend)
            sl = p.get("div_stop_loss_pct", 3.0)
            if sl > 0 and close[i] <= entry_price * (1 - sl / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            # Take profit
            tp = p.get("div_take_profit_pct", 10.0)
            if tp > 0 and close[i] >= entry_price * (1 + tp / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            # Time-based exit
            if bars_in_trade >= max_hold_bars:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            # Exit when moxie confirms the move (crosses above zero = divergence played out)
            if above_zero[i] and rising[i]:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            bars_in_trade += 1
            sl = p.get("div_stop_loss_pct", 3.0)
            if sl > 0 and close[i] >= entry_price * (1 + sl / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            tp = p.get("div_take_profit_pct", 10.0)
            if tp > 0 and close[i] <= entry_price * (1 - tp / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            if bars_in_trade >= max_hold_bars:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            # Exit when moxie confirms (crosses below zero)
            if not above_zero[i] and not rising[i]:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Bullish divergence + moxie starting to turn up (confirmation)
        if p["allow_long"] and bullish_div[i] and rising[i]:
            position = 1
            entry_price = close[i]
            signals[i] = 1
            bars_in_trade = 0
            continue

        # Bearish divergence + moxie starting to turn down
        if p["allow_short"] and bearish_div[i] and not rising[i]:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            bars_in_trade = 0
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S9: Extreme Mean-Reversion
# Counter-trend at MOXIE extremes — percentile-based
# ═══════════════════════════════════════════════════════════════════════════

def strategy_extreme_revert(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S9: Enter when MOXIE hits extreme percentile levels and starts reverting.

    Long: MOXIE percentile < 10% (oversold) + starts rising
    Short: MOXIE percentile > 90% (overbought) + starts falling

    Counter-trend with tight stops and time-based exits.
    """
    p = {**PARAMS, **(params or {})}
    low_pct = p.get("extreme_low_pct", 0.10)
    high_pct = p.get("extreme_high_pct", 0.90)

    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    rising = result["moxie_rising"].values
    above_zero = result["moxie_above_zero"].values
    pct_rank = result["moxie_pct_rank"].values

    position = 0
    entry_price = 0.0
    bars_in_trade = 0
    max_hold_bars = p.get("max_hold_bars", 25)

    for i in range(1, n):
        if np.isnan(moxie[i]) or np.isnan(pct_rank[i]):
            signals[i] = 0
            continue

        # ─── Exit logic ───
        if position == 1:
            bars_in_trade += 1
            sl = p.get("extreme_stop_loss_pct", 4.0)
            if sl > 0 and close[i] <= entry_price * (1 - sl / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            tp = p.get("extreme_take_profit_pct", 8.0)
            if tp > 0 and close[i] >= entry_price * (1 + tp / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            if bars_in_trade >= max_hold_bars:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            # Exit when moxie reaches neutral zone (mean reverted)
            if pct_rank[i] > 0.5 and above_zero[i]:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            bars_in_trade += 1
            sl = p.get("extreme_stop_loss_pct", 4.0)
            if sl > 0 and close[i] >= entry_price * (1 + sl / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            tp = p.get("extreme_take_profit_pct", 8.0)
            if tp > 0 and close[i] <= entry_price * (1 - tp / 100):
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            if bars_in_trade >= max_hold_bars:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            if pct_rank[i] < 0.5 and not above_zero[i]:
                position = 0
                signals[i] = 0
                bars_in_trade = 0
                continue
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Long: extreme low percentile + moxie turning up
        if p["allow_long"] and pct_rank[i] < low_pct and rising[i]:
            position = 1
            entry_price = close[i]
            signals[i] = 1
            bars_in_trade = 0
            continue

        # Short: extreme high percentile + moxie turning down
        if p["allow_short"] and pct_rank[i] > high_pct and not rising[i]:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            bars_in_trade = 0
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S10: Position Sizing Overlay
# Variable sizing based on MOXIE strength — applied to zero-cross base
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_sizing(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S10: Zero-cross base strategy with MOXIE-strength-based position sizing.

    Instead of binary 1/-1 signals, outputs fractional signals:
    - 1.0 = full long (moxie strong + rising + above SMA)
    - 0.75 = moderate long (moxie above zero + rising)
    - 0.5 = cautious long (moxie above zero + falling)
    - 0.25 = minimal long (moxie just crossed zero, not confirmed)

    The backtest engine uses |signal| as position fraction.
    """
    p = {**PARAMS, **(params or {})}
    result = df.copy()
    n = len(result)
    signals = np.zeros(n)

    close = result["Close"].values if "Close" in result.columns else result["close"].values
    moxie = result["moxie"].values
    above_zero = result["moxie_above_zero"].values
    rising = result["moxie_rising"].values
    above_sma = result["price_above_sma50"].values
    slope = result["moxie_slope"].values

    position = 0  # 0=flat, 1=long zone, -1=short zone
    entry_price = 0.0

    for i in range(1, n):
        if np.isnan(moxie[i]):
            signals[i] = 0
            continue

        # Determine zone (like regime filter)
        in_long_zone = above_zero[i]
        in_short_zone = not above_zero[i]

        # ─── Exit / zone change ───
        if position == 1 and in_short_zone:
            position = 0
            entry_price = 0.0
        elif position == -1 and in_long_zone:
            position = 0
            entry_price = 0.0

        # ─── Stop loss check ───
        if position == 1 and entry_price > 0:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                entry_price = 0.0
                continue
        if position == -1 and entry_price > 0:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                signals[i] = 0
                entry_price = 0.0
                continue

        # ─── Sizing logic ───
        if in_long_zone and p["allow_long"]:
            if position != 1:
                entry_price = close[i]
            position = 1

            # Determine strength
            is_rising = bool(rising[i])
            is_above_sma = bool(above_sma[i])
            is_steep = not np.isnan(slope[i]) and slope[i] > 0.1

            if is_rising and is_above_sma and is_steep:
                signals[i] = 1.0    # Full conviction
            elif is_rising and is_above_sma:
                signals[i] = 0.75   # Strong
            elif is_rising or is_above_sma:
                signals[i] = 0.5    # Moderate
            else:
                signals[i] = 0.25   # Minimal — above zero but weak
            continue

        if in_short_zone and p["allow_short"]:
            if position != -1:
                entry_price = close[i]
            position = -1

            is_falling = not bool(rising[i])
            is_below_sma = not bool(above_sma[i])
            is_steep_down = not np.isnan(slope[i]) and slope[i] < -0.1

            if is_falling and is_below_sma and is_steep_down:
                signals[i] = -1.0
            elif is_falling and is_below_sma:
                signals[i] = -0.75
            elif is_falling or is_below_sma:
                signals[i] = -0.5
            else:
                signals[i] = -0.25
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY REGISTRY
# ═══════════════════════════════════════════════════════════════════════════

STRATEGIES = {
    "zero_cross": {
        "fn": strategy_zero_cross,
        "name": "Zero-Cross Momentum",
        "timeframes": "all",
        "description": "Enter on MOXIE zero-cross, exit on reverse cross. Baseline strategy.",
    },
    "momentum_sma": {
        "fn": strategy_momentum_sma,
        "name": "Momentum + SMA Confluence",
        "timeframes": "all",
        "description": "Requires MOXIE direction + price/SMA50 alignment. More selective.",
    },
    "power_dots": {
        "fn": strategy_power_dots,
        "name": "S7: PowerDots Confluence",
        "timeframes": "15min",
        "description": "15m only — dual moxie lines + PowerDots for highest conviction.",
    },
    "dual_line": {
        "fn": strategy_dual_line,
        "name": "S6: Dual-Line Confluence",
        "timeframes": "15min",
        "description": "15m only — both moxie lines agree (both >0 or <0, both rising/falling). No convergence required.",
    },
    "regime_filter": {
        "fn": strategy_regime_filter,
        "name": "S1: Regime Filter",
        "timeframes": "all",
        "description": "Simplest — long when MOXIE>0, flat/short when <0. Tests raw filter value.",
    },
    "regime_dual_exit": {
        "fn": strategy_regime_dual_exit,
        "name": "S1v1.2: Regime Dual-TF Exit",
        "timeframes": "all",
        "description": "Enter on HTF MOXIE>0, exit on LTF MOXIE<0. Faster exits via TF hierarchy.",
    },
    "color_change": {
        "fn": strategy_color_change,
        "name": "S3: Color Change",
        "timeframes": "all",
        "description": "Enter on momentum direction flip BEFORE zero-cross. Earlier but riskier.",
    },
    "slope_strength": {
        "fn": strategy_slope_strength,
        "name": "S8: Slope Strength",
        "timeframes": "all",
        "description": "Only trade when MOXIE is accelerating past threshold. Avoids chop.",
    },
    "divergence": {
        "fn": strategy_divergence,
        "name": "S4: Divergence",
        "timeframes": "all",
        "description": "Counter-trend on price/MOXIE divergence. Tighter stops, time-based exit.",
    },
    "extreme_revert": {
        "fn": strategy_extreme_revert,
        "name": "S9: Extreme Revert",
        "timeframes": "all",
        "description": "Mean-reversion at MOXIE extremes (percentile-based). Counter-trend.",
    },
    "moxie_sizing": {
        "fn": strategy_moxie_sizing,
        "name": "S10: MOXIE Sizing",
        "timeframes": "all",
        "description": "Variable position sizing based on MOXIE strength. Fractional signals.",
    },
}


# ═══════════════════════════════════════════════════════════════════════════
# EMA CROSS STRATEGY — No MOXIE, pure EMA 8/21 crossover
# ═══════════════════════════════════════════════════════════════════════════

def strategy_ema_cross(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    EMA 8/21 Cross strategy.

    Entry Long: EMA8 crosses above EMA21
    Exit Long: EMA8 crosses below EMA21
    Entry Short: EMA8 crosses below EMA21
    Exit Short: EMA8 crosses above EMA21

    No MOXIE dependency — this is a baseline comparison strategy.
    """
    p = {
        "fast_ema": 8,
        "slow_ema": 21,
        "allow_long": True,
        "allow_short": True,
        **(params or {}),
    }
    result = df.copy()
    close = result["Close"].values
    n = len(close)

    # Calculate EMAs
    fast_period = p["fast_ema"]
    slow_period = p["slow_ema"]

    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    # Initialize with SMA
    if n > slow_period:
        ema_fast[fast_period - 1] = np.mean(close[:fast_period])
        ema_slow[slow_period - 1] = np.mean(close[:slow_period])

        k_fast = 2.0 / (fast_period + 1)
        k_slow = 2.0 / (slow_period + 1)

        for i in range(fast_period, n):
            ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)

        for i in range(slow_period, n):
            ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    result["ema_fast"] = ema_fast
    result["ema_slow"] = ema_slow

    # Generate signals
    signals = np.zeros(n)
    for i in range(slow_period + 1, n):
        if np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            signals[i] = signals[i - 1] if i > 0 else 0
            continue

        fast_above = ema_fast[i] > ema_slow[i]
        fast_above_prev = ema_fast[i - 1] > ema_slow[i - 1]

        if fast_above and p["allow_long"]:
            signals[i] = 1  # Long
        elif not fast_above and p["allow_short"]:
            signals[i] = -1  # Short
        elif fast_above and not p["allow_long"]:
            signals[i] = 0  # Flat (long disabled)
        elif not fast_above and not p["allow_short"]:
            signals[i] = 0  # Flat (short disabled)

    result["signal"] = signals
    return result


EMA_CROSS_STRATEGIES = {
    "ema_cross": {
        "fn": strategy_ema_cross,
        "name": "EMA 8/21 Cross",
        "timeframes": "all",
        "description": "Pure EMA crossover — long when 8>21, short when 8<21. No MOXIE.",
    },
}

# Add to main STRATEGIES dict
STRATEGIES.update(EMA_CROSS_STRATEGIES)


# ═══════════════════════════════════════════════════════════════════════════
# ATR TRAILING STOP — post-processing overlay
# ═══════════════════════════════════════════════════════════════════════════

def apply_atr_trailing_stop(df: pd.DataFrame, atr_length: int = 9,
                            atr_factor: float = 2.9) -> pd.DataFrame:
    """
    Apply ATR trailing stop to an existing signal DataFrame.

    For longs: trail_stop starts at close - ATR*factor, ratchets UP only.
    If close drops below trail_stop -> signal forced to 0 (exit).
    Strategy can re-enter on next valid signal.

    Args:
        df: DataFrame with 'signal', 'High', 'Low', 'Close' columns
        atr_length: ATR lookback period (default 9)
        atr_factor: ATR multiplier (default 2.9)

    Returns:
        DataFrame with modified 'signal' column
    """
    result = df.copy()
    high = result["High"].values
    low = result["Low"].values
    close = result["Close"].values
    signal = result["signal"].values.astype(float)
    n = len(result)

    # Calculate ATR
    tr = np.zeros(n)
    for i in range(1, n):
        tr[i] = max(high[i] - low[i],
                     abs(high[i] - close[i - 1]),
                     abs(low[i] - close[i - 1]))
    # EMA-based ATR (like TradingView's default RMA/Wilder)
    atr = np.zeros(n)
    atr[atr_length] = np.mean(tr[1:atr_length + 1])
    for i in range(atr_length + 1, n):
        atr[i] = (atr[i - 1] * (atr_length - 1) + tr[i]) / atr_length

    # Apply trailing stop
    trail_stop = np.full(n, np.nan)
    in_position = False
    stopped_out_bar = -999  # Track when we got stopped out

    for i in range(atr_length + 1, n):
        if atr[i] == 0:
            continue

        if signal[i] == 1:  # Strategy wants long
            if not in_position:
                # New entry — initialize trail stop
                trail_stop[i] = close[i] - atr[i] * atr_factor
                in_position = True
            else:
                # Already in position — ratchet up only
                new_stop = close[i] - atr[i] * atr_factor
                trail_stop[i] = max(trail_stop[i - 1], new_stop)

                # Check if stopped out
                if close[i] < trail_stop[i]:
                    signal[i] = 0  # Force exit
                    in_position = False
                    stopped_out_bar = i

        elif signal[i] == -1:  # Strategy wants short
            if not in_position:
                trail_stop[i] = close[i] + atr[i] * atr_factor
                in_position = True
            else:
                new_stop = close[i] + atr[i] * atr_factor
                trail_stop[i] = min(trail_stop[i - 1], new_stop)

                if close[i] > trail_stop[i]:
                    signal[i] = 0
                    in_position = False
                    stopped_out_bar = i
        else:
            # Signal is 0 (flat) — reset
            in_position = False
            trail_stop[i] = np.nan

    result["signal"] = signal
    result["atr"] = atr
    result["trail_stop"] = trail_stop
    return result


# ═══════════════════════════════════════════════════════════════════════════
# INSIDE CANDLE STRATEGY — No MOXIE dependency
# Entry: Inside candle at 50 SMA support → fires up/down
# Exit: ATR trailing stop
# ═══════════════════════════════════════════════════════════════════════════

def strategy_inside_candle(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    Inside Candle Breakout at 50 SMA + ATR Trailing Stop.

    Setup:
    1. Inside candle forms (close within previous candle's body)
    2. Price is near 50 SMA (within sma_proximity %)
    3. Next candle fires:
       - UP (close > mother high) → LONG
       - DOWN (close < mother low) → SHORT

    Exit: ATR trailing stop (length 9, factor 2.9)

    No MOXIE dependency — pure price action + SMA confluence.
    """
    p = {
        "sma_period": 50,
        "sma_proximity_pct": 3.0,    # price must be within N% of SMA
        "atr_length": 9,
        "atr_factor": 2.9,
        "allow_long": True,
        "allow_short": True,
        "require_sma_direction": True,  # long only if SMA rising, short only if falling
        **(params or {}),
    }
    result = df.copy()
    close_col = "Close" if "Close" in result.columns else "close"
    high_col = "High" if "High" in result.columns else "high"
    low_col = "Low" if "Low" in result.columns else "low"
    open_col = "Open" if "Open" in result.columns else "open"

    close = result[close_col].values
    high = result[high_col].values
    low = result[low_col].values
    opn = result[open_col].values
    n = len(close)

    # ─── Calculate SMA 50 ───
    sma_period = p["sma_period"]
    sma = np.full(n, np.nan)
    for i in range(sma_period - 1, n):
        sma[i] = np.mean(close[i - sma_period + 1:i + 1])

    # ─── Calculate ATR ───
    atr_len = p["atr_length"]
    tr = np.zeros(n)
    for i in range(1, n):
        tr[i] = max(high[i] - low[i],
                     abs(high[i] - close[i - 1]),
                     abs(low[i] - close[i - 1]))
    atr = np.zeros(n)
    if n > atr_len:
        atr[atr_len] = np.mean(tr[1:atr_len + 1])
        for i in range(atr_len + 1, n):
            atr[i] = (atr[i - 1] * (atr_len - 1) + tr[i]) / atr_len

    # ─── Detect inside candles ───
    # Body boundaries
    body_top = np.maximum(opn, close)
    body_bot = np.minimum(opn, close)

    is_inside = np.zeros(n, dtype=bool)
    for i in range(1, n):
        is_inside[i] = close[i] <= body_top[i - 1] and close[i] >= body_bot[i - 1]

    # ─── Generate signals ───
    signals = np.zeros(n)
    position = 0        # 0=flat, 1=long, -1=short
    trail_stop = np.nan
    mother_high = 0.0   # high of the candle before the inside bar
    mother_low = 0.0

    # Track inside bar state
    in_inside_zone = False
    inside_count = 0

    for i in range(sma_period + 1, n):
        if np.isnan(sma[i]) or atr[i] == 0:
            signals[i] = position
            continue

        # ─── Exit logic (ATR trailing stop) ───
        if position == 1:
            new_stop = close[i] - atr[i] * p["atr_factor"]
            trail_stop = max(trail_stop, new_stop) if not np.isnan(trail_stop) else new_stop
            if close[i] < trail_stop:
                position = 0
                trail_stop = np.nan
                signals[i] = 0
                continue
            signals[i] = 1
            continue

        if position == -1:
            new_stop = close[i] + atr[i] * p["atr_factor"]
            trail_stop = min(trail_stop, new_stop) if not np.isnan(trail_stop) else new_stop
            if close[i] > trail_stop:
                position = 0
                trail_stop = np.nan
                signals[i] = 0
                continue
            signals[i] = -1
            continue

        # ─── Flat: look for inside candle setup ───
        # Track inside bar clusters
        if is_inside[i]:
            if not in_inside_zone:
                # First inside bar — record the mother candle
                mother_high = high[i - 1]
                mother_low = low[i - 1]
                in_inside_zone = True
                inside_count = 1
            else:
                inside_count += 1
            signals[i] = 0
            continue

        # Not inside — check if we just came out of an inside zone
        if in_inside_zone:
            in_inside_zone = False

            # SMA proximity check
            sma_dist_pct = abs(close[i] - sma[i]) / sma[i] * 100
            near_sma = sma_dist_pct <= p["sma_proximity_pct"]

            # SMA direction check
            sma_rising = sma[i] > sma[i - 1] if p["require_sma_direction"] else True
            sma_falling = sma[i] < sma[i - 1] if p["require_sma_direction"] else True

            # Fired UP
            if p["allow_long"] and close[i] > mother_high and near_sma and sma_rising:
                position = 1
                trail_stop = close[i] - atr[i] * p["atr_factor"]
                signals[i] = 1
                continue

            # Fired DOWN
            if p["allow_short"] and close[i] < mother_low and near_sma and sma_falling:
                position = -1
                trail_stop = close[i] + atr[i] * p["atr_factor"]
                signals[i] = -1
                continue

        signals[i] = 0

    result["signal"] = signals
    result["sma50"] = sma
    result["atr_ic"] = atr
    return result


INSIDE_CANDLE_STRATEGIES = {
    "inside_candle": {
        "fn": strategy_inside_candle,
        "name": "Inside Candle Breakout",
        "timeframes": "all",
        "description": "Inside bar at 50 SMA → breakout entry, ATR trailing stop exit. No MOXIE.",
    },
}

STRATEGIES.update(INSIDE_CANDLE_STRATEGIES)


# ═══════════════════════════════════════════════════════════════════════════
# S11: MOXIE FADE — Short when price is above 50 SMA but MOXIE is negative
# Entry: 8 EMA crosses below 21 EMA (confirms pullback)
# Exit: 8 EMA crosses above 21 EMA (momentum returns)
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_fade(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S11: MOXIE Fade — short strength when momentum diverges from price.

    Setup: Price > 50 SMA (structurally bullish) BUT MOXIE < 0 (momentum bearish).
    This divergence suggests the trend is losing steam and a pullback is likely.

    Entry Short: 8 EMA crosses below 21 EMA (confirms the fade is underway)
    Exit Short: 8 EMA crosses above 21 EMA (pullback is over)

    Short-only strategy — we're fading strength, not riding trends.
    """
    p = {
        "fast_ema": 8,
        "slow_ema": 21,
        "stop_loss_pct": 5.0,
        "take_profit_pct": 15.0,
        **(params or {}),
    }
    result = df.copy()
    close_col = "Close" if "Close" in result.columns else "close"
    close = result[close_col].values
    n = len(close)

    moxie = result["moxie"].values
    above_sma = result["price_above_sma50"].values

    # Calculate 8 EMA and 21 EMA on chart timeframe
    fast_period = p["fast_ema"]
    slow_period = p["slow_ema"]

    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    if n > slow_period:
        ema_fast[fast_period - 1] = np.mean(close[:fast_period])
        ema_slow[slow_period - 1] = np.mean(close[:slow_period])

        k_fast = 2.0 / (fast_period + 1)
        k_slow = 2.0 / (slow_period + 1)

        for i in range(fast_period, n):
            ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)

        for i in range(slow_period, n):
            ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    result["ema8"] = ema_fast
    result["ema21"] = ema_slow

    # Generate signals
    signals = np.zeros(n)
    position = 0  # 0=flat, -1=short
    entry_price = 0.0

    for i in range(slow_period + 1, n):
        if np.isnan(moxie[i]) or np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            signals[i] = 0
            continue

        fast_below = ema_fast[i] < ema_slow[i]
        fast_below_prev = ema_fast[i - 1] < ema_slow[i - 1]

        # ─── Exit logic ───
        if position == -1:
            # Stop loss
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0
                entry_price = 0.0
                signals[i] = 0
                continue
            # Take profit
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0
                entry_price = 0.0
                signals[i] = 0
                continue
            # EMA cross back up — exit short
            if not fast_below:
                position = 0
                entry_price = 0.0
                signals[i] = 0
                continue
            # Setup no longer valid (price dropped below SMA or MOXIE turned positive)
            # Stay in trade — EMA exit handles it
            signals[i] = -1
            continue

        # ─── Entry logic ───
        # Setup: price above 50 SMA AND MOXIE negative
        setup_valid = bool(above_sma[i]) and moxie[i] < 0

        # Trigger: 8 EMA is below 21 EMA (fade confirmed)
        # We allow entry anytime during the fade, not just the exact cross bar,
        # because weekly MOXIE is slow and the cross often precedes the setup.
        if setup_valid and fast_below:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


MOXIE_FADE_STRATEGIES = {
    "moxie_fade": {
        "fn": strategy_moxie_fade,
        "name": "S11: MOXIE Fade",
        "timeframes": "all",
        "description": "Short when price>SMA50 but MOXIE<0, on 8/21 EMA cross down. Exit on EMA cross up.",
    },
}

STRATEGIES.update(MOXIE_FADE_STRATEGIES)


# ═══════════════════════════════════════════════════════════════════════════
# S11v2: MOXIE FADE + Slope Filter — only short when MOXIE is falling
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_fade_v2_slope(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S11v2: MOXIE Fade + Slope Filter.
    Same as S11 but adds: MOXIE must be falling (slope < 0) to enter.
    Filters out entries where MOXIE is negative but recovering.
    """
    p = {
        "fast_ema": 8,
        "slow_ema": 21,
        "stop_loss_pct": 5.0,
        "take_profit_pct": 15.0,
        **(params or {}),
    }
    result = df.copy()
    close_col = "Close" if "Close" in result.columns else "close"
    close = result[close_col].values
    n = len(close)

    moxie = result["moxie"].values
    rising = result["moxie_rising"].values
    above_sma = result["price_above_sma50"].values

    fast_period = p["fast_ema"]
    slow_period = p["slow_ema"]
    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    if n > slow_period:
        ema_fast[fast_period - 1] = np.mean(close[:fast_period])
        ema_slow[slow_period - 1] = np.mean(close[:slow_period])
        k_fast = 2.0 / (fast_period + 1)
        k_slow = 2.0 / (slow_period + 1)
        for i in range(fast_period, n):
            ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)
        for i in range(slow_period, n):
            ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    signals = np.zeros(n)
    position = 0
    entry_price = 0.0

    for i in range(slow_period + 1, n):
        if np.isnan(moxie[i]) or np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            signals[i] = 0
            continue

        fast_below = ema_fast[i] < ema_slow[i]

        if position == -1:
            if p["stop_loss_pct"] > 0 and close[i] >= entry_price * (1 + p["stop_loss_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            if p["take_profit_pct"] > 0 and close[i] <= entry_price * (1 - p["take_profit_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            if not fast_below:
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            signals[i] = -1
            continue

        # Setup: price > SMA50, MOXIE < 0, AND MOXIE is falling
        setup_valid = bool(above_sma[i]) and moxie[i] < 0 and not bool(rising[i])

        if setup_valid and fast_below:
            position = -1
            entry_price = close[i]
            signals[i] = -1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


# ═══════════════════════════════════════════════════════════════════════════
# S11v3: MOXIE FADE + Tight Stop — same as S11 but 3% stop loss
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_fade_v3_tight(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S11v3: MOXIE Fade + Tight Stop (3% SL instead of 5%).
    Cuts losers faster since we're shorting against the trend.
    """
    override = {"stop_loss_pct": 3.0, "take_profit_pct": 15.0}
    override.update(params or {})
    return strategy_moxie_fade(df, override)


# ═══════════════════════════════════════════════════════════════════════════
# S11v4: MOXIE TREND RIDE — LONG when price > SMA50 + MOXIE > 0 + EMA cross up
# (Flipped version — ride the trend instead of fading it)
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_trend_ride(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S11v4: MOXIE Trend Ride — long when everything aligns bullish.

    Setup: Price > 50 SMA (structurally bullish) AND MOXIE > 0 (momentum bullish).
    Entry Long: 8 EMA is above 21 EMA (trend confirmed)
    Exit Long: 8 EMA crosses below 21 EMA (momentum fading)

    Long-only strategy — riding the trend when structure + momentum + EMA agree.
    """
    p = {
        "fast_ema": 8,
        "slow_ema": 21,
        "stop_loss_pct": 5.0,
        "take_profit_pct": 15.0,
        **(params or {}),
    }
    result = df.copy()
    close_col = "Close" if "Close" in result.columns else "close"
    close = result[close_col].values
    n = len(close)

    moxie = result["moxie"].values
    above_sma = result["price_above_sma50"].values

    fast_period = p["fast_ema"]
    slow_period = p["slow_ema"]
    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    if n > slow_period:
        ema_fast[fast_period - 1] = np.mean(close[:fast_period])
        ema_slow[slow_period - 1] = np.mean(close[:slow_period])
        k_fast = 2.0 / (fast_period + 1)
        k_slow = 2.0 / (slow_period + 1)
        for i in range(fast_period, n):
            ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)
        for i in range(slow_period, n):
            ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    result["ema8"] = ema_fast
    result["ema21"] = ema_slow

    signals = np.zeros(n)
    position = 0
    entry_price = 0.0

    for i in range(slow_period + 1, n):
        if np.isnan(moxie[i]) or np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            signals[i] = 0
            continue

        fast_above = ema_fast[i] > ema_slow[i]

        # ─── Exit logic ───
        if position == 1:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            # EMA cross down — exit long
            if not fast_above:
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            signals[i] = 1
            continue

        # ─── Entry logic ───
        # Setup: price > SMA50 AND MOXIE > 0 (full trend alignment)
        setup_valid = bool(above_sma[i]) and moxie[i] > 0

        # Trigger: 8 EMA above 21 EMA (trend confirmed)
        if setup_valid and fast_above:
            position = 1
            entry_price = close[i]
            signals[i] = 1
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


S11_VARIANT_STRATEGIES = {
    "moxie_fade_v2_slope": {
        "fn": strategy_moxie_fade_v2_slope,
        "name": "S11v2: MOXIE Fade + Slope",
        "timeframes": "all",
        "description": "S11 + MOXIE must be falling to enter short. Filters recovering momentum.",
    },
    "moxie_fade_v3_tight": {
        "fn": strategy_moxie_fade_v3_tight,
        "name": "S11v3: MOXIE Fade + Tight SL",
        "timeframes": "all",
        "description": "S11 with 3% stop loss instead of 5%. Cuts losers faster.",
    },
    "moxie_trend_ride": {
        "fn": strategy_moxie_trend_ride,
        "name": "S11v4: MOXIE Trend Ride",
        "timeframes": "all",
        "description": "LONG when price>SMA50, MOXIE>0, EMA8>EMA21. Rides the trend.",
    },
}

STRATEGIES.update(S11_VARIANT_STRATEGIES)


# ═══════════════════════════════════════════════════════════════════════════
# S12: MOXIE REVERSAL CATCH — Long when price < 50 SMA but MOXIE > 0
# Momentum is leading price recovery. EMA cross confirms.
# Tracks 200 SMA relationship for future filtering.
# ═══════════════════════════════════════════════════════════════════════════

def strategy_moxie_reversal(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S12: MOXIE Reversal Catch.

    Setup: Price < 50 SMA (structurally weak) BUT MOXIE > 0 (momentum turning bullish).
    Momentum is leading — price hasn't caught up yet. Catching the early reversal.

    Entry Long: 8 EMA crosses above 21 EMA (confirms reversal underway)
    Exit Long: 8 EMA crosses below 21 EMA (reversal failed or played out)

    Also tracks price vs 200 SMA for each trade for analysis.
    """
    p = {
        "fast_ema": 8,
        "slow_ema": 21,
        "sma200_period": 200,
        "stop_loss_pct": 5.0,
        "take_profit_pct": 15.0,
        **(params or {}),
    }
    result = df.copy()
    close_col = "Close" if "Close" in result.columns else "close"
    close = result[close_col].values
    n = len(close)

    moxie = result["moxie"].values
    above_sma = result["price_above_sma50"].values

    # Calculate 8 EMA and 21 EMA
    fast_period = p["fast_ema"]
    slow_period = p["slow_ema"]
    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    if n > slow_period:
        ema_fast[fast_period - 1] = np.mean(close[:fast_period])
        ema_slow[slow_period - 1] = np.mean(close[:slow_period])
        k_fast = 2.0 / (fast_period + 1)
        k_slow = 2.0 / (slow_period + 1)
        for i in range(fast_period, n):
            ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)
        for i in range(slow_period, n):
            ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    # Calculate 200 SMA for tracking
    sma200_period = p["sma200_period"]
    sma200 = np.full(n, np.nan)
    for i in range(sma200_period - 1, n):
        sma200[i] = np.mean(close[i - sma200_period + 1:i + 1])

    result["ema8"] = ema_fast
    result["ema21"] = ema_slow
    result["sma200"] = sma200
    result["price_above_sma200"] = close > sma200

    # Generate signals
    signals = np.zeros(n)
    position = 0
    entry_price = 0.0
    dip_flagged = False  # Set when price dips below SMA50 while MOXIE > 0

    for i in range(max(slow_period + 1, sma200_period), n):
        if np.isnan(moxie[i]) or np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            signals[i] = 0
            continue

        fast_above = ema_fast[i] > ema_slow[i]
        fast_above_prev = ema_fast[i - 1] > ema_slow[i - 1]

        # ─── Exit logic ───
        if position == 1:
            if p["stop_loss_pct"] > 0 and close[i] <= entry_price * (1 - p["stop_loss_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            if p["take_profit_pct"] > 0 and close[i] >= entry_price * (1 + p["take_profit_pct"] / 100):
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            # EMA cross down — exit long
            if not fast_above:
                position = 0; entry_price = 0.0; signals[i] = 0; continue
            signals[i] = 1
            continue

        # ─── Setup: sequential conditions ───
        # Step 1: Flag when price dips below SMA50 while MOXIE > 0
        if not bool(above_sma[i]) and moxie[i] > 0:
            dip_flagged = True

        # Reset flag only if MOXIE goes decisively negative (below threshold)
        # Small negative values like -0.1 are noise — don't kill the setup
        moxie_reset_threshold = p.get("moxie_reset_threshold", -1.0)
        if moxie[i] < moxie_reset_threshold:
            dip_flagged = False

        # Step 2: Enter on 8 EMA crossing above 21 EMA after dip was flagged
        ema_cross_up = fast_above and not fast_above_prev

        if dip_flagged and ema_cross_up:
            position = 1
            entry_price = close[i]
            signals[i] = 1
            dip_flagged = False  # Reset after entry
            continue

        signals[i] = 0

    result["signal"] = signals
    return result


def strategy_moxie_reversal_ema_only(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S12b: Same entry as S12 but exit ONLY on 8 EMA crossing below 21 EMA.
    No stop loss, no take profit — pure EMA exit.
    """
    override = {"stop_loss_pct": 0.0, "take_profit_pct": 0.0}
    override.update(params or {})
    return strategy_moxie_reversal(df, override)


S12_STRATEGIES = {
    "moxie_reversal": {
        "fn": strategy_moxie_reversal,
        "name": "S12a: Reversal (SL/TP)",
        "timeframes": "all",
        "description": "LONG on dip<SMA50 + MOXIE>0 + EMA8 cross up. Exit: EMA cross down OR 5% SL OR 15% TP.",
    },
    "moxie_reversal_ema_only": {
        "fn": strategy_moxie_reversal_ema_only,
        "name": "S12b: Reversal (EMA exit only)",
        "timeframes": "all",
        "description": "Same entry as S12a but exit ONLY on 8 EMA crossing below 21 EMA. No SL/TP.",
    },
}

STRATEGIES.update(S12_STRATEGIES)


# ═══════════════════════════════════════════════════════════════════════════
# S13: INSIDE CANDLE BREAKOUT
# ═══════════════════════════════════════════════════════════════════════════

def strategy_inside_candle_breakout(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S13: Inside Candle Breakout.

    Logic:
    1. Detect inside candle (close within prior candle's body)
    2. Mark the body high/low of the inside candle as breakout levels
    3. Next bar(s): long if price breaks above inside body high,
                    short if price breaks below inside body low
    4. Exit: flip on opposite signal (no other exit yet)

    Detection mode is "Close Inside Body" by default.
    Breakout levels are the body (open/close) of the inside candle, not wicks.
    """
    p = params or {}
    mode = p.get("detection_mode", "close_inside_body")
    use_wicks_for_levels = p.get("use_wicks_for_levels", False)
    # How many bars after inside candle the breakout is valid
    breakout_window = p.get("breakout_window", 5)
    # Optional: only trade during cash hours (for futures)
    cash_only = p.get("cash_only", False)

    result = df.copy()
    close = result["Close"].values if "Close" in result.columns else result["close"].values
    open_ = result["Open"].values if "Open" in result.columns else result["open"].values
    high = result["High"].values if "High" in result.columns else result["high"].values
    low = result["Low"].values if "Low" in result.columns else result["low"].values

    n = len(result)
    signals = np.zeros(n)

    position = 0  # 0=flat, 1=long, -1=short
    breakout_high = np.nan
    breakout_low = np.nan
    bars_since_inside = 999

    for i in range(1, n):
        # Optional cash-hours filter (9:30-16:00 ET = 14:30-21:00 UTC)
        if cash_only and hasattr(result.index, 'hour'):
            h = result.index[i].hour
            m = result.index[i].minute
            utc_minutes = h * 60 + m
            # 14:30 UTC = 9:30 ET, 21:00 UTC = 16:00 ET
            if utc_minutes < 14 * 60 + 30 or utc_minutes >= 21 * 60:
                signals[i] = position
                continue

        # Previous candle body
        prev_body_top = max(open_[i - 1], close[i - 1])
        prev_body_bot = min(open_[i - 1], close[i - 1])

        # Current candle body
        cur_body_top = max(open_[i], close[i])
        cur_body_bot = min(open_[i], close[i])

        # Detect inside candle
        is_inside = False
        if mode == "body_inside_body":
            is_inside = cur_body_top <= prev_body_top and cur_body_bot >= prev_body_bot
        elif mode == "wick_inside_wick":
            is_inside = high[i] <= high[i - 1] and low[i] >= low[i - 1]
        else:  # close_inside_body (default)
            is_inside = close[i] <= prev_body_top and close[i] >= prev_body_bot

        if is_inside:
            # Set breakout levels from the inside candle
            if use_wicks_for_levels:
                breakout_high = high[i]
                breakout_low = low[i]
            else:
                breakout_high = cur_body_top
                breakout_low = cur_body_bot
            bars_since_inside = 0
            signals[i] = position
            continue

        bars_since_inside += 1

        # Check for breakout if we have valid levels and within window
        if not np.isnan(breakout_high) and bars_since_inside <= breakout_window:
            # Long breakout: price breaks above inside candle body high
            if high[i] > breakout_high and position != 1:
                position = 1
                signals[i] = 1
                # Don't invalidate levels — allow flip if price reverses
                continue

            # Short breakout: price breaks below inside candle body low
            if low[i] < breakout_low and position != -1:
                position = -1
                signals[i] = -1
                continue

        # Outside breakout window — go flat if still holding
        if bars_since_inside > breakout_window and position != 0:
            position = 0
            signals[i] = 0
            breakout_high = np.nan
            breakout_low = np.nan
            continue

        signals[i] = position

    result["signal"] = signals
    return result


S13_STRATEGIES = {
    "inside_candle_breakout": {
        "fn": strategy_inside_candle_breakout,
        "name": "S13: Inside Candle Breakout",
        "timeframes": "intraday",
        "description": "Long on break above inside candle body high, short on break below body low. Flip on opposite signal.",
    },
}


# ═══════════════════════════════════════════════════════════════════════════
# STRATEGY S14: EMA 8/21 Cross + MOXIE Regime Conviction
#
# Core idea: EMA 8/21 cross is the entry/exit trigger.
# MOXIE is the prerequisite — gates which direction is allowed.
#
# Eligibility rule: When EMA flips, look at the PREVIOUS opposite EMA flip
# period. If MOXIE stayed in the trade's regime (positive for longs,
# negative for shorts) the ENTIRE time, the trade qualifies.
#
# S14a "Wait": If MOXIE is currently against at the cross, wait for
#              the next HTF MOXIE close to confirm before entering.
# S14b "Enter": Enter immediately on the cross. If the next HTF MOXIE
#               close is still against, exit.
# ═══════════════════════════════════════════════════════════════════════════


def _build_ema_flips(close, fast=8, slow=21):
    """Calculate EMA 8/21 and return flip periods."""
    n = len(close)
    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    if n <= slow:
        return ema_fast, ema_slow, []

    ema_fast[fast - 1] = np.mean(close[:fast])
    ema_slow[slow - 1] = np.mean(close[:slow])
    k_fast = 2.0 / (fast + 1)
    k_slow = 2.0 / (slow + 1)

    for i in range(fast, n):
        ema_fast[i] = close[i] * k_fast + ema_fast[i - 1] * (1 - k_fast)
    for i in range(slow, n):
        ema_slow[i] = close[i] * k_slow + ema_slow[i - 1] * (1 - k_slow)

    # Build flip periods
    flips = []
    current_dir = None
    start = slow
    for i in range(slow, n):
        if np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]):
            continue
        d = "long" if ema_fast[i] > ema_slow[i] else "short"
        if d != current_dir:
            if current_dir is not None:
                flips.append({"start": start, "end": i - 1, "dir": current_dir})
            current_dir = d
            start = i
    if current_dir:
        flips.append({"start": start, "end": n - 1, "dir": current_dir})

    return ema_fast, ema_slow, flips


def _check_regime_conviction(moxie, flip, required_regime):
    """
    Check if MOXIE stayed in the required regime for the entire flip period.
    required_regime: 'pos' or 'neg'
    Returns True if MOXIE stayed in regime the whole time.
    """
    vals = moxie[flip["start"]:flip["end"] + 1]
    valid = [m for m in vals if not np.isnan(m)]
    if not valid:
        return False
    if required_regime == "pos":
        return all(m > 0 for m in valid)
    else:
        return all(m < 0 for m in valid)


def strategy_s14a_wait(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S14a: EMA 8/21 Cross + MOXIE Regime — Wait for Confirmation.

    Entry LONG:  EMA8 crosses above EMA21 + previous short flip had MOXIE > 0
                 entire time. If MOXIE is negative at cross, wait for next HTF
                 close where MOXIE > 0, then enter.
    Entry SHORT: EMA8 crosses below EMA21 + previous long flip had MOXIE < 0
                 entire time. If MOXIE is positive at cross, wait for next HTF
                 close where MOXIE < 0, then enter.
    Exit:        EMA8 crosses back (opposite cross).
    """
    p = {"fast_ema": 8, "slow_ema": 21, **(params or {})}
    result = df.copy()
    close = result["Close"].values
    moxie = result["moxie"].values
    n = len(close)

    ema_fast, ema_slow, flips = _build_ema_flips(close, p["fast_ema"], p["slow_ema"])
    result["ema_fast"] = ema_fast
    result["ema_slow"] = ema_slow

    signals = np.zeros(n)
    position = 0
    pending_dir = None     # 'long' or 'short' — waiting for MOXIE confirmation
    pending_since = -1

    for fi in range(1, len(flips)):
        curr = flips[fi]
        prev = flips[fi - 1]
        entry_bar = curr["start"]
        exit_bar = flips[fi + 1]["start"] if fi + 1 < len(flips) else curr["end"]

        if curr["dir"] == "long":
            # Check: MOXIE positive entire previous short flip?
            if not _check_regime_conviction(moxie, prev, "pos"):
                continue  # skip

            # Find entry point: first bar where MOXIE > 0
            actual_entry = None
            for i in range(entry_bar, min(exit_bar, n)):
                if not np.isnan(moxie[i]) and moxie[i] > 0:
                    actual_entry = i
                    break

            if actual_entry is not None:
                for i in range(actual_entry, min(exit_bar, n)):
                    signals[i] = 1

        elif curr["dir"] == "short":
            # Check: MOXIE negative entire previous long flip?
            if not _check_regime_conviction(moxie, prev, "neg"):
                continue  # skip

            # Find entry point: first bar where MOXIE < 0
            actual_entry = None
            for i in range(entry_bar, min(exit_bar, n)):
                if not np.isnan(moxie[i]) and moxie[i] < 0:
                    actual_entry = i
                    break

            if actual_entry is not None:
                for i in range(actual_entry, min(exit_bar, n)):
                    signals[i] = -1

    result["signal"] = signals
    return result


def strategy_s14b_enter(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S14b: EMA 8/21 Cross + MOXIE Regime — Enter Immediately, Validate Next Close.

    Entry LONG:  EMA8 crosses above EMA21 + previous short flip had MOXIE > 0
                 entire time. Enter immediately on the cross.
                 If next HTF MOXIE close is still negative, exit.
    Entry SHORT: EMA8 crosses below EMA21 + previous long flip had MOXIE < 0
                 entire time. Enter immediately.
                 If next HTF MOXIE close is still positive, exit.
    Exit:        EMA8 crosses back OR MOXIE fails to confirm on next HTF close.
    """
    p = {"fast_ema": 8, "slow_ema": 21, **(params or {})}
    result = df.copy()
    close = result["Close"].values
    moxie = result["moxie"].values
    moxie_prev = result["moxie_prev"].values
    n = len(close)

    ema_fast, ema_slow, flips = _build_ema_flips(close, p["fast_ema"], p["slow_ema"])
    result["ema_fast"] = ema_fast
    result["ema_slow"] = ema_slow

    signals = np.zeros(n)

    for fi in range(1, len(flips)):
        curr = flips[fi]
        prev = flips[fi - 1]
        entry_bar = curr["start"]
        exit_bar = flips[fi + 1]["start"] if fi + 1 < len(flips) else curr["end"]

        if curr["dir"] == "long":
            if not _check_regime_conviction(moxie, prev, "pos"):
                continue

            # Enter immediately
            signals[entry_bar] = 1
            exited = False
            for i in range(entry_bar + 1, min(exit_bar, n)):
                # Check if MOXIE changed (new HTF close) and is still negative
                if (not np.isnan(moxie[i]) and not np.isnan(moxie_prev[i])
                        and moxie[i] != moxie_prev[i]  # new HTF bar closed
                        and moxie[i] < 0):
                    # MOXIE confirmed negative on next close — exit
                    signals[i] = 0
                    exited = True
                    break
                signals[i] = 1

            # If we didn't exit early, position runs until EMA cross back

        elif curr["dir"] == "short":
            if not _check_regime_conviction(moxie, prev, "neg"):
                continue

            # Enter immediately
            signals[entry_bar] = -1
            exited = False
            for i in range(entry_bar + 1, min(exit_bar, n)):
                # Check if MOXIE changed and is still positive
                if (not np.isnan(moxie[i]) and not np.isnan(moxie_prev[i])
                        and moxie[i] != moxie_prev[i]
                        and moxie[i] > 0):
                    signals[i] = 0
                    exited = True
                    break
                signals[i] = -1

    result["signal"] = signals
    return result


def _check_regime_conviction_relaxed(moxie, flip, required_regime, tolerance=3.0):
    """
    Relaxed conviction: allow MOXIE to dip slightly past zero.
    For 'pos' regime: MOXIE must stay above -tolerance (instead of > 0).
    For 'neg' regime: MOXIE must stay below +tolerance (instead of < 0).
    """
    vals = moxie[flip["start"]:flip["end"] + 1]
    valid = [m for m in vals if not np.isnan(m)]
    if not valid:
        return False
    if required_regime == "pos":
        return all(m > -tolerance for m in valid)
    else:
        return all(m < tolerance for m in valid)


def _check_regime_conviction_consecutive(moxie, flip, required_regime, max_consecutive=1):
    """
    Consecutive-weeks conviction: only disqualify if MOXIE was against
    the regime for more than max_consecutive HTF closes in a row.
    1 week dip below zero = OK. 2+ consecutive = disqualified.

    We check using MOXIE changes (each unique value = one HTF close).
    """
    vals = moxie[flip["start"]:flip["end"] + 1]
    valid = [m for m in vals if not np.isnan(m)]
    if not valid:
        return False

    # Deduplicate to get HTF close values (MOXIE is forward-filled,
    # so consecutive identical values = same HTF bar)
    htf_closes = []
    prev = None
    for m in valid:
        if m != prev:
            htf_closes.append(m)
            prev = m

    # Count consecutive bars against regime
    against_count = 0
    for m in htf_closes:
        if required_regime == "pos" and m <= 0:
            against_count += 1
            if against_count > max_consecutive:
                return False
        elif required_regime == "neg" and m >= 0:
            against_count += 1
            if against_count > max_consecutive:
                return False
        else:
            against_count = 0

    return True


def strategy_s14c_relaxed(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S14c: EMA 8/21 Cross + MOXIE Regime — Relaxed Threshold.

    Same as S14a but allows MOXIE to dip slightly past zero (tolerance param).
    Default tolerance=3: for longs, MOXIE must stay above -3 (not strictly > 0).
    """
    p = {"fast_ema": 8, "slow_ema": 21, "tolerance": 3.0, **(params or {})}
    result = df.copy()
    close = result["Close"].values
    moxie = result["moxie"].values
    n = len(close)

    ema_fast, ema_slow, flips = _build_ema_flips(close, p["fast_ema"], p["slow_ema"])
    result["ema_fast"] = ema_fast
    result["ema_slow"] = ema_slow

    signals = np.zeros(n)

    for fi in range(1, len(flips)):
        curr = flips[fi]
        prev = flips[fi - 1]
        entry_bar = curr["start"]
        exit_bar = flips[fi + 1]["start"] if fi + 1 < len(flips) else curr["end"]

        if curr["dir"] == "long":
            if not _check_regime_conviction_relaxed(moxie, prev, "pos", p["tolerance"]):
                continue
            for i in range(entry_bar, min(exit_bar, n)):
                signals[i] = 1

        elif curr["dir"] == "short":
            if not _check_regime_conviction_relaxed(moxie, prev, "neg", p["tolerance"]):
                continue
            for i in range(entry_bar, min(exit_bar, n)):
                signals[i] = -1

    result["signal"] = signals
    return result


def strategy_s14d_consecutive(df: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    S14d: EMA 8/21 Cross + MOXIE Regime — Consecutive Weeks Rule.

    Same as S14a but allows 1 HTF close against regime. Only disqualifies
    if MOXIE was against for 2+ consecutive HTF closes.
    """
    p = {"fast_ema": 8, "slow_ema": 21, "max_consecutive": 1, **(params or {})}
    result = df.copy()
    close = result["Close"].values
    moxie = result["moxie"].values
    n = len(close)

    ema_fast, ema_slow, flips = _build_ema_flips(close, p["fast_ema"], p["slow_ema"])
    result["ema_fast"] = ema_fast
    result["ema_slow"] = ema_slow

    signals = np.zeros(n)

    for fi in range(1, len(flips)):
        curr = flips[fi]
        prev = flips[fi - 1]
        entry_bar = curr["start"]
        exit_bar = flips[fi + 1]["start"] if fi + 1 < len(flips) else curr["end"]

        if curr["dir"] == "long":
            if not _check_regime_conviction_consecutive(moxie, prev, "pos", p["max_consecutive"]):
                continue
            for i in range(entry_bar, min(exit_bar, n)):
                signals[i] = 1

        elif curr["dir"] == "short":
            if not _check_regime_conviction_consecutive(moxie, prev, "neg", p["max_consecutive"]):
                continue
            for i in range(entry_bar, min(exit_bar, n)):
                signals[i] = -1

    result["signal"] = signals
    return result


S14_STRATEGIES = {
    "s14a_ema_moxie_wait": {
        "fn": strategy_s14a_wait,
        "name": "S14a: EMA Cross + MOXIE Wait",
        "timeframes": "all",
        "description": "EMA 8/21 cross entry filtered by MOXIE regime conviction. Waits for MOXIE HTF close to confirm before entering.",
    },
    "s14b_ema_moxie_enter": {
        "fn": strategy_s14b_enter,
        "name": "S14b: EMA Cross + MOXIE Enter",
        "timeframes": "all",
        "description": "EMA 8/21 cross entry filtered by MOXIE regime conviction. Enters immediately, exits if next MOXIE HTF close is against.",
    },
    "s14c_ema_moxie_relaxed": {
        "fn": strategy_s14c_relaxed,
        "name": "S14c: EMA Cross + MOXIE Relaxed",
        "timeframes": "all",
        "description": "EMA 8/21 cross + MOXIE conviction with tolerance (allows small dips past zero). Default tolerance=3.",
    },
    "s14d_ema_moxie_consecutive": {
        "fn": strategy_s14d_consecutive,
        "name": "S14d: EMA Cross + MOXIE Consecutive",
        "timeframes": "all",
        "description": "EMA 8/21 cross + MOXIE conviction allowing 1 HTF close against regime. Disqualifies only on 2+ consecutive against.",
    },
}
STRATEGIES.update(S14_STRATEGIES)
