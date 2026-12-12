"""Four-way comparison of Color Flip + EOD strategy.

MODE 1 - REPAINT (TOS/TV style, ~80% WR):
  Color is based on CURRENT 15-min bar's final Moxie vs PREVIOUS 15-min bar's final Moxie.
  On historical data, you see the FINAL value at the START of the 15-min period.
  Entry: immediately on flip. THIS IS WHAT TOS/TV BACKTESTS DO.

MODE 2 - REPAINT + DELAYED ENTRY:
  Same signal as Mode 1, but you wait for the 15-min bar to close,
  then enter on the next 5-min bar's open.

MODE 3 - CONFIRMED (what we called "no-repaint"):
  Color is based on PREVIOUS CLOSED 15-min bar vs the one before it.
  You never see the current HTF bar's value. One full HTF bar behind.

MODE 4 - DEVELOPING (realistic live trading):
  Calculate Moxie using partial 15-min data (rebuilding the bar from 5-min closes).
  This simulates what TOS shows LIVE: updating every 5 minutes as the HTF bar forms.
  Entry: on the 5-min bar where the developing value flips.
"""
import os, datetime as dt
from pathlib import Path
import pandas as pd
import numpy as np
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

client = StockHistoricalDataClient(os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY"))

def fetch(sym, tf, start, end):
    r = StockBarsRequest(symbol_or_symbols=sym, timeframe=tf, start=start, end=end)
    df = client.get_stock_bars(r).df
    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel(0)
    df.index = pd.to_datetime(df.index)
    return df

def ema(s, p):
    return s.ewm(span=p, adjust=False).mean()

def moxie_from_close(close_series):
    ml = ema(close_series, 12) - ema(close_series, 26)
    sl = ema(ml, 9)
    return (ml - sl) * 3

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2024, 1, 1), dt.datetime(2025, 8, 29))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2023, 6, 1), dt.datetime(2025, 8, 29))

print(f"  5-min bars: {len(d5)}")
print(f"  15-min bars: {len(d15)}")

# 15-min Moxie
d15["moxie"] = moxie_from_close(d15["close"])
d15["moxie_prev"] = d15["moxie"].shift(1)

# CST conversion
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["time_cst"] = d5["cst"].dt.time
d5["date"] = d5["cst"].dt.date
d5["htf_bar"] = d5.index.floor("15min")
d5["is_htf_open"] = d5["htf_bar"] != d5["htf_bar"].shift(1)

# Session filter
session_start = dt.time(8, 30)
session_end = dt.time(15, 0)
d5["in_session"] = (d5["time_cst"] >= session_start) & (d5["time_cst"] < session_end)

# ─── MODE 1: REPAINT ───
# Each 5-min bar gets its 15-min period's FINAL moxie and the PREVIOUS period's FINAL moxie
# Color = current_htf_moxie > prev_htf_moxie (both final values, known at start of period)
d5["m1_cur"] = d15["moxie"].reindex(d5["htf_bar"]).values
d5["m1_prev"] = d15["moxie_prev"].reindex(d5["htf_bar"]).values
d5["m1_rising"] = d5["m1_cur"] > d5["m1_prev"]

# ─── MODE 3: CONFIRMED ───
# At each 5-min bar, you only see the PREVIOUS closed 15-min bar's moxie
# Color = prev_closed vs prev_prev_closed
d15["moxie_prev2"] = d15["moxie"].shift(2)
d5["m3_cur"] = d15["moxie_prev"].reindex(d5["htf_bar"]).values  # one bar back
d5["m3_prev"] = d15["moxie_prev2"].reindex(d5["htf_bar"]).values  # two bars back
d5["m3_rising"] = d5["m3_cur"] > d5["m3_prev"]

# ─── MODE 4: DEVELOPING ───
# Simulate TOS live behavior: recalculate 15-min Moxie using partial data
# Build a "developing 15-min close" from 5-min bars
# At each 5-min bar, the 15-min close = current 5-min close (latest within the period)
# Then recalculate Moxie on the developing 15-min series

# Create developing 15-min close: at each 5-min bar, take its close as the current 15-min close
# Build a series that looks like 15-min bars but updates every 5 minutes
print("Calculating developing Moxie (simulating TOS live)...")

# For each 5-min bar, build the "current" 15-min bar close (= this 5-min bar's close)
# Then combine with all previous CLOSED 15-min bars for EMA history
d5_sorted = d5.sort_index()

