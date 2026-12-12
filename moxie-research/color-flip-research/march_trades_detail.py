"""March 2026 individual trades - Original vs New exit side by side."""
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

# Find entries in March 2026
entries = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]
    if cst.year != 2026 or cst.month != 3:
        continue
    d = None
    if row["above"] and row["rising"] and not prev["rising"]:
        d = "LONG"
    elif not row["above"] and not row["rising"] and prev["rising"]:
        d = "SHORT"
    if d:
        lookback = d5.iloc[max(0, i - 3):i]
        if d == "LONG":
            risk = max(row["close"] - lookback["low"].min(), row["close"] * 0.002)
        else:
            risk = max(lookback["high"].max() - row["close"], row["close"] * 0.002)
        entries.append({"idx": i, "dir": d, "ep": row["close"], "et": cst, "risk": risk})


def sim_trade(entry, exit_type):
    idx = entry["idx"]
    direction = entry["dir"]
    ep = entry["ep"]
    risk = entry["risk"]
    stop = ep - risk if direction == "LONG" else ep + risk

    for j in range(idx + 1, min(idx + 200, len(d5))):
        b = d5.iloc[j]
        pb = d5.iloc[j - 1]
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
            if not exit_price and j - idx >= 15:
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
            bars = j - idx
            return {
                "exit_time": exit_cst,
                "exit_price": round(exit_price, 2),
                "stop": round(stop, 2),
                "pnl_pct": round(pnl_pct, 4),
                "pnl_dol": round(pnl_dol, 2),
                "reason": reason,
                "bars": bars,
                "hold_min": bars * 5,
            }
    return None


print()
print("=" * 170)
print("MARCH 2026 SPY — EVERY TRADE: ORIGINAL vs NEW EXIT")
print("5-min chart | Moxie on 15-min | Cash Session 8:30a-3p CST")
print("=" * 170)
print()

header1 = f"{'#':>2} {'Date':>6} {'Entry':>8} {'Dir':<5} {'Entry$':>7} |"
header2 = f" {'Exit':>8} {'Exit$':>7} {'Stop$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Exit Reason':<12} {'W/L':>3} |"
header3 = f" {'Exit':>8} {'Exit$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Exit Reason':<12} {'W/L':>3} | {'Diff':>6}"

print(f"{'':>2} {'':>6} {'':>8} {'':>5} {'':>7} | {'--- ORIGINAL ---':^60} | {'--- NEW (Color Flip OR EOD) ---':^55} | {'':>6}")
print(f"{header1}{header2}{header3}")
print("-" * 170)

total_orig_pnl = 0
total_new_pnl = 0

for i, e in enumerate(entries):
    o = sim_trade(e, "original")
    n = sim_trade(e, "new")
    if not o or not n:
        continue

    entry_time = e["et"].strftime("%I:%M%p")
    date_str = e["et"].strftime("%m/%d")
    o_wl = "W" if o["pnl_pct"] > 0 else ("L" if o["pnl_pct"] < 0 else "BE")
    n_wl = "W" if n["pnl_pct"] > 0 else ("L" if n["pnl_pct"] < 0 else "BE")
    o_exit_time = o["exit_time"].strftime("%I:%M%p")
    n_exit_time = n["exit_time"].strftime("%I:%M%p")
    diff = n["pnl_pct"] - o["pnl_pct"]
    better = "NEW" if diff > 0.001 else ("ORIG" if diff < -0.001 else "SAME")

    total_orig_pnl += o["pnl_pct"]
    total_new_pnl += n["pnl_pct"]

    print(f"{i+1:>2} {date_str:>6} {entry_time:>8} {e['dir']:<5} {e['ep']:>7.2f} | {o_exit_time:>8} {o['exit_price']:>7.2f} {o['stop']:>7.2f} {o['pnl_pct']:>+6.2f}% {o['pnl_dol']:>+5.2f} {o['hold_min']:>4}m {o['reason']:<12} {o_wl:>3} | {n_exit_time:>8} {n['exit_price']:>7.2f} {n['pnl_pct']:>+6.2f}% {n['pnl_dol']:>+5.2f} {n['hold_min']:>4}m {n['reason']:<12} {n_wl:>3} | {better:>6}")

print("-" * 170)
print(f"{'TOTAL':>35} | {'':>8} {'':>7} {'':>7} {total_orig_pnl:>+6.2f}% {'':>6} {'':>5} {'':>12} {'':>3} | {'':>8} {'':>7} {total_new_pnl:>+6.2f}% {'':>6} {'':>5} {'':>12} {'':>3} | {total_new_pnl - total_orig_pnl:>+5.2f}%")

# Count
orig_better = sum(1 for i, e in enumerate(entries) if sim_trade(e, "original") and sim_trade(e, "new") and sim_trade(e, "original")["pnl_pct"] > sim_trade(e, "new")["pnl_pct"] + 0.001)
new_better = sum(1 for i, e in enumerate(entries) if sim_trade(e, "original") and sim_trade(e, "new") and sim_trade(e, "new")["pnl_pct"] > sim_trade(e, "original")["pnl_pct"] + 0.001)
same = len(entries) - orig_better - new_better

print()
print(f"New exit better: {new_better} trades | Original better: {orig_better} trades | Same: {same} trades")
