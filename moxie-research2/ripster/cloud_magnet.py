"""
Ripster Cloud Magnet Strategy (ripster-cloud-magnet)

Theory: Cloud-to-cloud move — price inside or above a cloud gets pulled
        toward the next cloud above. Entry on 5/12 EMA cross.

Clouds:
  - 1H:  34/50 EMA of HL2
  - Daily short: 20/21 EMA of HL2
  - Daily long:  50/55 EMA of HL2

Trade rules:
  - TF: 5 min
  - Entry: 5 EMA crosses above 12 EMA
  - Exit:  5 EMA crosses below 12 EMA
  - P1: Price must be INSIDE or ABOVE the cloud (not below)
  - Session: Cash only (8:30 AM - 3:00 PM CST)
  - Pre-open window: triggers 8:00-8:30 AM CST deferred to cash open
  - Data includes extended hours for cloud calculation

Usage:
  python cloud_magnet.py TICKER [--days 5] [--near_pct 0]
"""
import sys
import argparse
import yfinance as yf
import pandas as pd
import numpy as np


def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()


def build_clouds(ticker, period_5m="5d", period_1h="60d", period_d="6mo"):
    """Fetch data and build cloud levels on 5min bars."""
    df5 = yf.Ticker(ticker).history(period=period_5m, interval="5m", prepost=True)
    df1h = yf.Ticker(ticker).history(period=period_1h, interval="1h", prepost=True)
    dfd = yf.Ticker(ticker).history(period=period_d, interval="1d")

    if df5.empty or df1h.empty:
        return None

    # 1H cloud: 34/50 EMA of HL2
    hl2_1h = (df1h["High"] + df1h["Low"]) / 2
    df1h["c1_fast"] = ema(hl2_1h, 34)
    df1h["c1_slow"] = ema(hl2_1h, 50)

    cloud1 = df1h[["c1_fast", "c1_slow"]].copy()
    cloud1.index = cloud1.index.tz_convert(df5.index.tz)
    df5 = df5.join(cloud1, how="left")
    df5[["c1_fast", "c1_slow"]] = df5[["c1_fast", "c1_slow"]].ffill()

    # Daily clouds: 20/21 and 50/55 EMA of HL2
    if not dfd.empty:
        hl2_d = (dfd["High"] + dfd["Low"]) / 2
        dfd["c2_fast"] = ema(hl2_d, 20)
        dfd["c2_slow"] = ema(hl2_d, 21)
        dfd["c3_fast"] = ema(hl2_d, 50)
        dfd["c3_slow"] = ema(hl2_d, 55)

        cloud_d = dfd[["c2_fast", "c2_slow", "c3_fast", "c3_slow"]].copy()
        if cloud_d.index.tz is None:
            cloud_d.index = cloud_d.index.tz_localize(df5.index.tz)
        else:
            cloud_d.index = cloud_d.index.tz_convert(df5.index.tz)
        df5 = df5.join(cloud_d, how="left")
        df5[["c2_fast", "c2_slow", "c3_fast", "c3_slow"]] = (
            df5[["c2_fast", "c2_slow", "c3_fast", "c3_slow"]].ffill()
        )

    # Cloud tops / bottoms
    df5["c1_top"] = df5[["c1_fast", "c1_slow"]].max(axis=1)
    df5["c1_bot"] = df5[["c1_fast", "c1_slow"]].min(axis=1)

    if "c2_fast" in df5.columns:
        df5["c2_top"] = df5[["c2_fast", "c2_slow"]].max(axis=1)
        df5["c2_bot"] = df5[["c2_fast", "c2_slow"]].min(axis=1)
        df5["c3_top"] = df5[["c3_fast", "c3_slow"]].max(axis=1)
        df5["c3_bot"] = df5[["c3_fast", "c3_slow"]].min(axis=1)

    # 5min trade EMAs
    df5["ema5"] = ema(df5["Close"], 5)
    df5["ema12"] = ema(df5["Close"], 12)

    # EMA crosses
    df5["cross_up"] = (df5["ema5"] > df5["ema12"]) & (
        df5["ema5"].shift(1) <= df5["ema12"].shift(1)
    )
    df5["cross_down"] = (df5["ema5"] < df5["ema12"]) & (
        df5["ema5"].shift(1) >= df5["ema12"].shift(1)
    )

    # Convert to CST
    df5.index = df5.index.tz_convert("US/Central")

    return df5


def is_inside_or_above(row, near_pct=0):
    """P1 filter: price must be INSIDE or ABOVE the 1H cloud.
    If near_pct > 0, also requires price within near_pct of cloud edge.
    """
    price = row["Close"]
    top, bot = row["c1_top"], row["c1_bot"]
    if pd.isna(top):
        return None
    if price < bot:
        return None

    inside = bot <= price <= top
    dist = ((price - top) / price * 100) if price > top else 0

    if near_pct > 0 and not inside and dist > near_pct:
        return None

    pos = "INSIDE" if inside else "ABOVE"
    return {"cloud": f"1H({bot:.1f}-{top:.1f})", "position": pos, "dist_pct": round(dist, 1)}


