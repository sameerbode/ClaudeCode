"""How much does the squeeze setup's success depend on the overall market (SPY)?

For every candidate (depth <= 50% on bodies, all swing modes, D/2D/3D/W) look up SPY's state on the entry
date (SPY daily: Big3 squeeze on?, above 21 EMA?, Big3 hist >0 / rising?, above 200 SMA?, 20-bar return;
SPY weekly: hist >0, above 21 EMA). States are known at the entry date's close - no lookahead.
Also (hindsight, explanatory only) SPY's return DURING the trade.
Outcome: win = EMA-stop return > 0; mean R as in sideways_test.py (risk = entry - pullback low, floor 1%).
"""
import numpy as np
import pandas as pd
import yfinance as yf

import scan
from mtf import tf_frames, weekly

scan.MAX_DEPTH = 0.50


def flat(x):
    x.columns = x.columns.get_level_values(0)
    return x[["Open", "High", "Low", "Close"]].dropna()


spy = flat(yf.download("SPY", start="1993-01-01", auto_adjust=True, progress=False))
d = scan.prep(spy.copy())
S = pd.DataFrame(
    {
        "spy_sqz": d.sqz,
        "spy_above21": d.Close > d.ema21,
        "spy_histpos": d["hist"] > 0,
        "spy_histrise": d["hist"] > d["hist"].shift(),
        "spy_above200": d.Close > d.Close.rolling(200).mean(),
        "spy_ret20": d.Close.pct_change(20),
        "spy_close": d.Close,
    }
)
S.index = pd.to_datetime(S.index)
w = scan.prep(weekly(spy).copy())
W = pd.DataFrame({"spy_w_histpos": w["hist"] > 0, "spy_w_above21": w.Close > w.ema21, "spy_w_sqz": w.sqz})
W.index = pd.to_datetime(W.index)

