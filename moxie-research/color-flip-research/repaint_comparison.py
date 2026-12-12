"""Compare repainting vs no-repaint Moxie backtest results."""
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

mx = moxie_calc(d15)

# --- REPAINT version (current): ffill directly ---
# 15-min bar at 9:00 (closes at 9:15) is visible at 9:00, 9:05, 9:10
mx_repaint = mx.reindex(d5.index, method="ffill")

# --- NO-REPAINT version: shift 15-min data by 1 bar before ffill ---
# 15-min bar at 9:00 (closes at 9:15) only becomes visible at 9:15+
mx_shifted = mx.shift(1)  # shift on 15-min index = delay by one 15-min bar
mx_norepaint = mx_shifted.reindex(d5.index, method="ffill")


def build_df(d5_raw, mx_data):
    """Attach moxie data to 5-min bars."""
    df = d5_raw.copy()
    df["moxie"] = mx_data["moxie"]
    df["rising"] = mx_data["rising"]
    df["above"] = mx_data["above"]
    df["cst"] = df.index - pd.Timedelta(hours=6)
    df["cst_hr"] = df["cst"].dt.hour + df["cst"].dt.minute / 60
    df = df.dropna(subset=["moxie"])
    return df


def run_backtest(df):
    """Run Color Flip + EOD on given dataframe."""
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


print("Running REPAINT version (current backtest)...")
df_repaint = build_df(d5, mx_repaint)
repaint = run_backtest(df_repaint)
print(f"  {len(repaint)} trades")

print("Running NO-REPAINT version (shifted 15-min data)...")
df_norepaint = build_df(d5, mx_norepaint)
norepaint = run_backtest(df_norepaint)
print(f"  {len(norepaint)} trades")

# Summary
print()
print("=" * 110)
print("REPAINT vs NO-REPAINT -- Moxie Color Flip + EOD (Unfiltered)")
print("SPY 5-min | 2020-2026 | Cash 8:30a-3p CST")
print("=" * 110)
print()

scenarios = [
    ("REPAINT (lookahead_on)", repaint),
    ("NO-REPAINT (lookahead_off)", norepaint),
]

hdr = f"{'Scenario':<35} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'$10K':>8} {'MaxDD':>7} {'AvgHold':>8}"
print(hdr)
print("-" * 100)

for name, df in scenarios:
    w = len(df[df.pnl > 0])
    wr = w / len(df) * 100
    dd = (df.pnl.cumsum() - df.pnl.cumsum().cummax()).min()
    val = 10000 * (1 + df.pnl.sum() / 100)
    avg_h = df.hold_bars.mean() * 5
    ln = f"{name:<35} | {len(df):>6} {wr:>5.1f}%"
    ln += f" {df.pnl.mean():>+7.3f}% {df.pnl.sum():>+9.2f}%"
    ln += f" {val:>7.0f} {dd:>+6.2f}% {avg_h:>6.0f}m"
    print(ln)

# Difference
diff_trades = len(norepaint) - len(repaint)
diff_pnl = norepaint.pnl.sum() - repaint.pnl.sum()
print()
print(f"Difference: {diff_trades:+d} trades, {diff_pnl:+.2f}% total PnL")

# Yearly breakdown
print()
print("=" * 110)
print("YEARLY COMPARISON")
print("=" * 110)
print()
hdr = f"{'Year':>5} | {'Trd':>5} {'WR%':>6} {'PnL%':>9} | {'Trd':>5} {'WR%':>6} {'PnL%':>9} | {'Delta':>7}"
print(f"{'':>5} | {'--- REPAINT ---':^22} | {'--- NO-REPAINT ---':^22} | {'':>7}")
print(hdr)
print("-" * 75)

for yr in sorted(repaint.year.unique()):
    r = repaint[repaint.year == yr]
    n = norepaint[norepaint.year == yr]
    rw = len(r[r.pnl > 0]) / len(r) * 100 if len(r) > 0 else 0
    nw = len(n[n.pnl > 0]) / len(n) * 100 if len(n) > 0 else 0
    delta = n.pnl.sum() - r.pnl.sum()

    ln = f"{yr:>5} | {len(r):>5} {rw:>5.1f}% {r.pnl.sum():>+8.2f}%"
    ln += f" | {len(n):>5} {nw:>5.1f}% {n.pnl.sum():>+8.2f}%"
    ln += f" | {delta:>+6.2f}%"
    print(ln)
