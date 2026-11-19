"""Old swing pick (window max high) vs new (window low -> highest high after it)."""
import numpy as np, pandas as pd, yfinance as yf
import scan
from mtf import AGG
S16 = [("WFC","2017-01-05"),("F","2017-02-17"),("NVDA","2017-06-26"),("SCHW","2017-11-06"),("SBUX","2018-12-06"),("WMT","2019-03-14"),("MCD","2020-05-19"),("GOOGL","2021-03-05"),("C","2021-03-29"),("AVGO","2024-02-20"),("CME","2024-09-24"),("ADP","2024-09-26"),("T","2024-10-04"),("V","2024-12-09"),("MO","2025-10-06"),("AMAT","2026-05-04")]
raw = yf.download(scan.TICKERS, start="2015-06-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
old, new = [], []
for sym in scan.TICKERS:
    try: df = raw[sym].dropna(subset=["Close"]).copy()
    except KeyError: continue
    if len(df) < 200: continue
    df = scan.prep(df)
    old += scan.find(sym, df, swing="window_high")
    new += scan.find(sym, df, swing="window_low")
old, new = pd.DataFrame(old), pd.DataFrame(new)
print("D candidates old", len(old), "new", len(new))
for lbl, d in (("old", old), ("new", new)):
    print(lbl, f"win {100*(d.ret_stopEMA>0).mean():.0f}% mean {100*d.ret_stopEMA.mean():+.2f}% 1bar {100*(d.bars_stopEMA<=1).mean():.0f}% A {100*(d.grade=='A').mean():.0f}%")
miss = []
for s, d in S16:
    x = new[(new.sym == s) & ((pd.to_datetime(new.entry_date) - pd.Timestamp(d)).abs() <= pd.Timedelta(days=5))]
    if x.empty: miss.append((s, d))
print("reviewed samples no longer found:", miss or "none")

# TSLA 3D with the new swing pick (depth cap raised to 0.8 to see everything)
r = yf.download("TSLA", start="2010-06-29", auto_adjust=True, progress=False)
r.columns = r.columns.get_level_values(0); r = r[["Open","High","Low","Close"]].dropna()
d = r.iloc[: len(r)//3*3]; f = d.groupby(np.arange(len(d))//3).agg(**AGG); f.index = d.index[::3]; f = scan.prep(f)
scan.MAX_DEPTH = 0.8
print("\nTSLA 3D, new swing pick, entries since 2025-04:")
for x in scan.find("TSLA", f, swing="window_low"):
    if str(x["entry_date"]) >= "2025-04-01":
        print(" ", x["entry_date"], f"impulse {x['low_date']}->{x['high_date']} +{x['impulse_pct']*100:.0f}% wick depth {x['depth']*100:.0f}% close depth {x['close_depth']*100:.0f}% | stopEMA {x['ret_stopEMA']*100:+.1f}% ({x['why_stopEMA']},{int(x['bars_stopEMA'])}b)")
