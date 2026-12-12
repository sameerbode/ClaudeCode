"""
Day2-Inside Strategy

Setup: Inside candle (Day 1 close inside Day 0 body) → Trade Day 2
Entry: 5 EMA crosses 12 EMA on 5 min (both longs and shorts)
Exit:  5 EMA crosses 12 EMA opposite direction on 5 min
Session: Cash hours (8:30 AM - 3:00 PM CST), pre-open defer 8:00-8:30 AM

Usage:
  python day2_inside.py TICKER [--days 30]
"""
import sys
import os
import argparse

sys.stdout.reconfigure(encoding="utf-8")
os.environ["PYTHONIOENCODING"] = "utf-8"

import yfinance as yf
import pandas as pd
import numpy as np


def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()


def fmt_time(ts):
    return ts.strftime("%m/%d %I:%M %p").replace(" 0", " ")


def session_check(ts):
    h, m = ts.hour, ts.minute
    t = h * 60 + m
    if 8 * 60 + 30 <= t <= 15 * 60:
        return "CASH"
    elif 8 * 60 <= t < 8 * 60 + 30:
        return "PRE_WINDOW"
    return "SKIP"


def find_inside_days(dfd):
    """Find days where close is inside previous day's body."""
    dfd["body_top"] = dfd[["Open", "Close"]].max(axis=1)
    dfd["body_bot"] = dfd[["Open", "Close"]].min(axis=1)

    inside_days = []
    for i in range(1, len(dfd)):
        prev_top = dfd["body_top"].iloc[i - 1]
        prev_bot = dfd["body_bot"].iloc[i - 1]
        curr_close = dfd["Close"].iloc[i]
        if prev_bot <= curr_close <= prev_top:
            inside_days.append(
                {
                    "day0": dfd.index[i - 1],
                    "day1": dfd.index[i],
                    "day0_body_top": prev_top,
                    "day0_body_bot": prev_bot,
                    "day0_body": f"{prev_bot:.2f}-{prev_top:.2f}",
                    "day1_close": curr_close,
                    "day1_idx": i,
                }
            )
    return inside_days


