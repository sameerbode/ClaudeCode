"""
Tr3ndy Edges - HTF Edge Touch Backtest (Weekly / Monthly / Yearly)
==================================================================

Same idea as the daily backtest, but the "session" is a full week / month /
year, and the levels come from the PRIOR period's H/L. We use DAILY bars
to walk through each period - daily resolution is fine for tracking which
day first touched an edge inside a week/month/year.

Using daily bars also gives us 20+ years of history for free.
"""

import sys
import pandas as pd
import yfinance as yf

TICKERS = ["SPY", "QQQ", "AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "META", "AMD", "GOOGL"]
PERIOD  = "20y"


def fetch_daily(tkr):
    df = yf.download(tkr, period=PERIOD, interval="1d",
                     auto_adjust=False, progress=False)
    if df.empty:
        return None
    df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
    df.index = pd.to_datetime(df.index)
    return df[["Open", "High", "Low", "Close"]]


def period_key(idx, freq):
    if freq == "W":
        # ISO week start (Monday)
        return idx.to_period("W").start_time
    if freq == "M":
        return idx.to_period("M").start_time
    if freq == "Y":
        return idx.to_period("Y").start_time
    raise ValueError(freq)


def backtest(df, freq):
    """freq in {'W','M','Y'}"""
    df = df.copy()
    df["pkey"] = period_key(df.index, freq)

    # period H/L from grouping
    grp = df.groupby("pkey").agg(H=("High", "max"), L=("Low", "min"))
    grp["prevH"] = grp["H"].shift(1)
    grp["prevL"] = grp["L"].shift(1)
    grp = grp.dropna()
    rng = grp["prevH"] - grp["prevL"]
    grp["LE"]  = grp["prevH"] - rng * 0.887
    grp["UE"]  = grp["prevL"] + rng * 0.887
    grp["MID"] = grp["prevL"] + rng * 0.5

    rows = []
    for pk, lvls in grp.iterrows():
        bars = df[df["pkey"] == pk]
        if bars.empty:
            continue
        LE, MID, UE = lvls["LE"], lvls["MID"], lvls["UE"]

        le_idx = bars.index[bars["Low"] <= LE]
        if len(le_idx) > 0:
            after = bars.loc[le_idx[0]:]
            rows.append({"side": "LE",
                         "mid_hit": bool((after["High"] >= MID).any()),
                         "far_hit": bool((after["High"] >= UE).any())})

        ue_idx = bars.index[bars["High"] >= UE]
        if len(ue_idx) > 0:
            after = bars.loc[ue_idx[0]:]
            rows.append({"side": "UE",
                         "mid_hit": bool((after["Low"] <= MID).any()),
                         "far_hit": bool((after["Low"] <= LE).any())})

    return pd.DataFrame(rows)


def summarize(df):
    out = {}
    for side in ["LE", "UE"]:
        sub = df[df["side"] == side]
        n = len(sub)
        out[side] = (n,
                     sub["mid_hit"].mean() * 100 if n else 0.0,
                     sub["far_hit"].mean() * 100 if n else 0.0)
    return out


def run_freq(freq, label):
    print(f"\n=== {label} EDGES ({PERIOD} daily bars) ===")
    print(f"{'ticker':<8}{'LE n':>6}{'->MID%':>9}{'->UE%':>9}   "
          f"{'UE n':>6}{'->MID%':>9}{'->LE%':>9}")
    print("-" * 64)
    all_rows = []
    for tkr in TICKERS:
        df = fetch_daily(tkr)
        if df is None or df.empty:
            print(f"{tkr:<8} no data")
            continue
        res = backtest(df, freq)
        if res.empty:
            print(f"{tkr:<8} no events")
            continue
        all_rows.append(res.assign(ticker=tkr))
        s = summarize(res)
        ln, lm, lf = s["LE"]
        un, um, uf = s["UE"]
        print(f"{tkr:<8}{ln:>6}{lm:>9.1f}{lf:>9.1f}   "
              f"{un:>6}{um:>9.1f}{uf:>9.1f}")
    if all_rows:
        combo = pd.concat(all_rows)
        s = summarize(combo)
        ln, lm, lf = s["LE"]
        un, um, uf = s["UE"]
        print("-" * 64)
        print(f"{'ALL':<8}{ln:>6}{lm:>9.1f}{lf:>9.1f}   "
              f"{un:>6}{um:>9.1f}{uf:>9.1f}")
        return s
    return None


def main():
    print(f"Tr3ndy Edges HTF Backtest - daily bars, {PERIOD}")
    run_freq("W", "WEEKLY")
    run_freq("M", "MONTHLY")
    run_freq("Y", "YEARLY")


if __name__ == "__main__":
    main()
