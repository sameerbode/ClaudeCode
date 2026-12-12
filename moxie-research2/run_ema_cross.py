"""
EMA 8/21 Cross — Run on all 24 symbols × Daily + 1H (cash + ext).
Compare against MOXIE strategies from full_sweep results.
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

CONFIGS = {
    "daily": {"chart_tf": "1d", "source": "yahoo", "label": "Daily"},
    "1h_cash": {"chart_tf": "1h", "source": "yahoo", "label": "1H Cash"},
}
if ALPACA_API_KEY:
    CONFIGS["1h_ext"] = {"chart_tf": "1h", "source": "alpaca", "label": "1H Extended"}

strat = STRATEGIES["ema_cross"]
# Test both long+short and long-only
VARIANTS = {
    "ema_cross_both": {"allow_long": True, "allow_short": True},
    "ema_cross_long": {"allow_long": True, "allow_short": False},
}

total = len(ALL_TICKERS) * len(CONFIGS) * len(VARIANTS)
print(f"Total backtests: {total}")

results = []
errors = []
count = 0

for cfg_name, cfg in CONFIGS.items():
    for var_name, var_params in VARIANTS.items():
        print(f"\n{'='*80}")
        print(f"  {var_name} | {cfg['label']} | {len(ALL_TICKERS)} symbols")
        print(f"{'='*80}")

        for ticker in ALL_TICKERS:
            count += 1
            try:
                print(f"  [{count}/{total}] {var_name} | {ticker} | {cfg_name} ... ",
                      end="", flush=True)

                kwargs = {"chart_tf": cfg["chart_tf"], "source": cfg["source"],
                          "use_exit_tf": False}
                if cfg["source"] == "alpaca":
                    kwargs["start"] = "2024-03-21"
                    kwargs["end"] = "2026-03-21"

                df = prepare_moxie_data(ticker, **kwargs)
                signals_df = strat["fn"](df, params=var_params)
                engine = BacktestEngine()
                result = engine.run(signals_df)

                m = result["metrics"]
                print(f"Ret={m['total_return_pct']:+.1f}% Sharpe={m['sharpe_ratio']:.2f} "
                      f"DD={m['max_drawdown_pct']:.1f}% WR={m['win_rate']:.1f}% "
                      f"Trades={m['total_trades']}")

                results.append({
                    "config": cfg_name,
                    "variant": var_name,
                    "ticker": ticker,
                    **m,
                })
            except Exception as e:
                print(f"ERROR: {e}")
                errors.append({"config": cfg_name, "variant": var_name,
                               "ticker": ticker, "error": str(e)})

# ─── Summary ───
df_r = pd.DataFrame(results)

# Load MOXIE full sweep for comparison
moxie_files = sorted(RESULTS_DIR.glob("full_sweep_*.csv"), reverse=True)
df_moxie = pd.read_csv(moxie_files[0]) if moxie_files else pd.DataFrame()

if not df_r.empty:
    print(f"\n{'='*120}")
    print(f"  EMA 8/21 CROSS RESULTS — {len(results)} backtests")
    print(f"{'='*120}")

    cols = ["variant", "config", "ticker", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]

    # Average per variant × config
    print("\n--- Average Metrics ---")
    avg = df_r.groupby(["variant", "config"])[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio",
         "max_drawdown_pct", "exposure_pct", "total_trades"]
    ].mean().round(2)
    print(avg.to_string())

    # Passing validation
    for var in VARIANTS:
        for cfg_name in CONFIGS:
            vdf = df_r[(df_r["variant"] == var) & (df_r["config"] == cfg_name)]
            valid = vdf[
                ((vdf["win_rate"] > 50) | (vdf["profit_factor"] > 1.5)) &
                (vdf["max_drawdown_pct"] > -20) &
                (vdf["sharpe_ratio"] > 1.0)
            ]
            print(f"\n--- PASSING: {var} / {cfg_name} ({len(valid)}/{len(vdf)}) ---")
            if not valid.empty:
                print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
            else:
                print("  None pass.")

    # ─── Compare with MOXIE ───
    if not df_moxie.empty:
        print(f"\n{'='*120}")
        print(f"  EMA 8/21 vs MOXIE COMPARISON")
        print(f"{'='*120}")

        # EMA averages by config
        ema_avg = df_r.groupby("config")[
            ["total_return_pct", "win_rate", "sharpe_ratio", "max_drawdown_pct"]
        ].mean().round(2)

        # MOXIE averages by config (across all strategies)
        moxie_avg = df_moxie.groupby("config")[
            ["total_return_pct", "win_rate", "sharpe_ratio", "max_drawdown_pct"]
        ].mean().round(2)

        print("\n--- EMA 8/21 (both variants averaged) ---")
        print(ema_avg.to_string())
        print("\n--- MOXIE (all strategies averaged) ---")
        print(moxie_avg.to_string())

        # MOXIE best strategy per config
        print("\n--- MOXIE Best Strategy per Config (by avg Sharpe) ---")
        for cfg_name in CONFIGS:
            mcdf = df_moxie[df_moxie["config"] == cfg_name]
            if not mcdf.empty:
                best = mcdf.groupby("strategy_name")["sharpe_ratio"].mean().sort_values(ascending=False)
                print(f"\n  {cfg_name}: best = {best.index[0]} (Sharpe {best.iloc[0]:.3f})")

        # EMA best variant per config
        print("\n--- EMA Best Variant per Config ---")
        for cfg_name in CONFIGS:
            ecdf = df_r[df_r["config"] == cfg_name]
            if not ecdf.empty:
                best = ecdf.groupby("variant")["sharpe_ratio"].mean().sort_values(ascending=False)
                print(f"  {cfg_name}: best = {best.index[0]} (Sharpe {best.iloc[0]:.3f})")

        # Pass count comparison
        moxie_valid = df_moxie[
            ((df_moxie["win_rate"] > 50) | (df_moxie["profit_factor"] > 1.5)) &
            (df_moxie["max_drawdown_pct"] > -20) &
            (df_moxie["sharpe_ratio"] > 1.0)
        ]
        ema_valid = df_r[
            ((df_r["win_rate"] > 50) | (df_r["profit_factor"] > 1.5)) &
            (df_r["max_drawdown_pct"] > -20) &
            (df_r["sharpe_ratio"] > 1.0)
        ]
        print(f"\n--- Pass Count ---")
        print(f"  MOXIE (8 strats × 24 symbols × 3 configs): {len(moxie_valid)}/{len(df_moxie)} ({len(moxie_valid)/len(df_moxie)*100:.1f}%)")
        print(f"  EMA 8/21 (2 variants × 24 symbols × {len(CONFIGS)} configs): {len(ema_valid)}/{len(df_r)} ({len(ema_valid)/len(df_r)*100:.1f}%)")

    # All results sorted by Sharpe
    print("\n--- All EMA Results (sorted by Sharpe, top 30) ---")
    print(df_r[cols].sort_values("sharpe_ratio", ascending=False).head(30).to_string(index=False))

    # Save
    fname = RESULTS_DIR / f"ema_cross_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors[:10]:
        print(f"  {e['variant']} / {e['config']} / {e['ticker']}: {e['error']}")
