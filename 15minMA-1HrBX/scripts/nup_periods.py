"""List all weekly N_UP periods with monthly BX context for NQ."""
import sys
from pathlib import Path

# Add project root so we can import from backtest_htf_bias
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from backtest_htf_bias import (
    load_1m, resample_to_15m, resample_daily_session, resample_weekly_session,
    compute_bx, compute_signals, generate_trades, map_htf_bx_to_15m,
    assign_session_date,
)

SYMBOL = "NQ"

# Load and resample
raw = load_1m(SYMBOL)
bars_15m = resample_to_15m(raw)

# Daily, Weekly, Monthly BX
daily = resample_daily_session(raw)
daily_bx = compute_bx(daily)

weekly = resample_weekly_session(raw)
weekly_bx = compute_bx(weekly)

# Monthly BX from daily
monthly = daily_bx.resample("MS").agg(
    open=("open", "first"), high=("high", "max"),
    low=("low", "min"), close=("close", "last"),
    volume=("volume", "sum"),
)
monthly = monthly.dropna(subset=["close"])
monthly_bx = compute_bx(monthly)

# Map HTF to 15m
bars_15m = compute_signals(bars_15m, 8, 21)
bars_mapped = map_htf_bx_to_15m(bars_15m, daily_bx, weekly_bx)

# Add monthly BX to 15m bars
# shift(1) for no look-ahead
m_shifted = monthly_bx[["bx_state"]].shift(1).rename(columns={"bx_state": "monthly_state"})

# Map session_date -> month start -> monthly state
sd = assign_session_date(bars_mapped.index)
sd_dt = pd.to_datetime(sd)
daily_bx["month_start"] = daily_bx.index.to_period("M").to_timestamp()
daily_bx["monthly_state"] = daily_bx["month_start"].map(m_shifted["monthly_state"])
bars_mapped["monthly_state"] = sd_dt.map(daily_bx["monthly_state"]).values
bars_mapped["monthly_state"] = bars_mapped["monthly_state"].fillna("NONE")

# Generate trades
trades = generate_trades(bars_mapped)
trades["dir_label"] = trades["direction"].map({1: "LONG", -1: "SHORT"})

# Add monthly state at entry
trades["monthly_state"] = bars_mapped.loc[trades["entry_ts"], "monthly_state"].values

# Filter N_UP
nup = trades[trades["weekly_state"] == "N_UP"].copy()

# Find contiguous N_UP periods from weekly BX timeline
w_states = weekly_bx[weekly_bx["bx_state"] != "NONE"][["bx_state"]].copy()
periods = []
in_nup = False
start = None
for idx, row in w_states.iterrows():
    if row["bx_state"] == "N_UP" and not in_nup:
        in_nup = True
        start = idx
    elif row["bx_state"] != "N_UP" and in_nup:
        in_nup = False
        periods.append((start, idx))
if in_nup:
    periods.append((start, w_states.index[-1]))

# Build results table
results = []
for i, (start, end) in enumerate(periods):
    s_utc = start.tz_localize("UTC") if start.tzinfo is None else start
    e_utc = (end + pd.Timedelta(days=7))
    e_utc = e_utc.tz_localize("UTC") if e_utc.tzinfo is None else e_utc
    mask = (nup["entry_ts"] >= s_utc) & (nup["entry_ts"] < e_utc)
    pt = nup[mask]
    if len(pt) == 0:
        continue
    weeks = max(1, (end - start).days // 7)
    all_pts = pt["pnl_pts"].sum()
    long_pts = pt[pt["direction"] == 1]["pnl_pts"].sum()
    short_pts = pt[pt["direction"] == -1]["pnl_pts"].sum()
    mth_states = pt["monthly_state"].unique()
    mth_states = [s for s in mth_states if s != "NONE"]
    mth_str = "/".join(sorted(set(mth_states))) if mth_states else "?"
    results.append({
        "#": i + 1,
        "Period": f'{start.strftime("%Y-%m-%d")} to {end.strftime("%Y-%m-%d")}',
        "Wks": weeks,
        "Trades": len(pt),
        "ALL": round(all_pts, 1),
        "LONG": round(long_pts, 1),
        "SHORT": round(short_pts, 1),
        "Monthly BX": mth_str,
        "W/L": "W" if all_pts > 0 else "L",
    })

rdf = pd.DataFrame(results)
pd.set_option("display.max_rows", 100)
pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 40)
print(rdf.to_string(index=False))

print()
print(f'TOTAL: {len(rdf)} periods | {rdf["Trades"].sum()} trades | ALL: {rdf["ALL"].sum():.1f} pts | LONG: {rdf["LONG"].sum():.1f} pts | SHORT: {rdf["SHORT"].sum():.1f} pts')
print(f'Winners: {len(rdf[rdf["W/L"]=="W"])} | Losers: {len(rdf[rdf["W/L"]=="L"])}')

print()
print("--- By Monthly BX state within N_UP ---")
for mth in ["P_UP", "P_DOWN", "N_UP", "N_DOWN"]:
    mask = rdf["Monthly BX"].str.contains(mth)
    sub = rdf[mask]
    if len(sub) > 0:
        w = len(sub[sub["W/L"] == "W"])
        l = len(sub[sub["W/L"] == "L"])
        print(f'  Monthly {mth}: {len(sub)} periods, ALL={sub["ALL"].sum():.1f}, LONG={sub["LONG"].sum():.1f}, SHORT={sub["SHORT"].sum():.1f}, W={w}/L={l}')
