"""Test Moxie Color Flip + EOD using SAME timeframe (no HTF, no repaint possible).
Compare: 5-min Moxie on 5-min chart vs 15-min Moxie on 15-min chart."""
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

def add_session(df):
    df["cst"] = df.index - pd.Timedelta(hours=6)
    df["cst_hr"] = df["cst"].dt.hour + df["cst"].dt.minute / 60
    return df


def run_backtest(df, label):
    """Run Color Flip + EOD on a single dataframe (same TF moxie)."""
    cash = (df["cst_hr"] >= 8.5) & (df["cst_hr"] < 15)
    trades = []
    for i in range(2, len(df)):
        if not cash.iloc[i]:
            continue
        row = df.iloc[i]
        prev = df.iloc[i - 1]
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

        for j in range(i + 1, min(i + 200, len(df))):
            b = df.iloc[j]
            pb = df.iloc[j - 1]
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
                    "year": cst.year,
                    "hold_bars": j - i,
                })
                break

    return pd.DataFrame(trades)


print("Fetching data...")
d1 = fetch("SPY", TimeFrame(1, TimeFrameUnit.Minute), dt.datetime(2019, 10, 1))
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2019, 10, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2019, 10, 1))

# Same-TF Moxie calculations (no HTF request = no repaint)
# 1-min chart, Moxie on 1-min
print("Calculating Moxie on 1-min...")
mx1 = moxie_calc(d1)
d1["moxie"] = mx1["moxie"]; d1["rising"] = mx1["rising"]; d1["above"] = mx1["above"]
d1 = add_session(d1)
d1 = d1.dropna(subset=["moxie"])

# 5-min chart, Moxie on 5-min
print("Calculating Moxie on 5-min...")
mx5 = moxie_calc(d5)
d5["moxie"] = mx5["moxie"]; d5["rising"] = mx5["rising"]; d5["above"] = mx5["above"]
d5 = add_session(d5)
d5 = d5.dropna(subset=["moxie"])

# 15-min chart, Moxie on 15-min
print("Calculating Moxie on 15-min...")
mx15 = moxie_calc(d15)
d15["moxie"] = mx15["moxie"]; d15["rising"] = mx15["rising"]; d15["above"] = mx15["above"]
d15 = add_session(d15)
d15 = d15.dropna(subset=["moxie"])

print("Running 1-min Moxie on 1-min chart...")
res_1m = run_backtest(d1, "1-min")
print(f"  {len(res_1m)} trades")

print("Running 5-min Moxie on 5-min chart...")
res_5m = run_backtest(d5, "5-min")
print(f"  {len(res_5m)} trades")

print("Running 15-min Moxie on 15-min chart...")
res_15m = run_backtest(d15, "15-min")
print(f"  {len(res_15m)} trades")

# Summary
scenarios = [
    ("1-min Moxie on 1-min chart", res_1m, 1),
    ("5-min Moxie on 5-min chart", res_5m, 5),
    ("15-min Moxie on 15-min chart", res_15m, 15),
]

print()
print("=" * 120)
print("SAME-TIMEFRAME MOXIE -- No HTF, No Repaint Possible")
print("SPY | Color Flip + EOD | Cash 8:30a-3p CST | 2020-2026")
print("=" * 120)
print()

hdr = f"{'Setup':<35} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'$10K':>8} {'MaxDD':>7} {'AvgHold':>8} {'T/Day':>6}"
print(hdr)
print("-" * 110)

for name, df, bar_min in scenarios:
    if len(df) == 0:
        print(f"{name:<35} | No trades")
        continue
    w = len(df[df.pnl > 0])
    wr = w / len(df) * 100
    dd = (df.pnl.cumsum() - df.pnl.cumsum().cummax()).min()
    val = 10000 * (1 + df.pnl.sum() / 100)
    avg_h = df.hold_bars.mean() * bar_min
    # Estimate trading days
    trading_days = len(df.year.unique()) * 252  # rough
    tpd = len(df) / trading_days
    ln = f"{name:<35} | {len(df):>6} {wr:>5.1f}%"
    ln += f" {df.pnl.mean():>+7.3f}% {df.pnl.sum():>+9.2f}%"
    ln += f" {val:>7.0f} {dd:>+6.2f}% {avg_h:>6.0f}m {tpd:>5.1f}"
    print(ln)

# Yearly breakdown for each
print()
print("=" * 120)
print("YEARLY BREAKDOWN")
print("=" * 120)

for name, df, bar_min in scenarios:
    if len(df) == 0:
        continue
    print(f"\n--- {name} ---")
    hdr = f"  {'Year':>5} | {'Trd':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'$10K':>7} {'MaxDD':>7} {'AvgHold':>8}"
    print(hdr)
    print(f"  {'-'*75}")

    for yr in sorted(df.year.unique()):
        y = df[df.year == yr]
        w = len(y[y.pnl > 0])
        wr = w / len(y) * 100
        dd = (y.pnl.cumsum() - y.pnl.cumsum().cummax()).min()
        val = 10000 * (1 + y.pnl.sum() / 100)
        avg_h = y.hold_bars.mean() * bar_min
        ln = f"  {yr:>5} | {len(y):>6} {wr:>5.1f}%"
        ln += f" {y.pnl.mean():>+7.3f}% {y.pnl.sum():>+9.2f}%"
        ln += f" {val:>6.0f} {dd:>+6.2f}% {avg_h:>6.0f}m"
        print(ln)

# Win/Loss size analysis
print()
print("=" * 120)
print("WIN/LOSS SIZE ANALYSIS")
print("=" * 120)
print()

for name, df, bar_min in scenarios:
    if len(df) == 0:
        continue
    wins = df[df.pnl > 0]
    losses = df[df.pnl <= 0]
    avg_w = wins.pnl.mean() if len(wins) > 0 else 0
    avg_l = losses.pnl.mean() if len(losses) > 0 else 0
    wl_ratio = abs(avg_w / avg_l) if avg_l != 0 else 999
    print(f"{name:<35} | AvgWin: {avg_w:>+.3f}% | AvgLoss: {avg_l:>+.3f}% | W/L Ratio: {wl_ratio:.2f}")
