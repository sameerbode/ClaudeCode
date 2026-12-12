"""
Backtest: Inside Candle Breakout at 50 SMA + ATR Trailing Stop
Tests across multiple symbols and timeframes.
"""
from prepare import fetch_yahoo, BacktestEngine, print_metrics
from strategy import strategy_inside_candle
import pandas as pd

SYMBOLS = [
    "AAPL", "TSLA", "MSFT", "GOOG", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "RKLB", "RCAT", "ASTS", "PLTR", "SMCI", "MSTR",
    "MRNA", "CAT", "WMT", "GS",
    "GLD", "USO", "SPY", "QQQ", "IWM",
]

CONFIGS = {
    "daily": {"interval": "1d", "period": "2y"},
    "weekly": {"interval": "1wk", "period": "5y"},
}

PARAM_SETS = {
    "base": {},
    "long_only": {"allow_short": False},
    "wider_sma": {"sma_proximity_pct": 5.0},
    "no_sma_dir": {"require_sma_direction": False},
    "tight_atr": {"atr_factor": 2.0},
}


def run():
    results = []

    for tf_name, tf_cfg in CONFIGS.items():
        for param_name, param_override in PARAM_SETS.items():
            print(f"\n{'='*70}")
            print(f"  {tf_name.upper()} | {param_name}")
            print(f"{'='*70}")

            for sym in SYMBOLS:
                try:
                    df = fetch_yahoo(sym, period=tf_cfg["period"], interval=tf_cfg["interval"])
                    if df.empty or len(df) < 60:
                        print(f"  {sym}: skip (not enough data)")
                        continue

                    signals = strategy_inside_candle(df, params=param_override)
                    bt = BacktestEngine()
                    result = bt.run(signals)
                    m = result["metrics"]

                    # Validation criteria
                    wr = m.get("win_rate", 0)
                    pf = min(m.get("profit_factor", 0), 999)
                    dd = m.get("max_drawdown_pct", 0)
                    sharpe = m.get("sharpe_ratio", 0)
                    trades = m.get("total_trades", 0)
                    ret = m.get("total_return_pct", 0)

                    passed = (wr > 50 or pf > 1.5) and dd > -20 and sharpe > 1.0 and trades >= 5
                    tag = "PASS" if passed else "----"

                    print(f"  {sym:6s} | {tag} | Trades={trades:3d}  WR={wr:5.1f}%  PF={pf:5.2f}  "
                          f"Ret={ret:+7.1f}%  DD={dd:5.1f}%  Sharpe={sharpe:.2f}")

                    results.append({
                        "symbol": sym, "timeframe": tf_name, "params": param_name,
                        "trades": trades, "win_rate": round(wr, 1), "profit_factor": round(pf, 2),
                        "return_pct": round(ret, 1), "max_dd_pct": round(dd, 1),
                        "sharpe": round(sharpe, 2), "passed": passed,
                    })

                except Exception as e:
                    print(f"  {sym}: ERROR — {e}")

    # ─── Summary ───
    df_results = pd.DataFrame(results)
    print(f"\n\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    total = len(df_results)
    passing = df_results[df_results["passed"]]
    print(f"Total tests: {total}")
    print(f"Passing:     {len(passing)} ({len(passing)/total*100:.1f}%)")

    if len(passing) > 0:
        print(f"\nPassing results:")
        print(passing.to_string(index=False))

    # Best by timeframe
    for tf in CONFIGS:
        tf_data = df_results[df_results["timeframe"] == tf]
        if len(tf_data) > 0:
            print(f"\n--- {tf.upper()} averages ---")
            for param in PARAM_SETS:
                subset = tf_data[tf_data["params"] == param]
                if len(subset) > 0:
                    print(f"  {param:15s} | Avg WR={subset['win_rate'].mean():5.1f}%  "
                          f"Avg PF={subset['profit_factor'].mean():5.2f}  "
                          f"Avg Ret={subset['return_pct'].mean():+6.1f}%  "
                          f"Avg DD={subset['max_dd_pct'].mean():5.1f}%  "
                          f"Avg Sharpe={subset['sharpe'].mean():.2f}")

    df_results.to_csv("results_inside_candle.csv", index=False)
    print("\nSaved to results_inside_candle.csv")


if __name__ == "__main__":
    run()