raw = yf.download(scan.TICKERS, start="1962-01-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
rows = []


def get(sym):
    """Batch download silently drops tickers sometimes (rate limits) - refetch those one by one."""
    try:
        x = raw[sym].dropna(subset=["Close"]).copy()
        if len(x):
            return x
    except Exception:
        pass
    for _ in range(3):
        try:
            y = yf.download(sym, start="1962-01-01", auto_adjust=True, progress=False)
            y.columns = y.columns.get_level_values(0)
            y = y.dropna(subset=["Close"]).copy()
            if len(y):
                return y
        except Exception:
            pass
    print("MISSING", sym, flush=True)
    return None


for sym in scan.TICKERS:
    df = get(sym)
    if df is None or len(df) < 400:
        continue
    for tf, f in tf_frames(df[["Open", "High", "Low", "Close"]]).items():
        f = scan.prep(f.copy())
        for r in scan.find(sym, f):
            r["tf"] = tf
            r["exit_date"] = f.index[min(r["t"] + int(r["bars_stopEMA"]), len(f) - 1)].date()
            rows.append(r)
res = pd.DataFrame(rows)
res["entry_dt"] = pd.to_datetime(res.entry_date)
res["exit_dt"] = pd.to_datetime(res.exit_date)
res = res.sort_values("entry_dt")
res = pd.merge_asof(res, S.reset_index(names="entry_dt"), on="entry_dt", direction="backward")
res = pd.merge_asof(res, W.reset_index(names="entry_dt"), on="entry_dt", direction="backward")
ex = pd.merge_asof(res[["exit_dt"]].reset_index().sort_values("exit_dt"), S[["spy_close"]].reset_index(names="exit_dt"), on="exit_dt", direction="backward").set_index("index")
res["spy_ret_during"] = ex["spy_close"] / res["spy_close"] - 1
BOOLS = ["spy_sqz", "spy_above21", "spy_histpos", "spy_histrise", "spy_above200", "spy_w_histpos", "spy_w_above21", "spy_w_sqz"]
res = res.dropna(subset=BOOLS + ["spy_ret20"])
res[BOOLS] = res[BOOLS].astype(bool)  # merge_asof leaves object dtype; ~ would otherwise break

risk = np.maximum(res.entry_px - res.pb_low, 0.01 * res.entry_px)
res["R_ema"] = res.ret_stopEMA * res.entry_px / risk
res["R_low"] = res.ret_stopLow * res.entry_px / risk
for c in ("R_ema", "R_low"):
    lo, hi = res[c].quantile([0.01, 0.99])
    res[c + "_w"] = res[c].clip(lo, hi)
res["win"] = res.ret_stopEMA > 0
res.drop(columns=["t", "lo", "hi", "hist_exit_idx"]).to_csv("candidates_market.csv", index=False)
print(f"candidates with SPY state: {len(res)}  overall win {100*res.win.mean():.0f}% meanR(EMA) {res.R_ema_w.mean():+.2f} meanR(low) {res.R_low_w.mean():+.2f}")


def line(lbl, x):
    return (
        f"{lbl:34s} n={len(x):5d} dates={x.entry_dt.nunique():4d} | win {100*x.win.mean():3.0f}% meanR(EMA) {x.R_ema_w.mean():+5.2f} "
        f"meanR(low) {x.R_low_w.mean():+5.2f} mean ret {100*x.ret_stopEMA.mean():+5.2f}%"
    )


print("\nSPY STATE AT ENTRY")
for col, lab in (
    ("spy_sqz", "SPY daily squeeze"),
    ("spy_above21", "SPY daily above 21 EMA"),
    ("spy_histpos", "SPY daily Big3 hist > 0"),
    ("spy_histrise", "SPY daily Big3 hist rising"),
    ("spy_above200", "SPY daily above 200 SMA"),
    ("spy_w_histpos", "SPY weekly Big3 hist > 0"),
    ("spy_w_above21", "SPY weekly above 21 EMA"),
    ("spy_w_sqz", "SPY weekly squeeze"),
):
    for v in (True, False):
        print(line(f"{lab} = {'YES' if v else 'NO'}", res[res[col] == v]))
res["ret20_bucket"] = pd.qcut(res.spy_ret20, 4, labels=["Q1 weakest", "Q2", "Q3", "Q4 strongest"])
for b, x in res.groupby("ret20_bucket", observed=True):
    print(line(f"SPY 20-bar return {b}", x))

print("\nCOMBOS")
print(line("SPY sqz AND above 21", res[res.spy_sqz & res.spy_above21]))
print(line("SPY sqz AND below 21", res[res.spy_sqz & ~res.spy_above21]))
print(line("SPY no sqz AND above 21", res[~res.spy_sqz & res.spy_above21]))
print(line("SPY no sqz AND below 21", res[~res.spy_sqz & ~res.spy_above21]))
print(line("SPY wk hist>0 & daily above 21", res[res.spy_w_histpos & res.spy_above21]))
print(line("SPY wk hist<=0 & daily below 21", res[~res.spy_w_histpos & ~res.spy_above21]))

print("\nBY TF - SPY daily squeeze YES vs NO, above21 YES vs NO")
for tf in ("D", "2D", "3D", "W"):
    x = res[res.tf == tf]
    print(line(f"{tf} SPY sqz YES", x[x.spy_sqz]))
    print(line(f"{tf} SPY sqz NO", x[~x.spy_sqz]))
    print(line(f"{tf} SPY above21 YES", x[x.spy_above21]))
    print(line(f"{tf} SPY above21 NO", x[~x.spy_above21]))

print("\nWINNERS vs LOSERS (EMA-stop): share in each SPY state + SPY return during trade (hindsight)")
for lbl, x in (("winners", res[res.win]), ("losers", res[~res.win])):
    print(
        f"{lbl:8s} n={len(x):5d} | SPY sqz {100*x.spy_sqz.mean():3.0f}% above21 {100*x.spy_above21.mean():3.0f}% histpos {100*x.spy_histpos.mean():3.0f}% "
        f"above200 {100*x.spy_above200.mean():3.0f}% wk histpos {100*x.spy_w_histpos.mean():3.0f}% | SPY ret20 at entry {100*x.spy_ret20.mean():+5.2f}% "
        f"| SPY return during trade mean {100*x.spy_ret_during.mean():+5.2f}% median {100*x.spy_ret_during.median():+5.2f}%"
    )
print(f"corr(stock trade return, SPY return during trade) = {res.ret_stopEMA.corr(res.spy_ret_during):.2f}")

print("\nSPREAD CHECK (mean R EMA-stop, best minus worst state) for comparison with depth/sideways effects (~0.5R)")
spreads = {}
for col in ("spy_sqz", "spy_above21", "spy_histpos", "spy_histrise", "spy_above200", "spy_w_histpos", "spy_w_above21", "spy_w_sqz"):
    a = res[res[col]].R_ema_w.mean()
    b = res[~res[col]].R_ema_w.mean()
    spreads[col] = a - b
    print(f"  {col:15s} YES - NO = {a-b:+.2f}R")

print("\nAAPL daily examples since 2018 (SPY state at entry)")
x = res[(res.sym == "AAPL") & (res.tf == "D") & (res.entry_dt >= "2018-01-01")]
for r in x.itertuples():
    print(f"  {r.entry_date} depth {r.depth*100:2.0f}% | SPY sqz={'Y' if r.spy_sqz else 'N'} above21={'Y' if r.spy_above21 else 'N'} histpos={'Y' if r.spy_histpos else 'N'} | ret {r.ret_stopEMA*100:+5.1f}% R(EMA) {r.R_ema:+5.2f}")
