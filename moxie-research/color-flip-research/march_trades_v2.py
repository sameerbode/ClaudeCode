"""March 2026 trades - Original vs New exit - ONE TRADE AT A TIME."""
import os, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

client = StockHistoricalDataClient(os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY"))

def fetch(sym, tf, start, end=None):
    if end is None: end = dt.datetime.now()
    r = StockBarsRequest(symbol_or_symbols=sym, timeframe=tf, start=start, end=end)
    df = client.get_stock_bars(r).df
    if isinstance(df.index, pd.MultiIndex): df = df.droplevel(0)
    df.index = pd.to_datetime(df.index)
    return df

def ema(s, p): return s.ewm(span=p, adjust=False).mean()

def moxie_calc(df):
    c = df["close"]
    ml = ema(c, 12) - ema(c, 26)
    sl = ema(ml, 9)
    m = (ml - sl) * 3
    r = pd.DataFrame(index=df.index)
    r["moxie"] = m
    r["rising"] = m > m.shift(1)
    r["above"] = m > 0
    return r

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2025, 10, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2025, 6, 1))
mx = moxie_calc(d15).reindex(d5.index, method="ffill")
d5["moxie"] = mx["moxie"]
d5["rising"] = mx["rising"]
d5["above"] = mx["above"]
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["cst_hr"] = d5["cst"].dt.hour + d5["cst"].dt.minute / 60
cash = (d5["cst_hr"] >= 8.5) & (d5["cst_hr"] < 15)
d5 = d5.dropna(subset=["moxie"])


def run_sequential(exit_type):
    """One trade at a time - no overlapping."""
    trades = []
    in_trade = False
    i = 2

    while i < len(d5):
        row = d5.iloc[i]
        prev = d5.iloc[i - 1]
        cst = row["cst"]

        if cst.year != 2026 or cst.month != 3:
            i += 1
            continue

        if not in_trade:
            if not cash.iloc[i]:
                i += 1
                continue

            direction = None
            if row["above"] and row["rising"] and not prev["rising"]:
                direction = "LONG"
            elif not row["above"] and not row["rising"] and prev["rising"]:
                direction = "SHORT"

            if direction:
                ep = row["close"]
                et = cst
                lookback = d5.iloc[max(0, i - 3):i]
                if direction == "LONG":
                    risk = max(ep - lookback["low"].min(), ep * 0.002)
                else:
                    risk = max(lookback["high"].max() - ep, ep * 0.002)
                stop = ep - risk if direction == "LONG" else ep + risk
                in_trade = True
                entry_idx = i

            i += 1
            continue

        # In a trade - check exit
        b = d5.iloc[i]
        pb = d5.iloc[i - 1]
        exit_price = None
        reason = None

        if exit_type == "original":
            target = ep + risk if direction == "LONG" else ep - risk
            if direction == "LONG":
                if b["high"] >= target:
                    exit_price = target
                    reason = "Target 1:1"
                elif b["low"] <= stop:
                    exit_price = stop
                    reason = "Stop Loss"
                elif not b["rising"] and pb["rising"]:
                    exit_price = b["close"]
                    reason = "Color flip"
            else:
                if b["low"] <= target:
                    exit_price = target
                    reason = "Target 1:1"
                elif b["high"] >= stop:
                    exit_price = stop
                    reason = "Stop Loss"
                elif b["rising"] and not pb["rising"]:
                    exit_price = b["close"]
                    reason = "Color flip"
            if not exit_price and i - entry_idx >= 15:
                exit_price = b["close"]
                reason = "Time stop"

        elif exit_type == "new":
            if direction == "LONG":
                if not b["rising"] and pb["rising"]:
                    exit_price = b["close"]
                    reason = "Color flip"
            else:
                if b["rising"] and not pb["rising"]:
                    exit_price = b["close"]
                    reason = "Color flip"
            if not exit_price and b["cst_hr"] >= 15:
                exit_price = b["close"]
                reason = "EOD"

        if exit_price:
            exit_cst = b["cst"]
            if direction == "LONG":
                pnl_pct = ((exit_price - ep) / ep) * 100
                pnl_dol = exit_price - ep
            else:
                pnl_pct = ((ep - exit_price) / ep) * 100
                pnl_dol = ep - exit_price

            trades.append({
                "date": et.strftime("%m/%d"),
                "day": et.strftime("%a"),
                "entry_time": et.strftime("%I:%M%p"),
                "exit_time": exit_cst.strftime("%I:%M%p"),
                "dir": direction,
                "entry_price": round(ep, 2),
                "exit_price": round(exit_price, 2),
                "stop": round(stop, 2),
                "pnl_pct": round(pnl_pct, 4),
                "pnl_dol": round(pnl_dol, 2),
                "reason": reason,
                "hold_min": (i - entry_idx) * 5,
                "wl": "W" if pnl_pct > 0 else ("L" if pnl_pct < 0 else "BE"),
            })
            in_trade = False

        i += 1

    return trades


