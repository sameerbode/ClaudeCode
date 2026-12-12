"""
run_s11_moxie_fade.py — Backtest S11: MOXIE Fade strategy across all assets.

Strategy: Short when price > 50 SMA but MOXIE < 0, triggered by 8 EMA crossing below 21 EMA.
Exit when 8 EMA crosses back above 21 EMA.
"""

import sys
import csv
import datetime as dt

from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results

# Test universe — all 14 core assets + commodities
TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO",
]


def run_moxie_fade(ticker: str, params: dict = None) -> dict:
    """Run S11 MOXIE Fade backtest on a single ticker."""
    from strategy import strategy_moxie_fade

    df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")
    signals_df = strategy_moxie_fade(df, params)

    engine = BacktestEngine()
    result = engine.run(signals_df)

    label = f"{ticker} | 1d | S11: MOXIE Fade"
    print_metrics(result["metrics"], label)
    save_results(result, ticker, "moxie_fade", "1d")

    return result


def main():
    params = {
        "fast_ema": 8,
        "slow_ema": 21,
        "stop_loss_pct": 5.0,
        "take_profit_pct": 15.0,
    }

    tickers = TICKERS
    if len(sys.argv) > 1:
        tickers = sys.argv[1:]

    all_results = []

    for ticker in tickers:
        try:
            result = run_moxie_fade(ticker, params)
            m = result["metrics"]
            all_results.append({"ticker": ticker, **m})
        except Exception as e:
            print(f"  ERROR {ticker}: {e}")
            continue

    # Summary table
    if all_results:
        print("\n" + "=" * 90)
        print("  S11: MOXIE FADE — SUMMARY (1d, Weekly MOXIE, 2Y)")
        print("=" * 90)
        header = f"{'Ticker':<8} {'Return%':>9} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>7} {'MaxDD%':>8} {'AvgWin%':>8} {'AvgLoss%':>9} {'Exp%':>6}"
        print(header)
        print("-" * 90)

        for r in sorted(all_results, key=lambda x: x["sharpe_ratio"], reverse=True):
            print(
                f"{r['ticker']:<8} {r['total_return_pct']:>+9.2f} {r['total_trades']:>7d} "
                f"{r['win_rate']:>7.1f} {r['profit_factor']:>7.2f} {r['sharpe_ratio']:>7.2f} "
                f"{r['max_drawdown_pct']:>8.2f} {r['avg_win_pct']:>8.2f} {r['avg_loss_pct']:>9.2f} "
                f"{r['exposure_pct']:>6.1f}"
            )

        # Averages
        n = len(all_results)
        avg_ret = sum(r["total_return_pct"] for r in all_results) / n
        avg_wr = sum(r["win_rate"] for r in all_results) / n
        avg_sharpe = sum(r["sharpe_ratio"] for r in all_results) / n
        avg_dd = sum(r["max_drawdown_pct"] for r in all_results) / n
        avg_trades = sum(r["total_trades"] for r in all_results) / n
        print("-" * 90)
        print(f"{'AVG':<8} {avg_ret:>+9.2f} {avg_trades:>7.1f} {avg_wr:>7.1f} {'':>7} {avg_sharpe:>7.2f} {avg_dd:>8.2f}")

        # Save CSV summary
        csv_path = "results/s11_moxie_fade_summary.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_results[0].keys())
            writer.writeheader()
            writer.writerows(sorted(all_results, key=lambda x: x["sharpe_ratio"], reverse=True))
        print(f"\nSummary saved to {csv_path}")


if __name__ == "__main__":
    main()