# Get all closed 15-min bars up to each point + current developing bar
# We need the full 15-min moxie series with the LAST bar being "developing"
# Efficient approach: for each 5-min bar, replace the current 15-min bar's close
# with this 5-min bar's close, recalculate moxie for just that bar

# Pre-compute: for each 15-min bar, get the EMA state just BEFORE that bar
# Then for each 5-min bar, compute moxie with the developing close

# Simpler approach: build a 15-min-resolution series where the last bar updates
# with each 5-min bar's close, then compute EMA-based moxie

developing_moxie = pd.Series(index=d5_sorted.index, dtype=float)

# Group 5-min bars by their 15-min period
groups = d5_sorted.groupby("htf_bar")

# Build the developing 15-min close series: at each 5-min bar, the "current"
# 15-min close is that 5-min bar's close
# We need to recalculate EMA on the full history up to that point

# For efficiency, use the closed 15-min bars + append developing bar
closed_15 = d15["close"].copy()

# Pre-calculate EMA states at each 15-min bar boundary using recursive approach
# EMA12, EMA26, Signal EMA9 - we need their values at each 15-min bar
# Then for developing bars, we can compute one-step-forward with the developing close

# Get EMA values at each closed 15-min bar
d15["ema12"] = ema(d15["close"], 12)
d15["ema26"] = ema(d15["close"], 26)
ml = d15["ema12"] - d15["ema26"]
d15["signal"] = ema(ml, 9)

# For developing: use previous bar's EMA state + current developing close
# EMA_new = alpha * close + (1-alpha) * EMA_prev
alpha12 = 2.0 / (12 + 1)
alpha26 = 2.0 / (26 + 1)
alpha9 = 2.0 / (9 + 1)

for htf_time, group in groups:
    # Get the previous closed 15-min bar's EMA values
    prev_bars = d15[d15.index < htf_time]
    if len(prev_bars) < 2:
        continue

    prev = prev_bars.iloc[-1]
    prev_ema12 = prev["ema12"]
    prev_ema26 = prev["ema26"]
    prev_macd = prev_ema12 - prev_ema26
    prev_signal = prev["signal"]

    for idx_5min in group.index:
        close_5 = d5_sorted.loc[idx_5min, "close"]
        # One-step EMA update with developing close
        dev_ema12 = alpha12 * close_5 + (1 - alpha12) * prev_ema12
        dev_ema26 = alpha26 * close_5 + (1 - alpha26) * prev_ema26
        dev_macd = dev_ema12 - dev_ema26
        dev_signal = alpha9 * dev_macd + (1 - alpha9) * prev_signal
        dev_moxie = (dev_macd - dev_signal) * 3
        developing_moxie[idx_5min] = dev_moxie

d5["m4_moxie"] = developing_moxie
d5["m4_rising"] = d5["m4_moxie"] > d5["m4_moxie"].shift(1)

# Skip warmup
d5 = d5[d5.index >= "2024-06-01"].copy()

def run_backtest(df, rising_col, moxie_col, mode_name, delay_to_htf_close=False):
    """Run Color Flip + EOD backtest."""
    trades = []
    position = 0
    entry_price = 0
    entry_time = None
    pending_signal = None

    rising = df[rising_col].values
    moxie_vals = df[moxie_col].values
    closes = df["close"].values
    opens = df["open"].values
    in_session = df["in_session"].values
    times_cst = df["time_cst"].values
    is_htf_open = df["is_htf_open"].values
    idx = df.index

    for i in range(1, len(df)):
        if pd.isna(rising[i]) or pd.isna(rising[i-1]) or pd.isna(moxie_vals[i]):
            continue

        cur_rising = bool(rising[i])
        prev_rising = bool(rising[i-1])

        flip_to_green = cur_rising and not prev_rising
        flip_to_red = not cur_rising and prev_rising
        above_zero = moxie_vals[i] > 0

        eod = times_cst[i] >= session_end

        # Exits
        if position == 1 and (flip_to_red or eod):
            pl = closes[i] - entry_price
            trades.append({"pl": pl, "dir": "LONG"})
            position = 0
            pending_signal = None
        elif position == -1 and (flip_to_green or eod):
            pl = entry_price - closes[i]
            trades.append({"pl": pl, "dir": "SHORT"})
            position = 0
            pending_signal = None

        if not in_session[i]:
            continue

        # Entries
        if delay_to_htf_close:
            if position == 0 and pending_signal is None:
                if above_zero and flip_to_green:
                    pending_signal = "LONG"
                elif not above_zero and flip_to_red:
                    pending_signal = "SHORT"
            if pending_signal and is_htf_open[i] and position == 0:
                entry_price = opens[i]
                entry_time = idx[i]
                position = 1 if pending_signal == "LONG" else -1
                pending_signal = None
        else:
            if position == 0:
                if above_zero and flip_to_green:
                    entry_price = closes[i]
                    entry_time = idx[i]
                    position = 1
                elif not above_zero and flip_to_red:
                    entry_price = closes[i]
                    entry_time = idx[i]
                    position = -1

    if not trades:
        return {"mode": mode_name, "trades": 0}

    pls = [t["pl"] for t in trades]
    wins = [p for p in pls if p > 0]
    losses = [p for p in pls if p <= 0]
    total = sum(pls)

    cum = 0
    peak = 0
    max_dd = 0
    for p in pls:
        cum += p
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)

    return {
        "mode": mode_name,
        "trades": len(trades),
        "wins": len(wins),
        "wr": 100 * len(wins) / len(trades) if trades else 0,
        "total_pl": total,
        "avg_pl": total / len(trades) if trades else 0,
        "avg_win": np.mean(wins) if wins else 0,
        "avg_loss": np.mean(losses) if losses else 0,
        "max_dd": max_dd,
    }

