"""Full comparison of ALL intraday strategies - 2020 to 2026."""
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
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def calc_vol_filter(df, period=20):
    return df["volume"] > df["volume"].rolling(period).mean()

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2019, 10, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2019, 6, 1))

mx = moxie_calc(d15).reindex(d5.index, method="ffill")
d5["moxie"] = mx["moxie"]
d5["rising"] = mx["rising"]
d5["above"] = mx["above"]
d5["atr"] = calc_atr(d5)
d5["vol_ok"] = calc_vol_filter(d5)
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["cst_hr"] = d5["cst"].dt.hour + d5["cst"].dt.minute / 60
cash = (d5["cst_hr"] >= 8.5) & (d5["cst_hr"] < 15)
d5 = d5.dropna(subset=["moxie", "atr"])

# EMA for Strategy 5 (EMA Cross + Moxie)
d5["ema8"] = ema(d5["close"], 8)
d5["ema21"] = ema(d5["close"], 21)


def find_moxie_entries(use_filters):
    """Find color flip entries."""
    entries = []
    for i in range(2, len(d5)):
        if not cash.iloc[i]:
            continue
        row = d5.iloc[i]
        prev = d5.iloc[i - 1]
        cst = row["cst"]
        if cst.year < 2020:
            continue

        if use_filters and not row["vol_ok"]:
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

            if use_filters:
                atr_val = row["atr"]
                if risk < atr_val * 0.3 or risk > atr_val * 2.0:
                    continue

            entries.append({"idx": i, "dir": d, "ep": row["close"], "et": cst, "risk": risk})
    return entries


def find_ema_entries():
    """Find EMA 8/21 cross entries with Moxie filter."""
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
        if row["ema8"] > row["ema21"] and prev["ema8"] <= prev["ema21"] and row["above"]:
            d = "LONG"
        elif row["ema8"] < row["ema21"] and prev["ema8"] >= prev["ema21"] and not row["above"]:
            d = "SHORT"
        if d:
            lookback = d5.iloc[max(0, i - 3):i]
            if d == "LONG":
                risk = max(row["close"] - lookback["low"].min(), row["close"] * 0.002)
            else:
                risk = max(lookback["high"].max() - row["close"], row["close"] * 0.002)
            entries.append({"idx": i, "dir": d, "ep": row["close"], "et": cst, "risk": risk})
    return entries


def simulate(entries, exit_type):
    """Simulate trades with given exit type."""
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

            if exit_type == "scalp":
                target = ep + risk if direction == "LONG" else ep - risk
                if direction == "LONG":
                    if b["high"] >= target:
                        exit_price = target; reason = "Target"
                    elif b["low"] <= stop:
                        exit_price = stop; reason = "Stop"
                    elif not b["rising"] and pb["rising"]:
                        exit_price = b["close"]; reason = "Flip"
                else:
                    if b["low"] <= target:
                        exit_price = target; reason = "Target"
                    elif b["high"] >= stop:
                        exit_price = stop; reason = "Stop"
                    elif b["rising"] and not pb["rising"]:
                        exit_price = b["close"]; reason = "Flip"
                if not exit_price and j - idx >= 15:
                    exit_price = b["close"]; reason = "Time"

            elif exit_type == "flip_eod":
                if direction == "LONG":
                    if not b["rising"] and pb["rising"]:
                        exit_price = b["close"]; reason = "Flip"
                else:
                    if b["rising"] and not pb["rising"]:
                        exit_price = b["close"]; reason = "Flip"
                if not exit_price and b["cst_hr"] >= 15:
                    exit_price = b["close"]; reason = "EOD"

            elif exit_type == "ema_cross":
                if direction == "LONG":
                    if b["ema8"] < b["ema21"] and pb["ema8"] >= pb["ema21"]:
                        exit_price = b["close"]; reason = "EMA cross"
                    elif not b["above"] and pb["above"]:
                        exit_price = b["close"]; reason = "Moxie flip"
                else:
                    if b["ema8"] > b["ema21"] and pb["ema8"] <= pb["ema21"]:
                        exit_price = b["close"]; reason = "EMA cross"
                    elif b["above"] and not pb["above"]:
                        exit_price = b["close"]; reason = "Moxie flip"
                if not exit_price and b["cst_hr"] >= 15:
                    exit_price = b["close"]; reason = "EOD"

            if exit_price:
                if direction == "LONG":
                    pnl = ((exit_price - ep) / ep) * 100
                else:
                    pnl = ((ep - exit_price) / ep) * 100
                trades.append({
                    "pnl": pnl,
                    "reason": reason,
                    "dir": direction,
                    "year": et.year,
                    "month": et.month,
                    "day": et.day,
                    "hold_bars": j - idx,
                })
                break
    return pd.DataFrame(trades)


# Run all 5 strategies
print("Running Moxie Scalp (Filtered)...")
e_filt = find_moxie_entries(use_filters=True)
scalp_filt = simulate(e_filt, "scalp")
print(f"  {len(scalp_filt)} trades")

print("Running Moxie Scalp (Unfiltered)...")
e_unfilt = find_moxie_entries(use_filters=False)
scalp_unfilt = simulate(e_unfilt, "scalp")
print(f"  {len(scalp_unfilt)} trades")

