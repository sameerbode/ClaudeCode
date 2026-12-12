"""
Phase 1 sweep - Run S1, S2, S3, S5, S8 on all 14 assets (Daily TF).
Power_dots skipped (15m only).
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results, ALL_TICKERS, RESULTS_DIR
from strategy import STRATEGIES

PHASE1_STRATEGIES = ["regime_filter", "zero_cross", "color_change", "momentum_sma", "slope_strength"]

results = []
errors = []

for strat_key in PHASE1_STRATEGIES:
    strat = STRATEGIES[strat_key]
    for ticker in ALL_TICKERS:
        try:
            print(f"\n{'─'*60}")
            print(f"  {strat['name']} | {ticker} | Daily")
            print(f"{'─'*60}")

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

# ─── Summary ───
df_results = pd.DataFrame(results)
if not df_results.empty:
    print(f"\n{'='*100}")
    print(f"  PHASE 1 RESULTS — Daily Timeframe — {len(results)} backtests")
    print(f"{'='*100}")

    # Full table sorted by Sharpe
    cols = ["strategy_name", "ticker", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
    print("\n--- All Results (sorted by Sharpe) ---")
    print(df_results[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))

    # Average per strategy
    print("\n--- Average Metrics per Strategy ---")
    avg = df_results.groupby("strategy_name")[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio", "max_drawdown_pct"]
    ].mean().round(2)
    print(avg.to_string())

    # Best per strategy
    print("\n--- Best Ticker per Strategy (by Sharpe) ---")
    best = df_results.loc[df_results.groupby("strategy_name")["sharpe_ratio"].idxmax()]
    print(best[cols].to_string(index=False))

    # Strategies passing validation: (WR>50 OR PF>1.5) AND DD>-20 AND Sharpe>1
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

    # Save
    fname = RESULTS_DIR / f"phase1_daily_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_results.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['strategy']} / {e['ticker']}: {e['error']}")