def run_strategy(ticker, period="30d", bias_mode="both"):
    """Run day2-inside strategy on a ticker.

    bias_mode:
      "both"      — take longs and shorts freely (flip on every cross)
      "day1_close" — price above Day 1 close = longs only, below = shorts only
      "gap"        — Day 2 open above Day 1 close = longs only, below = shorts only
      "day1_close_deferred" — same as day1_close but deferred entries check bias at cash open, not signal time
      "day2_day0"  — price must break Day 0 body (closed 5min candle above top = longs, below bottom = shorts)
    """
    t = yf.Ticker(ticker)
    dfd = t.history(period="3mo", interval="1d")
    if dfd.empty or len(dfd) < 5:
        return []

    inside_days = find_inside_days(dfd)
    if not inside_days:
        return []

    # Get 5min data
    df5 = t.history(period=period, interval="5m", prepost=True)
    if df5.empty:
        return []

    df5.index = df5.index.tz_convert("US/Central")
    df5["ema5"] = ema(df5["Close"], 5)
    df5["ema12"] = ema(df5["Close"], 12)
    df5["cross_up"] = (df5["ema5"] > df5["ema12"]) & (
        df5["ema5"].shift(1) <= df5["ema12"].shift(1)
    )
    df5["cross_down"] = (df5["ema5"] < df5["ema12"]) & (
        df5["ema5"].shift(1) >= df5["ema12"].shift(1)
    )

    all_trades = []

    for ic in inside_days:
        day1_idx = ic["day1_idx"]
        if day1_idx + 1 >= len(dfd):
            continue
        day2_date = dfd.index[day1_idx + 1].date()
        day1_close = float(ic["day1_close"])

        # Get 5min bars for day2 only
        day2_bars = df5[df5.index.date == day2_date]
        if len(day2_bars) < 10:
            continue

        # Determine gap direction (Day 2 open vs Day 1 close)
        day2_open = float(day2_bars.iloc[0]["Open"])
        gap_bias = "LONG" if day2_open > day1_close else "SHORT"

        # Day 0 body levels for day2_day0 mode
        day0_top = float(ic["day0_body_top"])
        day0_bot = float(ic["day0_body_bot"])
        broke_above = False
        broke_below = False

        in_trade = False
        trade_dir = None
        deferred = None
        entry_bar = 0

        def allowed_dir(direction, price):
            """Check if direction is allowed based on bias_mode."""
            if bias_mode == "both":
                return True
            elif bias_mode in ("day1_close", "day1_close_deferred"):
                if direction == "LONG" and price >= day1_close:
                    return True
                if direction == "SHORT" and price < day1_close:
                    return True
                return False
            elif bias_mode == "gap":
                return direction == gap_bias
            elif bias_mode == "day2_day0":
                if direction == "LONG" and broke_above:
                    return True
                if direction == "SHORT" and broke_below:
                    return True
                return False
            return True

        for i in range(1, len(day2_bars)):
            row = day2_bars.iloc[i]
            ts = day2_bars.index[i]
            sess = session_check(ts)

            # day2_day0: track breakout using previous closed candle
            if bias_mode == "day2_day0" and i >= 2:
                prev_close = float(day2_bars.iloc[i - 1]["Close"])
                if prev_close > day0_top:
                    broke_above = True
                if prev_close < day0_bot:
                    broke_below = True

            # Handle deferred entry at cash open
            if deferred and not in_trade:
                if ts.hour == 8 and ts.minute >= 30:
                    if deferred["dir"] == "LONG" and row["ema5"] > row["ema12"] and allowed_dir("LONG", row["Close"]):
                        in_trade = True
                        entry_bar = i
                        entry_price = row["Close"]
                        entry_time = ts
                        trade_dir = "LONG"
                        entry_note = f"Deferred from {fmt_time(deferred['time'])}"
                    elif deferred["dir"] == "SHORT" and row["ema5"] < row["ema12"] and allowed_dir("SHORT", row["Close"]):
                        in_trade = True
                        entry_bar = i
                        entry_price = row["Close"]
                        entry_time = ts
                        trade_dir = "SHORT"
                        entry_note = f"Deferred from {fmt_time(deferred['time'])}"
                    deferred = None

            if not in_trade:
                if row["cross_up"]:
                    if sess == "CASH" and allowed_dir("LONG", row["Close"]):
                        in_trade = True
                        entry_bar = i
                        entry_price = row["Close"]
                        entry_time = ts
                        trade_dir = "LONG"
                        entry_note = "Cash session"
                    elif sess == "PRE_WINDOW":
                        if bias_mode in ("day1_close_deferred", "day2_day0") or allowed_dir("LONG", row["Close"]):
                            deferred = {"dir": "LONG", "time": ts}
                elif row["cross_down"]:
                    if sess == "CASH" and allowed_dir("SHORT", row["Close"]):
                        in_trade = True
                        entry_bar = i
                        entry_price = row["Close"]
                        entry_time = ts
                        trade_dir = "SHORT"
                        entry_note = "Cash session"
                    elif sess == "PRE_WINDOW":
                        if bias_mode in ("day1_close_deferred", "day2_day0") or allowed_dir("SHORT", row["Close"]):
                            deferred = {"dir": "SHORT", "time": ts}

            elif in_trade:
                exit_signal = (trade_dir == "LONG" and row["cross_down"]) or (
                    trade_dir == "SHORT" and row["cross_up"]
                )
                # Force close at 3:00 PM CST if still in trade
                eod = ts.hour == 15 and ts.minute == 0
                if exit_signal or eod:
                    exit_price = row["Close"]
                    exit_time = ts
                    if trade_dir == "LONG":
                        pnl = ((exit_price / entry_price) - 1) * 100
                    else:
                        pnl = ((entry_price / exit_price) - 1) * 100

                    all_trades.append(
                        {
                            "ticker": ticker,
                            "day0": ic["day0"].strftime("%m/%d"),
                            "day1": ic["day1"].strftime("%m/%d"),
                            "day2": str(day2_date.strftime("%m/%d")),
                            "day0_body": ic["day0_body"],
                            "day1_close": day1_close,
                            "direction": trade_dir,
                            "entry": entry_time,
                            "exit": exit_time,
                            "entry_p": entry_price,
                            "exit_p": exit_price,
                            "pnl": pnl,
                            "duration_min": (i - entry_bar) * 5,
                            "note": entry_note + (" [EOD close]" if eod and not exit_signal else ""),
                            "bias_mode": bias_mode,
                        }
                    )
                    in_trade = False
                    trade_dir = None

                    # Flip: exit cross is also entry for opposite direction
                    if exit_signal and not eod and sess == "CASH":
                        flip_dir = "SHORT" if row["cross_down"] else "LONG"
                        if allowed_dir(flip_dir, row["Close"]):
                            in_trade = True
                            entry_bar = i
                            entry_price = row["Close"]
                            entry_time = ts
                            trade_dir = flip_dir
                            entry_note = "Flip"

    return all_trades


