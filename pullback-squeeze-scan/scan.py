"""Pullback + squeeze candidate finder (daily bars) - for the user to eyeball, not a verdict.

Rules (user's words, see memory project_pullback_squeeze_scanner):
 1 strong move up (impulse)
 2 then sideways with a lesser pullback (fib depth measured, shallow = better)
 3 squeeze ON (Big3 squeeze: BB(20,2.0) upper < Keltner(20,1.75) upper)
 4 ENTRY = price touches 21 EMA
 5 STOP  = close below 21 EMA, OR lowest point of pullback (both reported)
 6 EXIT  = Big3 histogram (24/52/9) crosses back below 0

Tunable guesses (mine, NOT the user's): IMP_MIN, IMP_MAX_BARS, LOOKBACK, MIN_BARS_SINCE_H, MAX_DEPTH.
Squeeze Ultra is not in the repo, so only Big3 is used.
"""
import importlib.util
import pathlib
import random
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "universe", ROOT.parent / "backtester" / "src" / "backtester" / "scanner" / "universe.py"
)
uni = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uni)
TICKERS = uni.SP500_TOP_100

IMP_MIN = 0.15        # impulse must gain >= 15% low->high
IMP_MAX_BARS = 40     # ...within 40 bars
LOOKBACK = 45         # swing high must be within the last 45 bars
MIN_BARS_SINCE_H = 5  # at least 5 bars of sideways after the high
MAX_DEPTH = 0.50      # keep pullbacks up to 50% of the impulse; grade by depth
GAP = 20              # min bars between candidates on one symbol
N_CHARTS = 16


def prep(df):
    c, h, l = df["Close"], df["High"], df["Low"]
    df["ema21"] = c.ewm(span=21, adjust=False).mean()
    v = c.ewm(span=24, adjust=False).mean() - c.ewm(span=52, adjust=False).mean()
    df["hist"] = v - v.ewm(span=9, adjust=False).mean()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    sd = c.rolling(20).std(ddof=0)
    df["sqz"] = (2.0 * sd) < (1.75 * tr.rolling(20).mean())
    return df


def grade(depth):
    return "A" if depth <= 0.382 else "B"


def simulate(df, t, pb_low):
    n = len(df)
    C, L, E, HI, H = (df[k].values for k in ("Close", "Low", "ema21", "hist", "High"))
    entry = E[t]
    armed, hist_x, stop_a, stop_b = False, None, None, None
    for j in range(t + 1, n):
        if HI[j] > 0:
            armed = True
        if hist_x is None and armed and HI[j] < 0:
            hist_x = j
        if stop_a is None and C[j] < E[j]:
            stop_a = j
        if stop_b is None and L[j] < pb_low:
            stop_b = j
        if hist_x is not None and stop_a is not None and stop_b is not None:
            break

    def resolve(stop_j, stop_px_fn):
        cands = [(x, k) for x, k in ((hist_x, "hist<0"), (stop_j, "stop")) if x is not None]
        if not cands:
            return n - 1, "open", C[-1] / entry - 1
        j, why = min(cands)
        px = C[j] if why == "hist<0" else stop_px_fn(j)
        return j, why, px / entry - 1

    ja, wa, ra = resolve(stop_a, lambda j: C[j])
    jb, wb, rb = resolve(stop_b, lambda j: pb_low)
    jx = hist_x if hist_x is not None else n - 1
    mfe = H[t + 1 : jx + 1].max() / entry - 1 if jx > t else 0.0
    return dict(
        ret_stopEMA=ra, why_stopEMA=wa, bars_stopEMA=ja - t,
        ret_stopLow=rb, why_stopLow=wb, bars_stopLow=jb - t,
        hist_exit_idx=hist_x, mfe_to_hist_exit=mfe,
    )


