import numpy as np, pandas as pd, yfinance as yf
import scan
from mtf import AGG, tf_frames
S16 = [("WFC","2017-01-05"),("F","2017-02-17"),("NVDA","2017-06-26"),("SCHW","2017-11-06"),("SBUX","2018-12-06"),("WMT","2019-03-14"),("MCD","2020-05-19"),("GOOGL","2021-03-05"),("C","2021-03-29"),("AVGO","2024-02-20"),("CME","2024-09-24"),("ADP","2024-09-26"),("T","2024-10-04"),("V","2024-12-09"),("MO","2025-10-06"),("AMAT","2026-05-04")]
raw = yf.download(scan.TICKERS, start="1962-01-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
rows = []
for sym in scan.TICKERS:
    try: df = raw[sym].dropna(subset=["Close"]).copy()
    except KeyError: continue
    if len(df) < 400: continue
    for tf, f in tf_frames(df[["Open","High","Low","Close"]]).items():
        f = scan.prep(f.copy())
        for r in scan.find(sym, f):
            r["tf"] = tf; rows.append(r)
res = pd.DataFrame(rows)
keep = [c for c in res.columns if c not in ("t","lo","hi","hist_exit_idx")]
res[keep].to_csv("candidates_mtf_body.csv", index=False)
print("counts by TF:", res.tf.value_counts().to_dict(), "| swing mode:", res.swing_mode.value_counts().to_dict())
for tf in ("D","2D","3D","W"):
    d = res[res.tf==tf]
    print(f"{tf:3s} n={len(d):5d} win {100*(d.ret_stopEMA>0).mean():3.0f}% mean {100*d.ret_stopEMA.mean():+5.2f}% 1bar {100*(d.bars_stopEMA<=1).mean():3.0f}% | A {100*(d.grade=='A').mean():3.0f}% | low-stop win {100*(d.ret_stopLow>0).mean():3.0f}% mean {100*d.ret_stopLow.mean():+5.2f}%")
D = res[res.tf=="D"]
miss = [(s,d) for s,d in S16 if D[(D.sym==s)&((pd.to_datetime(D.entry_date)-pd.Timestamp(d)).abs()<=pd.Timedelta(days=5))].empty]
print("16 reviewed samples (daily) not found:", miss or "none")
for sym, tf in (("TSLA","3D"),("AAPL","W"),("MS","D"),("MDT","D")):
    x = res[(res.sym==sym)&(res.tf==tf)&(pd.to_datetime(res.entry_date)>="2025-04-01")]
    print(sym, tf, [(str(r.entry_date), f"body {r.depth*100:.0f}% wick {r.wick_depth*100:.0f}%", r.swing_mode) for r in x.itertuples()] or "none")
