"""Does pullback depth (body basis) matter? Scan with a wide cap (80%), bucket by depth, compare outcomes."""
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
res.drop(columns=["t", "lo", "hi", "hist_exit_idx"]).to_csv("candidates_depth80.csv", index=False)
bins = [0, 0.236, 0.382, 0.5, 0.618, 0.8]
labels = ["<=23.6", "23.6-38.2", "38.2-50", "50-61.8", "61.8-80"]
res["bucket"] = pd.cut(res.depth, bins=bins, labels=labels, include_lowest=True)


def table(d, title):
    print(f"\n{title}")
    print(f"{'depth':10s} {'n':>5s} | EMA-stop: {'win':>4s} {'mean':>7s} {'med':>7s} {'1bar':>5s} | low-stop: {'win':>4s} {'mean':>7s} {'1bar':>5s} | {'mfe':>6s} {'se(mean)':>8s}")
    for b in labels:
        x = d[d.bucket == b]
        if len(x) < 5:
            continue
        se = x.ret_stopEMA.std() / np.sqrt(len(x))
        print(
            f"{b:10s} {len(x):5d} | {100*(x.ret_stopEMA>0).mean():9.0f}% {100*x.ret_stopEMA.mean():+6.2f}% {100*x.ret_stopEMA.median():+6.2f}% {100*(x.bars_stopEMA<=1).mean():4.0f}% | "
            f"{100*(x.ret_stopLow>0).mean():9.0f}% {100*x.ret_stopLow.mean():+6.2f}% {100*(x.bars_stopLow<=1).mean():4.0f}% | {100*x.mfe_to_hist_exit.mean():+5.1f}% {100*se:7.2f}%"
        )


table(res, "ALL timeframes")
for tf in ("D", "2D", "3D", "W"):
    table(res[res.tf == tf], f"TF {tf}")
# cumulative view: cap 50 vs cap 61.8
for cap in (0.382, 0.5, 0.618):
    x = res[res.depth <= cap]
    print(f"cap {cap*100:.1f}%: n={len(x)} win {100*(x.ret_stopEMA>0).mean():.0f}% mean {100*x.ret_stopEMA.mean():+.2f}% | low-stop win {100*(x.ret_stopLow>0).mean():.0f}% mean {100*x.ret_stopLow.mean():+.2f}%")
