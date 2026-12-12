"""
run_s12_1h.py — S12a vs S12b on 1H timeframe.
Tests cash-hours (Yahoo) and extended-hours (Alpaca) if available.
1H chart uses Daily MOXIE as HTF per RULES.md.
"""

import sys
import numpy as np
from prepare import (
    prepare_moxie_data, BacktestEngine, print_metrics, save_results,
    ALPACA_API_KEY,
)

TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO", "PLTR",
]


def run_both(ticker, source="yahoo"):
    from strategy import strategy_moxie_reversal, strategy_moxie_reversal_ema_only

    df = prepare_moxie_data(ticker, chart_tf="1h", source=source)
    engine = BacktestEngine()

    results = {}
    for label, fn, key in [
        ("S12a", strategy_moxie_reversal, f"moxie_reversal_1h_{source}"),
        ("S12b", strategy_moxie_reversal_ema_only, f"moxie_reversal_ema_only_1h_{source}"),
    ]:
        signals_df = fn(df)
        result = engine.run(signals_df)
        save_results(result, ticker, key, "1h")
        results[label] = {
            "metrics": result["metrics"],
            "trades": result["trades"],
            "signals_df": signals_df,
        }
    return results


def print_trades(trades_df, signals_df, label):
    if trades_df.empty:
        print(f"  No trades")
        return

    close_col = "Close" if "Close" in signals_df.columns else "close"
    close = signals_df[close_col].values
    sma200 = signals_df["sma200"].values if "sma200" in signals_df.columns else np.full(len(close), np.nan)
    moxie = signals_df["moxie"].values
    ema8 = signals_df["ema8"].values
    ema21 = signals_df["ema21"].values

    print(f"  {'#':>3} {'Entry':>18} {'Exit':>18} {'Bars':>5} {'Entry$':>9} {'Exit$':>9} {'PnL%':>8} {'W/L':<5} {'MOXIE':>8} {'vs200':<6}")
    print(f"  {'-' * 100}")

    for idx, (_, t) in enumerate(trades_df.iterrows(), 1):
        ei = t["entry_idx"]
        xi = t["exit_idx"]
        pnl = t["pnl_pct"] * 100
        wl = "WIN" if t["pnl"] > 0 else "LOSS"
        vs200 = "ABOVE" if (not np.isnan(sma200[ei]) and close[ei] > sma200[ei]) else "BELOW" if not np.isnan(sma200[ei]) else "N/A"
        mox = f"{moxie[ei]:.2f}" if not np.isnan(moxie[ei]) else "N/A"

        print(f"  {idx:>3} {str(t['entry_time'])[:16]:>18} {str(t['exit_time'])[:16]:>18} {xi-ei:>5} {t['entry_price']:>9.2f} {t['exit_price']:>9.2f} {pnl:>+8.2f} {wl:<5} {mox:>8} {vs200:<6}")


