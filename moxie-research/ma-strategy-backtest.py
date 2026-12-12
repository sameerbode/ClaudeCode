"""
MA Strategy Backtest — Turn findings into tradeable strategies

Strategies:
1. First Touch of 20 EMA Bounce — enter on first daily touch, trade the bounce
2. VWAP Mean Reversion — enter when extended >1 std from VWAP, exit on revert
3. 20 EMA Resistance Short — short when price hits 20 EMA from below in downtrend

Rules:
- Cash session only: 8:30-3:00 CST
- Entry on NEXT BAR OPEN after signal (no lookahead)
- All positions closed by 2:55 PM CST (EOD)
- Track P&L in dollars per share
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime


def fetch_and_prepare(symbol, period="60d"):
    """Fetch data and calculate all indicators."""
    print(f"Fetching {symbol} 5-min data...")
    df = yf.download(symbol, interval="5m", period=period, progress=False)
    df = df.droplevel(1, axis=1) if isinstance(df.columns, pd.MultiIndex) else df

    if len(df) == 0:
        return None

    df.index = df.index.tz_convert("US/Central")
    df = df.between_time("08:30", "14:55")

    # Indicators
    df["ema9"] = df["Close"].ewm(span=9, adjust=False).mean()
    df["ema20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["sma50"] = df["Close"].rolling(50).mean()
    df["sma200"] = df["Close"].rolling(200).mean()

    # EMA slopes
    df["ema20_slope"] = df["ema20"].diff()

    # VWAP per day
    if df["Volume"].sum() > 0:
        df["typical_price"] = (df["High"] + df["Low"] + df["Close"]) / 3
        df["cum_vol"] = df.groupby(df.index.date)["Volume"].cumsum()
        df["cum_tp_vol"] = df.groupby(df.index.date).apply(
            lambda g: (g["typical_price"] * g["Volume"]).cumsum()
        ).droplevel(0)
        df["vwap"] = df["cum_tp_vol"] / df["cum_vol"]

        # Rolling VWAP std (use last 78 bars = 1 day for std calculation)
        df["vwap_dist_pct"] = (df["Close"] - df["vwap"]) / df["vwap"] * 100
        df["vwap_std"] = df["vwap_dist_pct"].rolling(78, min_periods=20).std()
    else:
        df["vwap"] = np.nan
        df["vwap_dist_pct"] = np.nan
        df["vwap_std"] = np.nan

    # Drop warmup
    df = df.iloc[200:]
    print(f"  {len(df)} bars, {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    return df


def is_eod_bar(ts):
    """Check if this is the last tradeable bar (2:55 PM CST)."""
    return ts.hour == 14 and ts.minute == 55


def is_near_eod(ts):
    """No new entries after 2:30 PM CST — not enough time for trade to play out."""
    return ts.hour >= 14 and ts.minute >= 30


# =====================================================================
# STRATEGY 1: First Touch of 20 EMA Bounce
# =====================================================================
def strategy_first_touch_20ema(df):
    """
    Signal: First time price touches 20 EMA each day (within 0.05%).
    Entry: Next bar open, in the direction of the bounce.
    Stop: 0.15% against us.
    Target: 0.20% in our favor.
    EOD exit: Close at 2:55 PM if still open.
    """
    trades = []
    close = df["Close"].values
    opn = df["Open"].values
    high = df["High"].values
    low = df["Low"].values
    ema20 = df["ema20"].values
    dates = df.index

    days_seen = set()
    i = 0

    while i < len(df) - 1:
        day = dates[i].date()
        ts = dates[i]

        if np.isnan(ema20[i]) or day in days_seen or is_near_eod(ts):
            i += 1
            continue

        # Check for touch
        dist = abs(close[i] - ema20[i]) / ema20[i] * 100
        if dist > 0.05:
            i += 1
            continue

        # First touch of the day
        days_seen.add(day)

        # Determine direction: came from above = long bounce, from below = short bounce
        if i == 0:
            i += 1
            continue

        came_from_above = close[i-1] > ema20[i-1]

        # Entry on next bar open
        entry_idx = i + 1
        if entry_idx >= len(df):
            break

        entry_price = opn[entry_idx]
        entry_time = dates[entry_idx]
        direction = "LONG" if came_from_above else "SHORT"

        stop_pct = 0.15
        target_pct = 0.20

        if direction == "LONG":
            stop_price = entry_price * (1 - stop_pct / 100)
            target_price = entry_price * (1 + target_pct / 100)
        else:
            stop_price = entry_price * (1 + stop_pct / 100)
            target_price = entry_price * (1 - target_pct / 100)

        # Walk forward to find exit
        exit_price = None
        exit_reason = None
        exit_time = None

        for j in range(entry_idx, len(df)):
            if direction == "LONG":
                if low[j] <= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"
                    exit_time = dates[j]
                    break
                if high[j] >= target_price:
                    exit_price = target_price
                    exit_reason = "TARGET"
                    exit_time = dates[j]
                    break
            else:
                if high[j] >= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"
                    exit_time = dates[j]
                    break
                if low[j] <= target_price:
                    exit_price = target_price
                    exit_reason = "TARGET"
                    exit_time = dates[j]
                    break

            if is_eod_bar(dates[j]):
                exit_price = close[j]
                exit_reason = "EOD"
                exit_time = dates[j]
                break

        if exit_price is None:
            continue

        pnl = (exit_price - entry_price) if direction == "LONG" else (entry_price - exit_price)

        trades.append({
            "entry_time": entry_time,
            "exit_time": exit_time,
            "direction": direction,
            "entry_price": round(entry_price, 2),
            "exit_price": round(exit_price, 2),
            "pnl": round(pnl, 2),
            "exit_reason": exit_reason,
        })

        # Move past the trade
        i = j + 1 if exit_time else i + 1
        continue

    return pd.DataFrame(trades)


# =====================================================================
# STRATEGY 2: VWAP Mean Reversion
# =====================================================================
def strategy_vwap_reversion(df):
    """
    Signal: Price extends >1 std from VWAP.
    Entry: Next bar open, fade the extension (short if above, long if below).
    Stop: 0.20% further from VWAP (extension continues).
    Target: Price returns to within 0.3 std of VWAP.
    EOD exit: Close at 2:55 PM if still open.
    """
    trades = []
    close = df["Close"].values
    opn = df["Open"].values
    high = df["High"].values
    low = df["Low"].values
    vwap = df["vwap"].values
    vwap_dist = df["vwap_dist_pct"].values
    vwap_std = df["vwap_std"].values
    dates = df.index

    in_trade = False
    cooldown = 0
    i = 0

    while i < len(df) - 1:
        ts = dates[i]

        if cooldown > 0:
            cooldown -= 1
            i += 1
            continue

        if in_trade or np.isnan(vwap[i]) or np.isnan(vwap_std[i]) or is_near_eod(ts):
            i += 1
            continue

        # Check for extension
        if abs(vwap_dist[i]) <= vwap_std[i]:
            i += 1
            continue

        extended_above = vwap_dist[i] > 0
        direction = "SHORT" if extended_above else "LONG"

        # Entry on next bar open
        entry_idx = i + 1
        if entry_idx >= len(df):
            break

        entry_price = opn[entry_idx]
        entry_time = dates[entry_idx]

        stop_pct = 0.20
        if direction == "LONG":
            stop_price = entry_price * (1 - stop_pct / 100)
        else:
            stop_price = entry_price * (1 + stop_pct / 100)

        # Walk forward
        exit_price = None
        exit_reason = None
        exit_time = None

        for j in range(entry_idx, len(df)):
            # Check stop
            if direction == "LONG":
                if low[j] <= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"
                    exit_time = dates[j]
                    break
            else:
                if high[j] >= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"
                    exit_time = dates[j]
                    break

            # Check target: price back within 0.3 std of VWAP
            if not np.isnan(vwap[j]) and not np.isnan(vwap_std[j]):
                current_dist = abs(close[j] - vwap[j]) / vwap[j] * 100
                if current_dist <= 0.3 * vwap_std[j]:
                    exit_price = close[j]
                    exit_reason = "TARGET"
                    exit_time = dates[j]
                    break

            if is_eod_bar(dates[j]):
                exit_price = close[j]
                exit_reason = "EOD"
                exit_time = dates[j]
                break

        if exit_price is None:
            i += 1
            continue

        pnl = (exit_price - entry_price) if direction == "LONG" else (entry_price - exit_price)

        trades.append({
            "entry_time": entry_time,
            "exit_time": exit_time,
            "direction": direction,
            "entry_price": round(entry_price, 2),
            "exit_price": round(exit_price, 2),
            "pnl": round(pnl, 2),
            "exit_reason": exit_reason,
        })

        # Cooldown: skip 3 bars after trade to avoid re-entering same extension
        cooldown = 3
        i = j + 1 if exit_time else i + 1

    return pd.DataFrame(trades)


# =====================================================================
# STRATEGY 3: 20 EMA Resistance Short in Downtrend
# =====================================================================
def strategy_20ema_resist_short(df):
    """
    Signal: Price touches 20 EMA from below AND 20 EMA slope is negative (downtrend).
    Entry: Next bar open, SHORT.
    Stop: 0.15% above entry.
    Target: 0.25% below entry.
    EOD exit: Close at 2:55 PM if still open.
    """
    trades = []
    close = df["Close"].values
    opn = df["Open"].values
    high = df["High"].values
    low = df["Low"].values
    ema20 = df["ema20"].values
    ema20_slope = df["ema20_slope"].values
    dates = df.index

    cooldown = 0
    i = 1

    while i < len(df) - 1:
        ts = dates[i]

        if cooldown > 0:
            cooldown -= 1
            i += 1
            continue

        if np.isnan(ema20[i]) or is_near_eod(ts):
            i += 1
            continue

        # Touch from below + downtrend
        dist = abs(close[i] - ema20[i]) / ema20[i] * 100
        came_from_below = close[i-1] < ema20[i-1]
        slope_down = ema20_slope[i] < 0

        if dist > 0.05 or not came_from_below or not slope_down:
            i += 1
            continue

        # Entry on next bar open — SHORT
        entry_idx = i + 1
        if entry_idx >= len(df):
            break

        entry_price = opn[entry_idx]
        entry_time = dates[entry_idx]

        stop_pct = 0.15
        target_pct = 0.25

        stop_price = entry_price * (1 + stop_pct / 100)
        target_price = entry_price * (1 - target_pct / 100)

        exit_price = None
        exit_reason = None
        exit_time = None

        for j in range(entry_idx, len(df)):
            if high[j] >= stop_price:
                exit_price = stop_price
                exit_reason = "STOP"
                exit_time = dates[j]
                break
            if low[j] <= target_price:
                exit_price = target_price
                exit_reason = "TARGET"
                exit_time = dates[j]
                break
            if is_eod_bar(dates[j]):
                exit_price = close[j]
                exit_reason = "EOD"
                exit_time = dates[j]
                break

        if exit_price is None:
            i += 1
            continue

        pnl = entry_price - exit_price

        trades.append({
            "entry_time": entry_time,
            "exit_time": exit_time,
            "direction": "SHORT",
            "entry_price": round(entry_price, 2),
            "exit_price": round(exit_price, 2),
            "pnl": round(pnl, 2),
            "exit_reason": exit_reason,
        })

        cooldown = 6
        i = j + 1 if exit_time else i + 1

    return pd.DataFrame(trades)


# =====================================================================
# REPORTING
# =====================================================================
def print_strategy_report(name, trades_df):
    """Print strategy performance report."""
    print(f"\n{'='*65}")
    print(f"  {name}")
    print(f"{'='*65}")

    if len(trades_df) == 0:
        print("  No trades generated.")
        return

    total = len(trades_df)
    winners = trades_df[trades_df["pnl"] > 0]
    losers = trades_df[trades_df["pnl"] < 0]
    flat = trades_df[trades_df["pnl"] == 0]

    win_rate = len(winners) / total * 100
    total_pnl = trades_df["pnl"].sum()
    avg_pnl = trades_df["pnl"].mean()
    avg_win = winners["pnl"].mean() if len(winners) > 0 else 0
    avg_loss = losers["pnl"].mean() if len(losers) > 0 else 0
    profit_factor = abs(winners["pnl"].sum() / losers["pnl"].sum()) if len(losers) > 0 and losers["pnl"].sum() != 0 else float("inf")
    max_win = trades_df["pnl"].max()
    max_loss = trades_df["pnl"].min()

    # Max drawdown
    cumulative = trades_df["pnl"].cumsum()
    running_max = cumulative.cummax()
    drawdown = cumulative - running_max
    max_drawdown = drawdown.min()

    # Exit reasons
    exit_counts = trades_df["exit_reason"].value_counts()

    # Direction breakdown
    dir_counts = trades_df["direction"].value_counts()

    print(f"\n  SUMMARY")
    print(f"    Total trades:    {total}")
    print(f"    Winners:         {len(winners)} ({win_rate:.1f}%)")
    print(f"    Losers:          {len(losers)} ({len(losers)/total*100:.1f}%)")
    if len(flat) > 0:
        print(f"    Flat:            {len(flat)}")
    print(f"    Total P&L:       ${total_pnl:+.2f} per share")
    print(f"    Avg P&L/trade:   ${avg_pnl:+.2f}")
    print(f"    Avg winner:      ${avg_win:+.2f}")
    print(f"    Avg loser:       ${avg_loss:+.2f}")
    print(f"    Profit factor:   {profit_factor:.2f}")
    print(f"    Max winner:      ${max_win:+.2f}")
    print(f"    Max loser:       ${max_loss:+.2f}")
    print(f"    Max drawdown:    ${max_drawdown:.2f}")

    print(f"\n  EXIT REASONS")
    for reason, count in exit_counts.items():
        pnl_for_reason = trades_df[trades_df["exit_reason"] == reason]["pnl"]
        print(f"    {reason:<10} {count:>4} trades, P&L ${pnl_for_reason.sum():+.2f}, "
              f"WR {(pnl_for_reason > 0).mean()*100:.1f}%")

    print(f"\n  DIRECTION BREAKDOWN")
    for d, count in dir_counts.items():
        d_trades = trades_df[trades_df["direction"] == d]
        d_wr = (d_trades["pnl"] > 0).mean() * 100
        print(f"    {d:<10} {count:>4} trades, WR {d_wr:.1f}%, P&L ${d_trades['pnl'].sum():+.2f}")

    # Show first 10 and last 5 trades
    print(f"\n  RECENT TRADES (last 10)")
    print(f"    {'Entry Time':<22} {'Dir':<6} {'Entry':>8} {'Exit':>8} {'P&L':>8} {'Reason'}")
    for _, t in trades_df.tail(10).iterrows():
        print(f"    {str(t['entry_time'])[:19]:<22} {t['direction']:<6} ${t['entry_price']:>7.2f} ${t['exit_price']:>7.2f} ${t['pnl']:>+7.2f} {t['exit_reason']}")


# =====================================================================
# MAIN
# =====================================================================
print("=" * 65)
print("  MA STRATEGY BACKTEST")
print("  Cash session 8:30-3:00 CST | Next-bar-open entry | No lookahead")
print("=" * 65)

for symbol in ["SPY", "ES=F"]:
    df = fetch_and_prepare(symbol)
    if df is None or len(df) < 100:
        print(f"  Skipping {symbol}")
        continue

    label = "ES" if "ES" in symbol else symbol
    print(f"\n{'#'*65}")
    print(f"#  {label}")
    print(f"{'#'*65}")

    # Strategy 1: First Touch 20 EMA
    trades1 = strategy_first_touch_20ema(df)
    print_strategy_report(f"[{label}] First Touch of 20 EMA Bounce", trades1)

    # Strategy 2: VWAP Mean Reversion
    trades2 = strategy_vwap_reversion(df)
    print_strategy_report(f"[{label}] VWAP Mean Reversion", trades2)

    # Strategy 3: 20 EMA Resistance Short
    trades3 = strategy_20ema_resist_short(df)
    print_strategy_report(f"[{label}] 20 EMA Resistance Short (Downtrend)", trades3)

print(f"\n{'#'*65}")
print(f"#  DONE")
print(f"{'#'*65}")
