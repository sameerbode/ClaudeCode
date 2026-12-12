"""
All strategies with and without ATR trailing stop (9, 2.9).
Daily TF, 24 symbols. Before/after comparison.
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

import datetime as dt
import pandas as pd
import numpy as np
from prepare import (prepare_moxie_data, BacktestEngine, ALL_TICKERS, RESULTS_DIR)
from strategy import STRATEGIES, apply_atr_trailing_stop

SKIP = {"power_dots", "regime_dual_exit"}
STRAT_KEYS = [k for k in STRATEGIES if k not in SKIP]

# Long-only params for regime_filter and moxie_sizing (they default to long+short)
LONG_ONLY = {"allow_long": True, "allow_short": False}
STRAT_PARAMS = {
    "regime_filter": LONG_ONLY,
    "moxie_sizing": {},
    "ema_cross": LONG_ONLY,
}

ATR_LENGTH = 9
ATR_FACTOR = 2.9

total = len(STRAT_KEYS) * len(ALL_TICKERS) * 2  # with and without ATR
print(f"Strategies: {len(STRAT_KEYS)}, Symbols: {len(ALL_TICKERS)}, Total: {total}")

results = []
errors = []
count = 0

for strat_key in STRAT_KEYS:
    strat = STRATEGIES[strat_key]
    params = STRAT_PARAMS.get(strat_key, {})

    for use_atr in [False, True]:
        label = f"{strat['name']}" + (" +ATR" if use_atr else "")
        print(f"\n{'='*80}")
        print(f"  {label}")
        print(f"{'='*80}")

        for ticker in ALL_TICKERS:
            count += 1
            try:
                print(f"  [{count}/{total}] {ticker} ... ", end="", flush=True)

                df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo",
                                        use_exit_tf=False)
                signals_df = strat["fn"](df, params=params if params else None)

                if use_atr:
                    signals_df = apply_atr_trailing_stop(signals_df,
                                                          atr_length=ATR_LENGTH,
                                                          atr_factor=ATR_FACTOR)

                engine = BacktestEngine()
                result = engine.run(signals_df)
                m = result["metrics"]

                print(f"Ret={m['total_return_pct']:+.1f}% Sharpe={m['sharpe_ratio']:.2f} "
                      f"DD={m['max_drawdown_pct']:.1f}% WR={m['win_rate']:.1f}%")

                results.append({
                    "strategy": strat_key,
                    "strategy_name": strat["name"],
                    "atr": use_atr,
                    "label": label,
                    "ticker": ticker,
                    **m,
                })
            except Exception as e:
                print(f"ERROR: {e}")
                errors.append({"strategy": strat_key, "atr": use_atr,
                               "ticker": ticker, "error": str(e)})

# ─── Summary ───
df_r = pd.DataFrame(results)
if not df_r.empty:
    print(f"\n{'='*120}")
    print(f"  ALL STRATEGIES — BEFORE/AFTER ATR TRAILING STOP ({ATR_LENGTH}, {ATR_FACTOR})")
    print(f"  Daily TF, 24 symbols, {len(results)} backtests")
    print(f"{'='*120}")

    # Before/After table
    print(f"\n{'Strategy':<30s} | {'--- WITHOUT ATR ---':^50s} | {'--- WITH ATR ---':^50s} | {'DD Change':>10s}")
    print(f"{'':30s} | {'Ret%':>8s} {'WR%':>7s} {'Sharpe':>8s} {'DD%':>8s} {'Exp%':>7s} {'Pass':>6s} | {'Ret%':>8s} {'WR%':>7s} {'Sharpe':>8s} {'DD%':>8s} {'Exp%':>7s} {'Pass':>6s} | {'':>10s}")
    print("-" * 145)

    for sk in STRAT_KEYS:
        sname = STRATEGIES[sk]["name"]
        base = df_r[(df_r["strategy"] == sk) & (df_r["atr"] == False)]
        atr = df_r[(df_r["strategy"] == sk) & (df_r["atr"] == True)]

        def calc_pass(sdf):
            return len(sdf[
                ((sdf['win_rate'] > 50) | (sdf['profit_factor'] > 1.5)) &
                (sdf['max_drawdown_pct'] > -20) &
                (sdf['sharpe_ratio'] > 1.0)
            ])

        bp = calc_pass(base)
        ap = calc_pass(atr)
        dd_change = atr['max_drawdown_pct'].mean() - base['max_drawdown_pct'].mean()

        print(f"{sname:<30s} | {base['total_return_pct'].mean():>+8.1f} {base['win_rate'].mean():>7.1f} {base['sharpe_ratio'].mean():>8.3f} {base['max_drawdown_pct'].mean():>8.1f} {base['exposure_pct'].mean():>7.1f} {bp:>3d}/24 | "
              f"{atr['total_return_pct'].mean():>+8.1f} {atr['win_rate'].mean():>7.1f} {atr['sharpe_ratio'].mean():>8.3f} {atr['max_drawdown_pct'].mean():>8.1f} {atr['exposure_pct'].mean():>7.1f} {ap:>3d}/24 | {dd_change:>+10.1f}")

    # Per-strategy passing details
    print("\n\n--- PASSING DETAILS (WITH ATR) ---")
    atr_df = df_r[df_r["atr"] == True]
    valid = atr_df[
        ((atr_df['win_rate'] > 50) | (atr_df['profit_factor'] > 1.5)) &
        (atr_df['max_drawdown_pct'] > -20) &
        (atr_df['sharpe_ratio'] > 1.0)
    ]
    if not valid.empty:
        cols = ["label", "ticker", "total_return_pct", "win_rate", "profit_factor",
                "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
        print(valid[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))
    else:
        print("  None pass.")

    print("\n\n--- PASSING DETAILS (WITHOUT ATR) ---")
    base_df = df_r[df_r["atr"] == False]
    valid_b = base_df[
        ((base_df['win_rate'] > 50) | (base_df['profit_factor'] > 1.5)) &
        (base_df['max_drawdown_pct'] > -20) &
        (base_df['sharpe_ratio'] > 1.0)
    ]
    if not valid_b.empty:
        cols = ["label", "ticker", "total_return_pct", "win_rate", "profit_factor",
                "sharpe_ratio", "max_drawdown_pct", "total_trades", "exposure_pct"]
        print(valid_b[cols].sort_values("sharpe_ratio", ascending=False).to_string(index=False))

    # Per-ticker DD change for top movers
    print("\n\n--- BIGGEST DD IMPROVEMENTS (EMA 8/21 Long-Only + ATR) ---")
    ema_base = df_r[(df_r["strategy"] == "ema_cross") & (df_r["atr"] == False)]
    ema_atr = df_r[(df_r["strategy"] == "ema_cross") & (df_r["atr"] == True)]
    for ticker in ALL_TICKERS:
        b = ema_base[ema_base["ticker"] == ticker]
        a = ema_atr[ema_atr["ticker"] == ticker]
        if not b.empty and not a.empty:
            bv, av = b.iloc[0], a.iloc[0]
            dd_ch = av["max_drawdown_pct"] - bv["max_drawdown_pct"]
            print(f"  {ticker:5s}  DD: {bv['max_drawdown_pct']:>+7.1f}% -> {av['max_drawdown_pct']:>+7.1f}% ({dd_ch:>+6.1f}%)  "
                  f"Ret: {bv['total_return_pct']:>+8.1f}% -> {av['total_return_pct']:>+8.1f}%  "
                  f"Sharpe: {bv['sharpe_ratio']:.2f} -> {av['sharpe_ratio']:.2f}")

    # Save
    fname = RESULTS_DIR / f"all_atr_{dt.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df_r.to_csv(fname, index=False)
    print(f"\n  Saved to {fname}")

if errors:
    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors[:10]:
        print(f"  {e['strategy']} / {e['ticker']}: {e['error']}")
