"""
S1 on 1H Chart — Daily MOXIE entry, 1H MOXIE exit.
Tests v1.1 (single-TF) and v1.2 (dual-TF) on all 24 symbols.
Phase 1: Cash-only (Yahoo data = cash sessions only for 1H)
Phase 2: Extended hours (Alpaca data) — if available
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import (prepare_moxie_data, BacktestEngine, print_metrics,
                     save_results, ALL_TICKERS, RESULTS_DIR)
from strategy import STRATEGIES

VERSIONS = {
    "v1.1_1h_cash": {
        "strategy_key": "regime_filter",
        "use_exit_tf": False,
        "params": {"allow_long": True, "allow_short": False},
        "source": "yahoo",
        "label": "v1.1 (Daily entry, Daily exit) 1H cash",
    },
    "v1.2_1h_cash": {
        "strategy_key": "regime_dual_exit",
        "use_exit_tf": True,
        "params": {"allow_long": True, "allow_short": False},
        "source": "yahoo",
        "label": "v1.2 (Daily entry, 1H exit) 1H cash",
    },
}

# Try to add Alpaca extended hours versions
try:
    # Quick test if Alpaca works
    from prepare import fetch_alpaca, ALPACA_API_KEY
    if ALPACA_API_KEY:
        VERSIONS["v1.1_1h_ext"] = {
            "strategy_key": "regime_filter",
            "use_exit_tf": False,
            "params": {"allow_long": True, "allow_short": False},
            "source": "alpaca",
            "label": "v1.1 (Daily entry, Daily exit) 1H extended",
        }
        VERSIONS["v1.2_1h_ext"] = {
            "strategy_key": "regime_dual_exit",
            "use_exit_tf": True,
            "params": {"allow_long": True, "allow_short": False},
            "source": "alpaca",
            "label": "v1.2 (Daily entry, 1H exit) 1H extended",
        }
        print("  Alpaca API key found — will test extended hours too")
    else:
        print("  No Alpaca API key — skipping extended hours")
except Exception as e:
    print(f"  Alpaca not available: {e}")

results = []
errors = []

for version_name, cfg in VERSIONS.items():
    strat = STRATEGIES[cfg["strategy_key"]]
    print(f"\n{'='*80}")
    print(f"  RUNNING: {cfg['label']} on {len(ALL_TICKERS)} symbols")
    print(f"{'='*80}")

    for ticker in ALL_TICKERS:
        try:
            print(f"  {version_name} | {ticker} | 1H ... ", end="", flush=True)

            # For alpaca, need start/end dates
            if cfg["source"] == "alpaca":
                start = "2024-03-21"
                end = "2026-03-21"
                df = prepare_moxie_data(ticker, chart_tf="1h", source="alpaca",
                                        use_exit_tf=cfg["use_exit_tf"],
                                        start=start, end=end)
            else:
                df = prepare_moxie_data(ticker, chart_tf="1h", source="yahoo",
                                        use_exit_tf=cfg["use_exit_tf"])

            signals_df = strat["fn"](df, params=cfg["params"])
            engine = BacktestEngine()
            result = engine.run(signals_df)

            m = result["metrics"]
            print(f"Ret={m['total_return_pct']:+.1f}% Sharpe={m['sharpe_ratio']:.2f} "
                  f"DD={m['max_drawdown_pct']:.1f}% WR={m['win_rate']:.1f}% "
                  f"Trades={m['total_trades']} Exp={m['exposure_pct']:.1f}%")

            results.append({
                "version": version_name,
                "label": cfg["label"],
                "ticker": ticker,
                "timeframe": "1h",
                "source": cfg["source"],
                **m,
            })
        except Exception as e:
            print(f"ERROR: {e}")
            errors.append({"version": version_name, "ticker": ticker, "error": str(e)})

# ─── Summary ───
df_r = pd.DataFrame(results)
if not df_r.empty:
    print(f"\n{'='*100}")
    print(f"  S1 ON 1H CHART — {len(results)} backtests")
    print(f"{'='*100}")

    cols = ["version", "ticker", "total_return_pct", "win_rate", "profit_factor",
            "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]

    # Average per version
    print("\n--- Average Metrics per Version ---")
    avg = df_r.groupby("version")[
        ["total_return_pct", "win_rate", "profit_factor", "sharpe_ratio",
         "max_drawdown_pct", "exposure_pct", "total_trades"]
    ].mean().round(2)
    print(avg.to_string())

    # Passing validation per version
    for v in VERSIONS:
        vdf = df_r[df_r["version"] == v]
        valid = vdf[
            ((vdf["win_rate"] > 50) | (vdf["profit_factor"] > 1.5)) &
            (vdf["max_drawdown_pct"] > -20) &
            (vdf["sharpe_ratio"] > 1.0)
        ]
        print(f"\n--- PASSING: {v} ({len(valid)}/{len(vdf)}) ---")
        if not valid.empty:
            print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
        else:
            print("  None pass.")

    # Head-to-head: v1.1 vs v1.2 on 1H cash
    print("\n--- v1.1 vs v1.2 on 1H Cash (by ticker) ---")
    for ticker in ALL_TICKERS:
        v11 = df_r[(df_r["version"] == "v1.1_1h_cash") & (df_r["ticker"] == ticker)]
        v12 = df_r[(df_r["version"] == "v1.2_1h_cash") & (df_r["ticker"] == ticker)]
        if not v11.empty and not v12.empty:
            a, b = v11.iloc[0], v12.iloc[0]
            print(f"  {ticker:5s}  v1.1: Ret={a['total_return_pct']:+.1f}% Sharpe={a['sharpe_ratio']:.2f} DD={a['max_drawdown_pct']:.1f}%  |  "
                  f"v1.2: Ret={b['total_return_pct']:+.1f}% Sharpe={b['sharpe_ratio']:.2f} DD={b['max_drawdown_pct']:.1f}%")

    # If we have extended hours, compare cash vs extended
    if "v1.2_1h_ext" in VERSIONS:
        print("\n--- Cash vs Extended Hours (v1.2) ---")
        for ticker in ALL_TICKERS:
            cash = df_r[(df_r["version"] == "v1.2_1h_cash") & (df_r["ticker"] == ticker)]
            ext = df_r[(df_r["version"] == "v1.2_1h_ext") & (df_r["ticker"] == ticker)]
            if not cash.empty and not ext.empty:
                c, e = cash.iloc[0], ext.iloc[0]
                print(f"  {ticker:5s}  Cash: Ret={c['total_return_pct']:+.1f}% Sharpe={c['sharpe_ratio']:.2f} DD={c['max_drawdown_pct']:.1f}%  |  "
                      f"Ext: Ret={e['total_return_pct']:+.1f}% Sharpe={e['sharpe_ratio']:.2f} DD={e['max_drawdown_pct']:.1f}%")

    # All results sorted by Sharpe
    print("\n--- All Results (sorted by Sharpe) ---")
    print(df_r[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))

    # Save
    fname = RESULTS_DIR / f"s1_1h_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['version']} / {e['ticker']}: {e['error']}")
