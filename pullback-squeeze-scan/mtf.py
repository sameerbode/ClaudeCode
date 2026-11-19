"""Multi-timeframe scan: D, 2D, 3D, W built from daily bars. Same rules, same bar-count params per TF.
2D/3D bars are END-anchored blocks of N trading days (so the latest bars align with a live chart);
the user's platform may anchor differently - flagged as an open question.
"""
import pathlib
import random

import numpy as np
import pandas as pd
import yfinance as yf

import scan

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "charts_mtf"
OUT.mkdir(exist_ok=True)
AGG = dict(Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"), Close=("Close", "last"))


def block(df, n):
    # FORWARD-anchored from the first bar of history (how charting platforms build 2D/3D bars).
    # Verified on TSLA: this alignment puts a 3D bar at 2025-08-08, next to the user's Aug 9 2025 bar;
    # end-anchoring did not reproduce the user's TSLA 3D setup.
    d = df
    g = np.arange(len(d)) // n
    out = d.groupby(g).agg(**AGG)
    out.index = d.index[::n]
    return out


def weekly(df):
    return df.resample("W-FRI").agg(**AGG).dropna()


def tf_frames(df):
    return {"D": df, "2D": block(df, 2), "3D": block(df, 3), "W": weekly(df)}


def stat_row(tf, d):
    return (
        f"{tf:3s} n={len(d):5d} | EMA-stop win {100*(d.ret_stopEMA>0).mean():3.0f}% mean {100*d.ret_stopEMA.mean():+5.2f}% "
        f"med {100*d.ret_stopEMA.median():+5.2f}% 1bar {100*(d.bars_stopEMA<=1).mean():3.0f}% | "
        f"low-stop win {100*(d.ret_stopLow>0).mean():3.0f}% mean {100*d.ret_stopLow.mean():+5.2f}% 1bar {100*(d.bars_stopLow<=1).mean():3.0f}% | "
        f"A-grade {100*(d.grade=='A').mean():3.0f}% | mfe {100*d.mfe_to_hist_exit.mean():+5.1f}%"
    )


def main():
    raw = yf.download(scan.TICKERS, start="1962-01-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
    cands, frames = [], {}
    for sym in scan.TICKERS:
        try:
            df = raw[sym].dropna(subset=["Close"]).copy()
        except KeyError:
            continue
        if len(df) < 400:
            continue
        for tf, f in tf_frames(df[["Open", "High", "Low", "Close"]]).items():
            f = scan.prep(f.copy())
            frames[(sym, tf)] = f
            for r in scan.find(sym, f):
                r["tf"] = tf
                cands.append(r)
    res = pd.DataFrame(cands)
    keep = [c for c in res.columns if c not in ("t", "lo", "hi", "hist_exit_idx")]
    res[keep].to_csv(ROOT / "candidates_mtf.csv", index=False)
    print("per-timeframe results (original entry, Big3 squeeze, bars-based rules):")
    for tf in ("D", "2D", "3D", "W"):
        print(stat_row(tf, res[res.tf == tf]))

    # overlap: same symbol, a D candidate within 7 calendar days of a higher-TF candidate
    d = res[res.tf == "D"]
    print("\noverlap with a Daily candidate (same symbol, entry within 7 days):")
    for tf in ("2D", "3D", "W"):
        h = res[res.tf == tf]
        hit = 0
        for _, r in h.iterrows():
            dd = d[d.sym == r.sym]
            if ((pd.to_datetime(dd.entry_date) - pd.to_datetime(r.entry_date)).abs() <= pd.Timedelta(days=7)).any():
                hit += 1
        print(f"  {tf}: {hit}/{len(h)} ({100*hit/len(h):.0f}%)")

    # sanity vs the user's examples (2025-2026 hits)
    print("\nuser example symbols, entries since 2025-06 (check vs TSLA 3D, AAPL W, MS, MDT):")
    for sym, tf in (("TSLA", "3D"), ("TSLA", "D"), ("AAPL", "W"), ("AAPL", "D"), ("MS", "D"), ("MDT", "D"), ("MDT", "3D")):
        x = res[(res.sym == sym) & (res.tf == tf) & (pd.to_datetime(res.entry_date) >= "2025-06-01")]
        print(f"  {sym} {tf}: " + (", ".join(f"{r.entry_date} ({r.depth*100:.0f}%{r.grade})" for r in x.itertuples()) or "none"))

    random.seed(11)
    for tf, k in (("D", 3), ("2D", 3), ("3D", 3), ("W", 3)):
        pool = list(res[res.tf == tf].index)
        random.shuffle(pool)
        seen, n = set(), 0
        for i in pool:
            r = res.loc[i].to_dict()
            if r["sym"] in seen:
                continue
            seen.add(r["sym"])
            r["hist_exit_idx"] = None if pd.isna(r["hist_exit_idx"]) else int(r["hist_exit_idx"])
            scan.chart(frames[(r["sym"], tf)], r, OUT / f"{tf}_{r['sym']}_{r['entry_date']}.png")
            n += 1
            if n == k:
                break
    print("charts ->", OUT)


if __name__ == "__main__":
    main()
