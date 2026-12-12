"""Compare Original vs New exit for 2026 monthly + March daily."""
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
    ml = ema(c,12) - ema(c,26)
    sl = ema(ml,9)
    m = (ml - sl)*3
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

entries = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    d = None
    if row["above"] and row["rising"] and not prev["rising"]:
        d = "LONG"
    elif not row["above"] and not row["rising"] and prev["rising"]:
        d = "SHORT"
    if d:
        lookback = d5.iloc[max(0, i-3):i]
        if d == "LONG":
            risk = max(row["close"] - lookback["low"].min(), row["close"] * 0.002)
        else:
            risk = max(lookback["high"].max() - row["close"], row["close"] * 0.002)
        entries.append({"idx": i, "dir": d, "ep": row["close"], "et": row["cst"], "risk": risk})

entries_2026 = [e for e in entries if e["et"].year == 2026]

def simulate(entries, exit_type):
    trades = []
    for e in entries:
        idx = e["idx"]
        direction = e["dir"]
        ep = e["ep"]
        et = e["et"]
        risk = e["risk"]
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
                        reason = "Target"
                    elif b["low"] <= stop:
                        exit_price = stop
                        reason = "Stop"
                    elif not b["rising"] and pb["rising"]:
                        exit_price = b["close"]
                        reason = "Flip"
                else:
                    if b["low"] <= target:
                        exit_price = target
                        reason = "Target"
                    elif b["high"] >= stop:
                        exit_price = stop
                        reason = "Stop"
                    elif b["rising"] and not pb["rising"]:
                        exit_price = b["close"]
                        reason = "Flip"
                if not exit_price and j - idx >= 15:
                    exit_price = b["close"]
                    reason = "Time"

            elif exit_type == "new":
                if direction == "LONG":
                    if not b["rising"] and pb["rising"]:
                        exit_price = b["close"]
                        reason = "Color flip"
                elif direction == "SHORT":
                    if b["rising"] and not pb["rising"]:
                        exit_price = b["close"]
                        reason = "Color flip"
                if not exit_price and b["cst_hr"] >= 15:
                    exit_price = b["close"]
                    reason = "EOD"

            if exit_price:
                if direction == "LONG":
                    pnl = ((exit_price - ep) / ep) * 100
                else:
                    pnl = ((ep - exit_price) / ep) * 100
                trades.append({
                    "pnl": pnl,
                    "reason": reason,
                    "dir": direction,
                    "month": et.month,
                    "day": et.day,
                    "et": et,
                })
                break
    return pd.DataFrame(trades)

orig = simulate(entries_2026, "original")
new = simulate(entries_2026, "new")

months = {1: "Jan", 2: "Feb", 3: "Mar"}
starting = 10000

print()
print("=" * 120)
print("2026 MONTHLY: Original (1:1 + flip + stop) vs New (Color Flip OR EOD)")
print("SPY 5-min Cash Session")
print("=" * 120)
print()

header = f"{'Month':>5} | {'Trd':>4} {'W':>3} {'L':>3} {'WR%':>6} {'AvgPnL':>8} {'PnL%':>8} {'P&L$':>8} {'DD%':>7} | {'Trd':>4} {'W':>3} {'L':>3} {'WR%':>6} {'AvgPnL':>8} {'PnL%':>8} {'P&L$':>8} {'DD%':>7} | {'Delta':>7}"
labels = f"{'':>5} | {'------- ORIGINAL -------':^46}| {'-------- NEW ---------':^46}| {'':>7}"
print(labels)
print(header)
print("-" * 120)

for m in [1, 2, 3]:
    o = orig[orig.month == m]
    n = new[new.month == m]
    if len(o) == 0:
        continue

    ow = len(o[o.pnl > 0])
    ol = len(o) - ow
    owr = ow / len(o) * 100
    nw = len(n[n.pnl > 0])
    nl = len(n) - nw
    nwr = nw / len(n) * 100

    o_dd = (o.pnl.cumsum() - o.pnl.cumsum().cummax()).min()
    n_dd = (n.pnl.cumsum() - n.pnl.cumsum().cummax()).min()

    o_dol = starting * (o.pnl.sum() / 100)
    n_dol = starting * (n.pnl.sum() / 100)
    delta = n.pnl.sum() - o.pnl.sum()

    print(f"{months[m]:>5} | {len(o):>4} {ow:>3} {ol:>3} {owr:>5.1f}% {o.pnl.mean():>+7.3f}% {o.pnl.sum():>+7.2f}% {o_dol:>+7.0f} {o_dd:>+6.2f}% | {len(n):>4} {nw:>3} {nl:>3} {nwr:>5.1f}% {n.pnl.mean():>+7.3f}% {n.pnl.sum():>+7.2f}% {n_dol:>+7.0f} {n_dd:>+6.2f}% | {delta:>+6.2f}%")

