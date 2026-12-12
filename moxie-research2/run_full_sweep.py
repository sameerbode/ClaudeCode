"""
Full sweep — All strategies × 24 symbols × Daily + 1H (cash + extended).
Purpose: Determine if MOXIE is worth pursuing across timeframes.
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
import numpy as np
from prepare import (prepare_moxie_data, BacktestEngine, print_metrics,
                     save_results, ALL_TICKERS, RESULTS_DIR, ALPACA_API_KEY)
from strategy import STRATEGIES

# Skip 15m-only strategies and S1 dual-exit variant
SKIP = {"power_dots", "regime_dual_exit"}
STRAT_KEYS = [k for k in STRATEGIES if k not in SKIP]

print(f"Strategies: {STRAT_KEYS}")
print(f"Symbols: {len(ALL_TICKERS)}")

# Configs to test
CONFIGS = {
    "daily": {
        "chart_tf": "1d",
        "source": "yahoo",
        "use_exit_tf": False,
        "label": "Daily (Weekly MOXIE)",
    },
    "1h_cash": {
        "chart_tf": "1h",
        "source": "yahoo",
        "use_exit_tf": False,
        "label": "1H Cash (Daily MOXIE)",
    },
}

# Add Alpaca extended hours if available
if ALPACA_API_KEY:
    CONFIGS["1h_ext"] = {
        "chart_tf": "1h",
        "source": "alpaca",
        "use_exit_tf": False,
        "label": "1H Extended (Daily MOXIE)",
    }
    print("Alpaca API found — including extended hours")

total = len(STRAT_KEYS) * len(ALL_TICKERS) * len(CONFIGS)
print(f"Total backtests: {total}")

results = []
errors = []
count = 0

for cfg_name, cfg in CONFIGS.items():
    for strat_key in STRAT_KEYS:
        strat = STRATEGIES[strat_key]
        print(f"\n{'='*80}")
        print(f"  {strat['name']} | {cfg['label']} | {len(ALL_TICKERS)} symbols")
        print(f"{'='*80}")

        for ticker in ALL_TICKERS:
            count += 1
            try:
                print(f"  [{count}/{total}] {strat_key} | {ticker} | {cfg_name} ... ",
                      end="", flush=True)

                kwargs = {
                    "chart_tf": cfg["chart_tf"],
                    "source": cfg["source"],
                    "use_exit_tf": cfg["use_exit_tf"],
                }
                if cfg["source"] == "alpaca":
                    kwargs["start"] = "2024-03-21"
                    kwargs["end"] = "2026-03-21"

                df = prepare_moxie_data(ticker, **kwargs)
                signals_df = strat["fn"](df)
                engine = BacktestEngine()
                result = engine.run(signals_df)

                m = result["metrics"]
                print(f"Ret={m['total_return_pct']:+.1f}% Sharpe={m['sharpe_ratio']:.2f} "
                      f"DD={m['max_drawdown_pct']:.1f}% WR={m['win_rate']:.1f}% "
                      f"Trades={m['total_trades']}")

                results.append({
                    "config": cfg_name,
                    "config_label": cfg["label"],
                    "strategy": strat_key,
                    "strategy_name": strat["name"],
                    "ticker": ticker,
                    **m,
                })
            except Exception as e:
                print(f"ERROR: {e}")
                errors.append({
                    "config": cfg_name, "strategy": strat_key,
                    "ticker": ticker, "error": str(e)
                })

# ─── Summary ───
df_r = pd.DataFrame(results)
if not df_r.empty:
    print(f"\n{'='*120}")
    print(f"  FULL SWEEP COMPLETE — {len(results)} backtests ({len(errors)} errors)")
    print(f"{'='*120}")

    # ─── 1. Grand average by config ───
    print("\n\n=== GRAND AVERAGE BY TIMEFRAME ===")
    grand = df_r.groupby("config")[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio",
         "max_drawdown_pct", "exposure_pct", "total_trades"]
    ].mean().round(2)
    print(grand.to_string())

    # ─── 2. Average by strategy × config ───
    print("\n\n=== AVERAGE BY STRATEGY × TIMEFRAME ===")
    avg = df_r.groupby(["config", "strategy_name"])[
        ["total_return_pct", "win_rate", "sharpe_ratio", "max_drawdown_pct"]
    ].mean().round(2)
    print(avg.to_string())

    # ─── 3. Best strategy per config (by Sharpe) ───
    print("\n\n=== BEST STRATEGY PER TIMEFRAME (by avg Sharpe) ===")
    for cfg_name in CONFIGS:
        cdf = df_r[df_r["config"] == cfg_name]
        savg = cdf.groupby("strategy_name")["sharpe_ratio"].mean().sort_values(ascending=False)
        print(f"\n  {cfg_name}:")
        print(savg.round(3).to_string())

    # ─── 4. Passing validation per config ───
    print("\n\n=== PASSING VALIDATION (Sharpe>1, DD>-20%, WR>50 or PF>1.5) ===")
    cols = ["config", "strategy_name", "ticker", "total_return_pct", "win_rate",
            "profit_factor", "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
    for cfg_name in CONFIGS:
        cdf = df_r[df_r["config"] == cfg_name]
        valid = cdf[
            ((cdf["win_rate"] > 50) | (cdf["profit_factor"] > 1.5)) &
            (cdf["max_drawdown_pct"] > -20) &
            (cdf["sharpe_ratio"] > 1.0)
        ]
        total_tests = len(cdf)
        print(f"\n--- {cfg_name}: {len(valid)}/{total_tests} passing ---")
        if not valid.empty:
            print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
        else:
            print("  None pass.")

    # ─── 5. Top 20 overall (by Sharpe) ───
    print("\n\n=== TOP 20 RESULTS OVERALL (by Sharpe) ===")
    top = df_r.nlargest(20, "sharpe_ratio")
    print(top[cols].to_string(index=False))

    # ─── 6. Pass rate by strategy (across all configs) ───
    print("\n\n=== PASS RATE BY STRATEGY (across all configs) ===")
    valid_all = df_r[
        ((df_r["win_rate"] > 50) | (df_r["profit_factor"] > 1.5)) &
        (df_r["max_drawdown_pct"] > -20) &
        (df_r["sharpe_ratio"] > 1.0)
    ]
    for sk in STRAT_KEYS:
        sname = STRATEGIES[sk]["name"]
        total_s = len(df_r[df_r["strategy"] == sk])
        passing_s = len(valid_all[valid_all["strategy"] == sk])
        print(f"  {sname:35s} {passing_s}/{total_s} ({passing_s/total_s*100:.1f}%)")

    # ─── 7. Pass rate by ticker ───
    print("\n\n=== PASS RATE BY TICKER (across all strategies & configs) ===")
    for ticker in ALL_TICKERS:
        total_t = len(df_r[df_r["ticker"] == ticker])
        passing_t = len(valid_all[valid_all["ticker"] == ticker])
        print(f"  {ticker:5s} {passing_t}/{total_t} ({passing_t/total_t*100:.1f}%)")

    # Save
    fname = RESULTS_DIR / f"full_sweep_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors[:20]:
        print(f"  {e['config']} / {e['strategy']} / {e['ticker']}: {e['error']}")
    if len(errors) > 20:
        print(f"  ... and {len(errors)-20} more")
