"""Compare TOS vs TradingView vs Alpaca ground truth Moxie values.
3-way comparison for SPY 5-min bars on 3/19-3/20/2026."""
import os
import datetime as dt
from pathlib import Path
import pandas as pd
import numpy as np
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

# ─── 1. Load TOS data ───
tos = pd.read_csv("data/tos_moxie_values.csv", parse_dates=["timestamp_cst", "htf_bar_cst"])

# ─── 2. Load TV data ───
tv = pd.read_csv(r"c:\Users\sambo\Downloads\AMEX_SPY, 5_34b39.csv")
# Parse timezone-aware timestamps, strip tz to get LOCAL time (CDT, UTC-5 in March)
ts_aware = pd.to_datetime(tv["time"])
tv["time_local"] = ts_aware.apply(lambda x: x.replace(tzinfo=None))
tv["close_price"] = tv["close"]
# TV Moxie columns by position
tv_moxie_col = tv.columns[16]   # "Moxie" (from strategy overlay)
tv_moxie_alt = tv.columns[21]   # "Moxie.1" (standalone indicator)

# ─── 3. Calculate Alpaca ground truth ───
print("Fetching Alpaca 15-min data for ground truth...")
try:
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    client = StockHistoricalDataClient(os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY"))

    def fetch(sym, tf, start, end=None):
        if end is None:
            end = dt.datetime.now()
        r = StockBarsRequest(symbol_or_symbols=sym, timeframe=tf, start=start, end=end)
        df = client.get_stock_bars(r).df
        if isinstance(df.index, pd.MultiIndex):
            df = df.droplevel(0)
        df.index = pd.to_datetime(df.index)
        return df

    def ema(s, p):
        return s.ewm(span=p, adjust=False).mean()

    def moxie_calc(df):
        c = df["close"]
        ml = ema(c, 12) - ema(c, 26)
        sl = ema(ml, 9)
        m = (ml - sl) * 3
        df["moxie"] = m
        return df

    # Fetch 15-min bars with enough history for EMA warmup
    d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute),
                dt.datetime(2025, 6, 1),
                dt.datetime(2026, 3, 21))
    d15 = moxie_calc(d15)

    # Fetch 5-min bars for the comparison window
    d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute),
               dt.datetime(2026, 3, 18),
               dt.datetime(2026, 3, 21))

    # Forward-fill 15-min Moxie onto 5-min bars
    mx = d15[["moxie"]].copy()
    mx_on_5 = mx.reindex(d5.index, method="ffill")
    d5["alpaca_moxie"] = mx_on_5["moxie"]

    # Convert Alpaca UTC timestamps to CDT (UTC-5 in March due to DST)
    d5["time_cdt"] = d5.index - pd.Timedelta(hours=5)
    alpaca_available = True
    print(f"  Got {len(d15)} 15-min bars and {len(d5)} 5-min bars")
except Exception as e:
    print(f"  Alpaca fetch failed: {e}")
    alpaca_available = False

# ─── 4. Build merged comparison ───
# Start with TOS timestamps as base
tos_start = tos["timestamp_cst"].min()
tos_end = tos["timestamp_cst"].max()

# Filter TV
tv_match = tv[(tv["time_local"] >= tos_start) & (tv["time_local"] <= tos_end)].copy()

# Merge TOS + TV
merged = pd.merge(
    tos[["timestamp_cst", "tos_moxie"]],
    tv_match[["time_local", "close_price", tv_moxie_col, tv_moxie_alt]].rename(columns={
        "time_local": "timestamp_cst",
        tv_moxie_col: "tv_moxie",
        tv_moxie_alt: "tv_moxie_alt",
    }),
    on="timestamp_cst",
    how="outer"
)

# Merge Alpaca
if alpaca_available:
    alp = d5[["time_cdt", "alpaca_moxie", "close"]].copy()
    alp = alp.rename(columns={"time_cdt": "timestamp_cst", "close": "alpaca_close"})
    alp = alp[(alp["timestamp_cst"] >= tos_start) & (alp["timestamp_cst"] <= tos_end)]
    merged = pd.merge(merged, alp, on="timestamp_cst", how="outer")

merged = merged.sort_values("timestamp_cst").reset_index(drop=True)