# Totals
ow = len(orig[orig.pnl > 0])
ol = len(orig) - ow
owr = ow / len(orig) * 100
nw = len(new[new.pnl > 0])
nl = len(new) - nw
nwr = nw / len(new) * 100
o_dd = (orig.pnl.cumsum() - orig.pnl.cumsum().cummax()).min()
n_dd = (new.pnl.cumsum() - new.pnl.cumsum().cummax()).min()
o_dol = starting * (orig.pnl.sum() / 100)
n_dol = starting * (new.pnl.sum() / 100)
delta = new.pnl.sum() - orig.pnl.sum()

print("-" * 120)
print(f"{'TOTAL':>5} | {len(orig):>4} {ow:>3} {ol:>3} {owr:>5.1f}% {orig.pnl.mean():>+7.3f}% {orig.pnl.sum():>+7.2f}% {o_dol:>+7.0f} {o_dd:>+6.2f}% | {len(new):>4} {nw:>3} {nl:>3} {nwr:>5.1f}% {new.pnl.mean():>+7.3f}% {new.pnl.sum():>+7.2f}% {n_dol:>+7.0f} {n_dd:>+6.2f}% | {delta:>+6.2f}%")

# March daily
print()
print("=" * 120)
print("MARCH 2026 DAILY: Original vs New")
print("=" * 120)
print()
print(f"{'Date':>7} {'Day':>4} | {'Trd':>4} {'W':>3} {'L':>3} {'PnL%':>8} {'P&L$':>8} {'':>3} | {'Trd':>4} {'W':>3} {'L':>3} {'PnL%':>8} {'P&L$':>8} {'':>3} | {'Delta':>7}")
print(f"{'':>7} {'':>4} | {'--- ORIGINAL ---':^30} | {'---- NEW ----':^30} | {'':>7}")
print("-" * 100)

mar_o = orig[orig.month == 3]
mar_n = new[new.month == 3]
all_days = sorted(set(list(mar_o.day) + list(mar_n.day)))

for day in all_days:
    o_day = mar_o[mar_o.day == day]
    n_day = mar_n[mar_n.day == day]
    if len(o_day) == 0 and len(n_day) == 0:
        continue

    day_dt = dt.date(2026, 3, day)
    day_name = day_dt.strftime("%a")

    ot = len(o_day)
    ow = len(o_day[o_day.pnl > 0])
    ol = ot - ow
    nt = len(n_day)
    nw = len(n_day[n_day.pnl > 0])
    nl = nt - nw

    o_pnl = o_day.pnl.sum() if ot > 0 else 0
    n_pnl = n_day.pnl.sum() if nt > 0 else 0
    o_d = starting * (o_pnl / 100)
    n_d = starting * (n_pnl / 100)
    delta = n_pnl - o_pnl

    o_wl = "W" if o_pnl > 0 else ("L" if o_pnl < 0 else "BE")
    n_wl = "W" if n_pnl > 0 else ("L" if n_pnl < 0 else "BE")

    print(f"  3/{day:02d}  {day_name:>4} | {ot:>4} {ow:>3} {ol:>3} {o_pnl:>+7.2f}% {o_d:>+7.0f}  {o_wl:>2} | {nt:>4} {nw:>3} {nl:>3} {n_pnl:>+7.2f}% {n_d:>+7.0f}  {n_wl:>2} | {delta:>+6.2f}%")

# March totals
ot = len(mar_o); ow = len(mar_o[mar_o.pnl > 0]); ol = ot - ow
nt = len(mar_n); nw = len(mar_n[mar_n.pnl > 0]); nl = nt - nw
print("-" * 100)
print(f"  TOTAL {'':>4} | {ot:>4} {ow:>3} {ol:>3} {mar_o.pnl.sum():>+7.2f}% {starting*(mar_o.pnl.sum()/100):>+7.0f}     | {nt:>4} {nw:>3} {nl:>3} {mar_n.pnl.sum():>+7.2f}% {starting*(mar_n.pnl.sum()/100):>+7.0f}     | {mar_n.pnl.sum()-mar_o.pnl.sum():>+6.2f}%")
