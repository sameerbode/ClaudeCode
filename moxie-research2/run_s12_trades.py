"""
run_s12_trades.py — Export all S12 trades with full details for manual review.
"""

import numpy as np
from prepare import prepare_moxie_data, BacktestEngine

TICKERS = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "GLD", "USO",
]


def main():
    from strategy import strategy_moxie_reversal

    all_trades = []

    for ticker in TICKERS:
        try:
            df = prepare_moxie_data(ticker, chart_tf="1d", source="yahoo")
            signals_df = strategy_moxie_reversal(df)

            engine = BacktestEngine()
            result = engine.run(signals_df)

            trades_df = result["trades"]
            if trades_df.empty:
                continue

            close_col = "Close" if "Close" in signals_df.columns else "close"
            close = signals_df[close_col].values
            moxie = signals_df["moxie"].values
            sma50 = signals_df["sma50"].values
            sma200 = signals_df["sma200"].values
            ema8 = signals_df["ema8"].values
            ema21 = signals_df["ema21"].values

            for _, t in trades_df.iterrows():
                ei = t["entry_idx"]
                xi = t["exit_idx"]

                trade = {
                    "ticker": ticker,
                    "entry_date": str(t["entry_time"])[:10],
                    "exit_date": str(t["exit_time"])[:10],
                    "hold_days": xi - ei,
                    "direction": t["direction"],
                    "entry_price": round(t["entry_price"], 2),
                    "exit_price": round(t["exit_price"], 2),
                    "pnl_pct": round(t["pnl_pct"] * 100, 2),
                    "win": "WIN" if t["pnl"] > 0 else "LOSS",
                    # Context at entry
                    "moxie_at_entry": round(moxie[ei], 4) if not np.isnan(moxie[ei]) else "N/A",
                    "sma50_at_entry": round(sma50[ei], 2) if not np.isnan(sma50[ei]) else "N/A",
                    "sma200_at_entry": round(sma200[ei], 2) if not np.isnan(sma200[ei]) else "N/A",
                    "ema8_at_entry": round(ema8[ei], 2) if not np.isnan(ema8[ei]) else "N/A",
                    "ema21_at_entry": round(ema21[ei], 2) if not np.isnan(ema21[ei]) else "N/A",
                    "price_vs_sma50": "BELOW" if close[ei] < sma50[ei] else "ABOVE",
                    "price_vs_sma200": "BELOW" if (not np.isnan(sma200[ei]) and close[ei] < sma200[ei]) else "ABOVE",
                    # Context at exit
                    "moxie_at_exit": round(moxie[xi], 4) if not np.isnan(moxie[xi]) else "N/A",
                    "exit_reason": "EMA_CROSS" if (ema8[xi] < ema21[xi]) else ("SL" if t["pnl_pct"] < -0.045 else ("TP" if t["pnl_pct"] > 0.14 else "EMA_CROSS")),
                }
                all_trades.append(trade)

        except Exception as e:
            print(f"ERROR {ticker}: {e}")
            continue

    # Print all trades
    print(f"\n{'=' * 160}")
    print(f"  S12: MOXIE REVERSAL CATCH — ALL TRADES ({len(all_trades)} total)")
    print(f"{'=' * 160}")

    header = (
        f"{'#':>3} {'Ticker':<6} {'Entry Date':<12} {'Exit Date':<12} {'Days':>5} "
        f"{'Entry$':>9} {'Exit$':>9} {'PnL%':>8} {'W/L':<5} "
        f"{'MOXIE':>8} {'SMA50':>10} {'SMA200':>10} {'EMA8':>10} {'EMA21':>10} "
        f"{'vs50':<6} {'vs200':<6} {'Exit Reason':<12}"
    )
    print(header)
    print("-" * 160)

    for i, t in enumerate(all_trades, 1):
        print(
            f"{i:>3} {t['ticker']:<6} {t['entry_date']:<12} {t['exit_date']:<12} {t['hold_days']:>5} "
            f"{t['entry_price']:>9.2f} {t['exit_price']:>9.2f} {t['pnl_pct']:>+8.2f} {t['win']:<5} "
            f"{t['moxie_at_entry']:>8} {t['sma50_at_entry']:>10} {t['sma200_at_entry']:>10} {t['ema8_at_entry']:>10} {t['ema21_at_entry']:>10} "
            f"{t['price_vs_sma50']:<6} {t['price_vs_sma200']:<6} {t['exit_reason']:<12}"
        )

    # Summary by ticker
    print(f"\n{'=' * 80}")
    print("  TRADES BY TICKER")
    print(f"{'=' * 80}")
    tickers_seen = []
    for t in all_trades:
        if t["ticker"] not in tickers_seen:
            tickers_seen.append(t["ticker"])
    for tk in tickers_seen:
        tk_trades = [t for t in all_trades if t["ticker"] == tk]
        wins = sum(1 for t in tk_trades if t["win"] == "WIN")
        avg_pnl = np.mean([t["pnl_pct"] for t in tk_trades])
        print(f"  {tk:<6} {len(tk_trades)} trades, {wins} wins, avg PnL: {avg_pnl:+.2f}%")


if __name__ == "__main__":
    main()
