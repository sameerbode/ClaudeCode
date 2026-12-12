"""
Apples-to-apples: S3-A vs S3-D
Same entry, same Vol+ATR filters, only the EXIT changes.
S3-A: 1:1 target + color flip + stop + 15-bar time stop
S3-D: Color flip OR EOD (3pm CST) — no target cap
"""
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

def calc_atr(df, period=14):
    h, l, c = df["high"], df["low"], df["close"]
    tr = pd.DataFrame(index=df.index)
    tr["hl"] = h - l
    tr["hc"] = (h - c.shift(1)).abs()
    tr["lc"] = (l - c.shift(1)).abs()
    tr["tr"] = tr[["hl", "hc", "lc"]].max(axis=1)
    return tr["tr"].ewm(span=period, adjust=False).mean()

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2020, 1, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2019, 1, 1))

mx = moxie_calc(d15).reindex(d5.index, method="ffill")
d5["moxie"] = mx["moxie"]
d5["rising"] = mx["rising"]
d5["above"] = mx["above"]
d5["atr"] = calc_atr(d5)
d5["vol_ma"] = d5["volume"].rolling(20).mean()
d5["vol_ok"] = d5["volume"] > d5["vol_ma"]
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["cst_hr"] = d5["cst"].dt.hour + d5["cst"].dt.minute / 60
cash = (d5["cst_hr"] >= 8.5) & (d5["cst_hr"] < 15)
d5 = d5.dropna(subset=["moxie", "atr", "vol_ma"])


def run_strategy(exit_type, label):
    """One trade at a time, Vol+ATR filters ON."""
    trades = []
    in_trade = False
    i = 2

    while i < len(d5):
        row = d5.iloc[i]
        prev = d5.iloc[i - 1]
        cst = row["cst"]

        if not in_trade:
            if not cash.iloc[i]:
                i += 1
                continue

            # Vol filter
            if not row["vol_ok"]:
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
                atr_val = row["atr"]

                # ATR-based stop
                if direction == "LONG":
                    stop = ep - (1.5 * atr_val)
                else:
                    stop = ep + (1.5 * atr_val)

                risk = abs(ep - stop)
                in_trade = True
                entry_idx = i

            i += 1
            continue

        # In trade - check exit
        b = d5.iloc[i]
        pb = d5.iloc[i - 1]
        exit_price = None
        reason = None

        if exit_type == "S3-A":
            # Original: 1:1 target + color flip + stop + time stop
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

        elif exit_type == "S3-D":
            # New: color flip OR EOD only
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
                "year": et.year,
                "month": et.month,
                "day_num": et.day,
                "day": et.strftime("%a"),
                "entry_time": et.strftime("%I:%M%p"),
                "exit_time": exit_cst.strftime("%I:%M%p"),
                "dir": direction,
                "ep": round(ep, 2),
                "xp": round(exit_price, 2),
                "stop": round(stop, 2),
                "pnl_pct": round(pnl_pct, 4),
                "pnl_dol": round(pnl_dol, 2),
                "reason": reason,
                "hold": (i - entry_idx) * 5,
                "wl": "W" if pnl_pct > 0 else ("L" if pnl_pct < 0 else "BE"),
            })
            in_trade = False

        i += 1

    return pd.DataFrame(trades)


print("Running S3-A (Original + Filters)...")
s3a = run_strategy("S3-A", "S3-A")
print(f"  S3-A total trades: {len(s3a)}")

print("Running S3-D (Runner + Filters)...")
s3d = run_strategy("S3-D", "S3-D")
print(f"  S3-D total trades: {len(s3d)}")

# ─── YEARLY COMPARISON ───
print()
print("=" * 130)
print("YEARLY: S3-A (Original) vs S3-D (Runner) — SAME Vol+ATR Filters")
print("SPY 5-min | Moxie 15-min | Cash 8:30a-3p CST")
print("=" * 130)
print()
print(f"{'':>6} |{'--- S3-A: Original (1:1 + flip + stop) ---':^50}|{'--- S3-D: Runner (flip OR EOD) ---':^50}| {'Delta':>7}")
print(f"{'Year':>6} | {'Trd':>5} {'W':>4} {'L':>4} {'WR%':>6} {'AvgPnL':>8} {'PnL%':>9} {'$10K':>9} {'DD%':>7} | {'Trd':>5} {'W':>4} {'L':>4} {'WR%':>6} {'AvgPnL':>8} {'PnL%':>9} {'$10K':>9} {'DD%':>7} | {'':>7}")
print("-" * 130)