def find(sym, df, rising=False, near=0.01, swing="either", basis="body"):
    """rising=False: original entry (touch EMA from above).
    rising=True: user's refinement - don't enter while Big3 hist is falling; wait for hist rising
    and price near (within `near`) the 21 EMA, close >= EMA, squeeze on."""
    n = len(df)
    H, L, C, E, S, HI = (df[k].values for k in ("High", "Low", "Close", "ema21", "sqz", "hist"))
    BODY_LO = np.minimum(df["Open"].values, C)
    out, last = [], -999
    for t in range(80, n):
        if t - last < GAP:
            continue
        if rising:
            if not (S[t] and L[t] <= E[t] * (1 + near) and C[t] >= E[t] and HI[t] > HI[t - 1]):
                continue
        elif not (S[t] and L[t] <= E[t] and C[t] >= E[t] and C[t - 1] > E[t - 1]):
            continue
        w0 = max(0, t - LOOKBACK)
        modes = ("window_high", "window_low") if swing == "either" else (swing,)
        picked = None
        for mode in modes:
            if mode == "window_low":
                # impulse = lowest low in window -> highest high AFTER it (finds the latest major swing
                # even when an older, higher peak sits in the window - e.g. TSLA 2025)
                lo = w0 + int(np.argmin(L[w0 : t + 1]))
                if lo >= t - MIN_BARS_SINCE_H:
                    continue
                hi = lo + int(np.argmax(H[lo : t + 1]))
                if hi - lo > IMP_MAX_BARS:
                    continue
            else:
                hi = w0 + int(np.argmax(H[w0 : t + 1]))
                if t - hi < MIN_BARS_SINCE_H:
                    continue
                l0 = max(0, hi - IMP_MAX_BARS)
                lo = l0 + int(np.argmin(L[l0 : hi + 1]))
            if t - hi < MIN_BARS_SINCE_H or lo >= hi:
                continue
            rng = H[hi] - L[lo]  # fib swing is wick-to-wick, as drawn on the chart
            if rng / L[lo] < IMP_MIN:
                continue
            pb_wick = L[hi : t + 1].min()
            pb_body = BODY_LO[hi : t + 1].min()  # lowest body (min of open/close) in the pullback
            pb_ref = pb_body if basis == "body" else pb_wick
            depth = (H[hi] - pb_ref) / rng
            if depth > MAX_DEPTH:
                continue
            picked = (lo, hi, rng, pb_wick, depth, (H[hi] - pb_wick) / rng, mode)
            break
        if picked is None:
            continue
        lo, hi, rng, pb_low, depth, wick_depth, mode = picked
        last = t
        b0 = max(hi, t - 9)  # sideways measure: range of the last <=10 bars relative to the impulse range
        band_ratio = (H[b0 : t + 1].max() - L[b0 : t + 1].min()) / rng
        rec = dict(
            sym=sym, entry_date=df.index[t].date(), low_date=df.index[lo].date(),
            high_date=df.index[hi].date(), impulse_pct=rng / L[lo], depth=depth, wick_depth=wick_depth,
            grade=grade(depth), swing_mode=mode, entry_px=E[t], t=t, lo=lo, hi=hi, pb_low=pb_low,
            cons_bars=t - hi, band_ratio=band_ratio,
        )
        rec.update(simulate(df, t, pb_low))
        out.append(rec)
    return out


