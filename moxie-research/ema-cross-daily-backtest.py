"""
EMA Cross Daily Swing Strategy Backtest

Strategy:
- 8 EMA / 21 EMA cross as entry/exit signal
- 50 SMA as directional filter (price above 50 SMA = longs only, below = shorts only)
- 200 SMA tracked for bigger picture context
- Daily timeframe

Entry:
- LONG: 8 EMA crosses above 21 EMA AND price > 50 SMA
- SHORT: 8 EMA crosses below 21 EMA AND price < 50 SMA

Exit:
- Opposite EMA cross (8 crosses back under 21 for longs, above for shorts)

No fixed stop/target — pure cross-to-cross.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime


def fetch_daily(symbol, period="5y"):
    """Fetch daily data."""
    print(f"Fetching {symbol} daily data ({period})...")
    df = yf.download(symbol, interval="1d", period=period, progress=False)
    df = df.droplevel(1, axis=1) if isinstance(df.columns, pd.MultiIndex) else df
    print(f"  {len(df)} bars, {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    return df


def add_indicators(df):
    """Calculate EMAs and SMAs."""
    df["ema8"] = df["Close"].ewm(span=8, adjust=False).mean()
    df["ema21"] = df["Close"].ewm(span=21, adjust=False).mean()
    df["sma50"] = df["Close"].rolling(50).mean()
    df["sma200"] = df["Close"].rolling(200).mean()

    # Cross detection
    df["ema8_above_21"] = df["ema8"] > df["ema21"]
    prev = df["ema8_above_21"].shift(1).fillna(False).astype(bool)
    curr = df["ema8_above_21"].astype(bool)
    df["cross_up"] = curr & ~prev     # 8 crosses above 21
    df["cross_down"] = ~curr & prev   # 8 crosses below 21

    # Filters
    df["above_50sma"] = df["Close"] > df["sma50"]
    df["above_200sma"] = df["Close"] > df["sma200"]

    # Drop warmup
    df = df.iloc[200:]
    return df


def backtest_ema_cross(df, label):
    """
    Run backtest with 3 modes:
    1. UNFILTERED — take every 8/21 cross both directions
    2. 50 SMA FILTERED — longs only above 50 SMA, shorts only below
    3. 50 + 200 SMA FILTERED — add 200 SMA as additional filter
    """
    results = {}

    for mode_name, long_filter, short_filter in [
        ("Unfiltered (all crosses)", lambda r: True, lambda r: True),
        ("50 SMA filtered", lambda r: r["above_50sma"], lambda r: not r["above_50sma"]),
        ("50 + 200 SMA filtered", lambda r: r["above_50sma"] and r["above_200sma"],
         lambda r: not r["above_50sma"] and not r["above_200sma"]),
    ]:
        trades = []
        position = None  # None, "LONG", "SHORT"
        entry_price = 0
        entry_date = None

        for idx, row in df.iterrows():
            close = row["Close"]
            date = idx

            # Exit logic
            if position == "LONG" and row["cross_down"]:
                pnl = close - entry_price
                pnl_pct = pnl / entry_price * 100
                hold_days = (date - entry_date).days
                trades.append({
                    "entry_date": entry_date,
                    "exit_date": date,
                    "direction": "LONG",
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(close, 2),
                    "pnl": round(pnl, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "hold_days": hold_days,
                })
                position = None

            elif position == "SHORT" and row["cross_up"]:
                pnl = entry_price - close
                pnl_pct = pnl / entry_price * 100
                hold_days = (date - entry_date).days
                trades.append({
                    "entry_date": entry_date,
                    "exit_date": date,
                    "direction": "SHORT",
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(close, 2),
                    "pnl": round(pnl, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "hold_days": hold_days,
                })
                position = None

            # Entry logic (only if flat)
            if position is None:
                if row["cross_up"] and long_filter(row):
                    position = "LONG"
                    entry_price = close
                    entry_date = date
                elif row["cross_down"] and short_filter(row):
                    position = "SHORT"
                    entry_price = close
                    entry_date = date

        # Close any open position at end
        if position is not None:
            last = df.iloc[-1]
            close = last["Close"]
            date = df.index[-1]
            pnl = (close - entry_price) if position == "LONG" else (entry_price - close)
            pnl_pct = pnl / entry_price * 100
            hold_days = (date - entry_date).days
            trades.append({
                "entry_date": entry_date,
                "exit_date": date,
                "direction": position,
                "entry_price": round(entry_price, 2),
                "exit_price": round(close, 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2),
                "hold_days": hold_days,
            })

        results[mode_name] = pd.DataFrame(trades)

    return results


def print_report(label, results, df):
    """Print backtest results."""
    print(f"\n{'#'*70}")
    print(f"#  {label} — 8/21 EMA Cross Daily Strategy")
    print(f"#  {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    print(f"{'#'*70}")

    # Buy and hold benchmark
    bh_return = (df.iloc[-1]["Close"] - df.iloc[0]["Close"]) / df.iloc[0]["Close"] * 100
    print(f"\n  Buy & Hold: {bh_return:+.1f}% over period")

    for mode_name, trades_df in results.items():
        print(f"\n{'='*70}")
        print(f"  {mode_name}")
        print(f"{'='*70}")

        if len(trades_df) == 0:
            print("  No trades.")
            continue

        total = len(trades_df)
        winners = trades_df[trades_df["pnl"] > 0]
        losers = trades_df[trades_df["pnl"] < 0]

        win_rate = len(winners) / total * 100
        total_pnl = trades_df["pnl"].sum()
        total_pnl_pct = trades_df["pnl_pct"].sum()
        avg_pnl_pct = trades_df["pnl_pct"].mean()
        avg_win_pct = winners["pnl_pct"].mean() if len(winners) > 0 else 0
        avg_loss_pct = losers["pnl_pct"].mean() if len(losers) > 0 else 0
        profit_factor = abs(winners["pnl"].sum() / losers["pnl"].sum()) if len(losers) > 0 and losers["pnl"].sum() != 0 else float("inf")
        avg_hold = trades_df["hold_days"].mean()

        # Max drawdown on cumulative P&L
        cumulative = trades_df["pnl"].cumsum()
        running_max = cumulative.cummax()
        drawdown = cumulative - running_max
        max_dd = drawdown.min()

        # By direction
        longs = trades_df[trades_df["direction"] == "LONG"]
        shorts = trades_df[trades_df["direction"] == "SHORT"]

        print(f"\n  SUMMARY")
        print(f"    Total trades:      {total}")
        print(f"    Winners:           {len(winners)} ({win_rate:.1f}%)")
        print(f"    Losers:            {len(losers)} ({100-win_rate:.1f}%)")
        print(f"    Total P&L:         ${total_pnl:+.2f} ({total_pnl_pct:+.1f}%)")
        print(f"    Avg P&L/trade:     {avg_pnl_pct:+.2f}%")
        print(f"    Avg winner:        {avg_win_pct:+.2f}%")
        print(f"    Avg loser:         {avg_loss_pct:+.2f}%")
        print(f"    Profit factor:     {profit_factor:.2f}")
        print(f"    Max drawdown:      ${max_dd:.2f}")
        print(f"    Avg hold (days):   {avg_hold:.1f}")

        print(f"\n  DIRECTION BREAKDOWN")
        if len(longs) > 0:
            l_wr = (longs["pnl"] > 0).mean() * 100
            print(f"    LONG:  {len(longs)} trades, WR {l_wr:.1f}%, total {longs['pnl_pct'].sum():+.1f}%, avg {longs['pnl_pct'].mean():+.2f}%")
        if len(shorts) > 0:
            s_wr = (shorts["pnl"] > 0).mean() * 100
            print(f"    SHORT: {len(shorts)} trades, WR {s_wr:.1f}%, total {shorts['pnl_pct'].sum():+.1f}%, avg {shorts['pnl_pct'].mean():+.2f}%")

        # Biggest winners and losers
        print(f"\n  TOP 5 WINNERS")
        for _, t in trades_df.nlargest(5, "pnl_pct").iterrows():
            print(f"    {str(t['entry_date'])[:10]} -> {str(t['exit_date'])[:10]}  {t['direction']:<5}  {t['pnl_pct']:+.2f}%  ({t['hold_days']}d)")

        print(f"\n  TOP 5 LOSERS")
        for _, t in trades_df.nsmallest(5, "pnl_pct").iterrows():
            print(f"    {str(t['entry_date'])[:10]} -> {str(t['exit_date'])[:10]}  {t['direction']:<5}  {t['pnl_pct']:+.2f}%  ({t['hold_days']}d)")

        # Year-by-year breakdown
        trades_df["year"] = pd.to_datetime(trades_df["exit_date"]).dt.year
        print(f"\n  YEARLY BREAKDOWN")
        for year, yr_trades in trades_df.groupby("year"):
            yr_total = len(yr_trades)
            yr_wr = (yr_trades["pnl"] > 0).mean() * 100
            yr_pnl = yr_trades["pnl_pct"].sum()
            print(f"    {year}: {yr_total} trades, WR {yr_wr:.1f}%, P&L {yr_pnl:+.1f}%")


# =====================================================================
# MAIN
# =====================================================================
symbols = {
    "SPY": "SPY",
    "ES": "ES=F",
    "QQQ": "QQQ",
}

for label, ticker in symbols.items():
    df = fetch_daily(ticker)
    if df is None or len(df) < 300:
        print(f"  Skipping {label}")
        continue

    df = add_indicators(df)
    results = backtest_ema_cross(df, label)
    print_report(label, results, df)

print(f"\n{'#'*70}")
print(f"#  DONE")
print(f"{'#'*70}")
