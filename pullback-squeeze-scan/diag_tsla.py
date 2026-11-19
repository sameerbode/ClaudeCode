"""Why is TSLA 3D (user: Aug 9 2025) not found? Try all 3 anchor offsets, print the bars and condition checks."""
import numpy as np
import pandas as pd
import yfinance as yf

import scan
from mtf import AGG

raw = yf.download("TSLA", start="2010-06-29", auto_adjust=True, progress=False)
raw.columns = raw.columns.get_level_values(0)
raw = raw[["Open", "High", "Low", "Close"]].dropna()
n = 3
for off in range(3):
    d = raw.iloc[off:]
    d = d.iloc[: len(d) // n * n]  # forward-anchored from offset
    g = np.arange(len(d)) // n
    f = d.groupby(g).agg(**AGG)
    f.index = d.index[::n]
    f = scan.prep(f)
    print(f"\n=== offset {off}: found:", [(str(r['entry_date']), f"{r['depth']*100:.0f}%") for r in scan.find("TSLA", f) if str(r['entry_date']) >= "2025-04-01"])
    if off == 0:
        s = f.loc["2025-04-15":"2025-10-15", ["Open", "High", "Low", "Close", "ema21", "hist", "sqz"]]
        pd.set_option("display.width", 200)
        print(s.round(2).to_string())