def session_check(ts):
    """Check if timestamp is in tradeable session (CST)."""
    h, m = ts.hour, ts.minute
    t = h * 60 + m
    if 8 * 60 + 30 <= t <= 15 * 60:
        return "CASH"
    elif 8 * 60 <= t < 8 * 60 + 30:
        return "PRE_WINDOW"
    return "SKIP"


def fmt_time(ts):
    return ts.strftime("%m/%d %I:%M %p").replace(" 0", " ")


def run_strategy(ticker, period="5d", near_pct=0):
    """Run cloud magnet strategy on a ticker."""
    df5 = build_clouds(ticker, period_5m=period)
    if df5 is None or len(df5) < 50:
        print(f"  Not enough data for {ticker}")
        return []

    trades = []
    in_trade = False
    deferred_entry = None

    for i in range(1, len(df5)):
        row = df5.iloc[i]
        ts = df5.index[i]

        # Check deferred entry at cash open
        if deferred_entry is not None and not in_trade:
            if ts.hour == 8 and ts.minute >= 30 and ts.date() == deferred_entry["date"]:
                hit = is_inside_or_above(row, near_pct)
                if hit and row["ema5"] > row["ema12"]:
                    in_trade = True
                    entry_bar = i
                    entry_price = row["Close"]
                    entry_time = ts
                    entry_info = hit
                    entry_note = f"Deferred from {fmt_time(deferred_entry['time'])}"
                deferred_entry = None
            elif ts.date() != deferred_entry["date"]:
                deferred_entry = None

        if not in_trade and row["cross_up"]:
            hit = is_inside_or_above(row, near_pct)
            if hit:
                sess = session_check(ts)
                if sess == "CASH":
                    in_trade = True
                    entry_bar = i
                    entry_price = row["Close"]
                    entry_time = ts
                    entry_info = hit
                    entry_note = "Cash session"
                elif sess == "PRE_WINDOW":
                    deferred_entry = {"date": ts.date(), "time": ts, "info": hit}

        elif in_trade and row["cross_down"]:
            exit_price = row["Close"]
            exit_time = ts
            pnl = ((exit_price / entry_price) - 1) * 100
            trades.append(
                {
                    "ticker": ticker,
                    "entry": entry_time,
                    "exit": exit_time,
                    "entry_p": entry_price,
                    "exit_p": exit_price,
                    "pnl": pnl,
                    "cloud": entry_info["cloud"],
                    "position": entry_info["position"],
                    "dist_pct": entry_info["dist_pct"],
                    "bars": i - entry_bar,
                    "duration_min": (i - entry_bar) * 5,
                    "note": entry_note,
                }
            )
            in_trade = False

    return trades


def print_trades(trades, ticker):
    """Print trade results."""
    print(f"\n{'='*80}")
    print(f"  RIPSTER CLOUD MAGNET — {ticker} — {len(trades)} trades")
    print(f"  All times CST")
    print(f"{'='*80}")

    for j, t in enumerate(trades, 1):
        status = "WIN" if t["pnl"] > 0 else "LOSS"
        print(f"\n  Trade {j} [{status}]")
        print(f"    Entry: {fmt_time(t['entry'])} CST  @ ${t['entry_p']:.2f}  ({t['note']})")
        print(f"    Exit:  {fmt_time(t['exit'])} CST  @ ${t['exit_p']:.2f}")
        print(f"    P&L:   {t['pnl']:+.2f}%  ({t['duration_min']} min)")
        print(f"    Cloud: {t['cloud']} {t['position']} {t['dist_pct']}%")

    print(f"\n  {'─'*60}")
    print(f"  Total: {len(trades)} trades")
    winners = [t for t in trades if t["pnl"] > 0]
    losers = [t for t in trades if t["pnl"] <= 0]
    if trades:
        print(f"  Winners: {len(winners)}/{len(trades)} ({len(winners)/len(trades)*100:.0f}% WR)")
    if winners:
        print(f"  Avg win:  +{np.mean([t['pnl'] for t in winners]):.2f}%")
    if losers:
        print(f"  Avg loss: {np.mean([t['pnl'] for t in losers]):.2f}%")
    if trades:
        total = sum(t["pnl"] for t in trades)
        print(f"  Total P&L: {total:+.2f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ripster Cloud Magnet Strategy")
    parser.add_argument("ticker", help="Stock ticker symbol")
    parser.add_argument("--days", type=int, default=5, help="Lookback days (default: 5)")
    parser.add_argument("--near_pct", type=float, default=0, help="Max distance from cloud %% (0=no limit)")
    args = parser.parse_args()

    period = f"{args.days}d" if args.days <= 59 else f"{args.days // 30}mo"
    trades = run_strategy(args.ticker.upper(), period=period, near_pct=args.near_pct)
    if trades:
        print_trades(trades, args.ticker.upper())
    else:
        print(f"No trades found for {args.ticker.upper()}")
