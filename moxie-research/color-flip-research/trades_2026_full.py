"""Full list of Moxie Color Flip + EOD (Unfiltered) trades in 2026."""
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

# Find all entries in 2026
entries = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]
    if cst.year != 2026:
        continue
    d = None
    if row["above"] and row["rising"] and not prev["rising"]:
        d = "LONG"
    elif not row["above"] and not row["rising"] and prev["rising"]:
        d = "SHORT"
    if d:
        entries.append({"idx": i, "dir": d, "ep": row["close"], "et": cst})

# Simulate each trade
trades = []
for e in entries:
    idx = e["idx"]
    direction = e["dir"]
    ep = e["ep"]
    et = e["et"]

    for j in range(idx + 1, min(idx + 200, len(d5))):
        b = d5.iloc[j]
        pb = d5.iloc[j - 1]
        exit_price = None
        reason = None

        if direction == "LONG":
            if not b["rising"] and pb["rising"]:
                exit_price = b["close"]; reason = "Color flip"
        else:
            if b["rising"] and not pb["rising"]:
                exit_price = b["close"]; reason = "Color flip"
        if not exit_price and b["cst_hr"] >= 15:
            exit_price = b["close"]; reason = "EOD"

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
                "pnl_pct": round(pnl_pct, 4),
                "pnl_dol": round(pnl_dol, 2),
                "hold_min": (j - idx) * 5,
                "reason": reason,
                "wl": "W" if pnl_pct > 0 else ("L" if pnl_pct < 0 else "BE"),
                "month": et.month,
            })
            break

print()
print("=" * 120)
print("MOXIE COLOR FLIP + EOD (UNFILTERED) -- ALL 2026 TRADES")
print("SPY 5-min | Moxie 15-min | Cash 8:30a-3p CST")
print("=" * 120)

months = {1: "JANUARY", 2: "FEBRUARY", 3: "MARCH"}
running_pnl = 0
total_wins = 0
total_losses = 0

for m in sorted(set(t["month"] for t in trades)):
    month_trades = [t for t in trades if t["month"] == m]
    month_pnl = sum(t["pnl_pct"] for t in month_trades)
    mw = sum(1 for t in month_trades if t["pnl_pct"] > 0)
    ml = len(month_trades) - mw

    print()
    print(f"--- {months.get(m, f'MONTH {m}')} 2026 ---")
    print()
    hdr = f"{'#':>3} {'Date':>6} {'Day':>4} {'Entry':>8} {'Exit':>8}"
    hdr += f" {'Dir':<6} {'Entry$':>8} {'Exit$':>8}"
    hdr += f" {'PnL%':>8} {'PnL$':>7} {'Hold':>6} {'Exit Reason':<12} {'W/L':>3}"
    print(hdr)
    print("-" * 105)

    for i, t in enumerate(month_trades):
        running_pnl += t["pnl_pct"]
        if t["pnl_pct"] > 0:
            total_wins += 1
        else:
            total_losses += 1
        ln = f"{i+1:>3} {t['date']:>6} {t['day']:>4} {t['entry_time']:>8} {t['exit_time']:>8}"
        ln += f" {t['dir']:<6} {t['entry_price']:>8.2f} {t['exit_price']:>8.2f}"
        ln += f" {t['pnl_pct']:>+7.2f}% {t['pnl_dol']:>+6.02f} {t['hold_min']:>5}m {t['reason']:<12} {t['wl']:>3}"
        print(ln)

    print("-" * 105)
    wr = mw / len(month_trades) * 100 if month_trades else 0
    print(f"    {months.get(m, '')} TOTAL: {len(month_trades)} trades | {mw}W {ml}L | WR: {wr:.1f}% | PnL: {month_pnl:+.2f}%")

# Grand total
print()
print("=" * 105)
total = len(trades)
wr = total_wins / total * 100 if total else 0
print(f"2026 TOTAL: {total} trades | {total_wins}W {total_losses}L | WR: {wr:.1f}% | PnL: {running_pnl:+.2f}%")
avg_pnl = running_pnl / total if total else 0
avg_hold = sum(t["hold_min"] for t in trades) / total if total else 0
print(f"Avg PnL/trade: {avg_pnl:+.3f}% | Avg hold: {avg_hold:.0f}m")
print(f"$10K flat -> ${10000 * (1 + running_pnl/100):,.0f}")

# Exit reason breakdown
flip_count = sum(1 for t in trades if t["reason"] == "Color flip")
eod_count = sum(1 for t in trades if t["reason"] == "EOD")
print(f"Exit breakdown: {flip_count} color flips ({flip_count/total*100:.1f}%) | {eod_count} EOD ({eod_count/total*100:.1f}%)")