for yr in sorted(set(list(s3a.year) + list(s3d.year))):
    a = s3a[s3a.year == yr]
    d = s3d[s3d.year == yr]
    if len(a) == 0 and len(d) == 0:
        continue

    aw = len(a[a.pnl_pct > 0]); al = len(a) - aw; awr = aw / len(a) * 100 if len(a) > 0 else 0
    dw = len(d[d.pnl_pct > 0]); dl = len(d) - dw; dwr = dw / len(d) * 100 if len(d) > 0 else 0

    a_dd = (a.pnl_pct.cumsum() - a.pnl_pct.cumsum().cummax()).min() if len(a) > 0 else 0
    d_dd = (d.pnl_pct.cumsum() - d.pnl_pct.cumsum().cummax()).min() if len(d) > 0 else 0

    a_run = 10000
    for p in a.pnl_pct: a_run *= (1 + p / 100)
    d_run = 10000
    for p in d.pnl_pct: d_run *= (1 + p / 100)

    delta = d.pnl_pct.sum() - a.pnl_pct.sum()

    print(f"{yr:>6} | {len(a):>5} {aw:>4} {al:>4} {awr:>5.1f}% {a.pnl_pct.mean():>+7.3f}% {a.pnl_pct.sum():>+8.2f}% {a_run:>8,.0f} {a_dd:>+6.2f}% | {len(d):>5} {dw:>4} {dl:>4} {dwr:>5.1f}% {d.pnl_pct.mean():>+7.3f}% {d.pnl_pct.sum():>+8.2f}% {d_run:>8,.0f} {d_dd:>+6.2f}% | {delta:>+6.2f}%")

# Totals
aw = len(s3a[s3a.pnl_pct > 0]); al = len(s3a) - aw; awr = aw / len(s3a) * 100
dw = len(s3d[s3d.pnl_pct > 0]); dl = len(s3d) - dw; dwr = dw / len(s3d) * 100
a_dd = (s3a.pnl_pct.cumsum() - s3a.pnl_pct.cumsum().cummax()).min()
d_dd = (s3d.pnl_pct.cumsum() - s3d.pnl_pct.cumsum().cummax()).min()
a_run = 10000
for p in s3a.pnl_pct: a_run *= (1 + p / 100)
d_run = 10000
for p in s3d.pnl_pct: d_run *= (1 + p / 100)
delta = s3d.pnl_pct.sum() - s3a.pnl_pct.sum()

print("-" * 130)
print(f"{'TOTAL':>6} | {len(s3a):>5} {aw:>4} {al:>4} {awr:>5.1f}% {s3a.pnl_pct.mean():>+7.3f}% {s3a.pnl_pct.sum():>+8.2f}% {a_run:>8,.0f} {a_dd:>+6.2f}% | {len(s3d):>5} {dw:>4} {dl:>4} {dwr:>5.1f}% {s3d.pnl_pct.mean():>+7.3f}% {s3d.pnl_pct.sum():>+8.2f}% {d_run:>8,.0f} {d_dd:>+6.2f}% | {delta:>+6.2f}%")

# ─── 2026 MONTHLY ───
print()
print("=" * 130)
print("2026 MONTHLY: S3-A vs S3-D")
print("=" * 130)
months = {1: "Jan", 2: "Feb", 3: "Mar"}
a26 = s3a[s3a.year == 2026]
d26 = s3d[s3d.year == 2026]

print()
print(f"{'Month':>5} | {'Trd':>4} {'W':>3} {'L':>3} {'WR%':>6} {'PnL%':>8} {'$':>8} | {'Trd':>4} {'W':>3} {'L':>3} {'WR%':>6} {'PnL%':>8} {'$':>8} | {'Delta':>7}")
print(f"{'':>5} | {'--- S3-A ---':^33}| {'--- S3-D ---':^33}| {'':>7}")
print("-" * 90)

for m in [1, 2, 3]:
    a = a26[a26.month == m]
    d = d26[d26.month == m]
    if len(a) == 0:
        continue
    aw = len(a[a.pnl_pct > 0]); al = len(a) - aw; awr = aw / len(a) * 100
    dw = len(d[d.pnl_pct > 0]); dl = len(d) - dw; dwr = dw / len(d) * 100
    delta = d.pnl_pct.sum() - a.pnl_pct.sum()
    print(f"{months[m]:>5} | {len(a):>4} {aw:>3} {al:>3} {awr:>5.1f}% {a.pnl_pct.sum():>+7.2f}% {10000*(a.pnl_pct.sum()/100):>+7.0f} | {len(d):>4} {dw:>3} {dl:>3} {dwr:>5.1f}% {d.pnl_pct.sum():>+7.2f}% {10000*(d.pnl_pct.sum()/100):>+7.0f} | {delta:>+6.2f}%")

