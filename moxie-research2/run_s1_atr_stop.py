"""
S1 ATR Trailing Stop Test — v1.1 + ATR vs v1.2 + ATR on 24 symbols.
ATR length=9, factor=2.9 (user-specified).
Also includes v1.1 and v1.2 without ATR for comparison.
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results, ALL_TICKERS, RESULTS_DIR
from strategy import STRATEGIES, apply_atr_trailing_stop

ATR_LENGTH = 9
ATR_FACTOR = 2.9

VERSIONS = {
    "v1.1": {
        "strategy_key": "regime_filter",
        "use_exit_tf": False,
        "params": {"allow_long": True, "allow_short": False},
        "atr_stop": False,
    },
    "v1.1+ATR": {
        "strategy_key": "regime_filter",
        "use_exit_tf": False,
        "params": {"allow_long": True, "allow_short": False},
        "atr_stop": True,
    },
    "v1.2": {
        "strategy_key": "regime_dual_exit",
        "use_exit_tf": True,
        "params": {"allow_long": True, "allow_short": False},
        "atr_stop": False,
    },
    "v1.2+ATR": {
        "strategy_key": "regime_dual_exit",
        "use_exit_tf": True,
        "params": {"allow_long": True, "allow_short": False},
        "atr_stop": True,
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
            print(f"  {version_name} | {ticker} | Daily ... ", end="", flush=True)

            df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo",
                                    use_exit_tf=cfg["use_exit_tf"])
            signals_df = strat["fn"](df, params=cfg["params"])

            if cfg["atr_stop"]:
                signals_df = apply_atr_trailing_stop(signals_df,
                                                      atr_length=ATR_LENGTH,
                                                      atr_factor=ATR_FACTOR)

            engine = BacktestEngine()
            result = engine.run(signals_df)

            m = result["metrics"]
            print(f"Ret={m['total_return_pct']:+.1f}% Sharpe={m['sharpe_ratio']:.2f} "
                  f"DD={m['max_drawdown_pct']:.1f}% WR={m['win_rate']:.1f}% "
                  f"Trades={m['total_trades']} Exp={m['exposure_pct']:.1f}%")

            results.append({
                "version": version_name,
                "ticker": ticker,
                "timeframe": "1d",
                **m,
            })
        except Exception as e:
            print(f"ERROR: {e}")
            errors.append({"version": version_name, "ticker": ticker, "error": str(e)})

# ─── Summary ───
df_r = pd.DataFrame(results)
if not df_r.empty:
    print(f"\n{'='*100}")
    print(f"  S1 ATR TRAILING STOP RESULTS — {len(results)} backtests")
    print(f"  ATR Length={ATR_LENGTH}, Factor={ATR_FACTOR}")
    print(f"{'='*100}")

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
            cols = ["version", "ticker", "total_return_pct", "win_rate", "profit_factor",
                    "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
            print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
        else:
            print("  None pass.")

    # Head-to-head: v1.1 vs v1.1+ATR
    print("\n--- v1.1 vs v1.1+ATR (DD improvement) ---")
    for ticker in ALL_TICKERS:
        base = df_r[(df_r["version"] == "v1.1") & (df_r["ticker"] == ticker)]
        atr = df_r[(df_r["version"] == "v1.1+ATR") & (df_r["ticker"] == ticker)]
        if not base.empty and not atr.empty:
            b, a = base.iloc[0], atr.iloc[0]
            dd_change = a["max_drawdown_pct"] - b["max_drawdown_pct"]
            ret_change = a["total_return_pct"] - b["total_return_pct"]
            print(f"  {ticker:5s}  DD: {b['max_drawdown_pct']:+.1f}% -> {a['max_drawdown_pct']:+.1f}% ({dd_change:+.1f}%)  "
                  f"Ret: {b['total_return_pct']:+.1f}% -> {a['total_return_pct']:+.1f}% ({ret_change:+.1f}%)  "
                  f"Sharpe: {b['sharpe_ratio']:.2f} -> {a['sharpe_ratio']:.2f}")

    # Save
    fname = RESULTS_DIR / f"s1_atr_stop_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Full results saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  {e['version']} / {e['ticker']}: {e['error']}")
