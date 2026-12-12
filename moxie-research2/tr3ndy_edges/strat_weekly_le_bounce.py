"""
Weekly LE Bounce v2
===================

Entry  : First day in the week where Low <= LE -> fill at LE.
Target : MID (exit when High >= MID).
Stop   : Intraday Low <= entry * (1 - STOP_PCT) -> exit at stop price.
Time   : Friday close if neither hit.

Levels from prior-week H/L. Daily bars, 20y. One trade per symbol per week.

Same-day ambiguity:
  - If entry day's High >= MID  -> assume target hit (favorable).
  - If entry day's Close < LE   -> stopped out at close.
  - Both: target wins (target reached intrabar before close).
"""

import pandas as pd
import yfinance as yf

TICKERS = ["SPY", "XLP", "IWM", "QQQ", "RSP", "XLF"]
PERIOD  = "20y"
STOP_PCT = 0.02  # 2% below entry


def fetch(t):
    df = yf.download(t, period=PERIOD, interval="1d",
                     auto_adjust=False, progress=False)
    if df.empty:
        return None
    df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
    df.index = pd.to_datetime(df.index)
    return df[["Open", "High", "Low", "Close"]]


def backtest(df):
    df = df.copy()
    df["wkey"] = df.index.to_period("W").start_time
    grp = df.groupby("wkey").agg(H=("High", "max"), L=("Low", "min"))
    grp["prevH"] = grp["H"].shift(1)
    grp["prevL"] = grp["L"].shift(1)
    grp = grp.dropna()
    rng = grp["prevH"] - grp["prevL"]
    grp["LE"]  = grp["prevH"] - rng * 0.887
    grp["MID"] = grp["prevL"] + rng * 0.5

    trades = []
    for wk, lvls in grp.iterrows():
        bars = df[df["wkey"] == wk]
        if bars.empty:
            continue
        LE, MID = lvls["LE"], lvls["MID"]

        # find entry day
        touches = bars[bars["Low"] <= LE]
        if touches.empty:
            continue
        entry_day = touches.index[0]
        entry = LE
        stop_price = entry * (1 - STOP_PCT)

        # walk from entry day forward
        forward = bars.loc[entry_day:]
        outcome = None
        exit_price = None
        exit_day = None
        for day, row in forward.iterrows():
            hit_target = row["High"] >= MID
            hit_stop   = row["Low"]  <= stop_price
            if hit_target and hit_stop:
                # ambiguous same-day: assume stop hit first (conservative)
                outcome = "LOSS"; exit_price = stop_price; exit_day = day; break
            if hit_target:
                outcome = "WIN"; exit_price = MID; exit_day = day; break
            if hit_stop:
                outcome = "LOSS"; exit_price = stop_price; exit_day = day; break
        if outcome is None:
            outcome = "TIME"
            exit_price = forward.iloc[-1]["Close"]
            exit_day = forward.index[-1]

        trades.append({
            "week": wk, "entry_day": entry_day, "exit_day": exit_day,
            "LE": LE, "MID": MID, "entry": entry, "exit": exit_price,
            "outcome": outcome,
            "ret_pct": (exit_price / entry - 1) * 100,
        })
    return pd.DataFrame(trades)


def stats(df, label):
    n = len(df)
    if n == 0:
        return None
    wins = df[df["outcome"] == "WIN"]
    losses = df[df["outcome"] == "LOSS"]
    times = df[df["outcome"] == "TIME"]
    avg = df["ret_pct"].mean()
    win_rate = len(wins) / n * 100
    avg_win = wins["ret_pct"].mean() if len(wins) else 0
    avg_loss = losses["ret_pct"].mean() if len(losses) else 0
    avg_time = times["ret_pct"].mean() if len(times) else 0
    total = df["ret_pct"].sum()
    return {
        "label": label, "n": n, "win%": win_rate,
        "wins": len(wins), "losses": len(losses), "times": len(times),
        "avg_win%": avg_win, "avg_loss%": avg_loss, "avg_time%": avg_time,
        "avg_trade%": avg, "total_ret%": total,
    }


def main():
    print("Weekly LE Bounce v1 (20y daily)")
    print(f"{'sym':<6}{'n':>5}{'win%':>7}{'avg_w':>8}{'avg_l':>8}{'avg_t':>8}"
          f"{'avg/tr':>9}{'total%':>10}")
    print("-" * 61)
    all_trades = []
    for t in TICKERS:
        df = fetch(t)
        if df is None: print(f"{t} no data"); continue
        tr = backtest(df)
        if tr.empty: print(f"{t} no trades"); continue
        all_trades.append(tr.assign(sym=t))
        s = stats(tr, t)
        print(f"{t:<6}{s['n']:>5}{s['win%']:>7.1f}{s['avg_win%']:>8.2f}"
              f"{s['avg_loss%']:>8.2f}{s['avg_time%']:>8.2f}"
              f"{s['avg_trade%']:>9.3f}{s['total_ret%']:>10.1f}")

    if all_trades:
        combo = pd.concat(all_trades)
        s = stats(combo, "ALL")
        print("-" * 61)
        print(f"{'ALL':<6}{s['n']:>5}{s['win%']:>7.1f}{s['avg_win%']:>8.2f}"
              f"{s['avg_loss%']:>8.2f}{s['avg_time%']:>8.2f}"
              f"{s['avg_trade%']:>9.3f}{s['total_ret%']:>10.1f}")
        print(f"\nOutcome split: WIN={s['wins']} LOSS={s['losses']} TIME={s['times']}")


if __name__ == "__main__":
    main()
