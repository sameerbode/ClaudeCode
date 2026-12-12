"""
15-minute timeframe sweep — S6 (Dual-Line), S7 (PowerDots), plus
single-line strategies S2 (Zero-Cross), S8 (Slope), S9 (Extreme Revert).

15m chart uses 1H MOXIE (low mode) as the main HTF (Yahoo doesn't support 2H).
Dual-line strategies also get 30m alt MOXIE + PowerDots.

Runs BOTH cash-only (9:30-16:00 ET) and extended hours for comparison.
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results, ALL_TICKERS, RESULTS_DIR
from strategy import STRATEGIES

# 15m-specific strategies (use dual lines)
DUAL_LINE_STRATEGIES = ["dual_line", "power_dots"]

# Single-line strategies that worked on daily — test on 15m too
SINGLE_LINE_STRATEGIES = ["zero_cross", "slope_strength", "extreme_revert"]

ALL_15M_STRATEGIES = DUAL_LINE_STRATEGIES + SINGLE_LINE_STRATEGIES

SESSIONS = [
    {"name": "cash", "cash_only": True},
    {"name": "extended", "cash_only": False},
]

results = []
errors = []

for session in SESSIONS:
    session_name = session["name"]
    cash_only = session["cash_only"]

    print(f"\n{'#'*80}")
    print(f"  SESSION: {session_name.upper()} HOURS")
    print(f"{'#'*80}")

    for strat_key in ALL_15M_STRATEGIES:
        strat = STRATEGIES[strat_key]
        for ticker in ALL_TICKERS:
            try:
                print(f"\n{'─'*60}")
                print(f"  {strat['name']} | {ticker} | 15m ({session_name})")
                print(f"{'─'*60}")

                df = prepare_moxie_data(
                    ticker,
                    chart_tf="15min",
                    moxie_mode="low",
                    source="yahoo",
                    cash_only=cash_only,
                )

                if df is None or len(df) < 50:
                    print(f"  SKIP: not enough 15m data for {ticker}")
                    continue

                signals_df = strat["fn"](df)
                engine = BacktestEngine()
                result = engine.run(signals_df)

                label = f"{ticker} | 15m-{session_name} | {strat['name']}"
                print_metrics(result["metrics"], label)
                save_results(result, ticker, f"{strat_key}_{session_name}", "15min")

                results.append({
                    "strategy": strat_key,
                    "strategy_name": strat["name"],
                    "ticker": ticker,
                    "timeframe": "15min",
                    "session": session_name,
                    "moxie_htf": "1H",
                    **result["metrics"],
                })
            except Exception as e:
                print(f"  ERROR: {ticker} / {strat_key} / {session_name}: {e}")
                errors.append({"strategy": strat_key, "ticker": ticker, "session": session_name, "error": str(e)})

# ─── Summary ───
df_results = pd.DataFrame(results)
if not df_results.empty:
    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M")

    cols = ["strategy_name", "ticker", "session", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]

    # ─── Per-session summaries ───
    for sess in ["cash", "extended"]:
        subset = df_results[df_results["session"] == sess]
        if subset.empty:
            continue

        print(f"\n{'='*100}")
        print(f"  15-MINUTE RESULTS — {sess.upper()} — {len(subset)} backtests")
        print(f"{'='*100}")

        # Average per strategy
        print(f"\n--- Average Metrics per Strategy ({sess}) ---")
        avg = subset.groupby("strategy_name")[
            ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio", "max_drawdown_pct"]
        ].mean().round(2)
        print(avg.to_string())

        # Best per strategy
        print(f"\n--- Best Ticker per Strategy ({sess}, by Sharpe) ---")
        best = subset.loc[subset.groupby("strategy_name")["sharpe_ratio"].idxmax()]
        print(best[cols].to_string(index=False))

        # Passing validation
        valid = subset[
            ((subset["win_rate"] > 50) | (subset["profit_factor"] > 1.5)) &
            (subset["max_drawdown_pct"] > -20) &
            (subset["sharpe_ratio"] > 1.0)
        ]
        print(f"\n--- PASSING VALIDATION ({sess}, {len(valid)} results) ---")
        if not valid.empty:
            print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
        else:
            print("  No results pass validation criteria.")

    # ─── Cash vs Extended comparison ───
    print(f"\n{'='*100}")
    print(f"  CASH vs EXTENDED COMPARISON")
    print(f"{'='*100}")

    pivot = df_results.groupby(["strategy_name", "session"])[
        ["total_return_pct", "sharpe_ratio", "win_rate", "max_drawdown_pct"]
    ].mean().round(2).unstack("session")
    print(pivot.to_string())

    # Save CSV
    csv_path = RESULTS_DIR / f"15min_cash_vs_ext_{timestamp}.csv"
    df_results.to_csv(csv_path, index=False)
    print(f"\nSaved to {csv_path}")

if errors:
    print(f"\n--- ERRORS ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['strategy']} / {e['ticker']} / {e['session']}: {e['error']}")
