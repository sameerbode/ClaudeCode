"""
run_s12_reversal.py — Backtest S12: MOXIE Reversal Catch.

Strategy: Long when price < 50 SMA but MOXIE > 0, on 8 EMA > 21 EMA.
Tracks 200 SMA relationship per trade for future filter analysis.
"""

import sys
import csv
import json
import numpy as np

from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results

TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO",
]


def run_reversal(ticker: str, params: dict = None) -> dict:
    from strategy import strategy_moxie_reversal

    df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")
    signals_df = strategy_moxie_reversal(df, params)

    engine = BacktestEngine()
    result = engine.run(signals_df)

    label = f"{ticker} | 1d | S12: MOXIE Reversal Catch"
    print_metrics(result["metrics"], label)
    save_results(result, ticker, "moxie_reversal", "1d")

    # Analyze 200 SMA relationship per trade
    trades_df = result["trades"]
    sma200_stats = {"above_200": 0, "below_200": 0,
                    "above_200_wins": 0, "below_200_wins": 0,
                    "above_200_ret": [], "below_200_ret": []}

    if not trades_df.empty and "sma200" in signals_df.columns:
        sma200 = signals_df["sma200"].values
        close_col = "Close" if "Close" in signals_df.columns else "close"
        close = signals_df[close_col].values

        for _, trade in trades_df.iterrows():
            entry_idx = trade["entry_idx"]
            if np.isnan(sma200[entry_idx]):
                continue
            above_200 = close[entry_idx] > sma200[entry_idx]
            pnl_pct = trade["pnl_pct"] * 100
            is_win = trade["pnl"] > 0

            if above_200:
                sma200_stats["above_200"] += 1
                sma200_stats["above_200_wins"] += 1 if is_win else 0
                sma200_stats["above_200_ret"].append(pnl_pct)
            else:
                sma200_stats["below_200"] += 1
                sma200_stats["below_200_wins"] += 1 if is_win else 0
                sma200_stats["below_200_ret"].append(pnl_pct)

    result["sma200_stats"] = sma200_stats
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
    all_sma200 = {"above_200": 0, "below_200": 0,
                  "above_200_wins": 0, "below_200_wins": 0,
                  "above_200_ret": [], "below_200_ret": []}

    for ticker in tickers:
        try:
            result = run_reversal(ticker, params)
            m = result["metrics"]
            s = result["sma200_stats"]
            all_results.append({
                "ticker": ticker, **m,
                "trades_above_200": s["above_200"],
                "trades_below_200": s["below_200"],
            })
            # Aggregate 200 SMA stats
            for key in ["above_200", "below_200", "above_200_wins", "below_200_wins"]:
                all_sma200[key] += s[key]
            all_sma200["above_200_ret"].extend(s["above_200_ret"])
            all_sma200["below_200_ret"].extend(s["below_200_ret"])
        except Exception as e:
            print(f"  ERROR {ticker}: {e}")
            continue

    if all_results:
        # Main summary table
        print(f"\n{'=' * 105}")
        print("  S12: MOXIE REVERSAL CATCH — SUMMARY (1d, Weekly MOXIE, 2Y)")
        print(f"{'=' * 105}")
        header = f"{'Ticker':<8} {'Return%':>9} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>7} {'MaxDD%':>8} {'AvgWin%':>8} {'AvgLoss%':>9} {'Exp%':>6} {'Ab200':>6} {'Bl200':>6}"
        print(header)
        print("-" * 105)

        for r in sorted(all_results, key=lambda x: x["sharpe_ratio"], reverse=True):
            print(
                f"{r['ticker']:<8} {r['total_return_pct']:>+9.2f} {r['total_trades']:>7d} "
                f"{r['win_rate']:>7.1f} {r['profit_factor']:>7.2f} {r['sharpe_ratio']:>7.2f} "
                f"{r['max_drawdown_pct']:>8.2f} {r['avg_win_pct']:>8.2f} {r['avg_loss_pct']:>9.2f} "
                f"{r['exposure_pct']:>6.1f} {r['trades_above_200']:>6d} {r['trades_below_200']:>6d}"
            )

        n = len(all_results)
        avg_ret = sum(r["total_return_pct"] for r in all_results) / n
        avg_wr = sum(r["win_rate"] for r in all_results) / n
        avg_sharpe = sum(r["sharpe_ratio"] for r in all_results) / n
        avg_dd = sum(r["max_drawdown_pct"] for r in all_results) / n
        print("-" * 105)
        print(f"{'AVG':<8} {avg_ret:>+9.2f} {'':>7} {avg_wr:>7.1f} {'':>7} {avg_sharpe:>7.2f} {avg_dd:>8.2f}")

        # 200 SMA breakdown
        print(f"\n{'=' * 70}")
        print("  200 SMA ANALYSIS (all trades across all tickers)")
        print(f"{'=' * 70}")

        a200 = all_sma200["above_200"]
        b200 = all_sma200["below_200"]
        a200_wr = (all_sma200["above_200_wins"] / a200 * 100) if a200 > 0 else 0
        b200_wr = (all_sma200["below_200_wins"] / b200 * 100) if b200 > 0 else 0
        a200_avg = np.mean(all_sma200["above_200_ret"]) if all_sma200["above_200_ret"] else 0
        b200_avg = np.mean(all_sma200["below_200_ret"]) if all_sma200["below_200_ret"] else 0

        print(f"  {'Position':<25} {'Trades':>8} {'Win Rate':>10} {'Avg Return%':>13}")
        print(f"  {'-'*56}")
        print(f"  {'Price ABOVE 200 SMA':<25} {a200:>8d} {a200_wr:>9.1f}% {a200_avg:>+12.2f}%")
        print(f"  {'Price BELOW 200 SMA':<25} {b200:>8d} {b200_wr:>9.1f}% {b200_avg:>+12.2f}%")
        print(f"  {'TOTAL':<25} {a200 + b200:>8d}")
        print()

        if a200_avg > b200_avg:
            print(f"  >> Trades ABOVE 200 SMA outperform by {a200_avg - b200_avg:+.2f}% per trade")
        else:
            print(f"  >> Trades BELOW 200 SMA outperform by {b200_avg - a200_avg:+.2f}% per trade")

        # Save CSV
        csv_path = "results/s12_moxie_reversal_summary.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_results[0].keys())
            writer.writeheader()
            writer.writerows(sorted(all_results, key=lambda x: x["sharpe_ratio"], reverse=True))
        print(f"\n  Summary saved to {csv_path}")

        # Save 200 SMA analysis
        sma200_path = "results/s12_sma200_analysis.json"
        with open(sma200_path, "w") as f:
            json.dump({
                "above_200_trades": a200,
                "above_200_win_rate": round(a200_wr, 2),
                "above_200_avg_return_pct": round(a200_avg, 2),
                "below_200_trades": b200,
                "below_200_win_rate": round(b200_wr, 2),
                "below_200_avg_return_pct": round(b200_avg, 2),
            }, f, indent=2)
        print(f"  200 SMA analysis saved to {sma200_path}")


if __name__ == "__main__":
    main()
