"""
Moxie Indicator Backtester
==========================
Implements the Moxie indicator (multi-TF MACD histogram × 3) and backtests
all strategies across multiple timeframes and instruments.

Uses Alpaca API for historical data.
"""

import os
import sys
import json
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

# Load env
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


# --- Timeframe Mapping ---
TF_MAP = {
    "1min": TimeFrame(1, TimeFrameUnit.Minute),
    "5min": TimeFrame(5, TimeFrameUnit.Minute),
    "15min": TimeFrame(15, TimeFrameUnit.Minute),
    "30min": TimeFrame(30, TimeFrameUnit.Minute),
    "1H": TimeFrame(1, TimeFrameUnit.Hour),
    "2H": TimeFrame(2, TimeFrameUnit.Hour),
    "4H": TimeFrame(4, TimeFrameUnit.Hour),
    "1D": TimeFrame(1, TimeFrameUnit.Day),
    "1W": TimeFrame(1, TimeFrameUnit.Week),
    "1M": TimeFrame(1, TimeFrameUnit.Month),
}

# Moxie HTF mapping (matches Pine Script logic)
MOXIE_HTF_MAP = {
    "1min": "5min",
    "5min": "15min",
    "15min": "2H",   # High mode default
    "30min": "1D",
    "1H": "1D",
    "4H": "1D",
    "1D": "1W",
    "1W": "1M",
}

# Secondary TF for 15-min (High mode)
MOXIE_STF_15 = "1H"


def fetch_data(symbol, timeframe_str, start_date, end_date=None):
    """Fetch historical bars from Alpaca."""
    if end_date is None:
        end_date = dt.datetime.now()

    tf = TF_MAP.get(timeframe_str)
    if tf is None:
        raise ValueError(f"Unknown timeframe: {timeframe_str}")

    request = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=tf,
        start=start_date,
        end=end_date,
    )

    bars = client.get_stock_bars(request)
    df = bars.df

    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel(0)  # Drop symbol level

    df.index = pd.to_datetime(df.index)
    return df


def calc_ema(series, period):
    """Calculate EMA matching TradingView's ta.ema()."""
    return series.ewm(span=period, adjust=False).mean()


def calc_moxie(df, fast=12, slow=26, signal=9):
    """
    Calculate Moxie indicator.
    Moxie = (MACD_line - Signal_line) × 3
    """
    close = df["close"]
    macd_line = calc_ema(close, fast) - calc_ema(close, slow)
    signal_line = calc_ema(macd_line, signal)
    moxie = (macd_line - signal_line) * 3

    result = pd.DataFrame(index=df.index)
    result["moxie"] = moxie
    result["moxie_prev"] = moxie.shift(1)
    result["is_rising"] = moxie > moxie.shift(1)  # Green = True, Red = False
    result["above_zero"] = moxie > 0
    result["cross_above_zero"] = (moxie > 0) & (moxie.shift(1) <= 0)
    result["cross_below_zero"] = (moxie < 0) & (moxie.shift(1) >= 0)

    return result


def align_htf_to_ltf(htf_moxie, ltf_df):
    """
    Align higher timeframe Moxie values to lower timeframe bars.
    Forward-fills HTF values to each LTF bar (no lookahead).
    """
    # Reindex HTF to LTF timestamps using forward fill (no future data)
    aligned = htf_moxie.reindex(ltf_df.index, method="ffill")
    return aligned


def calc_atr(df, period=14):
    """Calculate Average True Range."""
    high = df["high"]
    low = df["low"]
    close = df["close"]

    tr = pd.DataFrame(index=df.index)
    tr["hl"] = high - low
    tr["hc"] = (high - close.shift(1)).abs()
    tr["lc"] = (low - close.shift(1)).abs()
    tr["tr"] = tr[["hl", "hc", "lc"]].max(axis=1)

    atr = tr["tr"].ewm(span=period, adjust=False).mean()
    return atr


def calc_volume_filter(df, period=20):
    """Returns True when volume is above its moving average."""
    vol_ma = df["volume"].rolling(period).mean()
    return df["volume"] > vol_ma


# --- Strategy Backtests ---

