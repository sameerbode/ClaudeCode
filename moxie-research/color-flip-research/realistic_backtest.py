"""Realistic vs Ideal backtest comparison.
- Ideal: enter/exit at signal bar close (current method)
- Realistic: enter/exit at NEXT bar open + slippage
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


def run_backtest(mode, slippage_cents=0):
    """
    mode='ideal': entry at signal bar close, exit at signal bar close
    mode='realistic': entry at next bar open, exit at next bar open + slippage
    """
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

        # Entry price
        if mode == "ideal":
            ep = row["close"]
            entry_idx = i
        else:
            # Next bar open
            if i + 1 >= len(d5):
                continue
            next_bar = d5.iloc[i + 1]
            ep = next_bar["open"]
            # Add slippage against us
            if direction == "LONG":
                ep += slippage_cents / 100
            else:
                ep -= slippage_cents / 100
            entry_idx = i + 1

        # Find exit
        for j in range(entry_idx + 1, min(entry_idx + 200, len(d5))):
            b = d5.iloc[j]
            pb = d5.iloc[j - 1]
            exit_signal = False
            reason = None

            if direction == "LONG":
                if not b["rising"] and pb["rising"]:
                    exit_signal = True; reason = "Flip"
            else:
                if b["rising"] and not pb["rising"]:
                    exit_signal = True; reason = "Flip"
            if not exit_signal and b["cst_hr"] >= 15:
                exit_signal = True; reason = "EOD"

            if exit_signal:
                if mode == "ideal":
                    xp = b["close"]
                else:
                    # Next bar open after exit signal
                    if j + 1 < len(d5):
                        xp = d5.iloc[j + 1]["open"]
                    else:
                        xp = b["close"]
                    # Slippage against us on exit
                    if direction == "LONG":
                        xp -= slippage_cents / 100
                    else:
                        xp += slippage_cents / 100

                if direction == "LONG":
                    pnl = ((xp - ep) / ep) * 100
                else:
                    pnl = ((ep - xp) / ep) * 100

                trades.append({
                    "pnl": pnl,
                    "year": cst.year,
                    "month": cst.month,
                })
                break

    return pd.DataFrame(trades)


# Run all versions
print("Running Ideal (current method)...")
ideal = run_backtest("ideal")
print(f"  {len(ideal)} trades")

print("Running Realistic (next bar open, no slippage)...")
real_0 = run_backtest("realistic", slippage_cents=0)
print(f"  {len(real_0)} trades")

print("Running Realistic + 1 cent slippage each way...")
real_1 = run_backtest("realistic", slippage_cents=1)
print(f"  {len(real_1)} trades")

print("Running Realistic + 2 cents slippage each way...")
real_2 = run_backtest("realistic", slippage_cents=2)
print(f"  {len(real_2)} trades")

print("Running Realistic + 5 cents slippage each way...")
real_5 = run_backtest("realistic", slippage_cents=5)
print(f"  {len(real_5)} trades")

scenarios = [
    ("Ideal (bar close)", ideal),
    ("Next bar open (0 slip)", real_0),
    ("Next bar open + 1c slip", real_1),
    ("Next bar open + 2c slip", real_2),
    ("Next bar open + 5c slip", real_5),
]

# Summary
print()
print("=" * 120)
print("REALISTIC FILL COMPARISON -- Moxie Color Flip + EOD (Unfiltered)")
print("SPY 5-min | 2020-2026 | Cash 8:30a-3p CST")
print("=" * 120)
print()

hdr = f"{'Scenario':<30} | {'Trades':>6} {'WR%':>6} {'AvgPnL':>8} {'TotalPnL':>10} {'$10K':>8} {'MaxDD':>7}"
print(hdr)
print("-" * 90)

for name, df in scenarios:
    if len(df) == 0:
        print(f"{name:<30} | No trades")
        continue
    w = len(df[df.pnl > 0])
    wr = w / len(df) * 100
    dd = (df.pnl.cumsum() - df.pnl.cumsum().cummax()).min()
    val = 10000 * (1 + df.pnl.sum() / 100)
    ln = f"{name:<30} | {len(df):>6} {wr:>5.1f}% {df.pnl.mean():>+7.3f}%"
    ln += f" {df.pnl.sum():>+9.2f}% {val:>7.0f} {dd:>+6.2f}%"
    print(ln)

# Yearly for ideal vs realistic+2c
print()
print("=" * 120)
print("YEARLY: Ideal vs Realistic (next bar open + 2c slippage)")
print("=" * 120)
print()

hdr = f"{'Year':>5} | {'Trd':>5} {'WR%':>6} {'PnL%':>9} {'$10K':>7}"
hdr += f" | {'Trd':>5} {'WR%':>6} {'PnL%':>9} {'$10K':>7} | {'Delta':>7}"
print(f"{'':>5} | {'--- Ideal ---':^30} | {'--- Realistic +2c ---':^30} | {'':>7}")
print(hdr)
print("-" * 90)

for yr in sorted(ideal.year.unique()):
    yi = ideal[ideal.year == yr]
    yr2 = real_2[real_2.year == yr]
    wi = len(yi[yi.pnl > 0])
    wr_i = wi / len(yi) * 100
    val_i = 10000 * (1 + yi.pnl.sum() / 100)
    wr2 = len(yr2[yr2.pnl > 0])
    wr_r = wr2 / len(yr2) * 100 if len(yr2) > 0 else 0
    val_r = 10000 * (1 + yr2.pnl.sum() / 100) if len(yr2) > 0 else 10000
    delta = yr2.pnl.sum() - yi.pnl.sum() if len(yr2) > 0 else 0

    ln = f"{yr:>5} | {len(yi):>5} {wr_i:>5.1f}% {yi.pnl.sum():>+8.2f}% {val_i:>6.0f}"
    ln += f" | {len(yr2):>5} {wr_r:>5.1f}% {yr2.pnl.sum():>+8.2f}% {val_r:>6.0f}"
    ln += f" | {delta:>+6.2f}%"
    print(ln)

# Impact per trade
print()
print("=" * 120)
print("SLIPPAGE IMPACT PER TRADE")
print("=" * 120)
print()
print(f"  Ideal avg PnL/trade:              {ideal.pnl.mean():>+.4f}%")
print(f"  Realistic (0 slip) avg PnL/trade: {real_0.pnl.mean():>+.4f}%")
print(f"  Realistic (1c) avg PnL/trade:     {real_1.pnl.mean():>+.4f}%")
print(f"  Realistic (2c) avg PnL/trade:     {real_2.pnl.mean():>+.4f}%")
print(f"  Realistic (5c) avg PnL/trade:     {real_5.pnl.mean():>+.4f}%")
print()
cost_per_trade = ideal.pnl.mean() - real_2.pnl.mean()
print(f"  Cost of realistic fills (2c): {cost_per_trade:>.4f}% per trade")
print(f"  That's ${10000 * cost_per_trade / 100:.2f} per trade on $10K position")
