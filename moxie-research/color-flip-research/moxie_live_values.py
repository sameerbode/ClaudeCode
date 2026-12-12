"""Calculate ground-truth Moxie values for the last hour using raw Alpaca data.
Compare these against TOS and TradingView to see which matches."""
import os, datetime as dt
from pathlib import Path
import pandas as pd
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
    df["moxie"] = m
    df["macd_line"] = ml
    df["signal_line"] = sl
    df["ema12"] = ema(c, 12)
    df["ema26"] = ema(c, 26)
    return df

# Fetch enough history for EMA warmup
print("Fetching 15-min data (for Moxie calculation)...")
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2025, 6, 1))
d15 = moxie_calc(d15)

print("Fetching 5-min data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2025, 10, 1))

# Show last 30 mins of 15-min bars (2 bars)
print()
print("=" * 90)
print("GROUND TRUTH MOXIE VALUES — from raw Alpaca market data")
print("SPY | Moxie = (EMA12 - EMA26 - EMA9(MACD)) * 3")
print("=" * 90)

# Last 10 15-min bars
print()
print("--- LAST 10 BARS: 15-min Moxie (this is what 5-min chart pulls from) ---")
print()
hdr = f"{'Timestamp (UTC)':>25} {'Close':>8} {'EMA12':>8} {'EMA26':>8} {'MACD':>8} {'Signal':>8} {'Moxie':>10} {'Color':>6}"
print(hdr)
print("-" * 90)

last10 = d15.tail(10)
for i in range(len(last10)):
    row = last10.iloc[i]
    prev_moxie = last10.iloc[i-1]["moxie"] if i > 0 else None
    color = "GREEN" if prev_moxie is not None and row["moxie"] > prev_moxie else "RED"
    ts = last10.index[i].strftime("%Y-%m-%d %H:%M UTC")
    print(f"{ts:>25} {row['close']:>8.2f} {row['ema12']:>8.4f} {row['ema26']:>8.4f} {row['macd_line']:>8.4f} {row['signal_line']:>8.4f} {row['moxie']:>+10.4f} {color:>6}")

# CST conversion
print()
print("--- SAME IN CST (UTC - 6) ---")
print()
print(f"{'Timestamp (CST)':>25} {'Close':>8} {'Moxie':>10} {'Color':>6}")
print("-" * 55)

for i in range(len(last10)):
    row = last10.iloc[i]
    prev_moxie = last10.iloc[i-1]["moxie"] if i > 0 else None
    color = "GREEN" if prev_moxie is not None and row["moxie"] > prev_moxie else "RED"
    cst = last10.index[i] - pd.Timedelta(hours=6)
    ts = cst.strftime("%Y-%m-%d %I:%M %p")
    print(f"{ts:>25} {row['close']:>8.2f} {row['moxie']:>+10.4f} {color:>6}")

# Now show what the 5-min chart SHOULD see (forward-filled from 15-min)
print()
print("--- LAST 30 MINS: What 5-min bars should show (15-min Moxie forward-filled) ---")
print()

mx = d15[["moxie"]].copy()
mx_on_5 = mx.reindex(d5.index, method="ffill")
d5["moxie_htf"] = mx_on_5["moxie"]

last_30 = d5.last("2h")  # get more than needed for context
last_30 = last_30.tail(12)  # ~1 hour of 5-min bars

print(f"{'5-min Bar (CST)':>25} {'Close':>8} {'15m Moxie':>10} {'Which 15m bar?':>20}")
print("-" * 70)

for i in range(len(last_30)):
    row = last_30.iloc[i]
    cst = last_30.index[i] - pd.Timedelta(hours=6)
    ts = cst.strftime("%Y-%m-%d %I:%M %p")
    # Find which 15-min bar this value came from
    bar_time = d15.index[d15.index <= last_30.index[i]][-1]
    bar_cst = (bar_time - pd.Timedelta(hours=6)).strftime("%I:%M %p")
    print(f"{ts:>25} {row['close']:>8.2f} {row['moxie_htf']:>+10.4f} {'from ' + bar_cst:>20}")

print()
print("Compare these Moxie values against what TOS and TradingView show.")
print("Whichever platform matches these numbers is calculating correctly.")