def print_trades(trades, ticker):
    """Print trade results."""
    print(f"\n{'='*80}")
    print(f"  DAY2-INSIDE STRATEGY \u2014 {ticker} \u2014 {len(trades)} trades")
    print(f"  All times CST")
    print(f"{'='*80}")

    for j, t in enumerate(trades, 1):
        status = "WIN" if t["pnl"] > 0 else "LOSS"
        print(f"\n  Trade {j} [{status}] {t['direction']}")
        print(
            f"    Setup: Day0={t['day0']} body=[{t['day0_body']}] -> Day1={t['day1']} (inside) -> Day2={t['day2']}"
        )
        print(f"    Entry: {fmt_time(t['entry'])} CST  @ ${t['entry_p']:.2f}  ({t['note']})")
        print(f"    Exit:  {fmt_time(t['exit'])} CST  @ ${t['exit_p']:.2f}")
        print(f"    P&L:   {t['pnl']:+.2f}%  ({t['duration_min']} min)")

    print(f"\n  {'~'*60}")
    print(f"  Total: {len(trades)} trades")
    if trades:
        winners = [t for t in trades if t["pnl"] > 0]
        losers = [t for t in trades if t["pnl"] <= 0]
        longs = [t for t in trades if t["direction"] == "LONG"]
        shorts = [t for t in trades if t["direction"] == "SHORT"]
        print(
            f"  Winners: {len(winners)}/{len(trades)} ({len(winners)/len(trades)*100:.0f}% WR)"
        )
        if winners:
            print(f"  Avg win:  +{np.mean([t['pnl'] for t in winners]):.2f}%")
        if losers:
            print(f"  Avg loss: {np.mean([t['pnl'] for t in losers]):.2f}%")
        print(f"  Total P&L: {sum(t['pnl'] for t in trades):+.2f}%")
        print(
            f"  Longs:  {len(longs)} ({len([t for t in longs if t['pnl']>0])}W/{len([t for t in longs if t['pnl']<=0])}L)"
        )
        print(
            f"  Shorts: {len(shorts)} ({len([t for t in shorts if t['pnl']>0])}W/{len([t for t in shorts if t['pnl']<=0])}L)"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Day2-Inside Strategy")
    parser.add_argument("ticker", help="Stock ticker symbol")
    parser.add_argument("--days", type=int, default=30, help="5min lookback days (default: 30)")
    args = parser.parse_args()

    period = f"{args.days}d"
    trades = run_strategy(args.ticker.upper(), period=period)
    if trades:
        print_trades(trades, args.ticker.upper())
    else:
        print(f"No trades found for {args.ticker.upper()}")