def chart(df, r, path):
    t, lo, hi = r["t"], r["lo"], r["hi"]
    end = min(len(df) - 1, (r["hist_exit_idx"] or t + 40) + 12)
    s = max(0, lo - 12)
    d = df.iloc[s : end + 1]
    x = np.arange(len(d))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), gridspec_kw={"height_ratios": [3, 1]}, sharex=True)
    for i, (_, row) in enumerate(d.iterrows()):
        col = "#26a69a" if row.Close >= row.Open else "#ef5350"
        a1.vlines(i, row.Low, row.High, color=col, lw=1)
        a1.add_patch(plt.Rectangle((i - 0.3, min(row.Open, row.Close)), 0.6, abs(row.Close - row.Open) or 0.01, color=col))
    a1.plot(x, d["ema21"].values, color="black", lw=1.2, label="21 EMA")
    Hh, Ll = df.High.values[hi], df.Low.values[lo]
    for f in (0.236, 0.382, 0.5):
        a1.axhline(Hh - f * (Hh - Ll), color="gray", lw=0.6, ls="--")
        a1.text(len(d) - 1, Hh - f * (Hh - Ll), f"{f*100:.1f}%", fontsize=7, va="bottom", ha="right")
    a1.scatter(lo - s, Ll, marker="^", color="blue", s=50, zorder=5)
    a1.scatter(hi - s, Hh, marker="v", color="purple", s=50, zorder=5)
    a1.scatter(t - s, r["entry_px"], marker="o", color="orange", edgecolor="k", s=80, zorder=6, label="entry (EMA touch)")
    if r["hist_exit_idx"] is not None:
        a1.axvline(r["hist_exit_idx"] - s, color="red", lw=0.8, ls=":", label="hist<0 exit")
    a1.set_title(
        f"{r['sym']}  entry {r['entry_date']}  impulse +{r['impulse_pct']*100:.0f}%  "
        f"pullback {r['depth']*100:.0f}% (grade {r['grade']})"
    )
    a1.legend(loc="upper left", fontsize=8)
    h = d["hist"].values
    a2.bar(x, h, color=np.where(h >= 0, "#26a69a", "#ef5350"))
    a2.axhline(0, color="k", lw=0.6)
    sq = d["sqz"].values
    a2.scatter(x[sq], np.zeros(sq.sum()), color="orange", s=14, zorder=5, label="Big3 squeeze on")
    a2.legend(loc="upper left", fontsize=8)
    step = max(1, len(d) // 10)
    a2.set_xticks(x[::step])
    a2.set_xticklabels([str(i.date()) for i in d.index[::step]], rotation=30, fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


def main():
    raw = yf.download(TICKERS, start="2015-06-01", auto_adjust=True, group_by="ticker", progress=False, threads=True)
    rows, frames = [], {}
    for sym in TICKERS:
        try:
            df = raw[sym].dropna(subset=["Close"]).copy()
        except KeyError:
            continue
        if len(df) < 200:
            continue
        df = prep(df)
        frames[sym] = df
        rows += find(sym, df)
    res = pd.DataFrame(rows)
    keep = [c for c in res.columns if c not in ("t", "lo", "hi", "hist_exit_idx")]
    res[keep].to_csv(ROOT / "candidates.csv", index=False)
    print(f"symbols {len(frames)}, candidates {len(res)}  (A={int((res.grade=='A').sum())}, B={int((res.grade=='B').sum())})")

    random.seed(7)
    pool = list(res.index)
    random.shuffle(pool)
    seen, pick = set(), []
    for i in pool:
        if res.loc[i, "sym"] not in seen:
            seen.add(res.loc[i, "sym"])
            pick.append(i)
        if len(pick) == N_CHARTS:
            break
    pick.sort(key=lambda i: res.loc[i, "entry_date"])
    lines = []
    for k, i in enumerate(pick, 1):
        r = res.loc[i].to_dict()
        r["hist_exit_idx"] = None if pd.isna(r["hist_exit_idx"]) else int(r["hist_exit_idx"])
        path = OUT / f"{k:02d}_{r['sym']}_{r['entry_date']}.png"
        chart(frames[r["sym"]], r, path)
        lines.append(
            f"{k:02d} | {r['sym']:5s} | {r['entry_date']} | imp +{r['impulse_pct']*100:4.0f}% | depth {r['depth']*100:3.0f}% {r['grade']} | "
            f"stopEMA {r['ret_stopEMA']*100:+6.1f}% ({r['why_stopEMA']},{int(r['bars_stopEMA'])}b) | "
            f"stopLow {r['ret_stopLow']*100:+6.1f}% ({r['why_stopLow']},{int(r['bars_stopLow'])}b)"
        )
    print("\n".join(lines))
    print("charts ->", OUT)


if __name__ == "__main__":
    main()
