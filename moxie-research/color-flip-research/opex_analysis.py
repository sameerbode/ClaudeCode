"""Analyze Moxie Color Flip + EOD performance on OPEX vs non-OPEX days."""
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

# Find monthly OPEX dates (3rd Friday of each month)
def get_monthly_opex(start_year, end_year):
    opex_dates = set()
    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            # Find 3rd Friday
            first_day = dt.date(year, month, 1)
            # Day of week: 0=Mon, 4=Fri
            first_friday = first_day.day + (4 - first_day.weekday()) % 7
            third_friday = first_friday + 14
            opex_dates.add(dt.date(year, month, third_friday))
    return opex_dates

# Weekly OPEX = every Friday
def is_weekly_opex(d):
    return d.weekday() == 4  # Friday

monthly_opex = get_monthly_opex(2020, 2026)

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

# Run backtest with day type tagging
trades = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]
    if cst.year < 2020:
        continue

    direction = None
    if row["above"] and row["rising"] and not prev["rising"]:
        direction = "LONG"
    elif not row["above"] and not row["rising"] and prev["rising"]:
        direction = "SHORT"

    if not direction:
        continue

    ep = row["close"]
    et = cst
    trade_date = cst.date()

    for j in range(i + 1, min(i + 200, len(d5))):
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

            is_monthly = trade_date in monthly_opex
            is_friday = trade_date.weekday() == 4
            # Day before monthly OPEX
            day_before = trade_date + dt.timedelta(days=1)
            is_day_before_monthly = day_before in monthly_opex
            # Day after monthly OPEX
            day_after = trade_date - dt.timedelta(days=1)
            is_day_after_monthly = day_after in monthly_opex

            if is_monthly:
                day_type = "Monthly OPEX"
            elif is_day_before_monthly:
                day_type = "Day Before Monthly OPEX"
            elif is_day_after_monthly:
                day_type = "Day After Monthly OPEX"
            elif is_friday:
                day_type = "Weekly OPEX (non-monthly Fri)"
            else:
                day_type = "Regular Day"

            trades.append({
                "pnl": pnl,
                "date": trade_date,
                "year": cst.year,
                "day_type": day_type,
                "direction": direction,
                "hold_bars": j - i,
            })
            break

df = pd.DataFrame(trades)

print()
print("=" * 110)
print("OPEX DAY ANALYSIS -- Moxie Color Flip + EOD (Unfiltered)")
print("SPY 5-min | 2020-2026 | Cash 8:30a-3p CST")
print("=" * 110)

# Summary by day type
print()
print("--- BY DAY TYPE ---")
print()
hdr = f"{'Day Type':<35} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'AvgHold':>8} {'MaxDD':>7}"
print(hdr)
print("-" * 95)

for dt_type in ["Monthly OPEX", "Day Before Monthly OPEX", "Day After Monthly OPEX",
                 "Weekly OPEX (non-monthly Fri)", "Regular Day"]:
    sub = df[df.day_type == dt_type]
    if len(sub) == 0:
        continue
    w = len(sub[sub.pnl > 0])
    wr = w / len(sub) * 100
    dd = (sub.pnl.cumsum() - sub.pnl.cumsum().cummax()).min()
    avg_h = sub.hold_bars.mean() * 5
    ln = f"{dt_type:<35} | {len(sub):>6} {wr:>5.1f}%"
    ln += f" {sub.pnl.mean():>+7.3f}% {sub.pnl.sum():>+9.2f}%"
    ln += f" {avg_h:>6.0f}m {dd:>+6.2f}%"
    print(ln)

# Total
print("-" * 95)
w = len(df[df.pnl > 0])
wr = w / len(df) * 100
dd = (df.pnl.cumsum() - df.pnl.cumsum().cummax()).min()
avg_h = df.hold_bars.mean() * 5
ln = f"{'ALL DAYS':<35} | {len(df):>6} {wr:>5.1f}%"
ln += f" {df.pnl.mean():>+7.3f}% {df.pnl.sum():>+9.2f}%"
ln += f" {avg_h:>6.0f}m {dd:>+6.2f}%"
print(ln)

# OPEX vs non-OPEX simple split
print()
print("--- SIMPLE SPLIT: OPEX FRIDAY vs EVERYTHING ELSE ---")
print()
opex_fri = df[df.day_type.isin(["Monthly OPEX", "Weekly OPEX (non-monthly Fri)"])]
non_opex = df[~df.day_type.isin(["Monthly OPEX", "Weekly OPEX (non-monthly Fri)"])]

for name, sub in [("All Fridays (OPEX)", opex_fri), ("Non-Friday days", non_opex)]:
    if len(sub) == 0:
        continue
    w = len(sub[sub.pnl > 0])
    wr = w / len(sub) * 100
    dd = (sub.pnl.cumsum() - sub.pnl.cumsum().cummax()).min()
    avg_h = sub.hold_bars.mean() * 5
    ln = f"{name:<35} | {len(sub):>6} {wr:>5.1f}%"
    ln += f" {sub.pnl.mean():>+7.3f}% {sub.pnl.sum():>+9.2f}%"
    ln += f" {avg_h:>6.0f}m {dd:>+6.2f}%"
    print(ln)

# Monthly OPEX yearly breakdown
print()
print("--- MONTHLY OPEX BY YEAR ---")
print()
opex_only = df[df.day_type == "Monthly OPEX"]
hdr = f"{'Year':>5} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10}"
print(hdr)
print("-" * 45)
for yr in sorted(opex_only.year.unique()):
    sub = opex_only[opex_only.year == yr]
    w = len(sub[sub.pnl > 0])
    wr = w / len(sub) * 100
    print(f"{yr:>5} | {len(sub):>6} {wr:>5.1f}% {sub.pnl.mean():>+7.3f}% {sub.pnl.sum():>+9.2f}%")

# Day of week breakdown
print()
print("--- BY DAY OF WEEK ---")
print()
day_names = {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday"}
hdr = f"{'Day':<12} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'AvgHold':>8}"
print(hdr)
print("-" * 60)

for dow in range(5):
    sub = df[df.date.apply(lambda x: x.weekday()) == dow]
    if len(sub) == 0:
        continue
    w = len(sub[sub.pnl > 0])
    wr = w / len(sub) * 100
    avg_h = sub.hold_bars.mean() * 5
    ln = f"{day_names[dow]:<12} | {len(sub):>6} {wr:>5.1f}%"
    ln += f" {sub.pnl.mean():>+7.3f}% {sub.pnl.sum():>+9.2f}%"
    ln += f" {avg_h:>6.0f}m"
    print(ln)
