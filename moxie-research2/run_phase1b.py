"""
Phase 1b sweep - Run S4, S9, S10 on all 14 assets (Daily TF).
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results, ALL_TICKERS, RESULTS_DIR
from strategy import STRATEGIES

PHASE1B_STRATEGIES = ["divergence", "extreme_revert", "moxie_sizing"]

results = []
errors = []

for strat_key in PHASE1B_STRATEGIES:
    strat = STRATEGIES[strat_key]
    for ticker in ALL_TICKERS:
        try:
            print(f"\n{'_'*60}")
            print(f"  {strat['name']} | {ticker} | Daily")
            print(f"{'_'*60}")

            df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")
            signals_df = strat["fn"](df)
            engine = BacktestEngine()
            result = engine.run(signals_df)

            print_metrics(result["metrics"], f"{ticker} | 1d | {strat['name']}")
            save_results(result, ticker, strat_key, "1d")

            results.append({
                "strategy": strat_key,
                "strategy_name": strat["name"],
                "ticker": ticker,
                "timeframe": "1d",
                **result["metrics"],
            })
        except Exception as e:
            print(f"  ERROR: {ticker} / {strat_key}: {e}")
            errors.append({"strategy": strat_key, "ticker": ticker, "error": str(e)})

# Summary
df_results = pd.DataFrame(results)
if not df_results.empty:
    print(f"\n{'='*100}")
    print(f"  PHASE 1B RESULTS - Daily Timeframe - {len(results)} backtests")
    print(f"{'='*100}")

    cols = ["strategy_name", "ticker", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
    print("\n--- All Results (sorted by Sharpe) ---")
    print(df_results[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))

    print("\n--- Average Metrics per Strategy ---")
    avg = df_results.groupby("strategy_name")[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio", "max_drawdown_pct"]
    ].mean().round(2)
    print(avg.to_string())

    print("\n--- Best Ticker per Strategy (by Sharpe) ---")
    best = df_results.loc[df_results.groupby("strategy_name")["sharpe_ratio"].idxmax()]
    print(best[cols].to_string(index=False))

    valid = df_results[
        ((df_results["win_rate"] > 50) | (df_results["profit_factor"] > 1.5)) &
        (df_results["max_drawdown_pct"] > -20) &
        (df_results["sharpe_ratio"] > 1.0)
    ]
    print(f"\n--- PASSING VALIDATION CRITERIA ({len(valid)} results) ---")
    if not valid.empty:
        print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
    else:
        print("  None pass all criteria yet.")

    fname = RESULTS_DIR / f"phase1b_daily_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_results.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['strategy']} / {e['ticker']}: {e['error']}")
