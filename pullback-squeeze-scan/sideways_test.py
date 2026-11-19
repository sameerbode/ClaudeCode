"""Depth x sideways-ness, judged in R-multiples (risk = entry - pullback low wick, floored at 1% of entry).
Sideways measures: band_ratio = range of last <=10 bars / impulse range (small = tight/sideways);
cons_bars = bars since the swing high.
R is computed for both the EMA-close stop and the pullback-low stop using the SAME risk unit.
"""
import numpy as np
import pandas as pd
import yfinance as yf

import scan
from mtf import tf_frames

scan.MAX_DEPTH = 0.80
raw = yf.download(scan.TICKERS, start="1962-01-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
rows = []
for sym in scan.TICKERS:
    try:
        df = raw[sym].dropna(subset=["Close"]).copy()
    except KeyError:
        continue
    if len(df) < 400:
        continue
    for tf, f in tf_frames(df[["Open", "High", "Low", "Close"]]).items():
        f = scan.prep(f.copy())
        for r in scan.find(sym, f):
            r["tf"] = tf
            rows.append(r)
res = pd.DataFrame(rows)

risk = np.maximum(res.entry_px - res.pb_low, 0.01 * res.entry_px)
res["R_ema"] = res.ret_stopEMA * res.entry_px / risk
res["R_low"] = res.ret_stopLow * res.entry_px / risk
for c in ("R_ema", "R_low"):
    lo, hi = res[c].quantile([0.01, 0.99])
    res[c + "_w"] = res[c].clip(lo, hi)  # winsorized so a few outliers don't dominate
res.drop(columns=["t", "lo", "hi", "hist_exit_idx"]).to_csv("candidates_sideways.csv", index=False)

res["dbucket"] = pd.cut(res.depth, [0, 0.382, 0.5, 0.618, 0.8], labels=["<=38.2", "38.2-50", "50-61.8", "61.8-80"], include_lowest=True)
res["sbucket"] = pd.qcut(res.band_ratio, 3, labels=["tight", "mid", "loose"])
print("band_ratio terciles (last-10-bar range / impulse):", [round(x, 2) for x in res.band_ratio.quantile([1 / 3, 2 / 3])])


def line(lbl, x):
    return (
        f"{lbl:22s} n={len(x):5d} | EMA-stop win {100*(x.ret_stopEMA>0).mean():3.0f}% meanR {x.R_ema_w.mean():+5.2f} medR {x.R_ema.median():+5.2f} | "
        f"low-stop win {100*(x.ret_stopLow>0).mean():3.0f}% meanR {x.R_low_w.mean():+5.2f} medR {x.R_low.median():+5.2f} | 1bar(low) {100*(x.bars_stopLow<=1).mean():3.0f}%"
    )


print("\nBY DEPTH (R units)")
for b, x in res.groupby("dbucket", observed=True):
    print(line(str(b), x))
print("\nBY SIDEWAYS (tight = last-10-bar range small vs impulse)")
for b, x in res.groupby("sbucket", observed=True):
    print(line(str(b), x))
print("\nDEPTH x SIDEWAYS")
for d, xd in res.groupby("dbucket", observed=True):
    for s, x in xd.groupby("sbucket", observed=True):
        print(line(f"{d} / {s}", x))
print("\nBY BARS IN CONSOLIDATION")
res["cbucket"] = pd.cut(res.cons_bars, [0, 8, 15, 30, 1000], labels=["5-8", "9-15", "16-30", "31+"])
for b, x in res.groupby("cbucket", observed=True):
    print(line(f"cons {b}", x))
print("\nBY TF, depth<=50 & tight")
for tf, x in res[(res.depth <= 0.5) & (res.sbucket == "tight")].groupby("tf"):
    print(line(f"{tf} <=50 tight", x))
