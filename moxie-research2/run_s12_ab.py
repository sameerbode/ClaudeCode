"""
run_s12_ab.py — Run S12a (SL/TP) vs S12b (EMA exit only) side by side, with full trade list.
"""

import numpy as np
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results

TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO",
]


def run_both(ticker):
    from strategy import strategy_moxie_reversal, strategy_moxie_reversal_ema_only

    df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")

    results = {}
    for label, fn, key in [
        ("S12a: SL/TP", strategy_moxie_reversal, "moxie_reversal"),
        ("S12b: EMA only", strategy_moxie_reversal_ema_only, "moxie_reversal_ema_only"),
    ]:
        signals_df = fn(df)
        engine = BacktestEngine()
        result = engine.run(signals_df)
        save_results(result, ticker, key, "1d")
        results[label] = {
            "metrics": result["metrics"],
            "trades": result["trades"],
            "signals_df": signals_df,
        }
    return results


def print_trade_table(trades_df, signals_df, ticker, label):
    if trades_df.empty:
        print(f"  No trades")
        return

    close_col = "Close" if "Close" in signals_df.columns else "close"
    close = signals_df[close_col].values
    moxie = signals_df["moxie"].values
    sma50 = signals_df["sma50"].values
    sma200 = signals_df["sma200"].values

    print(f"  {'#':>3} {'Entry':>12} {'Exit':>12} {'Days':>5} {'Entry$':>9} {'Exit$':>9} {'PnL%':>8} {'W/L':<5} {'MOXIE':>8} {'vs200':<6} {'Exit Reason':<12}")
    print(f"  {'-' * 100}")

    for idx, t in trades_df.iterrows():
        ei = t["entry_idx"]
        xi = t["exit_idx"]
        days = xi - ei
        pnl = t["pnl_pct"] * 100
        wl = "WIN" if t["pnl"] > 0 else "LOSS"
        vs200 = "ABOVE" if (not np.isnan(sma200[ei]) and close[ei] > sma200[ei]) else "BELOW"
        mox = f"{moxie[ei]:.2f}" if not np.isnan(moxie[ei]) else "N/A"

        ema8 = signals_df["ema8"].values
        ema21 = signals_df["ema21"].values
        if not np.isnan(ema8[xi]) and ema8[xi] < ema21[xi]:
            reason = "EMA_CROSS"
        elif pnl < -4.5:
            reason = "STOP_LOSS"
        elif pnl > 14:
            reason = "TAKE_PROFIT"
        else:
            reason = "EMA_CROSS"

        print(f"  {idx+1:>3} {str(t['entry_time'])[:10]:>12} {str(t['exit_time'])[:10]:>12} {days:>5} {t['entry_price']:>9.2f} {t['exit_price']:>9.2f} {pnl:>+8.2f} {wl:<5} {mox:>8} {vs200:<6} {reason:<12}")


def main():
    all_a = []
    all_b = []

    for ticker in TICKERS:
        try:
            results = run_both(ticker)
            all_a.append({"ticker": ticker, **results["S12a: SL/TP"]["metrics"],
                          "trades_data": results["S12a: SL/TP"]})
            all_b.append({"ticker": ticker, **results["S12b: EMA only"]["metrics"],
                          "trades_data": results["S12b: EMA only"]})
        except Exception as e:
            print(f"  ERROR {ticker}: {e}")

    # Print trade lists side by side per ticker
    for i, ticker in enumerate(TICKERS):
        a = next((x for x in all_a if x["ticker"] == ticker), None)
        b = next((x for x in all_b if x["ticker"] == ticker), None)
        if not a or not b:
            continue
        if a["total_trades"] == 0 and b["total_trades"] == 0:
            continue

        print(f"\n{'=' * 110}")
        print(f"  {ticker}")
        print(f"{'=' * 110}")

        print(f"\n  S12a (SL/TP): {a['total_trades']} trades, Return {a['total_return_pct']:+.2f}%, Sharpe {a['sharpe_ratio']:.2f}")
        print_trade_table(a["trades_data"]["trades"], a["trades_data"]["signals_df"], ticker, "S12a")

        print(f"\n  S12b (EMA only): {b['total_trades']} trades, Return {b['total_return_pct']:+.2f}%, Sharpe {b['sharpe_ratio']:.2f}")
        print_trade_table(b["trades_data"]["trades"], b["trades_data"]["signals_df"], ticker, "S12b")

    # Summary comparison
    print(f"\n\n{'=' * 110}")
    print(f"  COMPARISON: S12a vs S12b")
    print(f"{'=' * 110}")
    print(f"{'Ticker':<8} {'--- S12a (SL/TP) ---':>30} {'':>5} {'--- S12b (EMA only) ---':>30}")
    print(f"{'':8} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7} {'':>5} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7}")
    print("-" * 110)

    for ticker in TICKERS:
        a = next((x for x in all_a if x["ticker"] == ticker), None)
        b = next((x for x in all_b if x["ticker"] == ticker), None)
        if not a or not b:
            continue
        print(f"{ticker:<8} {a['total_return_pct']:>+8.2f} {a['total_trades']:>7} {a['win_rate']:>7.1f} {a['sharpe_ratio']:>7.2f} {'':>5} {b['total_return_pct']:>+8.2f} {b['total_trades']:>7} {b['win_rate']:>7.1f} {b['sharpe_ratio']:>7.2f}")

    # Averages
    def avg(lst, key):
        vals = [x[key] for x in lst]
        return sum(vals) / len(vals) if vals else 0

    print("-" * 110)
    print(f"{'AVG':<8} {avg(all_a, 'total_return_pct'):>+8.2f} {avg(all_a, 'total_trades'):>7.1f} {avg(all_a, 'win_rate'):>7.1f} {avg(all_a, 'sharpe_ratio'):>7.2f} {'':>5} {avg(all_b, 'total_return_pct'):>+8.2f} {avg(all_b, 'total_trades'):>7.1f} {avg(all_b, 'win_rate'):>7.1f} {avg(all_b, 'sharpe_ratio'):>7.2f}")


if __name__ == "__main__":
    main()