print("Running Original exit...")
orig_trades = run_sequential("original")
print(f"Original trades: {len(orig_trades)}")

print("Running New exit...")
new_trades = run_sequential("new")
print(f"New trades: {len(new_trades)}")

# Print side by side
print()
print("=" * 170)
print("MARCH 2026 SPY - ONE TRADE AT A TIME: ORIGINAL vs NEW")
print("5-min chart | Moxie on 15-min | Cash 8:30a-3p CST")
print("=" * 170)
print()

# They may have different number of trades due to different exit times freeing up for next entry
max_len = max(len(orig_trades), len(new_trades))

# Print Original
print("--- ORIGINAL EXIT (1:1 target + color flip + stop + 15-bar time stop) ---")
print()
print(f"{'#':>2} {'Date':>6} {'Day':>4} {'Entry':>8} {'Exit':>8} {'Dir':<6} {'Entry$':>7} {'Exit$':>7} {'Stop$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Exit Reason':<12} {'W/L':>3}")
print("-" * 105)

o_total = 0
for i, t in enumerate(orig_trades):
    o_total += t["pnl_pct"]
    print(f"{i+1:>2} {t['date']:>6} {t['day']:>4} {t['entry_time']:>8} {t['exit_time']:>8} {t['dir']:<6} {t['entry_price']:>7.2f} {t['exit_price']:>7.2f} {t['stop']:>7.2f} {t['pnl_pct']:>+6.2f}% {t['pnl_dol']:>+5.2f} {t['hold_min']:>4}m {t['reason']:<12} {t['wl']:>3}")

wins = sum(1 for t in orig_trades if t["pnl_pct"] > 0)
losses = len(orig_trades) - wins
print("-" * 105)
print(f"   TOTAL: {len(orig_trades)} trades | {wins}W {losses}L | WR: {wins/len(orig_trades)*100:.1f}% | PnL: {o_total:+.2f}%")

# Print New
print()
print()
print("--- NEW EXIT (Color flip OR EOD 3pm CST) ---")
print()
print(f"{'#':>2} {'Date':>6} {'Day':>4} {'Entry':>8} {'Exit':>8} {'Dir':<6} {'Entry$':>7} {'Exit$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Exit Reason':<12} {'W/L':>3}")
print("-" * 100)

n_total = 0
for i, t in enumerate(new_trades):
    n_total += t["pnl_pct"]
    print(f"{i+1:>2} {t['date']:>6} {t['day']:>4} {t['entry_time']:>8} {t['exit_time']:>8} {t['dir']:<6} {t['entry_price']:>7.2f} {t['exit_price']:>7.2f} {t['pnl_pct']:>+6.2f}% {t['pnl_dol']:>+5.2f} {t['hold_min']:>4}m {t['reason']:<12} {t['wl']:>3}")

wins = sum(1 for t in new_trades if t["pnl_pct"] > 0)
losses = len(new_trades) - wins
print("-" * 100)
print(f"   TOTAL: {len(new_trades)} trades | {wins}W {losses}L | WR: {wins/len(new_trades)*100:.1f}% | PnL: {n_total:+.2f}%")

print()
print(f"DIFFERENCE: Original {o_total:+.2f}% vs New {n_total:+.2f}% = {n_total - o_total:+.2f}% advantage for {'NEW' if n_total > o_total else 'ORIGINAL'}")
