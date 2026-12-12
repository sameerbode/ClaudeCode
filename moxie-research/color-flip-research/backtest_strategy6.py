"""
Strategy 6: EMA Cross + Moxie Filter (Intraday)
- LONG: 8 EMA crosses above 21 EMA + Moxie > 0
- SHORT: 8 EMA crosses below 21 EMA + Moxie < 0
- EXIT: EMA cross back, Moxie flips, or EOD (3 PM CST)
- Cash session only: 8:30 AM - 3:00 PM CST
"""

import os
import sys
import json
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")

if not ALPACA_API_KEY or not ALPACA_SECRET_KEY or ALPACA_SECRET_KEY == "your_secret_key_here":
    print("ERROR: Set ALPACA_API_KEY and ALPACA_SECRET_KEY in .env file")
    sys.exit(1)

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

client = StockHistoricalDataClient(ALPACA_API_KEY, ALPACA_SECRET_KEY)


def fetch_data(symbol, timeframe, start_date, end_date=None):
    if end_date is None:
        end_date = dt.datetime.now()
    request = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=timeframe,
        start=start_date,
        end=end_date,
    )
    bars = client.get_stock_bars(request)
    df = bars.df
    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel(0)
    df.index = pd.to_datetime(df.index)
    return df


def calc_ema(series, period):
    return series.ewm(span=period, adjust=False).mean()


def calc_moxie(df, fast=12, slow=26, signal=9):
    close = df["close"]
    macd_line = calc_ema(close, fast) - calc_ema(close, slow)
    signal_line = calc_ema(macd_line, signal)
    moxie = (macd_line - signal_line) * 3
    result = pd.DataFrame(index=df.index)
    result["moxie"] = moxie
    result["above_zero"] = moxie > 0
    return result