def run_session(source, session_label):
    """Run all tickers for a given session type."""
    tickers = TICKERS
    if len(sys.argv) > 1:
        tickers = sys.argv[1:]

    all_a = []
    all_b = []

    for ticker in tickers:
        try:
            results = run_both(ticker, source=source)
            for label, store in [("S12a", all_a), ("S12b", all_b)]:
                m = results[label]["metrics"]
                store.append({"ticker": ticker, **m, "_data": results[label]})
        except Exception as e:
            print(f"  ERROR {ticker}: {e}")
            import traceback; traceback.print_exc()

    if not all_a:
        print(f"\n  No results for {session_label}")
        return all_a, all_b

    # Print trades per ticker
    for ticker in tickers:
        a = next((x for x in all_a if x["ticker"] == ticker), None)
        b = next((x for x in all_b if x["ticker"] == ticker), None)
        if not a or not b:
            continue
        if a["total_trades"] == 0 and b["total_trades"] == 0:
            continue

        print(f"\n{'=' * 110}")
        print(f"  {ticker} ({session_label})")
        print(f"{'=' * 110}")

        print(f"\n  S12a (SL/TP): {a['total_trades']} trades, Return {a['total_return_pct']:+.2f}%, Sharpe {a['sharpe_ratio']:.2f}")
        print_trades(a["_data"]["trades"], a["_data"]["signals_df"], "S12a")

        print(f"\n  S12b (EMA only): {b['total_trades']} trades, Return {b['total_return_pct']:+.2f}%, Sharpe {b['sharpe_ratio']:.2f}")
        print_trades(b["_data"]["trades"], b["_data"]["signals_df"], "S12b")

    # Comparison table
    print(f"\n\n{'=' * 110}")
    print(f"  S12 — 1H BACKTEST ({session_label})")
    print(f"{'=' * 110}")
    print(f"{'Ticker':<8} {'--- S12a (SL/TP) ---':>35} {'':>5} {'--- S12b (EMA only) ---':>35}")
    print(f"{'':8} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7} {'MaxDD%':>8} {'':>3} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7} {'MaxDD%':>8}")
    print("-" * 110)

    for ticker in tickers:
        a = next((x for x in all_a if x["ticker"] == ticker), None)
        b = next((x for x in all_b if x["ticker"] == ticker), None)
        if not a or not b:
            continue
        print(f"{ticker:<8} {a['total_return_pct']:>+8.2f} {a['total_trades']:>7} {a['win_rate']:>7.1f} {a['sharpe_ratio']:>7.2f} {a['max_drawdown_pct']:>8.2f} {'':>3} {b['total_return_pct']:>+8.2f} {b['total_trades']:>7} {b['win_rate']:>7.1f} {b['sharpe_ratio']:>7.2f} {b['max_drawdown_pct']:>8.2f}")

    def avg(lst, key):
        vals = [x[key] for x in lst]
        return sum(vals) / len(vals) if vals else 0

    print("-" * 110)
    print(f"{'AVG':<8} {avg(all_a, 'total_return_pct'):>+8.2f} {avg(all_a, 'total_trades'):>7.1f} {avg(all_a, 'win_rate'):>7.1f} {avg(all_a, 'sharpe_ratio'):>7.2f} {avg(all_a, 'max_drawdown_pct'):>8.2f} {'':>3} {avg(all_b, 'total_return_pct'):>+8.2f} {avg(all_b, 'total_trades'):>7.1f} {avg(all_b, 'win_rate'):>7.1f} {avg(all_b, 'sharpe_ratio'):>7.2f} {avg(all_b, 'max_drawdown_pct'):>8.2f}")

    # Count passing
    for label, store in [("S12a", all_a), ("S12b", all_b)]:
        passing = [x for x in store if x["sharpe_ratio"] > 1.0 and x["max_drawdown_pct"] > -20
                   and (x["win_rate"] > 50 or x["profit_factor"] > 1.5)]
        if passing:
            print(f"\n  {label} PASSING ({len(passing)}):")
            for p in passing:
                print(f"    {p['ticker']}: Ret {p['total_return_pct']:+.2f}%, Sharpe {p['sharpe_ratio']:.2f}, WR {p['win_rate']:.1f}%, DD {p['max_drawdown_pct']:.2f}%")

    return all_a, all_b


def main():
    # Phase 1: Cash hours (Yahoo — already cash-only for 1H data)
    print("\n" + "=" * 110)
    print("  PHASE 1: CASH HOURS ONLY (Yahoo Finance, ~730 days)")
    print("=" * 110)
    cash_a, cash_b = run_session("yahoo", "CASH HOURS")

    # Phase 2: Extended hours (Alpaca — if API key configured)
    if ALPACA_API_KEY:
        print("\n\n" + "=" * 110)
        print("  PHASE 2: EXTENDED HOURS (Alpaca, pre/post market)")
        print("=" * 110)
        ext_a, ext_b = run_session("alpaca", "EXTENDED HOURS")

        # Cross-comparison if both ran
        if cash_b and ext_b:
            print(f"\n\n{'=' * 110}")
            print(f"  CASH vs EXTENDED — S12b (EMA only) COMPARISON")
            print(f"{'=' * 110}")
            print(f"{'Ticker':<8} {'--- Cash Hours ---':>30} {'':>5} {'--- Extended Hours ---':>30}")
            print(f"{'':8} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7} {'':>5} {'Ret%':>8} {'Trades':>7} {'WR%':>7} {'Sharpe':>7}")
            print("-" * 110)

            tickers = TICKERS if len(sys.argv) <= 1 else sys.argv[1:]
            for ticker in tickers:
                c = next((x for x in cash_b if x["ticker"] == ticker), None)
                e = next((x for x in ext_b if x["ticker"] == ticker), None)
                if not c or not e:
                    continue
                print(f"{ticker:<8} {c['total_return_pct']:>+8.2f} {c['total_trades']:>7} {c['win_rate']:>7.1f} {c['sharpe_ratio']:>7.2f} {'':>5} {e['total_return_pct']:>+8.2f} {e['total_trades']:>7} {e['win_rate']:>7.1f} {e['sharpe_ratio']:>7.2f}")
    else:
        print("\n\n  [SKIP] Extended hours — no ALPACA_API_KEY configured.")
        print("  Set ALPACA_API_KEY and ALPACA_SECRET_KEY in .env to test extended hours.")


if __name__ == "__main__":
    main()
