"""Generate N_UP periods JSON for the viz website — all 4 symbols."""
import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from backtest_htf_bias import (
    load_1m, resample_to_15m, resample_daily_session, resample_weekly_session,
    compute_bx, compute_signals, generate_trades, map_htf_bx_to_15m,
    assign_session_date, POINT_VALUES,
)

VIZ_DIR = Path(__file__).resolve().parents[1] / ".." / "htf-bx-viz"

for SYMBOL in ["NQ", "ES", "GC", "CL"]:
    print(f"Processing {SYMBOL}...")
    usd = POINT_VALUES[SYMBOL]["usd_per_point"]

    raw = load_1m(SYMBOL)
    bars_15m = resample_to_15m(raw)

    daily = resample_daily_session(raw)
    daily_bx = compute_bx(daily)
    weekly = resample_weekly_session(raw)
    weekly_bx = compute_bx(weekly)

    # Monthly BX
    monthly = daily_bx.resample("MS").agg(
        open=("open", "first"), high=("high", "max"),
        low=("low", "min"), close=("close", "last"),
        volume=("volume", "sum"),
    ).dropna(subset=["close"])
    monthly_bx = compute_bx(monthly)

    # Map HTF to 15m
    bars_15m = compute_signals(bars_15m, 8, 21)
    bars_mapped = map_htf_bx_to_15m(bars_15m, daily_bx, weekly_bx)

    # Monthly mapping
    m_shifted = monthly_bx[["bx_state"]].shift(1).rename(columns={"bx_state": "monthly_state"})
    sd = assign_session_date(bars_mapped.index)
    sd_dt = pd.to_datetime(sd)
    daily_bx["month_start"] = daily_bx.index.to_period("M").to_timestamp()
    daily_bx["monthly_state"] = daily_bx["month_start"].map(m_shifted["monthly_state"])
    bars_mapped["monthly_state"] = sd_dt.map(daily_bx["monthly_state"]).values
    bars_mapped["monthly_state"] = bars_mapped["monthly_state"].fillna("NONE")

    # Generate trades
    trades = generate_trades(bars_mapped)
    trades["dir_label"] = trades["direction"].map({1: "LONG", -1: "SHORT"})
    trades["monthly_state"] = bars_mapped.loc[trades["entry_ts"], "monthly_state"].values
    trades["pnl_usd"] = trades["pnl_pts"] * usd

    # All trades (for full equity curve)
    all_trades = trades.copy()

    # N_UP trades
    nup = trades[trades["weekly_state"] == "N_UP"].copy()

    # Find contiguous N_UP periods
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

    # Build periods data
    period_data = []
    for i, (start, end) in enumerate(periods):
        s_utc = start.tz_localize("UTC") if start.tzinfo is None else start
        e_utc = (end + pd.Timedelta(days=7))
        e_utc = e_utc.tz_localize("UTC") if e_utc.tzinfo is None else e_utc

        mask = (nup["entry_ts"] >= s_utc) & (nup["entry_ts"] < e_utc)
        pt = nup[mask]
        if len(pt) == 0:
            continue

        weeks = max(1, (end - start).days // 7)
        all_pts = float(pt["pnl_pts"].sum())
        long_pts = float(pt[pt["direction"] == 1]["pnl_pts"].sum())
        short_pts = float(pt[pt["direction"] == -1]["pnl_pts"].sum())
        all_usd = float(pt["pnl_usd"].sum())
        long_usd = float(pt[pt["direction"] == 1]["pnl_usd"].sum())
        short_usd = float(pt[pt["direction"] == -1]["pnl_usd"].sum())

        mth_states = [s for s in pt["monthly_state"].unique() if s != "NONE"]
        mth_str = "/".join(sorted(set(mth_states))) if mth_states else "?"

        # Per-trade equity within this period
        eq = 0
        eq_curve = []
        for _, t in pt.iterrows():
            eq += t["pnl_usd"]
            eq_curve.append({
                "ts": t["entry_ts"].isoformat(),
                "pnl": round(t["pnl_usd"], 2),
                "dir": t["dir_label"],
                "pts": round(t["pnl_pts"], 2),
                "cum_pnl": round(eq, 2),
            })

        wins = len(pt[pt["pnl_pts"] > 0])
        wr = round(wins / len(pt) * 100, 1) if len(pt) > 0 else 0

        period_data.append({
            "id": i + 1,
            "start": start.strftime("%Y-%m-%d"),
            "end": end.strftime("%Y-%m-%d"),
            "weeks": weeks,
            "trades": len(pt),
            "wr": wr,
            "all_pts": round(all_pts, 1),
            "long_pts": round(long_pts, 1),
            "short_pts": round(short_pts, 1),
            "all_usd": round(all_usd, 2),
            "long_usd": round(long_usd, 2),
            "short_usd": round(short_usd, 2),
            "monthly_bx": mth_str,
            "wl": "W" if all_pts > 0 else "L",
            "equity_curve": eq_curve,
        })

    # Full N_UP equity curve (cumulative across all periods)
    nup_sorted = nup.sort_values("entry_ts")
    eq = 0
    full_eq = []
    for _, t in nup_sorted.iterrows():
        eq += t["pnl_usd"]
        full_eq.append({
            "ts": t["entry_ts"].isoformat(),
            "pnl": round(t["pnl_usd"], 2),
            "dir": t["dir_label"],
            "equity": round(10000 + eq, 2),
        })

    output = {
        "symbol": SYMBOL,
        "contract": POINT_VALUES[SYMBOL]["contract"],
        "usd_per_point": usd,
        "initial_capital": 10000,
        "total_nup_trades": len(nup),
        "total_nup_pts": round(float(nup["pnl_pts"].sum()), 1),
        "periods": period_data,
        "full_equity": full_eq,
    }

    out_path = VIZ_DIR / f"nup_data_{SYMBOL}.json"
    with open(out_path, "w") as f:
        json.dump(output, f)
    print(f"  {SYMBOL}: {len(period_data)} periods, {len(nup)} trades -> {out_path.name}")

print("Done.")