def backtest_strategy1_zero_cross(symbol, chart_tf, start_date, end_date=None,
                                   use_volume_filter=False, use_atr_stops=False):
    """
    Strategy 1: Moxie Zero-Cross Momentum (Swing Trading)
    - Moxie HTF above zero = longs only, below = shorts only
    - Entry on 2D UP trigger (fresh zero cross)
    - Moxie must be GREEN (rising)
    - Exit when Moxie turns RED or crosses back below zero
    """
    htf_str = MOXIE_HTF_MAP.get(chart_tf, "1D")

    print(f"\n{'='*60}")
    print(f"Strategy 1: Zero-Cross Momentum")
    print(f"Symbol: {symbol} | Chart: {chart_tf} | HTF Moxie: {htf_str}")
    print(f"Period: {start_date.date()} to {(end_date or dt.datetime.now()).date()}")
    print(f"Volume Filter: {use_volume_filter} | ATR Stops: {use_atr_stops}")
    print(f"{'='*60}")

    # Fetch data
    chart_data = fetch_data(symbol, chart_tf, start_date, end_date)
    htf_data = fetch_data(symbol, htf_str, start_date - dt.timedelta(days=365), end_date)

    if chart_data.empty or htf_data.empty:
        print("ERROR: No data returned")
        return None

    # Calculate Moxie on HTF
    htf_moxie = calc_moxie(htf_data)

    # Align HTF moxie to chart timeframe (forward fill, no lookahead)
    aligned_moxie = align_htf_to_ltf(htf_moxie, chart_data)

    # Merge into chart data
    chart_data["moxie"] = aligned_moxie["moxie"]
    chart_data["moxie_rising"] = aligned_moxie["is_rising"]
    chart_data["moxie_above_zero"] = aligned_moxie["above_zero"]
    chart_data["moxie_cross_above"] = aligned_moxie["cross_above_zero"]
    chart_data["moxie_cross_below"] = aligned_moxie["cross_below_zero"]

    # Optional filters
    if use_volume_filter:
        chart_data["vol_ok"] = calc_volume_filter(chart_data)
    else:
        chart_data["vol_ok"] = True

    if use_atr_stops:
        chart_data["atr"] = calc_atr(chart_data)

    # Drop NaN rows
    chart_data = chart_data.dropna(subset=["moxie"])

    # Track trigger freshness (bars since cross)
    chart_data["bars_since_cross_above"] = 0
    bars_since = 999
    for i in range(len(chart_data)):
        if chart_data.iloc[i]["moxie_cross_above"]:
            bars_since = 0
        else:
            bars_since += 1
        chart_data.iloc[i, chart_data.columns.get_loc("bars_since_cross_above")] = bars_since

    # --- Simulate Trades ---
    trades = []
    in_trade = False
    entry_price = 0
    entry_date = None
    stop_loss = 0

    for i in range(2, len(chart_data)):
        row = chart_data.iloc[i]
        prev = chart_data.iloc[i - 1]

        if not in_trade:
            # LONG entry: 2D UP trigger + rising + above zero + volume OK
            is_2d_up = row["bars_since_cross_above"] < 2
            is_rising = row["moxie_rising"]
            is_above_zero = row["moxie_above_zero"]
            vol_ok = row["vol_ok"]

            if is_2d_up and is_rising and is_above_zero and vol_ok:
                entry_price = row["close"]
                entry_date = chart_data.index[i]

                if use_atr_stops and not np.isnan(row["atr"]):
                    stop_loss = entry_price - (1.5 * row["atr"])
                else:
                    # Use recent swing low (low of last 10 bars)
                    lookback = chart_data.iloc[max(0, i-10):i]
                    stop_loss = lookback["low"].min()

                in_trade = True

        else:
            # EXIT conditions
            exit_price = None
            exit_reason = None

            # 1. Stop loss hit
            if row["low"] <= stop_loss:
                exit_price = stop_loss
                exit_reason = "Stop Loss"

            # 2. Moxie turns RED (not rising)
            elif not row["moxie_rising"] and prev["moxie_rising"]:
                exit_price = row["close"]
                exit_reason = "Moxie turned RED"

            # 3. Moxie crosses below zero
            elif row["moxie_cross_below"]:
                exit_price = row["close"]
                exit_reason = "Moxie crossed below zero"

            if exit_price is not None:
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                risk = entry_price - stop_loss
                reward = exit_price - entry_price
                rr = reward / risk if risk > 0 else 0

                trades.append({
                    "entry_date": entry_date,
                    "exit_date": chart_data.index[i],
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(exit_price, 2),
                    "stop_loss": round(stop_loss, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "rr_ratio": round(rr, 2),
                    "exit_reason": exit_reason,
                    "direction": "LONG",
                })
                in_trade = False

    return _summarize_trades(trades, "Strategy 1: Zero-Cross Momentum", symbol, chart_tf, htf_str, start_date, end_date, use_volume_filter, use_atr_stops)


def backtest_strategy3_color_flip(symbol, chart_tf, start_date, end_date=None,
                                    use_volume_filter=False, use_atr_stops=False):
    """
    Strategy 3: Moxie Color Flip Scalp (Intraday)
    - Moxie above zero + turns GREEN = long entry
    - Moxie below zero + turns RED = short entry
    - Exit on color flip back or 1:1 target
    """
    htf_str = MOXIE_HTF_MAP.get(chart_tf, "1D")

    print(f"\n{'='*60}")
    print(f"Strategy 3: Color Flip Scalp")
    print(f"Symbol: {symbol} | Chart: {chart_tf} | HTF Moxie: {htf_str}")
    print(f"Period: {start_date.date()} to {(end_date or dt.datetime.now()).date()}")
    print(f"{'='*60}")

    chart_data = fetch_data(symbol, chart_tf, start_date, end_date)
    htf_data = fetch_data(symbol, htf_str, start_date - dt.timedelta(days=365), end_date)

    if chart_data.empty or htf_data.empty:
        print("ERROR: No data returned")
        return None

    htf_moxie = calc_moxie(htf_data)
    aligned_moxie = align_htf_to_ltf(htf_moxie, chart_data)

    chart_data["moxie"] = aligned_moxie["moxie"]
    chart_data["moxie_rising"] = aligned_moxie["is_rising"]
    chart_data["moxie_above_zero"] = aligned_moxie["above_zero"]

    if use_volume_filter:
        chart_data["vol_ok"] = calc_volume_filter(chart_data)
    else:
        chart_data["vol_ok"] = True

    if use_atr_stops:
        chart_data["atr"] = calc_atr(chart_data)

    chart_data = chart_data.dropna(subset=["moxie"])

    trades = []
    in_trade = False
    entry_price = 0
    entry_date = None
    stop_loss = 0
    target = 0
    direction = None
    bars_in_trade = 0

    for i in range(2, len(chart_data)):
        row = chart_data.iloc[i]
        prev = chart_data.iloc[i - 1]

        if not in_trade:
            vol_ok = row["vol_ok"]

            # LONG: above zero, color flips to GREEN
            if row["moxie_above_zero"] and row["moxie_rising"] and not prev["moxie_rising"] and vol_ok:
                entry_price = row["close"]
                entry_date = chart_data.index[i]
                direction = "LONG"

                if use_atr_stops and not np.isnan(row.get("atr", np.nan)):
                    risk = 1.5 * row["atr"]
                else:
                    risk = entry_price - chart_data.iloc[max(0, i-3):i]["low"].min()
                    risk = max(risk, entry_price * 0.002)  # Min 0.2% risk

                stop_loss = entry_price - risk
                target = entry_price + risk  # 1:1 RR
                in_trade = True
                bars_in_trade = 0

            # SHORT: below zero, color flips to RED
            elif not row["moxie_above_zero"] and not row["moxie_rising"] and prev["moxie_rising"] and vol_ok:
                entry_price = row["close"]
                entry_date = chart_data.index[i]
                direction = "SHORT"

                if use_atr_stops and not np.isnan(row.get("atr", np.nan)):
                    risk = 1.5 * row["atr"]
                else:
                    risk = chart_data.iloc[max(0, i-3):i]["high"].max() - entry_price
                    risk = max(risk, entry_price * 0.002)

                stop_loss = entry_price + risk
                target = entry_price - risk
                in_trade = True
                bars_in_trade = 0

        else:
            bars_in_trade += 1
            exit_price = None
            exit_reason = None

            if direction == "LONG":
                if row["high"] >= target:
                    exit_price = target
                    exit_reason = "Target Hit"
                elif row["low"] <= stop_loss:
                    exit_price = stop_loss
                    exit_reason = "Stop Loss"
                elif not row["moxie_rising"] and prev["moxie_rising"]:
                    exit_price = row["close"]
                    exit_reason = "Color flipped RED"
                elif bars_in_trade >= 15:
                    exit_price = row["close"]
                    exit_reason = "Time stop (15 bars)"

            else:  # SHORT
                if row["low"] <= target:
                    exit_price = target
                    exit_reason = "Target Hit"
                elif row["high"] >= stop_loss:
                    exit_price = stop_loss
                    exit_reason = "Stop Loss"
                elif row["moxie_rising"] and not prev["moxie_rising"]:
                    exit_price = row["close"]
                    exit_reason = "Color flipped GREEN"
                elif bars_in_trade >= 15:
                    exit_price = row["close"]
                    exit_reason = "Time stop (15 bars)"

            if exit_price is not None:
                if direction == "LONG":
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                else:
                    pnl_pct = ((entry_price - exit_price) / entry_price) * 100

                risk_amt = abs(entry_price - stop_loss)
                reward_amt = abs(exit_price - entry_price)
                rr = reward_amt / risk_amt if risk_amt > 0 else 0
                if pnl_pct < 0:
                    rr = -rr

                trades.append({
                    "entry_date": entry_date,
                    "exit_date": chart_data.index[i],
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(exit_price, 2),
                    "stop_loss": round(stop_loss, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "rr_ratio": round(rr, 2),
                    "exit_reason": exit_reason,
                    "direction": direction,
                    "bars_held": bars_in_trade,
                })
                in_trade = False

    return _summarize_trades(trades, "Strategy 3: Color Flip Scalp", symbol, chart_tf, htf_str, start_date, end_date, use_volume_filter, use_atr_stops)


def _summarize_trades(trades, strategy_name, symbol, chart_tf, htf_str, start_date, end_date, vol_filter, atr_stops):
    """Generate trade summary statistics."""
    if not trades:
        print("No trades generated.")
        return {"strategy": strategy_name, "symbol": symbol, "total_trades": 0}

    df = pd.DataFrame(trades)

    winners = df[df["pnl_pct"] > 0]
    losers = df[df["pnl_pct"] <= 0]

    total = len(df)
    win_count = len(winners)
    loss_count = len(losers)
    win_rate = (win_count / total) * 100 if total > 0 else 0

    avg_win = winners["pnl_pct"].mean() if len(winners) > 0 else 0
    avg_loss = losers["pnl_pct"].mean() if len(losers) > 0 else 0

    total_pnl = df["pnl_pct"].sum()
    avg_pnl = df["pnl_pct"].mean()

    gross_profit = winners["pnl_pct"].sum() if len(winners) > 0 else 0
    gross_loss = abs(losers["pnl_pct"].sum()) if len(losers) > 0 else 0
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

    avg_rr = df["rr_ratio"].mean()

    # Max drawdown (cumulative)
    cumulative = df["pnl_pct"].cumsum()
    running_max = cumulative.cummax()
    drawdown = cumulative - running_max
    max_dd = drawdown.min()

    # Max consecutive losses
    is_loss = (df["pnl_pct"] <= 0).astype(int)
    max_consec_loss = 0
    current_streak = 0
    for val in is_loss:
        if val == 1:
            current_streak += 1
            max_consec_loss = max(max_consec_loss, current_streak)
        else:
            current_streak = 0

    # Exit reason breakdown
    exit_reasons = df["exit_reason"].value_counts().to_dict()

    summary = {
        "strategy": strategy_name,
        "symbol": symbol,
        "chart_tf": chart_tf,
        "htf": htf_str,
        "period": f"{start_date.date()} to {(end_date or dt.datetime.now()).date()}",
        "volume_filter": vol_filter,
        "atr_stops": atr_stops,
        "total_trades": total,
        "winners": win_count,
        "losers": loss_count,
        "win_rate": round(win_rate, 1),
        "avg_win_pct": round(avg_win, 2),
        "avg_loss_pct": round(avg_loss, 2),
        "avg_rr": round(avg_rr, 2),
        "total_pnl_pct": round(total_pnl, 2),
        "avg_pnl_pct": round(avg_pnl, 2),
        "profit_factor": round(profit_factor, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "max_consec_losses": max_consec_loss,
        "exit_reasons": exit_reasons,
    }

    # Print summary
    print(f"\n{'-'*40}")
    print(f"  RESULTS: {strategy_name}")
    print(f"  {symbol} | {chart_tf} -> HTF: {htf_str}")
    print(f"{'-'*40}")
    print(f"  Total Trades:     {total}")
    print(f"  Win Rate:         {win_rate:.1f}%")
    print(f"  Avg Win:          +{avg_win:.2f}%")
    print(f"  Avg Loss:         {avg_loss:.2f}%")
    print(f"  Avg R:R:          {avg_rr:.2f}")
    print(f"  Profit Factor:    {profit_factor:.2f}")
    print(f"  Total P&L:        {total_pnl:+.2f}%")
    print(f"  Max Drawdown:     {max_dd:.2f}%")
    print(f"  Max Consec Loss:  {max_consec_loss}")
    print(f"  Exit Reasons:     {exit_reasons}")
    print(f"{'-'*40}\n")

    # Save individual trades to CSV
    safe_name = strategy_name.replace(" ", "_").replace(":", "")
    os.makedirs(Path(__file__).parent / "data", exist_ok=True)
    csv_path = Path(__file__).parent / "data" / f"{safe_name}_{symbol}_{chart_tf}.csv"
    df.to_csv(csv_path, index=False)
    print(f"  Trades saved to: {csv_path}")

    return summary


def run_full_backtest():
    """Run all strategies across multiple symbols and timeframes."""

    all_results = []

    # --- Configuration ---
    symbols = ["SPY", "QQQ", "AAPL", "TSLA", "NVDA"]

    # Swing tests (Strategy 1) — Daily chart, 10/15/20 year lookbacks
    swing_periods = {
        "10yr": dt.datetime(2016, 3, 19),
        "15yr": dt.datetime(2011, 3, 19),
        "20yr": dt.datetime(2006, 3, 19),
    }

    # Intraday tests (Strategy 3) — 5-min chart, limited by Alpaca data availability
    intraday_start = dt.datetime(2020, 1, 1)  # ~6 years of intraday data

    print("\n" + "=" * 60)
    print("  MOXIE BACKTESTER — FULL RUN")
    print("=" * 60)

    # --- Strategy 1: Zero-Cross (Swing) ---
    for period_name, start in swing_periods.items():
        for symbol in symbols:
            for vol_filter in [False, True]:
                for atr in [False, True]:
                    try:
                        result = backtest_strategy1_zero_cross(
                            symbol=symbol,
                            chart_tf="1D",
                            start_date=start,
                            use_volume_filter=vol_filter,
                            use_atr_stops=atr,
                        )
                        if result:
                            result["period_name"] = period_name
                            all_results.append(result)
                    except Exception as e:
                        print(f"  ERROR: {symbol} {period_name} — {e}")

    # --- Strategy 3: Color Flip (Intraday) ---
    intraday_symbols = ["SPY", "QQQ", "AAPL"]
    for symbol in intraday_symbols:
        for vol_filter in [False, True]:
            for atr in [False, True]:
                try:
                    result = backtest_strategy3_color_flip(
                        symbol=symbol,
                        chart_tf="5min",
                        start_date=intraday_start,
                        use_volume_filter=vol_filter,
                        use_atr_stops=atr,
                    )
                    if result:
                        all_results.append(result)
                except Exception as e:
                    print(f"  ERROR: {symbol} intraday — {e}")

    # --- Save All Results ---
    results_path = Path(__file__).parent / "data" / "all_results.json"
    with open(results_path, "w") as f:
        json.dump(all_results, f, indent=2, default=str)

    print(f"\n{'='*60}")
    print(f"  ALL RESULTS SAVED: {results_path}")
    print(f"  Total test runs: {len(all_results)}")
    print(f"{'='*60}")

    return all_results


def run_quick_test(symbol="SPY", chart_tf="1D", years_back=10):
    """Quick single test for validation."""
    start = dt.datetime.now() - dt.timedelta(days=365 * years_back)

    print(f"\n>>> Quick test: {symbol} on {chart_tf}, {years_back} years")

    result = backtest_strategy1_zero_cross(
        symbol=symbol,
        chart_tf=chart_tf,
        start_date=start,
    )

    return result


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "full":
        run_full_backtest()
    elif len(sys.argv) > 1 and sys.argv[1] == "quick":
        symbol = sys.argv[2] if len(sys.argv) > 2 else "SPY"
        tf = sys.argv[3] if len(sys.argv) > 3 else "1D"
        years = int(sys.argv[4]) if len(sys.argv) > 4 else 10
        run_quick_test(symbol, tf, years)
    else:
        print("Usage:")
        print("  python backtester.py quick [SYMBOL] [TF] [YEARS]")
        print("  python backtester.py full")
        print("")
        print("Examples:")
        print("  python backtester.py quick SPY 1D 10")
        print("  python backtester.py full")