# Total 2026
aw = len(a26[a26.pnl_pct > 0]); al = len(a26) - aw; awr = aw / len(a26) * 100
dw = len(d26[d26.pnl_pct > 0]); dl = len(d26) - dw; dwr = dw / len(d26) * 100
delta = d26.pnl_pct.sum() - a26.pnl_pct.sum()
print("-" * 90)
print(f"{'TOTAL':>5} | {len(a26):>4} {aw:>3} {al:>3} {awr:>5.1f}% {a26.pnl_pct.sum():>+7.2f}% {10000*(a26.pnl_pct.sum()/100):>+7.0f} | {len(d26):>4} {dw:>3} {dl:>3} {dwr:>5.1f}% {d26.pnl_pct.sum():>+7.2f}% {10000*(d26.pnl_pct.sum()/100):>+7.0f} | {delta:>+6.2f}%")

# ─── MARCH 2026 TRADE BY TRADE ───
print()
print("=" * 130)
print("MARCH 2026 — EVERY TRADE: S3-A vs S3-D (Same Vol+ATR Filters)")
print("=" * 130)

a_mar = s3a[(s3a.year == 2026) & (s3a.month == 3)].reset_index(drop=True)
d_mar = s3d[(s3d.year == 2026) & (s3d.month == 3)].reset_index(drop=True)

# Print S3-A
print()
print("--- S3-A: Color Flip Scalp Original (1:1 target + flip + stop + time stop) ---")
print(f"{'#':>2} {'Date':>6} {'Day':>4} {'Entry':>8} {'Exit':>8} {'Dir':<6} {'Entry$':>7} {'Exit$':>7} {'Stop$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Reason':<12} {'W/L':>3}")
print("-" * 105)
for i, t in a_mar.iterrows():
    print(f"{i+1:>2} {t['date']:>6} {t['day']:>4} {t['entry_time']:>8} {t['exit_time']:>8} {t['dir']:<6} {t['ep']:>7.2f} {t['xp']:>7.2f} {t['stop']:>7.2f} {t['pnl_pct']:>+6.2f}% {t['pnl_dol']:>+5.2f} {t['hold']:>4}m {t['reason']:<12} {t['wl']:>3}")
aw = len(a_mar[a_mar.pnl_pct > 0]); al = len(a_mar) - aw
print("-" * 105)
print(f"   {len(a_mar)} trades | {aw}W {al}L | WR: {aw/len(a_mar)*100:.1f}% | PnL: {a_mar.pnl_pct.sum():+.2f}%")

# Print S3-D
print()
print("--- S3-D: Color Flip Runner (flip OR EOD only) ---")
print(f"{'#':>2} {'Date':>6} {'Day':>4} {'Entry':>8} {'Exit':>8} {'Dir':<6} {'Entry$':>7} {'Exit$':>7} {'PnL%':>7} {'PnL$':>6} {'Hold':>5} {'Reason':<12} {'W/L':>3}")
print("-" * 100)
for i, t in d_mar.iterrows():
    print(f"{i+1:>2} {t['date']:>6} {t['day']:>4} {t['entry_time']:>8} {t['exit_time']:>8} {t['dir']:<6} {t['ep']:>7.2f} {t['xp']:>7.2f} {t['pnl_pct']:>+6.2f}% {t['pnl_dol']:>+5.2f} {t['hold']:>4}m {t['reason']:<12} {t['wl']:>3}")
dw = len(d_mar[d_mar.pnl_pct > 0]); dl = len(d_mar) - dw
print("-" * 100)
print(f"   {len(d_mar)} trades | {dw}W {dl}L | WR: {dw/len(d_mar)*100:.1f}% | PnL: {d_mar.pnl_pct.sum():+.2f}%")

print()
print(f"RESULT: S3-A {a_mar.pnl_pct.sum():+.2f}% vs S3-D {d_mar.pnl_pct.sum():+.2f}% = {d_mar.pnl_pct.sum() - a_mar.pnl_pct.sum():+.2f}% for {'S3-D (Runner)' if d_mar.pnl_pct.sum() > a_mar.pnl_pct.sum() else 'S3-A (Original)'}")
