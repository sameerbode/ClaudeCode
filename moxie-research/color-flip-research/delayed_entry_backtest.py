"""Test Color Flip + EOD with delayed entry after HTF bar closes.

Three modes compared:
1. REPAINT:  Enter immediately on signal (future data, fake)
2. DELAYED:  Signal fires from repainting, but wait for HTF bar close to enter
3. CONFIRMED: Only use previous closed HTF bar (no future data at all)

All use the same exit logic: opposite color flip or EOD 3:00 PM CST.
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

def moxie_calc(df):
    c = df["close"]
    ml = ema(c, 12) - ema(c, 26)
    sl = ema(ml, 9)
    return (ml - sl) * 3

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2024, 1, 1), dt.datetime(2025, 8, 29))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2023, 6, 1), dt.datetime(2025, 8, 29))

print(f"  5-min bars: {len(d5)}")
print(f"  15-min bars: {len(d15)}")

# Calculate 15-min Moxie
d15["moxie"] = moxie_calc(d15)

# Convert to CST (UTC-6) for session filtering
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["time_cst"] = d5["cst"].dt.time
d5["date"] = d5["cst"].dt.date

# Identify which 15-min bar each 5-min bar belongs to
d5["htf_bar"] = d5.index.floor("15min")

# For each 5-min bar, determine if it's the FIRST bar of a new 15-min period
d5["is_htf_open"] = d5["htf_bar"] != d5["htf_bar"].shift(1)

# ─── MODE 1: REPAINT (current HTF bar's final Moxie, forward-filled) ───
# This is what repainting does: at 8:05, you see the 8:00-8:15 bar's FINAL value
repaint_moxie = d15[["moxie"]].copy()
# Reindex: each 5-min bar gets its 15-min bar's FINAL moxie
d5["moxie_repaint"] = repaint_moxie["moxie"].reindex(d5["htf_bar"]).values

# ─── MODE 2: CONFIRMED (previous closed HTF bar, shift by 1) ───
# At 8:00-8:14, you see the 7:45-8:00 bar's Moxie (one HTF bar behind)
d15["moxie_prev"] = d15["moxie"].shift(1)
d5["moxie_confirmed"] = d15[["moxie_prev"]].reindex(d5["htf_bar"]).values

# ─── Session filter: 8:30 AM - 3:00 PM CST ───
session_start = dt.time(8, 30)
session_end = dt.time(15, 0)
d5["in_session"] = (d5["time_cst"] >= session_start) & (d5["time_cst"] < session_end)

# Skip weekends and warmup
d5 = d5[d5.index >= "2024-06-01"]
d5 = d5.dropna(subset=["moxie_repaint", "moxie_confirmed"])

def run_backtest(df, moxie_col, mode_name, delay_to_htf_close=False):
    """Run Color Flip + EOD backtest.

    If delay_to_htf_close=True: signal fires from repainting data,
    but entry is delayed to the first 5-min bar of the NEXT HTF period.
    """
    trades = []
    position = 0  # 0=flat, 1=long, -1=short
    entry_price = 0
    entry_time = None
    pending_signal = None  # for delayed mode

    moxie = df[moxie_col].values
    closes = df["close"].values
    opens = df["open"].values
    in_session = df["in_session"].values
    times_cst = df["time_cst"].values
    is_htf_open = df["is_htf_open"].values
    dates = df["date"].values
    idx = df.index

    for i in range(1, len(df)):
        cur_moxie = moxie[i]
        prev_moxie = moxie[i-1]

        if pd.isna(cur_moxie) or pd.isna(prev_moxie):
            continue

        is_rising = cur_moxie > prev_moxie
        was_rising = moxie[i-1] > moxie[i-2] if i >= 2 and not pd.isna(moxie[i-2]) else None

        if was_rising is None:
            continue

        flip_to_green = is_rising and not was_rising
        flip_to_red = not is_rising and was_rising
        above_zero = cur_moxie > 0

        # EOD exit
        eod = times_cst[i] >= session_end

        # Exit logic
        if position == 1 and (flip_to_red or eod):
            pl = closes[i] - entry_price
            trades.append({"pl": pl, "direction": "LONG", "entry": entry_time, "exit": idx[i]})
            position = 0
        elif position == -1 and (flip_to_green or eod):
            pl = entry_price - closes[i]
            trades.append({"pl": pl, "direction": "SHORT", "entry": entry_time, "exit": idx[i]})
            position = 0

        if not in_session[i]:
            continue

        # Entry logic
        if delay_to_htf_close:
            # In delayed mode: detect signal, but wait for next HTF bar open
            if position == 0 and pending_signal is None:
                if above_zero and flip_to_green:
                    pending_signal = "LONG"
                elif not above_zero and flip_to_red:
                    pending_signal = "SHORT"

            # Execute pending signal when new HTF bar opens
            if pending_signal and is_htf_open[i] and position == 0:
                entry_price = opens[i]
                entry_time = idx[i]
                position = 1 if pending_signal == "LONG" else -1
                pending_signal = None
        else:
            # Normal mode: enter immediately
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
        if cum > peak:
            peak = cum
        dd = peak - cum
        if dd > max_dd:
            max_dd = dd

    return {
        "mode": mode_name,
        "trades": len(trades),
        "wins": len(wins),
        "wr": 100 * len(wins) / len(trades),
        "total_pl": total,
        "avg_pl": total / len(trades),
        "avg_win": np.mean(wins) if wins else 0,
        "avg_loss": np.mean(losses) if losses else 0,
        "max_dd": max_dd,
        "max_win": max(pls),
        "max_loss": min(pls),
    }

print()
print("Running backtests...")

r1 = run_backtest(d5, "moxie_repaint", "REPAINT (fake)")
r2 = run_backtest(d5, "moxie_repaint", "DELAYED (wait for HTF close)", delay_to_htf_close=True)
r3 = run_backtest(d5, "moxie_confirmed", "CONFIRMED (prev closed bar)")

print()
print("=" * 80)
print("COMPARISON: Repaint vs Delayed Entry vs Confirmed Only")
print("SPY 5-min | Color Flip + EOD | Cash Session 8:30-3:00 CST")
print("=" * 80)
print()

header = f"{'':>30} {'REPAINT':>12} {'DELAYED':>12} {'CONFIRMED':>12}"
print(header)
print(f"{'':>30} {'(fake)':>12} {'(wait HTF)':>12} {'(prev bar)':>12}")
print("-" * 70)

for label, key, fmt in [
    ("Trades", "trades", "d"),
    ("Win Rate", "wr", ".1f"),
    ("Total P/L ($)", "total_pl", "+.2f"),
    ("Avg P/L/Trade ($)", "avg_pl", "+.2f"),
    ("Avg Win ($)", "avg_win", "+.2f"),
    ("Avg Loss ($)", "avg_loss", "+.2f"),
    ("Win/Loss Ratio", None, None),
    ("Max Win ($)", "max_win", "+.2f"),
    ("Max Loss ($)", "max_loss", "+.2f"),
    ("Max Drawdown ($)", "max_dd", ".2f"),
]:
    if key is None:
        # Win/loss ratio
        def wlr(r):
            if r["trades"] == 0:
                return "---"
            al = r.get("avg_loss", 0)
            return f"{abs(r['avg_win']/al):.2f}x" if al != 0 else "---"
        print(f"{label:>30} {wlr(r1):>12} {wlr(r2):>12} {wlr(r3):>12}")
    else:
        def fv(r, k, f):
            v = r.get(k)
            if v is None or r["trades"] == 0:
                return "---"
            if f == "d":
                return str(int(v))
            return f"${v:{f}}" if "f" in f else f"{v:{f}}"

        v1 = fv(r1, key, fmt)
        v2 = fv(r2, key, fmt)
        v3 = fv(r3, key, fmt)

        if fmt and "f" in fmt and key not in ("wr",):
            v1 = f"${r1.get(key, 0):{fmt}}" if r1["trades"] > 0 else "---"
            v2 = f"${r2.get(key, 0):{fmt}}" if r2["trades"] > 0 else "---"
            v3 = f"${r3.get(key, 0):{fmt}}" if r3["trades"] > 0 else "---"
        elif key == "wr":
            v1 = f"{r1.get(key, 0):.1f}%" if r1["trades"] > 0 else "---"
            v2 = f"{r2.get(key, 0):.1f}%" if r2["trades"] > 0 else "---"
            v3 = f"{r3.get(key, 0):.1f}%" if r3["trades"] > 0 else "---"
        elif key == "trades":
            v1 = str(r1["trades"])
            v2 = str(r2["trades"])
            v3 = str(r3["trades"])

        print(f"{label:>30} {v1:>12} {v2:>12} {v3:>12}")

print()
print("REPAINT = enters on signal (uses future HTF data, not possible live)")
print("DELAYED = same signal, but waits for HTF bar to close before entering")
print("CONFIRMED = only uses previous closed HTF bar for signal + entry")