print("\nRunning 4 backtests...")

r1 = run_backtest(d5, "m1_rising", "m1_cur", "1. REPAINT (80% TOS/TV)")
r2 = run_backtest(d5, "m1_rising", "m1_cur", "2. REPAINT + DELAYED", delay_to_htf_close=True)
r3 = run_backtest(d5, "m3_rising", "m3_cur", "3. CONFIRMED (prev bar)")
r4 = run_backtest(d5, "m4_rising", "m4_moxie", "4. DEVELOPING (live TOS)")

results = [r1, r2, r3, r4]

print()
print("=" * 85)
print("4-WAY COMPARISON: Moxie Color Flip + EOD")
print("SPY 5-min | Cash Session 8:30-3:00 CST | Jun 2024 - Aug 2025")
print("=" * 85)
print()
print(f"{'':>28} {'1.REPAINT':>11} {'2.DELAYED':>11} {'3.CONFIRM':>11} {'4.DEVELOP':>11}")
print(f"{'':>28} {'(TOS/TV)':>11} {'(wait HTF)':>11} {'(prev bar)':>11} {'(live sim)':>11}")
print("-" * 75)

for label, key, fmt in [
    ("Trades", "trades", None),
    ("Win Rate", "wr", None),
    ("Total P/L", "total_pl", None),
    ("Avg P/L / Trade", "avg_pl", None),
    ("Avg Win", "avg_win", None),
    ("Avg Loss", "avg_loss", None),
    ("Win/Loss Ratio", None, None),
    ("Max Drawdown", "max_dd", None),
]:
    vals = []
    for r in results:
        if r["trades"] == 0:
            vals.append("---")
            continue
        if key is None:  # W/L ratio
            al = r["avg_loss"]
            vals.append(f"{abs(r['avg_win']/al):.2f}x" if al != 0 else "---")
        elif key == "trades":
            vals.append(f"{r[key]}")
        elif key == "wr":
            vals.append(f"{r[key]:.1f}%")
        else:
            vals.append(f"${r[key]:+.2f}")

    print(f"{label:>28} {vals[0]:>11} {vals[1]:>11} {vals[2]:>11} {vals[3]:>11}")

print()
print("WHAT EACH MODE IS:")
print("-" * 75)
print("1. REPAINT:    Sees current HTF bar's FINAL value at START of period.")
print("               Enters immediately. This is what TOS/TV backtests show.")
print("               NOT POSSIBLE in live trading.")
print()
print("2. DELAYED:    Same repainting signal, but waits for HTF bar to close")
print("               then enters on next 5-min bar open.")
print("               Still uses future data for the SIGNAL, just delays entry.")
print()
print("3. CONFIRMED:  Only sees PREVIOUS closed HTF bar. No future data at all.")
print("               Signal + entry both use stale data. One full HTF bar behind.")
print()
print("4. DEVELOPING: Simulates TOS LIVE behavior. Recalculates Moxie every")
print("               5-min bar using partial HTF data. No future data.")
print("               THIS IS WHAT YOU ACTUALLY SEE ON A LIVE TOS CHART.")
