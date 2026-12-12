"""
8/21 EMA Cross Intraday Strategy — 5-min SPY/ES/SPX

Compare directly against Moxie Color Flip results.

Strategy:
- 8 EMA / 21 EMA cross on 5-min chart
- 50 SMA as directional filter (price > 50 SMA = longs only, < 50 SMA = shorts only)
- Entry on next bar open after cross
- Exit on opposite cross OR EOD at 2:55 PM CST
- Cash session only: 8:30-3:00 CST

Modes tested:
1. Unfiltered — take all crosses both directions
2. 50 SMA filtered — longs above, shorts below
3. Long only + 50 SMA — only longs when above 50 SMA
"""

import yfinance as yf
import pandas as pd
import numpy as np


def fetch_and_prepare(symbol, period="60d"):
    """Fetch 5-min data and add indicators."""
    print(f"Fetching {symbol} 5-min data...")
    df = yf.download(symbol, interval="5m", period=period, progress=False)
    df = df.droplevel(1, axis=1) if isinstance(df.columns, pd.MultiIndex) else df

    if len(df) == 0:
        return None

    df.index = df.index.tz_convert("US/Central")
    df = df.between_time("08:30", "14:55")

    # Indicators
    df["ema8"] = df["Close"].ewm(span=8, adjust=False).mean()
    df["ema21"] = df["Close"].ewm(span=21, adjust=False).mean()
    df["sma50"] = df["Close"].rolling(50).mean()

    # Cross detection
    prev = (df["ema8"] > df["ema21"]).shift(1).fillna(False).astype(bool)
    curr = (df["ema8"] > df["ema21"]).astype(bool)
    df["cross_up"] = curr & ~prev
    df["cross_down"] = ~curr & prev

    # Filter
    df["above_50sma"] = df["Close"] > df["sma50"]

    # Drop warmup
    df = df.iloc[50:]
    print(f"  {len(df)} bars, {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    return df


def is_eod_bar(ts):
    return ts.hour == 14 and ts.minute == 55


def is_near_eod(ts):
    return ts.hour == 14 and ts.minute >= 45


def backtest(df, mode_name, long_filter, short_filter, long_only=False):
    """Run backtest for one mode."""
    trades = []
    close = df["Close"].values
    opn = df["Open"].values
    high = df["High"].values
    low = df["Low"].values
    dates = df.index

    position = None  # None, "LONG", "SHORT"
    entry_price = 0
    entry_time = None

    for i in range(len(df)):
        row = df.iloc[i]
        ts = dates[i]

        # EOD forced exit
        if position is not None and is_eod_bar(ts):
            pnl = (close[i] - entry_price) if position == "LONG" else (entry_price - close[i])
            trades.append({
                "entry_time": entry_time,
                "exit_time": ts,
                "direction": position,
                "entry_price": round(entry_price, 2),
                "exit_price": round(close[i], 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl / entry_price * 100, 3),
                "exit_reason": "EOD",
            })
            position = None
            continue

        # Exit on opposite cross
        if position == "LONG" and row["cross_down"]:
            # Exit at this bar's close (signal bar), enter new on next open if applicable
            pnl = close[i] - entry_price
            trades.append({
                "entry_time": entry_time,
                "exit_time": ts,
                "direction": "LONG",
                "entry_price": round(entry_price, 2),
                "exit_price": round(close[i], 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl / entry_price * 100, 3),
                "exit_reason": "CROSS",
            })
            position = None

        elif position == "SHORT" and row["cross_up"]:
            pnl = entry_price - close[i]
            trades.append({
                "entry_time": entry_time,
                "exit_time": ts,
                "direction": "SHORT",
                "entry_price": round(entry_price, 2),
                "exit_price": round(close[i], 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl / entry_price * 100, 3),
                "exit_reason": "CROSS",
            })
            position = None

        # Entry on cross — use next bar open
        if position is None and not is_near_eod(ts) and i + 1 < len(df):
            if row["cross_up"] and long_filter(row):
                position = "LONG"
                entry_price = opn[i + 1]
                entry_time = dates[i + 1]
            elif row["cross_down"] and short_filter(row) and not long_only:
                position = "SHORT"
                entry_price = opn[i + 1]
                entry_time = dates[i + 1]

    return pd.DataFrame(trades)


def print_report(label, trades_df, mode_name):
    """Print results for one mode."""
    print(f"\n{'='*65}")
    print(f"  [{label}] {mode_name}")
    print(f"{'='*65}")

    if len(trades_df) == 0:
        print("  No trades.")
        return

    total = len(trades_df)
    winners = trades_df[trades_df["pnl"] > 0]
    losers = trades_df[trades_df["pnl"] < 0]

    win_rate = len(winners) / total * 100
    total_pnl = trades_df["pnl"].sum()
    total_pnl_pct = trades_df["pnl_pct"].sum()
    avg_pnl = trades_df["pnl"].mean()
    avg_pnl_pct = trades_df["pnl_pct"].mean()
    avg_win = winners["pnl"].mean() if len(winners) > 0 else 0
    avg_win_pct = winners["pnl_pct"].mean() if len(winners) > 0 else 0
    avg_loss = losers["pnl"].mean() if len(losers) > 0 else 0
    avg_loss_pct = losers["pnl_pct"].mean() if len(losers) > 0 else 0
    gross_win = winners["pnl"].sum() if len(winners) > 0 else 0
    gross_loss = abs(losers["pnl"].sum()) if len(losers) > 0 else 0
    profit_factor = gross_win / gross_loss if gross_loss > 0 else float("inf")

    max_win = trades_df["pnl"].max()
    max_win_pct = trades_df["pnl_pct"].max()
    max_loss = trades_df["pnl"].min()
    max_loss_pct = trades_df["pnl_pct"].min()

    cumulative = trades_df["pnl"].cumsum()
    max_dd = (cumulative - cumulative.cummax()).min()

    # Exit reasons
    exit_counts = trades_df["exit_reason"].value_counts()

    # Direction
    longs = trades_df[trades_df["direction"] == "LONG"]
    shorts = trades_df[trades_df["direction"] == "SHORT"]

    print(f"\n  Total trades:    {total}")
    print(f"  Winners:         {len(winners)} ({win_rate:.1f}%)")
    print(f"  Losers:          {len(losers)} ({100-win_rate:.1f}%)")
    print(f"  Total P&L:       ${total_pnl:+.2f}  ({total_pnl_pct:+.2f}%)")
    print(f"  Avg P&L/trade:   ${avg_pnl:+.2f}  ({avg_pnl_pct:+.3f}%)")
    print(f"  Avg winner:      ${avg_win:+.2f}  ({avg_win_pct:+.3f}%)")
    print(f"  Avg loser:       ${avg_loss:+.2f}  ({avg_loss_pct:+.3f}%)")
    print(f"  Profit factor:   {profit_factor:.2f}")
    print(f"  Max drawdown:    ${max_dd:.2f}")
    print(f"  Max winner:      ${max_win:+.2f}  ({max_win_pct:+.3f}%)")
    print(f"  Max loser:       ${max_loss:+.2f}  ({max_loss_pct:+.3f}%)")

    print(f"\n  Exit reasons:")
    for reason, count in exit_counts.items():
        r_trades = trades_df[trades_df["exit_reason"] == reason]
        r_wr = (r_trades["pnl"] > 0).mean() * 100
        print(f"    {reason:<10} {count:>4} trades, P&L ${r_trades['pnl'].sum():+.2f} ({r_trades['pnl_pct'].sum():+.2f}%), WR {r_wr:.1f}%")

    print(f"\n  Direction:")
    if len(longs) > 0:
        l_wr = (longs["pnl"] > 0).mean() * 100
        print(f"    LONG:  {len(longs):>4} trades, WR {l_wr:.1f}%, P&L ${longs['pnl'].sum():+.2f} ({longs['pnl_pct'].sum():+.2f}%)")
    if len(shorts) > 0:
        s_wr = (shorts["pnl"] > 0).mean() * 100
        print(f"    SHORT: {len(shorts):>4} trades, WR {s_wr:.1f}%, P&L ${shorts['pnl'].sum():+.2f} ({shorts['pnl_pct'].sum():+.2f}%)")


# =====================================================================
# MAIN
# =====================================================================
print("=" * 65)
print("  8/21 EMA CROSS — 5-MIN INTRADAY BACKTEST")
print("  Cash session 8:30-3:00 CST | Next-bar-open entry")
print("=" * 65)

symbols = {"SPY": "SPY", "ES": "ES=F", "SPX": "^GSPC"}
all_results = {}

for label, ticker in symbols.items():
    df = fetch_and_prepare(ticker)
    if df is None or len(df) < 100:
        print(f"  Skipping {label}")
        continue

    print(f"\n{'#'*65}")
    print(f"#  {label}")
    print(f"{'#'*65}")

    modes = [
        ("Unfiltered (all crosses)", lambda r: True, lambda r: True, False),
        ("50 SMA filtered", lambda r: r["above_50sma"], lambda r: not r["above_50sma"], False),
        ("Long only + 50 SMA", lambda r: r["above_50sma"], lambda r: False, True),
    ]

    for mode_name, lf, sf, lo in modes:
        trades = backtest(df, mode_name, lf, sf, lo)
        print_report(label, trades, mode_name)
        all_results[(label, mode_name)] = trades

# =====================================================================
# COMPARISON TABLE
# =====================================================================
print(f"\n\n{'#'*65}")
print(f"#  COMPARISON TABLE")
print(f"{'#'*65}")

print(f"\n  {'Strategy':<35} {'Trades':>6} {'WR':>7} {'P&L $':>10} {'P&L %':>8} {'PF':>6} {'MaxDD':>8}")
print(f"  {'-'*35} {'-'*6} {'-'*7} {'-'*10} {'-'*8} {'-'*6} {'-'*8}")

for (label, mode), trades in all_results.items():
    if len(trades) == 0:
        continue
    t = len(trades)
    wr = (trades["pnl"] > 0).mean() * 100
    pnl = trades["pnl"].sum()
    pnl_pct = trades["pnl_pct"].sum()
    gw = trades[trades["pnl"] > 0]["pnl"].sum()
    gl = abs(trades[trades["pnl"] < 0]["pnl"].sum())
    pf = gw / gl if gl > 0 else 999
    dd = (trades["pnl"].cumsum() - trades["pnl"].cumsum().cummax()).min()
    short_mode = mode.split("(")[0].strip() if "(" in mode else mode[:20]
    name = f"{label} {short_mode}"
    print(f"  {name:<35} {t:>6} {wr:>6.1f}% ${pnl:>+8.2f} {pnl_pct:>+7.2f}% {pf:>5.2f} ${dd:>7.2f}")

# Moxie comparison (from four_way_backtest.py results)
print(f"\n  {'--- MOXIE COMPARISON ---':<35}")
print(f"  {'Moxie REPAINT (fake)':<35} {'404':>6} {'83.9':>6}% {'$+812':>10} {'N/A':>8} {'N/A':>6} {'N/A':>8}")
print(f"  {'Moxie CONFIRMED (honest)':<35} {'201':>6} {'44.0':>6}% {'$+34':>10} {'N/A':>8} {'N/A':>6} {'N/A':>8}")
print(f"  {'Moxie DEVELOPING (reality)':<35} {'5681':>6} {'36.8':>6}% {'$-49':>10} {'N/A':>8} {'N/A':>6} {'N/A':>8}")

print(f"\n{'#'*65}")
print(f"#  DONE")
print(f"{'#'*65}")