print("Running Moxie Color Flip + EOD (Unfiltered)...")
flip_eod_unfilt = simulate(e_unfilt, "flip_eod")
print(f"  {len(flip_eod_unfilt)} trades")

print("Running Moxie Color Flip + EOD (Filtered)...")
flip_eod_filt = simulate(e_filt, "flip_eod")
print(f"  {len(flip_eod_filt)} trades")

print("Running EMA Cross + Moxie...")
e_ema = find_ema_entries()
ema_strat = simulate(e_ema, "ema_cross")
print(f"  {len(ema_strat)} trades")


strategies = [
    ("Moxie Scalp (Filtered)", scalp_filt),
    ("Moxie Scalp (Unfiltered)", scalp_unfilt),
    ("Moxie Flip+EOD (Unfiltered)", flip_eod_unfilt),
    ("Moxie Flip+EOD (Filtered)", flip_eod_filt),
    ("EMA Cross + Moxie", ema_strat),
]

# ---- SUMMARY TABLE ----
print()
print("=" * 140)
print("ALL INTRADAY STRATEGIES -- FULL COMPARISON (2020-2026) -- SPY 5-min | Cash 8:30a-3p CST")
print("=" * 140)
print()

header = f"{'Strategy':<30} | {'Trades':>6} {'Wins':>5} {'Losses':>6} {'WR%':>6} | {'Avg PnL':>8} {'Total PnL':>10} {'$10K ->':>9} | {'Max DD':>7} {'Avg Hold':>9} | {'Avg Win':>8} {'Avg Loss':>9} {'W/L Ratio':>9}"
print(header)
print("-" * 140)

for name, df in strategies:
    if len(df) == 0:
        print(f"{name:<30} | No trades")
        continue
    wins = len(df[df.pnl > 0])
    losses = len(df) - wins
    wr = wins / len(df) * 100
    avg_pnl = df.pnl.mean()
    total_pnl = df.pnl.sum()
    final_val = 10000 * (1 + total_pnl / 100)
    dd = (df.pnl.cumsum() - df.pnl.cumsum().cummax()).min()
    avg_hold = df.hold_bars.mean() * 5  # minutes
    avg_win = df[df.pnl > 0].pnl.mean() if wins > 0 else 0
    avg_loss = df[df.pnl <= 0].pnl.mean() if losses > 0 else 0
    wl_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 999

    line = f"{name:<30} | {len(df):>6} {wins:>5} {losses:>6} {wr:>5.1f}%"
    line += f" | {avg_pnl:>+7.3f}% {total_pnl:>+9.2f}% {final_val:>8.0f}"
    line += f" | {dd:>+6.2f}% {avg_hold:>7.0f}m"
    line += f" | {avg_win:>+7.3f}% {avg_loss:>+8.3f}% {wl_ratio:>9.2f}"
    print(line)

# ---- YEARLY BREAKDOWN ----
print()
print("=" * 140)
print("YEARLY BREAKDOWN")
print("=" * 140)

for name, df in strategies:
    if len(df) == 0:
        continue
    print(f"\n--- {name} ---")
    print(f"  {'Year':>5} | {'Trd':>5} {'W':>4} {'L':>4} {'WR%':>6} | {'AvgPnL':>8} {'TotalPnL':>10} {'$10K':>8} | {'MaxDD':>7} {'AvgHold':>8} | {'AvgWin':>8} {'AvgLoss':>9}")
    print(f"  {'-'*110}")

    for yr in sorted(df.year.unique()):
        y = df[df.year == yr]
        w = len(y[y.pnl > 0])
        l = len(y) - w
        wr = w / len(y) * 100
        dd = (y.pnl.cumsum() - y.pnl.cumsum().cummax()).min()
        avg_h = y.hold_bars.mean() * 5
        avg_w = y[y.pnl > 0].pnl.mean() if w > 0 else 0
        avg_l = y[y.pnl <= 0].pnl.mean() if l > 0 else 0
        val = 10000 * (1 + y.pnl.sum() / 100)
        ln = f"  {yr:>5} | {len(y):>5} {w:>4} {l:>4} {wr:>5.1f}%"
        ln += f" | {y.pnl.mean():>+7.3f}% {y.pnl.sum():>+9.2f}% {val:>7.0f}"
        ln += f" | {dd:>+6.2f}% {avg_h:>6.0f}m"
        ln += f" | {avg_w:>+7.3f}% {avg_l:>+8.3f}%"
        print(ln)

# ---- 2026 MONTHLY ----
print()
print("=" * 140)
print("2026 MONTHLY BREAKDOWN")
print("=" * 140)

months = {1: "Jan", 2: "Feb", 3: "Mar"}
print(f"\n{'Month':>5}", end="")
for name, _ in strategies:
    short = name[:20]
    print(f" | {short:^30}", end="")
print()
print("-" * 170)

for m in [1, 2, 3]:
    print(f"{months[m]:>5}", end="")
    for name, df in strategies:
        mo = df[(df.year == 2026) & (df.month == m)]
        if len(mo) == 0:
            print(f" | {'--':^30}", end="")
            continue
        w = len(mo[mo.pnl > 0])
        l = len(mo) - w
        wr = w / len(mo) * 100
        txt = f"{len(mo)}t {w}W {l}L {wr:.0f}% {mo.pnl.sum():+.2f}%"
        print(f" | {txt:^30}", end="")
    print()

print()
print("DONE.")
