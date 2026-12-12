"""Break down trades per day for unfiltered Moxie Flip+EOD."""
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
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2019, 10, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2019, 6, 1))

mx = moxie_calc(d15).reindex(d5.index, method="ffill")
d5["moxie"] = mx["moxie"]
d5["rising"] = mx["rising"]
d5["above"] = mx["above"]
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["cst_hr"] = d5["cst"].dt.hour + d5["cst"].dt.minute / 60
cash = (d5["cst_hr"] >= 8.5) & (d5["cst_hr"] < 15)
d5 = d5.dropna(subset=["moxie"])

# Find all unfiltered entries
entries = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]
    if cst.year < 2020:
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

# Simulate flip+eod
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
                exit_price = b["close"]; reason = "Flip"
        else:
            if b["rising"] and not pb["rising"]:
                exit_price = b["close"]; reason = "Flip"
        if not exit_price and b["cst_hr"] >= 15:
            exit_price = b["close"]; reason = "EOD"

        if exit_price:
            if direction == "LONG":
                pnl = ((exit_price - ep) / ep) * 100
            else:
                pnl = ((ep - exit_price) / ep) * 100
            trades.append({
                "pnl": pnl,
                "date": et.date(),
                "year": et.year,
                "month": et.month,
                "hold_bars": j - idx,
                "reason": reason,
                "wl": "W" if pnl > 0 else "L",
            })
            break

df_trades = pd.DataFrame(trades)

# Trades per day distribution
daily = df_trades.groupby("date").agg(
    trades=("pnl", "count"),
    pnl=("pnl", "sum"),
    wins=("wl", lambda x: (x == "W").sum()),
).reset_index()
daily["losses"] = daily["trades"] - daily["wins"]

print()
print("=" * 80)
print("MOXIE COLOR FLIP + EOD (UNFILTERED) -- TRADES PER DAY ANALYSIS")
print("SPY 5-min | 2020-2026 | Cash 8:30a-3p CST")
print("=" * 80)

# Distribution
print()
print("--- HOW MANY TRADES PER DAY? ---")
print()
dist = daily.trades.value_counts().sort_index()
for n_trades, count in dist.items():
    pct = count / len(daily) * 100
    avg_pnl = daily[daily.trades == n_trades].pnl.mean()
    bar = "#" * int(pct)
    print(f"  {n_trades:>2} trades/day: {count:>4} days ({pct:>5.1f}%) {bar}  avg PnL: {avg_pnl:>+.3f}%")

print(f"\n  Total trading days: {len(daily)}")
print(f"  Average trades/day: {daily.trades.mean():.1f}")
print(f"  Median trades/day:  {daily.trades.median():.0f}")

# Daily PnL stats
print()
print("--- DAILY PnL ---")
print()
print(f"  Avg daily PnL:    {daily.pnl.mean():>+.3f}%")
print(f"  Median daily PnL: {daily.pnl.median():>+.3f}%")
print(f"  Best day:         {daily.pnl.max():>+.3f}%")
print(f"  Worst day:        {daily.pnl.min():>+.3f}%")
print(f"  Green days:       {len(daily[daily.pnl > 0])} ({len(daily[daily.pnl > 0])/len(daily)*100:.1f}%)")
print(f"  Red days:         {len(daily[daily.pnl < 0])} ({len(daily[daily.pnl < 0])/len(daily)*100:.1f}%)")
print(f"  Flat days:        {len(daily[daily.pnl == 0])}")

# By year
print()
print("--- TRADES PER DAY BY YEAR ---")
print()
hdr = f"  {'Year':>5} | {'Days':>5} {'Avg T/Day':>10} {'Med T/Day':>10}"
hdr += f" | {'Green':>6} {'Red':>5} {'GreenPct':>9}"
hdr += f" | {'AvgDayPnL':>10} {'TotalPnL':>10}"
print(hdr)
print(f"  {'-'*80}")

for yr in sorted(daily.date.apply(lambda x: x.year).unique()):
    yd = daily[daily.date.apply(lambda x: x.year) == yr]
    green = len(yd[yd.pnl > 0])
    red = len(yd[yd.pnl < 0])
    gpct = green / len(yd) * 100
    ln = f"  {yr:>5} | {len(yd):>5} {yd.trades.mean():>9.1f} {yd.trades.median():>9.0f}"
    ln += f" | {green:>6} {red:>5} {gpct:>7.1f}%"
    ln += f" | {yd.pnl.mean():>+9.3f}% {yd.pnl.sum():>+9.2f}%"
    print(ln)

# One-trade-at-a-time comparison
print()
print("=" * 80)
print("WHAT IF YOU ONLY TAKE 1 TRADE AT A TIME? (sequential)")
print("=" * 80)

# Sequential simulation
seq_trades = []
in_trade = False
i = 2
while i < len(d5):
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]

    if cst.year < 2020:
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
            entry_idx = i
            in_trade = True
        i += 1
        continue

    b = d5.iloc[i]
    pb = d5.iloc[i - 1]
    exit_price = None
    reason = None

    if direction == "LONG":
        if not b["rising"] and pb["rising"]:
            exit_price = b["close"]; reason = "Flip"
    else:
        if b["rising"] and not pb["rising"]:
            exit_price = b["close"]; reason = "Flip"
    if not exit_price and b["cst_hr"] >= 15:
        exit_price = b["close"]; reason = "EOD"

    if exit_price:
        if direction == "LONG":
            pnl = ((exit_price - ep) / ep) * 100
        else:
            pnl = ((ep - exit_price) / ep) * 100
        seq_trades.append({
            "pnl": pnl,
            "date": et.date(),
            "year": et.year,
        })
        in_trade = False
    i += 1

df_seq = pd.DataFrame(seq_trades)

print()
print(f"  Overlapping (all signals):  {len(df_trades)} trades | +{df_trades.pnl.sum():.2f}% total")
print(f"  Sequential (1 at a time):   {len(df_seq)} trades | +{df_seq.pnl.sum():.2f}% total")
print(f"  Trades lost by going seq:   {len(df_trades) - len(df_seq)}")
print()

seq_daily = df_seq.groupby("date").agg(trades=("pnl", "count"), pnl=("pnl", "sum")).reset_index()
print(f"  Sequential avg trades/day:  {seq_daily.trades.mean():.1f}")
print(f"  Sequential avg daily PnL:   {seq_daily.pnl.mean():>+.3f}%")
print(f"  Sequential green days:      {len(seq_daily[seq_daily.pnl > 0])} ({len(seq_daily[seq_daily.pnl > 0])/len(seq_daily)*100:.1f}%)")

# Yearly for sequential
print()
print("  Sequential by year:")
print(f"  {'Year':>5} | {'Trades':>6} {'TotalPnL':>10}")
print(f"  {'-'*30}")
for yr in sorted(df_seq.year.unique()):
    ys = df_seq[df_seq.year == yr]
    print(f"  {yr:>5} | {len(ys):>6} {ys.pnl.sum():>+9.2f}%")
