"""
S1 Expanded Test — v1.1 (Long-Only) vs v1.2 (Dual-TF Exit) on 24 symbols.
Tests both versions on the same expanded basket for equal comparison.
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results, ALL_TICKERS, RESULTS_DIR
from strategy import STRATEGIES

# ─── Config ───
VERSIONS = {
    "v1.1_long_only": {
        "strategy_key": "regime_filter",
        "use_exit_tf": False,
        "params": {"allow_long": True, "allow_short": False},
    },
    "v1.2_dual_tf": {
        "strategy_key": "regime_dual_exit",
        "use_exit_tf": True,
        "params": {"allow_long": True, "allow_short": False},
    },
}

results = []
errors = []

for version_name, cfg in VERSIONS.items():
    strat = STRATEGIES[cfg["strategy_key"]]
    print(f"\n{'='*80}")
    print(f"  RUNNING: {version_name} on {len(ALL_TICKERS)} symbols")
    print(f"{'='*80}")

    for ticker in ALL_TICKERS:
        try:
            print(f"\n{'─'*60}")
            print(f"  {version_name} | {ticker} | Daily")
            print(f"{'─'*60}")

            df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo",
                                    use_exit_tf=cfg["use_exit_tf"])
            signals_df = strat["fn"](df, params=cfg["params"])
            engine = BacktestEngine()
            result = engine.run(signals_df)

            print_metrics(result["metrics"], f"{ticker} | 1d | {version_name}")
            save_results(result, ticker, f"s1_{version_name}", "1d")

            results.append({
                "version": version_name,
                "strategy_name": strat["name"],
                "ticker": ticker,
                "timeframe": "1d",
                **result["metrics"],
            })
        except Exception as e:
            print(f"  ERROR: {ticker} / {version_name}: {e}")
            errors.append({"version": version_name, "ticker": ticker, "error": str(e)})

# ─── Summary ───
df_r = pd.DataFrame(results)
if not df_r.empty:
    cols = ["version", "ticker", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]

    print(f"\n{'='*100}")
    print(f"  S1 EXPANDED RESULTS — {len(results)} backtests across {len(ALL_TICKERS)} symbols")
    print(f"{'='*100}")

    # Average per version
    print("\n--- Average Metrics per Version ---")
    avg = df_r.groupby("version")[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio",
         "max_drawdown_pct", "exposure_pct"]
    ].mean().round(2)
    print(avg.to_string())

    # Head-to-head per symbol
    print("\n--- Head-to-Head Comparison (by Sharpe) ---")
    pivot = df_r.pivot_table(index="ticker",
                              columns="version",
                              values=["sharpe_ratio", "total_return_pct", "max_drawdown_pct"],
                              aggfunc="first")
    print(pivot.round(2).to_string())

    # Passing validation per version
    for v in VERSIONS:
        vdf = df_r[df_r["version"] == v]
        valid = vdf[
            ((vdf["win_rate"] > 50) | (vdf["profit_factor"] > 1.5)) &
            (vdf["max_drawdown_pct"] > -20) &
            (vdf["sharpe_ratio"] > 1.0)
        ]
        print(f"\n--- PASSING VALIDATION: {v} ({len(valid)}/{len(vdf)}) ---")
        if not valid.empty:
            print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
        else:
            print("  None pass.")

    # Full sorted by Sharpe
    print("\n--- All Results (sorted by Sharpe) ---")
    print(df_r[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))

    # Save
    fname = RESULTS_DIR / f"s1_expanded_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['version']} / {e['ticker']}: {e['error']}")
