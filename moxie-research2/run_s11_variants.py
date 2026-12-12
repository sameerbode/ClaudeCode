"""
run_s11_variants.py — Backtest S11 variants:
  v2: MOXIE Fade + Slope filter (only short when MOXIE falling)
  v3: MOXIE Fade + Tight stop (3% SL)
  v4: MOXIE Trend Ride (flipped to long — price>SMA50, MOXIE>0, EMA8>EMA21)
"""

import sys
import csv

from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results

TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO",
]

VARIANTS = {
    "moxie_fade_v2_slope": {
        "label": "S11v2: Fade+Slope",
        "params": {},
    },
    "moxie_fade_v3_tight": {
        "label": "S11v3: Fade+TightSL",
        "params": {},
    },
    "moxie_trend_ride": {
        "label": "S11v4: Trend Ride",
        "params": {},
    },
}


def run_variant(strategy_key: str, ticker: str, params: dict = None) -> dict:
    from strategy import STRATEGIES
    strat = STRATEGIES[strategy_key]

    df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")
    signals_df = strat["fn"](df, params)

    engine = BacktestEngine()
    result = engine.run(signals_df)

    label = f"{ticker} | 1d | {strat['name']}"
    print_metrics(result["metrics"], label)
    save_results(result, ticker, strategy_key, "1d")

    return result


def print_summary(variant_key: str, variant_label: str, results: list):
    print(f"\n{'=' * 95}")
    print(f"  {variant_label} — SUMMARY (1d, Weekly MOXIE, 2Y)")
    print(f"{'=' * 95}")
    header = f"{'Ticker':<8} {'Return%':>9} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>7} {'MaxDD%':>8} {'AvgWin%':>8} {'AvgLoss%':>9} {'Exp%':>6}"
    print(header)
    print("-" * 95)

    for r in sorted(results, key=lambda x: x["sharpe_ratio"], reverse=True):
        print(
            f"{r['ticker']:<8} {r['total_return_pct']:>+9.2f} {r['total_trades']:>7d} "
            f"{r['win_rate']:>7.1f} {r['profit_factor']:>7.2f} {r['sharpe_ratio']:>7.2f} "
            f"{r['max_drawdown_pct']:>8.2f} {r['avg_win_pct']:>8.2f} {r['avg_loss_pct']:>9.2f} "
            f"{r['exposure_pct']:>6.1f}"
        )

    n = len(results)
    avg_ret = sum(r["total_return_pct"] for r in results) / n
    avg_wr = sum(r["win_rate"] for r in results) / n
    avg_sharpe = sum(r["sharpe_ratio"] for r in results) / n
    avg_dd = sum(r["max_drawdown_pct"] for r in results) / n
    avg_trades = sum(r["total_trades"] for r in results) / n
    print("-" * 95)
    print(f"{'AVG':<8} {avg_ret:>+9.2f} {avg_trades:>7.1f} {avg_wr:>7.1f} {'':>7} {avg_sharpe:>7.2f} {avg_dd:>8.2f}")

    # Passing validation
    passing = [r for r in results if r["sharpe_ratio"] > 1.0 and r["max_drawdown_pct"] > -20
               and (r["win_rate"] > 50 or r["profit_factor"] > 1.5)]
    if passing:
        print(f"\n  PASSING VALIDATION ({len(passing)}):")
        for r in passing:
            print(f"    {r['ticker']}: Return {r['total_return_pct']:+.2f}%, Sharpe {r['sharpe_ratio']:.2f}, WR {r['win_rate']:.1f}%, DD {r['max_drawdown_pct']:.2f}%")

    # Save CSV
    csv_path = f"results/{variant_key}_summary.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(sorted(results, key=lambda x: x["sharpe_ratio"], reverse=True))
    print(f"  Summary saved to {csv_path}")

    return avg_ret, avg_sharpe, avg_dd


def main():
    tickers = TICKERS
    if len(sys.argv) > 1:
        tickers = sys.argv[1:]

    comparison = []

    for variant_key, variant_info in VARIANTS.items():
        print(f"\n\n{'#' * 95}")
        print(f"  RUNNING: {variant_info['label']}")
        print(f"{'#' * 95}")

        results = []
        for ticker in tickers:
            try:
                result = run_variant(variant_key, ticker, variant_info["params"])
                m = result["metrics"]
                results.append({"ticker": ticker, **m})
            except Exception as e:
                print(f"  ERROR {ticker}: {e}")
                continue

        if results:
            avg_ret, avg_sharpe, avg_dd = print_summary(variant_key, variant_info["label"], results)
            comparison.append({
                "variant": variant_info["label"],
                "avg_return": avg_ret,
                "avg_sharpe": avg_sharpe,
                "avg_dd": avg_dd,
                "passing": len([r for r in results if r["sharpe_ratio"] > 1.0 and r["max_drawdown_pct"] > -20
                               and (r["win_rate"] > 50 or r["profit_factor"] > 1.5)]),
            })

    # Final comparison
    print(f"\n\n{'=' * 80}")
    print("  VARIANT COMPARISON")
    print(f"{'=' * 80}")
    # Include S11 v1 baseline
    print(f"{'Variant':<30} {'AvgReturn%':>11} {'AvgSharpe':>10} {'AvgDD%':>9} {'Passing':>8}")
    print("-" * 80)
    print(f"{'S11v1: Fade (baseline)':<30} {'+0.52':>11} {'-0.15':>10} {'-6.87':>9} {'0':>8}")
    for c in comparison:
        print(f"{c['variant']:<30} {c['avg_return']:>+11.2f} {c['avg_sharpe']:>10.2f} {c['avg_dd']:>9.2f} {c['passing']:>8d}")


if __name__ == "__main__":
    main()
