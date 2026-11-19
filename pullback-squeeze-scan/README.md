# Pullback + Squeeze continuation scan

Research on one setup, read from the user's charts: **strong move -> sideways, shallow pullback -> squeeze -> price touches the 21 EMA -> second leg.**
Written in a Claude Code session on Windows; this README carries the context so a session on another machine can continue.

## The setup (user's words, authoritative)
1. Strong move up (impulse).
2. Then SIDEWAYS action with a lesser pullback, measured with fibs (shallow = better: ~23.6-38.2% best, not 61.8/77%).
3. Squeeze visible on Big3 (or Squeeze Ultra - **Ultra's definition is not in the repo, only Big3 is implemented**). Ideal vs non-ideal squeeze does not matter.
4. **Entry:** price touches the 21 EMA (low <= EMA, close >= EMA, coming from above). Later touches count too.
5. **Stop:** candle close below the 21 EMA, OR the lowest point of the pullback (wick vs close to be decided by backtest; both reported).
6. **Exit:** whichever of the Big3 / Ultra histogram crosses back below 0 first (after having been positive).

Rules the user settled during the session:
- Fib depth is measured to the lowest **body** (min of open/close) in the pullback; the fib swing itself is wick-to-wick (matches the fib the user draws). Depth cap 50% (TSLA 3D = 53% on bodies, so excluded; 61.8% cap not adopted).
- Fib is a **quality grade, not the stop**. A <=38.2%, B 38.2-50%.
- "Histogram stays positive during the pullback" is NOT required.
- Do not filter on SPY (see results). Process comes first: if a step cannot be coded, make it a manual step and ask the user, never change the process to suit the code.
- Works on 195min, 4H, D, 2D, 3D, W. Scanned so far: D, 2D, 3D (forward-anchored from the first bar of history, which matched the user's TSLA 3D at 2025-08-08/09), W (W-FRI). 4H/195m not done (needs intraday data).
- Big3 definitions: histogram = (EMA24-EMA52) - EMA9 of that; squeeze = Bollinger(20, 2.0) upper < Keltner(20, 1.75) upper (SMA20 +/- 1.75 x SMA(TR,20)), from `Big3SQZ-Momo/` and `big3_sqz_scanner/` ThinkScript.

## Files
- `scan.py` - the finder: swing pick (either window-high or window-low), body depth, sideways measures, entry, simulated stops/exit.
- `mtf.py` - builds 2D/3D/W bars from daily and scans every timeframe.
- `compare.py`, `check_body.py`, `swing_cmp.py`, `diag_tsla.py` - one-off checks (rising-histogram entry variant, TSLA 3D diagnosis).
- `depth_buckets.py`, `sideways_test.py` - depth and sideways tests (in R-multiples).
- `market_regime.py`, `selloff_test.py`, `regime_test.py` - SPY state / selloff / up-sideways-down regime tests.
- `candidates*.csv` - outputs; `charts/`, `charts_mtf/` - sample charts the user reviewed (15 of 16 fit; MO was a valid setup that hit its stop).
- Results are written up in `../moxie-research2/RESULTS_TABLE.md` (sections at the end).
- Universe: top-100 list in `../backtester/src/backtester/scanner/universe.py` (113 usable; BK has no yfinance data). Data: yfinance (batch download silently drops tickers - `market_regime.py` retries them one by one).

## Key results (114 stocks, history to 1962/IPO, original entry; no costs; medians ~0, edge is from a minority of winners)
- By timeframe, mean R (EMA stop): D +0.5, 2D +0.75, 3D +0.85, W +1.1; win rate 40-46%.
- In R, shallow/tight/fresh is best: depth <=38.2 & tight ~ +0.9R; deeper pullbacks win more often but pay less per win; 5-8 bar consolidations beat 31+ bars.
- SPY state at entry barely matters (largest effect: SPY above 200 SMA +0.16R). Only SPY >10% below its 60-day high clearly cuts the edge (+0.27R, still positive). Up +0.74R, sideways +0.76R, down +0.49-0.57R. Where SPY goes NEXT matters a lot but cannot be known at entry.
- A "histogram rising" entry filter looked better on win rate (38->51%) but moved some entries earlier; parked by the user, the original entry stays.

## Next step
Build the live scanner: after the close, pull data for a universe (S&P 500 proposed), build D/2D/3D/W bars, flag (a) WATCH = impulse + sideways + squeeze on, price not yet at the 21 EMA, and (b) ENTRY = price touching the 21 EMA with squeeze on; rank by depth and tightness; output a CSV plus chart images or one HTML page. The fib swing check is a manual step for the user. Open: universe, output format.
