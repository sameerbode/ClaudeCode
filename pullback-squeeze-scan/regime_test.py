"""How does the setup do when SPY is trending up / down / sideways?
Candidates: candidates_market.csv (113 stocks, D/2D/3D/W, body depth <= 50%).
Regime definitions (all computed from SPY daily):
  A (backward, usable at entry): 63-day return > +5% = UP, < -5% = DOWN, else SIDEWAYS
  B (backward, usable at entry): close vs 50-SMA and 50-SMA 20-day slope: UP = above & slope > +1%,
                                 DOWN = below & slope < -1%, else SIDEWAYS
  C (HINDSIGHT, centered +-30 days; explains but cannot be used live): same thresholds as A on the window
                                 [t-30, t+30]
Standard errors clustered by entry date.
"""
import numpy as np
import pandas as pd
import yfinance as yf

c = pd.read_csv("candidates_market.csv", parse_dates=["entry_dt", "exit_dt"])
spy = yf.download("SPY", start="1993-01-01", auto_adjust=True, progress=False)
spy.columns = spy.columns.get_level_values(0)
s = spy.Close
sma50 = s.rolling(50).mean()
A = s.pct_change(63)
slope = sma50 / sma50.shift(20) - 1
C = s.shift(-30) / s.shift(30) - 1  # centered: close 30 days ahead vs 30 days back


def lab(r, up, dn):
    return np.where(r > up, "UP", np.where(r < dn, "DOWN", "SIDEWAYS"))


st = pd.DataFrame(index=s.index)
st["A"] = np.where(A.isna(), None, lab(A, 0.05, -0.05))
st["B"] = np.where(slope.isna(), None, np.where((s > sma50) & (slope > 0.01), "UP", np.where((s < sma50) & (slope < -0.01), "DOWN", "SIDEWAYS")))
st["C"] = np.where(C.isna(), None, lab(C, 0.05, -0.05))
st.index = pd.to_datetime(st.index).as_unit("ns")
c["entry_dt"] = c.entry_dt.astype("datetime64[ns]")
c = c.sort_values("entry_dt")
c = pd.merge_asof(c, st.reset_index(names="entry_dt"), on="entry_dt", direction="backward")


def se(x):
    g = x.groupby("entry_dt").R_ema_w.mean()
    return g.std() / np.sqrt(len(g)) if len(g) > 1 else np.nan


def line(lbl, x):
    return (
        f"{lbl:22s} n={len(x):5d} dates={x.entry_dt.nunique():4d} | win {100*x.win.mean():3.0f}% meanR(EMA) {x.R_ema_w.mean():+5.2f} (se {se(x):.2f}) "
        f"meanR(low) {x.R_low_w.mean():+5.2f} medR {x.R_ema.median():+5.2f} ret {100*x.ret_stopEMA.mean():+5.2f}%"
    )


for col, name in (("A", "A: 63-day SPY return +-5% (usable)"), ("B", "B: SPY vs 50-SMA + slope (usable)"), ("C", "C: centered +-30d (HINDSIGHT)")):
    d = c.dropna(subset=[col])
    share = st[col].dropna().value_counts(normalize=True)
    print(f"\n=== {name}   (share of all SPY days: " + ", ".join(f"{k} {100*v:.0f}%" for k, v in share.items()) + ")")
    for k in ("UP", "SIDEWAYS", "DOWN"):
        print(line(k, d[d[col] == k]))
    for tf in ("D", "2D", "3D", "W"):
        for k in ("UP", "SIDEWAYS", "DOWN"):
            x = d[(d.tf == tf) & (d[col] == k)]
            if len(x) >= 20:
                print("   " + line(f"{tf} {k}", x))

print("\nAGREEMENT between A and B at entry (share of candidates with same label):", f"{100*(c.A == c.B).mean():.0f}%")
print("\nA x C crosstab (what regime looked like at entry vs what actually followed):")
print(pd.crosstab(c.A, c.C, margins=True))
