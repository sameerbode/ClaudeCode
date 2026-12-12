"""
Exit Strategy Research
Same entry as Strategy 3 (Color Flip) but testing different exit methods.
Goal: Keep the 82.9% WR entry, find exits that capture more profit.
"""

import os
import sys
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

client = StockHistoricalDataClient(
    os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY")
)


def fetch_data(symbol, timeframe, start_date, end_date=None):
    if end_date is None:
        end_date = dt.datetime.now()
    request = StockBarsRequest(
        symbol_or_symbols=symbol, timeframe=timeframe,
        start=start_date, end=end_date,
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
    result["is_rising"] = moxie > moxie.shift(1)
    result["above_zero"] = moxie > 0
    return result


def calc_atr(df, period=14):
    high, low, close = df["high"], df["low"], df["close"]
    tr = pd.DataFrame(index=df.index)
    tr["hl"] = high - low
    tr["hc"] = (high - close.shift(1)).abs()
    tr["lc"] = (low - close.shift(1)).abs()
    tr["tr"] = tr[["hl", "hc", "lc"]].max(axis=1)
    return tr["tr"].ewm(span=period, adjust=False).mean()


def run_exit_research(symbol="SPY", start_date=None):
    if start_date is None:
        start_date = dt.datetime(2020, 1, 1)

    print(f"Fetching data for {symbol}...")
    data_5m = fetch_data(symbol, TimeFrame(5, TimeFrameUnit.Minute), start_date)
    data_15m = fetch_data(symbol, TimeFrame(15, TimeFrameUnit.Minute),
                          start_date - dt.timedelta(days=365))

    print(f"5-min bars: {len(data_5m)}, 15-min bars: {len(data_15m)}")

    # Moxie on 15-min, aligned to 5-min
    moxie_15m = calc_moxie(data_15m)
    aligned = moxie_15m.reindex(data_5m.index, method="ffill")
    data_5m["moxie"] = aligned["moxie"]
    data_5m["moxie_rising"] = aligned["is_rising"]
    data_5m["moxie_above_zero"] = aligned["above_zero"]

    # ATR on 5-min
    data_5m["atr"] = calc_atr(data_5m)

    # 8/21 EMA on 5-min (for EMA-based exits)
    data_5m["ema8"] = calc_ema(data_5m["close"], 8)
    data_5m["ema21"] = calc_ema(data_5m["close"], 21)

    # CST conversion
    data_5m["cst_time"] = data_5m.index - pd.Timedelta(hours=6)
    data_5m["cst_hour"] = data_5m["cst_time"].dt.hour + data_5m["cst_time"].dt.minute / 60

    # Cash session
    cash_mask = (data_5m["cst_hour"] >= 8.5) & (data_5m["cst_hour"] < 15)
    data_5m = data_5m.dropna(subset=["moxie"])

    # Find all Color Flip ENTRIES (same as Strategy 3)
    entries = []
    for i in range(2, len(data_5m)):
        if not cash_mask.iloc[i]:
            continue
        row = data_5m.iloc[i]
        prev = data_5m.iloc[i - 1]

        # LONG: above zero, color flips RED -> GREEN
        if row["moxie_above_zero"] and row["moxie_rising"] and not prev["moxie_rising"]:
            entries.append({"idx": i, "direction": "LONG", "entry_price": row["close"],
                           "entry_time": row["cst_time"], "atr": row["atr"]})

        # SHORT: below zero, color flips GREEN -> RED
        elif not row["moxie_above_zero"] and not row["moxie_rising"] and prev["moxie_rising"]:
            entries.append({"idx": i, "direction": "SHORT", "entry_price": row["close"],
                           "entry_time": row["cst_time"], "atr": row["atr"]})

    print(f"Total entries found: {len(entries)}")

    # ─── TEST DIFFERENT EXIT STRATEGIES ───

    exit_strategies = {
        # Original
        "A: Original (1:1 RR + color flip)": {"type": "original"},

        # Wider targets
        "B: 1.5:1 RR target": {"type": "fixed_rr", "rr": 1.5},
        "C: 2:1 RR target": {"type": "fixed_rr", "rr": 2.0},
        "D: 3:1 RR target": {"type": "fixed_rr", "rr": 3.0},

        # Trailing stops
        "E: 1 ATR trailing stop": {"type": "trailing_atr", "mult": 1.0},
        "F: 1.5 ATR trailing stop": {"type": "trailing_atr", "mult": 1.5},
        "G: 2 ATR trailing stop": {"type": "trailing_atr", "mult": 2.0},

        # Moxie-based exits
        "H: Hold until Moxie flips zero": {"type": "moxie_zero"},
        "I: Hold until Moxie turns RED + EOD": {"type": "moxie_color_eod"},

        # EMA-based exits
        "J: Hold until 8 EMA crosses 21": {"type": "ema_cross"},

        # Hybrid: partial at 1:1, trail rest
        "K: 50% at 1:1, trail rest 1.5 ATR": {"type": "hybrid_partial"},

        # Time-based + moxie
        "L: Moxie color flip OR EOD": {"type": "color_or_eod"},
    }

    results = {}

    for name, config in exit_strategies.items():
        trades = []

        for entry in entries:
            idx = entry["idx"]
            direction = entry["direction"]
            entry_price = entry["entry_price"]
            entry_time = entry["entry_time"]
            atr = entry["atr"] if not np.isnan(entry["atr"]) else entry_price * 0.002

            # Risk calculation (3-bar lookback)
            lookback = data_5m.iloc[max(0, idx-3):idx]
            if direction == "LONG":
                risk = entry_price - lookback["low"].min()
                risk = max(risk, entry_price * 0.002)
            else:
                risk = lookback["high"].max() - entry_price
                risk = max(risk, entry_price * 0.002)

            stop = entry_price - risk if direction == "LONG" else entry_price + risk

            # Track trade state
            best_price = entry_price
            trailing_stop = None
            partial_filled = False
            partial_pnl = 0

            if config["type"] == "trailing_atr":
                mult = config["mult"]
                if direction == "LONG":
                    trailing_stop = entry_price - (atr * mult)
                else:
                    trailing_stop = entry_price + (atr * mult)

            if config["type"] == "hybrid_partial":
                if direction == "LONG":
                    trailing_stop = entry_price - (atr * 1.5)
                else:
                    trailing_stop = entry_price + (atr * 1.5)

            exit_price = None
            exit_reason = None
            bars_held = 0

            for j in range(idx + 1, min(idx + 200, len(data_5m))):
                bars_held += 1
                bar = data_5m.iloc[j]
                prev_bar = data_5m.iloc[j - 1]
                bar_cst_hr = bar["cst_hour"]

                # Update best price for trailing
                if direction == "LONG":
                    best_price = max(best_price, bar["high"])
                else:
                    best_price = min(best_price, bar["low"])

                # ─── EXIT LOGIC BY TYPE ───

                if config["type"] == "original":
                    target = entry_price + risk if direction == "LONG" else entry_price - risk
                    if direction == "LONG":
                        if bar["high"] >= target:
                            exit_price = target
                            exit_reason = "Target 1:1"
                            break
                        if bar["low"] <= stop:
                            exit_price = stop
                            exit_reason = "Stop Loss"
                            break
                        if not bar["moxie_rising"] and prev_bar["moxie_rising"]:
                            exit_price = bar["close"]
                            exit_reason = "Color flip"
                            break
                    else:
                        if bar["low"] <= target:
                            exit_price = target
                            exit_reason = "Target 1:1"
                            break
                        if bar["high"] >= stop:
                            exit_price = stop
                            exit_reason = "Stop Loss"
                            break
                        if bar["moxie_rising"] and not prev_bar["moxie_rising"]:
                            exit_price = bar["close"]
                            exit_reason = "Color flip"
                            break
                    if bars_held >= 15:
                        exit_price = bar["close"]
                        exit_reason = "Time stop"
                        break

                elif config["type"] == "fixed_rr":
                    rr = config["rr"]
                    target = entry_price + (risk * rr) if direction == "LONG" else entry_price - (risk * rr)
                    if direction == "LONG":
                        if bar["high"] >= target:
                            exit_price = target; exit_reason = f"Target {rr}:1"; break
                        if bar["low"] <= stop:
                            exit_price = stop; exit_reason = "Stop Loss"; break
                    else:
                        if bar["low"] <= target:
                            exit_price = target; exit_reason = f"Target {rr}:1"; break
                        if bar["high"] >= stop:
                            exit_price = stop; exit_reason = "Stop Loss"; break
                    if bars_held >= 30:
                        exit_price = bar["close"]; exit_reason = "Time stop"; break

                elif config["type"] == "trailing_atr":
                    mult = config["mult"]
                    if direction == "LONG":
                        new_trail = best_price - (atr * mult)
                        trailing_stop = max(trailing_stop, new_trail)
                        if bar["low"] <= trailing_stop:
                            exit_price = trailing_stop; exit_reason = "Trailing stop"; break
                    else:
                        new_trail = best_price + (atr * mult)
                        trailing_stop = min(trailing_stop, new_trail)
                        if bar["high"] >= trailing_stop:
                            exit_price = trailing_stop; exit_reason = "Trailing stop"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

                elif config["type"] == "moxie_zero":
                    if direction == "LONG" and not bar["moxie_above_zero"]:
                        exit_price = bar["close"]; exit_reason = "Moxie below zero"; break
                    elif direction == "SHORT" and bar["moxie_above_zero"]:
                        exit_price = bar["close"]; exit_reason = "Moxie above zero"; break
                    if direction == "LONG" and bar["low"] <= stop:
                        exit_price = stop; exit_reason = "Stop Loss"; break
                    elif direction == "SHORT" and bar["high"] >= stop:
                        exit_price = stop; exit_reason = "Stop Loss"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

                elif config["type"] == "moxie_color_eod":
                    if direction == "LONG":
                        if not bar["moxie_rising"] and prev_bar["moxie_rising"]:
                            exit_price = bar["close"]; exit_reason = "Moxie RED"; break
                        if bar["low"] <= stop:
                            exit_price = stop; exit_reason = "Stop Loss"; break
                    else:
                        if bar["moxie_rising"] and not prev_bar["moxie_rising"]:
                            exit_price = bar["close"]; exit_reason = "Moxie GREEN"; break
                        if bar["high"] >= stop:
                            exit_price = stop; exit_reason = "Stop Loss"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

                elif config["type"] == "ema_cross":
                    ema8_above = bar["ema8"] > bar["ema21"]
                    prev_ema8_above = prev_bar["ema8"] > prev_bar["ema21"]
                    if direction == "LONG" and not ema8_above and prev_ema8_above:
                        exit_price = bar["close"]; exit_reason = "EMA cross down"; break
                    elif direction == "SHORT" and ema8_above and not prev_ema8_above:
                        exit_price = bar["close"]; exit_reason = "EMA cross up"; break
                    if direction == "LONG" and bar["low"] <= stop:
                        exit_price = stop; exit_reason = "Stop Loss"; break
                    elif direction == "SHORT" and bar["high"] >= stop:
                        exit_price = stop; exit_reason = "Stop Loss"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

                elif config["type"] == "hybrid_partial":
                    target_1r = entry_price + risk if direction == "LONG" else entry_price - risk
                    if not partial_filled:
                        if direction == "LONG" and bar["high"] >= target_1r:
                            partial_pnl = (risk / entry_price) * 100 * 0.5
                            partial_filled = True
                            trailing_stop = max(trailing_stop, entry_price)
                        elif direction == "SHORT" and bar["low"] <= target_1r:
                            partial_pnl = (risk / entry_price) * 100 * 0.5
                            partial_filled = True
                            trailing_stop = min(trailing_stop, entry_price)

                    if direction == "LONG":
                        new_trail = best_price - (atr * 1.5)
                        trailing_stop = max(trailing_stop, new_trail)
                        if bar["low"] <= trailing_stop:
                            exit_price = trailing_stop; exit_reason = "Trail (partial filled)" if partial_filled else "Trail"; break
                    else:
                        new_trail = best_price + (atr * 1.5)
                        trailing_stop = min(trailing_stop, new_trail)
                        if bar["high"] >= trailing_stop:
                            exit_price = trailing_stop; exit_reason = "Trail (partial filled)" if partial_filled else "Trail"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

                elif config["type"] == "color_or_eod":
                    if direction == "LONG":
                        if not bar["moxie_rising"] and prev_bar["moxie_rising"]:
                            exit_price = bar["close"]; exit_reason = "Color flip"; break
                    else:
                        if bar["moxie_rising"] and not prev_bar["moxie_rising"]:
                            exit_price = bar["close"]; exit_reason = "Color flip"; break
                    if bar_cst_hr >= 15:
                        exit_price = bar["close"]; exit_reason = "EOD"; break

            if exit_price is None:
                continue

            if direction == "LONG":
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
            else:
                pnl_pct = ((entry_price - exit_price) / entry_price) * 100

            if config["type"] == "hybrid_partial":
                pnl_pct = pnl_pct * 0.5 + partial_pnl

            trades.append({"pnl_pct": pnl_pct, "direction": direction, "exit_reason": exit_reason})

        # Summarize
        if trades:
            tdf = pd.DataFrame(trades)
            total = len(tdf)
            wins = len(tdf[tdf.pnl_pct > 0])
            wr = wins / total * 100
            total_pnl = tdf.pnl_pct.sum()
            avg_pnl = tdf.pnl_pct.mean()
            avg_win = tdf[tdf.pnl_pct > 0].pnl_pct.mean() if wins > 0 else 0
            avg_loss = tdf[tdf.pnl_pct <= 0].pnl_pct.mean() if total - wins > 0 else 0

            gross_w = tdf[tdf.pnl_pct > 0].pnl_pct.sum() if wins > 0 else 0
            gross_l = abs(tdf[tdf.pnl_pct <= 0].pnl_pct.sum()) if total - wins > 0 else 0
            pf = gross_w / gross_l if gross_l > 0 else float("inf")

            cum = tdf.pnl_pct.cumsum()
            max_dd = (cum - cum.cummax()).min()

            running = 10000
            for p in tdf.pnl_pct:
                running *= (1 + p / 100)

            results[name] = {
                "trades": total, "wins": wins, "wr": wr,
                "avg_win": avg_win, "avg_loss": avg_loss,
                "avg_pnl": avg_pnl, "total_pnl": total_pnl,
                "pf": pf, "max_dd": max_dd, "compound": running,
            }

    # Print comparison
    print(f"\n{'='*120}")
    print(f"EXIT STRATEGY COMPARISON — {symbol} 5-min Cash Session (2020-2026)")
    print(f"Same Color Flip entry for all. Only the exit changes.")
    print(f"{'='*120}")
    print(f"{'Strategy':<42} {'Trades':>7} {'WR%':>7} {'AvgWin':>8} {'AvgLoss':>8} {'AvgPnL':>8} {'TotalPnL':>10} {'PF':>7} {'MaxDD':>8} {'$10K->':>10}")
    print("-" * 120)

    for name, r in sorted(results.items(), key=lambda x: x[1]["total_pnl"], reverse=True):
        print(f"{name:<42} {r['trades']:>7} {r['wr']:>6.1f}% {r['avg_win']:>+7.3f}% {r['avg_loss']:>+7.3f}% {r['avg_pnl']:>+7.4f}% {r['total_pnl']:>+9.2f}% {r['pf']:>6.2f} {r['max_dd']:>+7.2f}% ${r['compound']:>9,.0f}")


if __name__ == "__main__":
    symbol = sys.argv[1] if len(sys.argv) > 1 else "SPY"
    run_exit_research(symbol)