def backtest_ema_cross_moxie(symbol="SPY", start_date=None, end_date=None):
    if start_date is None:
        start_date = dt.datetime(2020, 1, 1)

    print(f"\n{'='*60}")
    print(f"Strategy 6: EMA Cross + Moxie Filter")
    print(f"Symbol: {symbol} | Chart: 5-min | Moxie TF: 15-min")
    print(f"Session: Cash only 8:30a-3:00p CST")
    print(f"Period: {start_date.date()} to {(end_date or dt.datetime.now()).date()}")
    print(f"{'='*60}")

    # Fetch 5-min data
    print("Fetching 5-min data...")
    data_5m = fetch_data(symbol, TimeFrame(5, TimeFrameUnit.Minute),
                         start_date, end_date)

    # Fetch 15-min data for Moxie
    print("Fetching 15-min data...")
    data_15m = fetch_data(symbol, TimeFrame(15, TimeFrameUnit.Minute),
                          start_date - dt.timedelta(days=365), end_date)

    if data_5m.empty or data_15m.empty:
        print("ERROR: No data returned")
        return None

    print(f"5-min bars: {len(data_5m)}, 15-min bars: {len(data_15m)}")

    # Calculate 8/21 EMA on 5-min
    data_5m["ema8"] = calc_ema(data_5m["close"], 8)
    data_5m["ema21"] = calc_ema(data_5m["close"], 21)
    data_5m["ema8_above"] = data_5m["ema8"] > data_5m["ema21"]
    data_5m["ema_cross_up"] = data_5m["ema8_above"] & ~data_5m["ema8_above"].shift(1).fillna(False)
    data_5m["ema_cross_down"] = ~data_5m["ema8_above"] & data_5m["ema8_above"].shift(1).fillna(True)

    # Calculate Moxie on 15-min
    moxie_15m = calc_moxie(data_15m)

    # Align Moxie to 5-min (forward fill, no lookahead)
    aligned_moxie = moxie_15m.reindex(data_5m.index, method="ffill")
    data_5m["moxie"] = aligned_moxie["moxie"]
    data_5m["moxie_above_zero"] = aligned_moxie["above_zero"]

    # Convert to CST
    data_5m["cst_time"] = data_5m.index - pd.Timedelta(hours=6)
    data_5m["cst_hour"] = data_5m["cst_time"].dt.hour + data_5m["cst_time"].dt.minute / 60
    data_5m["cst_date"] = data_5m["cst_time"].dt.date

    # Cash session filter: 8:30 AM - 3:00 PM CST
    cash_mask = (data_5m["cst_hour"] >= 8.5) & (data_5m["cst_hour"] < 15)

    data_5m = data_5m.dropna(subset=["moxie"])

    # Simulate trades
    trades = []
    in_trade = False
    entry_price = 0
    entry_date = None
    entry_cst = None
    direction = None
    current_date = None

    for i in range(1, len(data_5m)):
        row = data_5m.iloc[i]
        idx = data_5m.index[i]
        cst = row["cst_time"]
        cst_hr = row["cst_hour"]
        is_cash = cash_mask.iloc[i]
        trade_date = row["cst_date"]

        if not in_trade:
            if not is_cash:
                continue

            # LONG: 8 EMA crosses above 21 EMA + Moxie > 0
            if row["ema_cross_up"] and row["moxie_above_zero"]:
                entry_price = row["close"]
                entry_date = idx
                entry_cst = cst
                direction = "LONG"
                current_date = trade_date
                in_trade = True

            # SHORT: 8 EMA crosses below 21 EMA + Moxie < 0
            elif row["ema_cross_down"] and not row["moxie_above_zero"]:
                entry_price = row["close"]
                entry_date = idx
                entry_cst = cst
                direction = "SHORT"
                current_date = trade_date
                in_trade = True

        else:
            exit_price = None
            exit_reason = None

            if direction == "LONG":
                # Exit 1: 8 EMA crosses below 21 EMA
                if row["ema_cross_down"]:
                    exit_price = row["close"]
                    exit_reason = "EMA cross down"
                # Exit 2: Moxie closes below zero
                elif not row["moxie_above_zero"]:
                    exit_price = row["close"]
                    exit_reason = "Moxie below zero"

            else:  # SHORT
                # Exit 1: 8 EMA crosses above 21 EMA
                if row["ema_cross_up"]:
                    exit_price = row["close"]
                    exit_reason = "EMA cross up"
                # Exit 2: Moxie closes above zero
                elif row["moxie_above_zero"]:
                    exit_price = row["close"]
                    exit_reason = "Moxie above zero"

            # Exit 3: End of day (3:00 PM CST or later)
            if exit_price is None and cst_hr >= 15:
                exit_price = row["close"]
                exit_reason = "End of day"

            if exit_price is not None:
                if direction == "LONG":
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                    pnl_dollar = exit_price - entry_price
                else:
                    pnl_pct = ((entry_price - exit_price) / entry_price) * 100
                    pnl_dollar = entry_price - exit_price

                trades.append({
                    "entry_date": str(entry_cst),
                    "exit_date": str(cst),
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(exit_price, 2),
                    "pnl_pct": round(pnl_pct, 4),
                    "pnl_dollar": round(pnl_dollar, 2),
                    "exit_reason": exit_reason,
                    "direction": direction,
                })
                in_trade = False

    # Results
    if not trades:
        print("No trades generated.")
        return None

    df_trades = pd.DataFrame(trades)
    df_trades["entry_dt"] = pd.to_datetime(df_trades["entry_date"])
    df_trades["year"] = df_trades["entry_dt"].dt.year
    df_trades["month"] = df_trades["entry_dt"].dt.month

    # Save trades
    os.makedirs(Path(__file__).parent / "data", exist_ok=True)
    csv_path = Path(__file__).parent / "data" / f"Strategy_6_EMA_Cross_Moxie_{symbol}_5min.csv"
    df_trades.to_csv(csv_path, index=False)

    # Summary
    total = len(df_trades)
    winners = df_trades[df_trades.pnl_pct > 0]
    losers = df_trades[df_trades.pnl_pct <= 0]
    win_count = len(winners)
    loss_count = len(losers)
    win_rate = win_count / total * 100

    avg_win = winners.pnl_pct.mean() if len(winners) > 0 else 0
    avg_loss = losers.pnl_pct.mean() if len(losers) > 0 else 0
    total_pnl = df_trades.pnl_pct.sum()

    gross_profit = winners.pnl_pct.sum() if len(winners) > 0 else 0
    gross_loss = abs(losers.pnl_pct.sum()) if len(losers) > 0 else 0
    pf = gross_profit / gross_loss if gross_loss > 0 else float("inf")

    # Max drawdown
    cumulative = df_trades.pnl_pct.cumsum()
    running_max = cumulative.cummax()
    max_dd = (cumulative - running_max).min()

    # Compounded return
    running = 10000
    peak = running
    max_dd_dollar = 0
    for pnl in df_trades.pnl_pct:
        running = running * (1 + pnl / 100)
        if running > peak:
            peak = running
        dd = peak - running
        if dd > max_dd_dollar:
            max_dd_dollar = dd

    print(f"\n{'-'*40}")
    print(f"  RESULTS: Strategy 6 EMA Cross + Moxie")
    print(f"  {symbol} | 5-min | Cash Session")
    print(f"{'-'*40}")
    print(f"  Total Trades:     {total}")
    print(f"  Winners:          {win_count}")
    print(f"  Losers:           {loss_count}")
    print(f"  Win Rate:         {win_rate:.1f}%")
    print(f"  Avg Win:          +{avg_win:.4f}%")
    print(f"  Avg Loss:         {avg_loss:.4f}%")
    print(f"  Total PnL:        {total_pnl:+.2f}%")
    print(f"  Profit Factor:    {pf:.2f}")
    print(f"  Max Drawdown:     {max_dd:.2f}%")
    print(f"  $10K compounded:  ${running:,.2f}")
    print(f"{'-'*40}")

    # Yearly breakdown
    print(f"\n{'Year':<6} {'Trades':>7} {'Wins':>6} {'Losses':>7} {'WR%':>7} {'AvgPnL%':>9} {'TotalPnL%':>11} {'P&L$':>10}")
    print("-" * 75)
    for yr, grp in df_trades.groupby("year"):
        w = grp[grp.pnl_pct > 0]
        l = grp[grp.pnl_pct <= 0]
        wr = len(w) / len(grp) * 100
        yr_running = 10000
        for p in grp.pnl_pct:
            yr_running = yr_running * (1 + p / 100)
        print(f"{yr:<6} {len(grp):>7} {len(w):>6} {len(l):>7} {wr:>6.1f}% {grp.pnl_pct.mean():>+8.4f}% {grp.pnl_pct.sum():>+10.2f}% {yr_running - 10000:>+9.2f}")

    # By direction
    print(f"\nBy Direction:")
    for d in ["LONG", "SHORT"]:
        sub = df_trades[df_trades.direction == d]
        w = sub[sub.pnl_pct > 0]
        print(f"  {d}: {len(sub)} trades, {len(w)/len(sub)*100:.1f}% WR, avg {sub.pnl_pct.mean():+.4f}%, total {sub.pnl_pct.sum():+.2f}%")

    # By exit reason
    print(f"\nBy Exit Reason:")
    for reason, grp in df_trades.groupby("exit_reason"):
        w = grp[grp.pnl_pct > 0]
        print(f"  {reason}: {len(grp)} ({len(grp)/total*100:.1f}%), WR {len(w)/len(grp)*100:.1f}%, avg {grp.pnl_pct.mean():+.4f}%")

    print(f"\nTrades saved to: {csv_path}")
    return df_trades


if __name__ == "__main__":
    symbol = sys.argv[1] if len(sys.argv) > 1 else "SPY"
    years = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    start = dt.datetime.now() - dt.timedelta(days=365 * years)
    backtest_ema_cross_moxie(symbol, start)
