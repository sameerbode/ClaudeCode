"""
run_s13_inside_candle.py — S13: Inside Candle Breakout on ES futures.
Tests on 5min and 15min timeframes.
"""

import sys
import numpy as np
import pandas as pd
from prepare import fetch_yahoo, BacktestEngine, print_metrics, save_results

TICKERS = ["ES=F"]
TIMEFRAMES = ["5m", "15m"]


def fetch_es_data(ticker, interval):
    """Fetch ES futures data from Yahoo."""
    period = "60d"
    print(f"\n[{ticker}] Fetching {interval} data ({period})...")
    df = fetch_yahoo(ticker, period=period, interval=interval)
    print(f"  Data: {len(df)} bars ({str(df.index[0])[:19]} to {str(df.index[-1])[:19]})")
    return df


def run_strategy(ticker, interval, params):
    from strategy import strategy_inside_candle_breakout

    df = fetch_es_data(ticker, interval)
    signals_df = strategy_inside_candle_breakout(df, params)

    engine = BacktestEngine()
    result = engine.run(signals_df)

    label = f"{ticker} | {interval} | S13: Inside Candle Breakout"
    if params.get("cash_only"):
        label += " (cash only)"
    print_metrics(result["metrics"], label)
    save_results(result, ticker, f"inside_candle_{interval}", interval)

    return result


def print_trades(trades_df, max_trades=50):
    if trades_df.empty:
        print("  No trades")
        return

    print(f"  {'#':>3} {'Dir':<6} {'Entry':>18} {'Exit':>18} {'Bars':>5} {'Entry$':>10} {'Exit$':>10} {'PnL%':>8}")
    print(f"  {'-' * 85}")

    for idx, (_, t) in enumerate(trades_df.iterrows(), 1):
        if idx > max_trades:
            print(f"  ... and {len(trades_df) - max_trades} more trades")
            break
        pnl = t["pnl_pct"] * 100
        direction = t["direction"].upper()
        print(f"  {idx:>3} {direction:<6} {str(t['entry_time'])[:16]:>18} {str(t['exit_time'])[:16]:>18} {t['exit_idx']-t['entry_idx']:>5} {t['entry_price']:>10.2f} {t['exit_price']:>10.2f} {pnl:>+8.2f}")


def main():
    tickers = TICKERS
    if len(sys.argv) > 1:
        tickers = sys.argv[1:]

    all_results = []

    for ticker in tickers:
        for interval in TIMEFRAMES:
            # Param variations to test
            variants = [
                ("default (window=5)", {"breakout_window": 5}),
                ("window=3", {"breakout_window": 3}),
                ("window=1 (next bar only)", {"breakout_window": 1}),
                ("wick levels", {"breakout_window": 5, "use_wicks_for_levels": True}),
                ("body inside body", {"breakout_window": 5, "detection_mode": "body_inside_body"}),
                ("wick inside wick", {"breakout_window": 5, "detection_mode": "wick_inside_wick"}),
            ]

            for name, params in variants:
                try:
                    result = run_strategy(ticker, interval, params)
                    m = result["metrics"]
                    trades = result["trades"]

                    # Count long vs short trades
                    n_long = len(trades[trades["direction"] == "long"]) if not trades.empty else 0
                    n_short = len(trades[trades["direction"] == "short"]) if not trades.empty else 0
                    long_pnl = trades[trades["direction"] == "long"]["pnl_pct"].sum() * 100 if n_long > 0 else 0
                    short_pnl = trades[trades["direction"] == "short"]["pnl_pct"].sum() * 100 if n_short > 0 else 0

                    all_results.append({
                        "ticker": ticker,
                        "interval": interval,
                        "variant": name,
                        **m,
                        "n_long": n_long,
                        "n_short": n_short,
                        "long_pnl": round(long_pnl, 2),
                        "short_pnl": round(short_pnl, 2),
                        "_trades": trades,
                    })

                except Exception as e:
                    print(f"  ERROR {ticker} {interval} {name}: {e}")
                    import traceback; traceback.print_exc()

    if not all_results:
        print("No results")
        return

    # Summary table
    print(f"\n\n{'=' * 140}")
    print(f"  S13: INSIDE CANDLE BREAKOUT — SUMMARY")
    print(f"{'=' * 140}")
    print(f"{'TF':<5} {'Variant':<25} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>7} {'MaxDD%':>8} {'Longs':>6} {'LongPnL':>8} {'Shorts':>7} {'ShortPnL':>9}")
    print("-" * 140)

    for r in all_results:
        print(f"{r['interval']:<5} {r['variant']:<25} {r['total_return_pct']:>+8.2f} {r['total_trades']:>7} {r['win_rate']:>7.1f} {r['profit_factor']:>7.2f} {r['sharpe_ratio']:>7.2f} {r['max_drawdown_pct']:>8.2f} {r['n_long']:>6} {r['long_pnl']:>+8.2f} {r['n_short']:>7} {r['short_pnl']:>+9.2f}")

    # Print trades for the best variant
    best = max(all_results, key=lambda x: x["sharpe_ratio"])
    print(f"\n\n{'=' * 100}")
    print(f"  BEST: {best['interval']} {best['variant']} — Sharpe {best['sharpe_ratio']:.2f}, Return {best['total_return_pct']:+.2f}%")
    print(f"{'=' * 100}")
    print_trades(best["_trades"])


if __name__ == "__main__":
    main()