# ─── 5. Display 3-way comparison ───
print()
print("=" * 120)
print("3-WAY MOXIE COMPARISON — TOS vs TradingView vs Alpaca Ground Truth")
print("SPY 5-min bars | 3/19/2026 - 3/20/2026 cash session")
print("=" * 120)
print()

if alpaca_available:
    hdr = f"{'Time (CDT)':>20}  {'TV Close':>8}  {'TOS':>8}  {'TV':>8}  {'Alpaca':>8}  {'TOS-ALP':>8}  {'TV-ALP':>8}"
else:
    hdr = f"{'Time (CDT)':>20}  {'TV Close':>8}  {'TOS':>8}  {'TV':>8}  {'TOS-TV':>8}"
print(hdr)
print("-" * len(hdr))

for _, row in merged.iterrows():
    ts = row["timestamp_cst"].strftime("%m/%d %I:%M %p")
    tos_val = row["tos_moxie"]
    tv_val = row["tv_moxie"]
    close = row.get("close_price", None)

    tos_str = f"{tos_val:+.2f}" if not pd.isna(tos_val) else "---"
    tv_str = f"{tv_val:+.2f}" if not pd.isna(tv_val) else "---"
    close_str = f"{close:.2f}" if not pd.isna(close) else "---"

    if alpaca_available:
        alp_val = row.get("alpaca_moxie", None)
        alp_str = f"{alp_val:+.2f}" if not pd.isna(alp_val) else "---"

        if not pd.isna(tos_val) and not pd.isna(alp_val):
            tos_alp = f"{tos_val - alp_val:+.2f}"
        else:
            tos_alp = "---"

        if not pd.isna(tv_val) and not pd.isna(alp_val):
            tv_alp = f"{tv_val - alp_val:+.2f}"
        else:
            tv_alp = "---"

        print(f"{ts:>20}  {close_str:>8}  {tos_str:>8}  {tv_str:>8}  {alp_str:>8}  {tos_alp:>8}  {tv_alp:>8}")
    else:
        if not pd.isna(tos_val) and not pd.isna(tv_val):
            diff_str = f"{tos_val - tv_val:+.2f}"
        else:
            diff_str = "---"
        print(f"{ts:>20}  {close_str:>8}  {tos_str:>8}  {tv_str:>8}  {diff_str:>8}")

# ─── 6. Summary stats ───
print()
print("=" * 80)
print("SUMMARY")
print("=" * 80)

both = merged.dropna(subset=["tos_moxie", "tv_moxie"])
if len(both) > 0:
    diff_tos_tv = (both["tos_moxie"] - both["tv_moxie"]).abs()
    print(f"\nTOS vs TV ({len(both)} bars compared):")
    print(f"  Avg absolute diff:  {diff_tos_tv.mean():.4f}")
    print(f"  Max absolute diff:  {diff_tos_tv.max():.4f}")
    print(f"  Same sign:          {((both['tos_moxie'] > 0) == (both['tv_moxie'] > 0)).sum()}/{len(both)}")

if alpaca_available:
    both_a = merged.dropna(subset=["tos_moxie", "alpaca_moxie"])
    if len(both_a) > 0:
        diff_tos_alp = (both_a["tos_moxie"] - both_a["alpaca_moxie"]).abs()
        print(f"\nTOS vs Alpaca ({len(both_a)} bars compared):")
        print(f"  Avg absolute diff:  {diff_tos_alp.mean():.4f}")
        print(f"  Max absolute diff:  {diff_tos_alp.max():.4f}")
        print(f"  Same sign:          {((both_a['tos_moxie'] > 0) == (both_a['alpaca_moxie'] > 0)).sum()}/{len(both_a)}")

    both_b = merged.dropna(subset=["tv_moxie", "alpaca_moxie"])
    if len(both_b) > 0:
        diff_tv_alp = (both_b["tv_moxie"] - both_b["alpaca_moxie"]).abs()
        print(f"\nTV vs Alpaca ({len(both_b)} bars compared):")
        print(f"  Avg absolute diff:  {diff_tv_alp.mean():.4f}")
        print(f"  Max absolute diff:  {diff_tv_alp.max():.4f}")
        print(f"  Same sign:          {((both_b['tv_moxie'] > 0) == (both_b['alpaca_moxie'] > 0)).sum()}/{len(both_b)}")

# Save full comparison
merged.to_csv("data/tos_vs_tv_vs_alpaca.csv", index=False)
print(f"\nFull comparison saved to data/tos_vs_tv_vs_alpaca.csv")
