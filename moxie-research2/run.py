"""
run.py — Autoresearch loop orchestrator & manual backtest runner.

Usage:
  # Run all strategies on all assets (daily timeframe)
  python run.py --mode sweep

  # Run a specific strategy on a specific ticker
  python run.py --mode single --strategy zero_cross --ticker AAPL --timeframe 1d

  # Run all strategies on all assets and all timeframes
  python run.py --mode full

  # Compare all saved results
  python run.py --mode compare
"""

import argparse
import json
import sys
import datetime as dt
from pathlib import Path

import pandas as pd

from prepare import (
    prepare_moxie_data, BacktestEngine, print_metrics, save_results,
    load_all_results, ALL_TICKERS, RESULTS_DIR
)
from strategy import STRATEGIES


# ─── Timeframe configs ──────────────────────────────────────────────────────

TIMEFRAME_CONFIGS = {
    "1d": {"chart_tf": "1d", "source": "yahoo", "period": "2y"},
    "1h": {"chart_tf": "1h", "source": "yahoo", "period": "730d"},
    "15min": {"chart_tf": "15min", "source": "yahoo", "period": "60d"},
    "5min": {"chart_tf": "5min", "source": "yahoo", "period": "60d"},
    "1min": {"chart_tf": "1min", "source": "yahoo", "period": "7d"},
}


def run_single(strategy_key: str, ticker: str, timeframe: str,
               params: dict = None, moxie_mode: str = "high") -> dict:
    """Run a single backtest."""
    strat = STRATEGIES[strategy_key]

    # Check timeframe compatibility
    if strat["timeframes"] == "15min" and timeframe != "15min":
        print(f"  SKIP: {strat['name']} only works on 15min, got {timeframe}")
        return None

    tf_config = TIMEFRAME_CONFIGS[timeframe]

    # Prepare data
    df = prepare_moxie_data(
        ticker,
        chart_tf=tf_config["chart_tf"],
        source=tf_config["source"],
        moxie_mode=moxie_mode,
    )

    # Generate signals
    signals_df = strat["fn"](df, params)

    # Run backtest
    engine = BacktestEngine()
    result = engine.run(signals_df)

    # Report
    label = f"{ticker} | {timeframe} | {strat['name']}"
    print_metrics(result["metrics"], label)

    # Save
    save_results(result, ticker, strategy_key, timeframe)

    return result


def run_sweep(timeframe: str = "1d", tickers: list = None, params: dict = None):
    """Run all strategies on all tickers for a given timeframe."""
    tickers = tickers or ALL_TICKERS
    results = []

    for strategy_key, strat in STRATEGIES.items():
        for ticker in tickers:
            print(f"\n{'─'*60}")
            print(f"  Running: {strat['name']} on {ticker} ({timeframe})")
            print(f"{'─'*60}")

            result = run_single(strategy_key, ticker, timeframe, params)
            if result:
                results.append({
                    "strategy": strategy_key,
                    "ticker": ticker,
                    "timeframe": timeframe,
                    **result["metrics"],
                })

    # Summary table
    if results:
        summary = pd.DataFrame(results)
        print(f"\n{'='*80}")
        print(f"  SWEEP RESULTS — {timeframe}")
        print(f"{'='*80}")
        print(summary.to_string(index=False))
        summary.to_csv(RESULTS_DIR / f"sweep_{timeframe}_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv", index=False)

    return results


def run_full(tickers: list = None, params: dict = None):
    """Run all strategies on all tickers across all timeframes."""
    all_results = []
    for tf in ["1d", "1h", "15min"]:
        print(f"\n{'#'*80}")
        print(f"  TIMEFRAME: {tf}")
        print(f"{'#'*80}")
        results = run_sweep(tf, tickers, params)
        all_results.extend(results)

    # Grand summary
    if all_results:
        grand = pd.DataFrame(all_results)
        print(f"\n{'='*80}")
        print(f"  GRAND SUMMARY — ALL TIMEFRAMES")
        print(f"{'='*80}")
        print(grand.sort_values("sharpe_ratio", ascending=False).head(20).to_string(index=False))
        grand.to_csv(RESULTS_DIR / f"full_run_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv", index=False)

    return all_results


def compare_results():
    """Load and compare all saved results."""
    df = load_all_results()
    if df.empty:
        print("No results found. Run some backtests first.")
        return

    print(f"\n{'='*80}")
    print(f"  ALL RESULTS COMPARISON")
    print(f"{'='*80}")

    # Sort by Sharpe
    df_sorted = df.sort_values("sharpe_ratio", ascending=False)
    print("\n--- Top 10 by Sharpe Ratio ---")
    print(df_sorted.head(10).to_string(index=False))

    # Best per strategy
    print("\n--- Best Ticker per Strategy (by Sharpe) ---")
    best = df.loc[df.groupby("strategy")["sharpe_ratio"].idxmax()]
    print(best.to_string(index=False))

    # Best per ticker
    print("\n--- Best Strategy per Ticker (by Sharpe) ---")
    best_t = df.loc[df.groupby("ticker")["sharpe_ratio"].idxmax()]
    print(best_t.to_string(index=False))

    # Strategies that pass validation criteria (from RULES.md)
    valid = df[
        ((df["win_rate"] > 50) | (df["profit_factor"] > 1.5)) &
        (df["max_drawdown_pct"] > -20) &
        (df["sharpe_ratio"] > 1.0)
    ]
    print(f"\n--- Strategies Passing Validation Criteria ---")
    if not valid.empty:
        print(valid.sort_values("sharpe_ratio", ascending=False).to_string(index=False))
    else:
        print("  No strategies currently pass all validation criteria.")

    return df


# ─── Main ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MOXIE Strategy Backtester")
    parser.add_argument("--mode", choices=["single", "sweep", "full", "compare"],
                        default="sweep", help="Run mode")
    parser.add_argument("--strategy", default="zero_cross", help="Strategy key")
    parser.add_argument("--ticker", default="AAPL", help="Ticker symbol")
    parser.add_argument("--timeframe", default="1d", help="Timeframe")
    parser.add_argument("--tickers", nargs="+", default=None, help="Override ticker list")

    args = parser.parse_args()

    print(f"MOXIE Autoresearch Runner — {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Mode: {args.mode}")

    if args.mode == "single":
        run_single(args.strategy, args.ticker, args.timeframe)
    elif args.mode == "sweep":
        run_sweep(args.timeframe, args.tickers)
    elif args.mode == "full":
        run_full(args.tickers)
    elif args.mode == "compare":
        compare_results()
