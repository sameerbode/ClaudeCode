"""Does a sharp SPY selloff hurt the setup? Uses candidates_market.csv (113 stocks, depth<=50% body, D/2D/3D/W).
SPY drawdown = close / highest close of last 60 trading days - 1 at the entry date (known at entry).
'falling' = SPY close below its close 5 trading days earlier (still going down) vs 'bouncing'.
Standard errors are clustered by entry date (many signals share a date).
"""
import numpy as np
import pandas as pd
import yfinance as yf

c = pd.read_csv("candidates_market.csv", parse_dates=["entry_dt", "exit_dt"])
spy = yf.download("SPY", start="1993-01-01", auto_adjust=True, progress=False)
spy.columns = spy.columns.get_level_values(0)
s = spy.Close
st = pd.DataFrame({"dd60": s / s.rolling(60).max() - 1, "chg5": s / s.shift(5) - 1})
st.index = pd.to_datetime(st.index).as_unit("ns")
c["entry_dt"] = c.entry_dt.astype("datetime64[ns]")
c = c.sort_values("entry_dt")
c = pd.merge_asof(c, st.reset_index(names="entry_dt"), on="entry_dt", direction="backward").dropna(subset=["dd60", "chg5"])
c["falling"] = c.chg5 < 0
c["dbucket"] = pd.cut(c.dd60, [-1, -0.10, -0.07, -0.05, -0.03, 0.0001], labels=["<-10%", "-10..-7%", "-7..-5%", "-5..-3%", "-3..0%"])


def se_clustered(x):
    g = x.groupby("entry_dt").R_ema_w.mean()
    return g.std() / np.sqrt(len(g)) if len(g) > 1 else np.nan


def line(lbl, x):
    return (
        f"{lbl:28s} n={len(x):5d} dates={x.entry_dt.nunique():4d} | win {100*x.win.mean():3.0f}% meanR(EMA) {x.R_ema_w.mean():+5.2f} "
        f"(se {se_clustered(x):.2f}) meanR(low) {x.R_low_w.mean():+5.2f} medR {x.R_ema.median():+5.2f}"
    )


print(f"candidates with SPY drawdown state: {len(c)}")
print("\nBY SPY DRAWDOWN FROM 60-DAY HIGH (all timeframes)")
for b, x in c.groupby("dbucket", observed=True):
    print(line(str(b), x))
print("\nBY TIMEFRAME x SELLOFF (SPY >= 7% below 60d high  vs  < 7%)")
for tf in ("D", "2D", "3D", "W"):
    x = c[c.tf == tf]
    print(line(f"{tf} selloff (dd<=-7%)", x[x.dd60 <= -0.07]))
    print(line(f"{tf} normal (dd>-7%)", x[x.dd60 > -0.07]))
print("\nSELLOFF (dd<=-7%) still falling vs bouncing")
x = c[c.dd60 <= -0.07]
print(line("selloff + falling (5d<0)", x[x.falling]))
print(line("selloff + bouncing (5d>=0)", x[~x.falling]))
for tf in ("D", "2D", "3D", "W"):
    y = x[x.tf == tf]
    print(line(f"  {tf} falling", y[y.falling]))
    print(line(f"  {tf} bouncing", y[~y.falling]))

print("\nFILTER TEST: what if we skipped entries during a selloff?")
tot = c.R_ema_w.sum()
for name, mask in (
    ("take all", np.ones(len(c), bool)),
    ("skip dd<=-7%", c.dd60 > -0.07),
    ("skip dd<=-7% & falling", ~((c.dd60 <= -0.07) & c.falling)),
    ("skip dd<=-5%", c.dd60 > -0.05),
    ("skip dd<=-5% & falling", ~((c.dd60 <= -0.05) & c.falling)),
):
    x = c[mask]
    print(f"{name:26s} n={len(x):5d} win {100*x.win.mean():3.0f}% meanR {x.R_ema_w.mean():+5.2f} totalR {x.R_ema_w.sum():8.0f} (all: {tot:.0f})")
print("\nD only:")
d = c[c.tf == "D"]
for name, mask in (("take all", np.ones(len(d), bool)), ("skip dd<=-7%", d.dd60 > -0.07), ("skip dd<=-7% & falling", ~((d.dd60 <= -0.07) & d.falling))):
    x = d[mask]
    print(f"{name:26s} n={len(x):5d} win {100*x.win.mean():3.0f}% meanR {x.R_ema_w.mean():+5.2f} totalR {x.R_ema_w.sum():8.0f}")

print("\nSELLOFF EPISODES (distinct year-months with SPY dd<=-7% at entry), mean R per episode-month, worst/best:")
x = c[c.dd60 <= -0.07].assign(ym=lambda z: z.entry_dt.dt.to_period("M"))
g = x.groupby("ym").agg(n=("R_ema_w", "size"), meanR=("R_ema_w", "mean"), win=("win", "mean"))
g = g[g.n >= 10]
print(f"months with >=10 trades: {len(g)}, positive meanR in {int((g.meanR>0).sum())} of them")
print(g.sort_values("meanR").head(5).round(2).to_string())
print(g.sort_values("meanR").tail(5).round(2).to_string())
