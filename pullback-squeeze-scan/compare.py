"""Compare original entry vs 'hist rising' entry (user's refinement)."""
import pandas as pd
import yfinance as yf

import scan


def stats(df, label):
    d = df
    for v in ("EMA", "Low"):
        r = d[f"ret_stop{v}"]
        print(
            f"{label:10s} stop{v:3s}: n={len(d)} win={100*(r>0).mean():.0f}% mean={100*r.mean():+.2f}% "
            f"median={100*r.median():+.2f}% stopped<=1bar={100*(d[f'bars_stop{v}']<=1).mean():.0f}%"
        )
    print(f"{label:10s} mfe to hist exit: mean={100*d.mfe_to_hist_exit.mean():+.1f}%")


def main():
    raw = yf.download(scan.TICKERS, start="2015-06-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
    old, new = [], []
    for sym in scan.TICKERS:
        try:
            df = raw[sym].dropna(subset=["Close"]).copy()
        except KeyError:
            continue
        if len(df) < 200:
            continue
        df = scan.prep(df)
        old += scan.find(sym, df, rising=False)
        new += scan.find(sym, df, rising=True)
    old, new = pd.DataFrame(old), pd.DataFrame(new)
    print(f"candidates: old={len(old)} new={len(new)}")
    stats(old, "OLD")
    stats(new, "NEW(rising)")

    # the 16 reviewed samples
    s16 = [
        ("WFC", "2017-01-05"), ("F", "2017-02-17"), ("NVDA", "2017-06-26"), ("SCHW", "2017-11-06"),
        ("SBUX", "2018-12-06"), ("WMT", "2019-03-14"), ("MCD", "2020-05-19"), ("GOOGL", "2021-03-05"),
        ("C", "2021-03-29"), ("AVGO", "2024-02-20"), ("CME", "2024-09-24"), ("ADP", "2024-09-26"),
        ("T", "2024-10-04"), ("V", "2024-12-09"), ("MO", "2025-10-06"), ("AMAT", "2026-05-04"),
    ]
    print("\nsample | old entry -> new entry (same swing high) | old stopEMA/stopLow -> new stopEMA/stopLow")
    for sym, d in s16:
        o = old[(old.sym == sym) & (old.entry_date.astype(str) == d)].iloc[0]
        m = new[(new.sym == sym) & (new.high_date == o.high_date)]
        fmt = lambda r: f"{r.ret_stopEMA*100:+.1f}%({r.why_stopEMA[:4]},{int(r.bars_stopEMA)}b)/{r.ret_stopLow*100:+.1f}%({r.why_stopLow[:4]},{int(r.bars_stopLow)}b)"
        if m.empty:
            print(f"{sym:5s} | {d} -> NO ENTRY | {fmt(o)} -> -")
        else:
            n = m.iloc[0]
            print(f"{sym:5s} | {d} -> {n.entry_date} | {fmt(o)} -> {fmt(n)}")


if __name__ == "__main__":
    main()
