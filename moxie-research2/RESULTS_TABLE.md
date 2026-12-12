# MOXIE Strategy Results & Rules

> Updated: 2026-03-21 | Daily TF Complete (all 8 strategies x 14 assets = 112 backtests)

---

## Results Table

### Passing Validation Criteria (WR>50% OR PF>1.5, DD>-20%, Sharpe>1)
| Strategy | Ticker | TF | HTF Moxie | Data Range | Return% | Trades | Win Rate | PF | Sharpe | Max DD% | Avg Win% | Avg Loss% | RR | Exposure% |
|----------|--------|----|-----------|------------|---------|--------|----------|----|--------|---------|----------|-----------|----|-----------|
| S1v1.2: Dual-TF Exit | JNJ | 1d | Wk/Daily | 2Y (2024-03 to 2026-03) | +37.36 | — | — | — | 1.67 | — | — | — | — | — |
| S1v1.2: Dual-TF Exit | TSLA | 1d | Wk/Daily | 2Y (2024-03 to 2026-03) | +138.44 | — | — | — | 1.55 | — | — | — | — | — |
| S1v1.2: Dual-TF Exit | AMD | 1d | Wk/Daily | 2Y (2024-03 to 2026-03) | +70.40 | — | — | — | 1.06 | — | — | — | — | — |
| S8: Slope Strength | JNJ | 1d | Weekly | 2Y (2024-03 to 2026-03) | +46.13 | 13 | 69.2% | 5.91 | 1.69 | -9.62 | +5.94 | -2.15 | 2.76 | 51.70 |
| S2: Zero-Cross | GLD | 1d | Weekly | 2Y (2024-03 to 2026-03) | +35.07 | 6 | 50.0% | 3.41 | 1.47 | -8.63 | +16.81 | -4.51 | 3.73 | 48.30 |
| S4: Divergence | AMZN | 1d | Weekly | 2Y (2024-03 to 2026-03) | +17.59 | 3 | 100.0% | inf | 1.29 | -3.78 | +6.07 | 0.00 | inf | 9.38 |
| S1: Regime Filter | JNJ | 1d | Weekly | 2Y (2024-03 to 2026-03) | +49.06 | 7 | 57.1% | 1.08 | 1.28 | -11.60 | +2.07 | -2.46 | 0.84 | 99.60 |
| S5: Momentum+SMA | JNJ | 1d | Weekly | 2Y (2024-03 to 2026-03) | +44.01 | 11 | 45.5% | 4.72 | 1.27 | -12.92 | +9.02 | -1.64 | 5.50 | 78.84 |
| S9: Extreme Revert | JNJ | 1d | Weekly | 2Y (2024-03 to 2026-03) | +24.52 | 5 | 80.0% | 6.43 | 1.26 | -6.16 | +7.34 | -4.13 | 1.78 | 19.76 |
| S3: Color Change | AMD | 1d | Weekly | 2Y (2024-03 to 2026-03) | +51.96 | 10 | 60.0% | 2.77 | 1.19 | -15.62 | +13.17 | -6.70 | 1.97 | 17.76 |

### Average by Strategy (all 14 symbols, 1d, Weekly MOXIE, 2Y data)
| Strategy | Symbols Tested | TF | HTF Moxie | Exit TF | Data Range | Avg Return% | Avg WR | Avg PF | Avg Sharpe | Avg Max DD% | Avg Exp% |
|----------|----------------|----|-----------|---------|------------|------------|--------|--------|------------|-------------|----------|
| S1v1.2: Regime Dual-TF | All 14 | 1d | Weekly | Daily | 2Y | +15.85 | 45.3% | — | 0.27 | -18.98 | 27.5 |
| S1v1.1: Regime Long-Only | All 14 | 1d | Weekly | — | 2Y | +18.13 | 41.6% | — | 0.46 | -24.4 | ~50 |
| S2: Zero-Cross | All 14 | 1d | Weekly | — | 2Y | +2.18 | 35.2% | 2.06 | 0.05 | -29.9 | — |
| S1v1.0: Regime Filter | All 14 | 1d | Weekly | — | 2Y | -3.49 | 28.4% | 0.75 | 0.01 | -38.8 | 99.6 |
| S9: Extreme Revert | All 14 | 1d | Weekly | 2Y | +0.23 | 40.6% | 1.42 | 0.00 | -12.6 |
| S8: Slope Strength | All 14 | 1d | Weekly | 2Y | -10.20 | 39.2% | 1.31 | -0.12 | -33.6 |
| S5: Momentum+SMA | All 14 | 1d | Weekly | 2Y | -15.09 | 23.5% | 1.07 | -0.19 | -37.7 |
| S10: MOXIE Sizing | All 14 | 1d | Weekly | 2Y | -19.06 | 46.0% | 0.96 | -0.29 | -43.8 |
| S3: Color Change | All 14 | 1d | Weekly | 2Y | -9.34 | 31.9% | 0.85 | -0.30 | -26.5 |
| S4: Divergence | All 14 | 1d | Weekly | 2Y | -8.13 | 35.8% | * | -0.44 | -15.4 |

*S4 PF avg skewed by AMZN 100% WR (3 trades, no losses = infinite PF)

### Key Findings - Daily Timeframe
1. **JNJ is the champion** - passes with 4 different strategies (S1, S5, S8, S9). Defensive/clean trending.
2. **GLD works with zero-cross** - trending commodity suits simple momentum regime change.
3. **S4 Divergence on AMZN** - 3/3 wins but very low trade count, needs more data to validate.
4. **S3 Color Change on AMD** - early entry works on volatile semi with clear swings.
5. **S9 Extreme Revert has best avg DD** (-12.6%) - counter-trend with tight risk management.
6. **Explosive stocks (TSLA, NVDA) fail across ALL strategies** - too choppy for HTF MOXIE.
7. **S10 Position Sizing** - highest avg WR (46%) but poor returns; sizing alone doesn't fix bad regime.

### All Results - Daily TF (sorted by Sharpe, top 20 + bottom 10)
| Strategy | Ticker | TF | HTF | Data | Return% | Trades | WR | PF | Sharpe | Max DD% | Exp% |
|----------|--------|----|-----|------|---------|--------|----|-----|--------|---------|------|
| S8: Slope | JNJ | 1d | Wk | 2Y | +46.13 | 13 | 69.2% | 5.91 | 1.69 | -9.62 | 51.7 |
| S2: Zero-Cross | GLD | 1d | Wk | 2Y | +35.07 | 6 | 50.0% | 3.41 | 1.47 | -8.63 | 48.3 |
| S4: Divergence | AMZN | 1d | Wk | 2Y | +17.59 | 3 | 100% | inf | 1.29 | -3.78 | 9.4 |
| S1: Regime | JNJ | 1d | Wk | 2Y | +49.06 | 7 | 57.1% | 1.08 | 1.28 | -11.60 | 99.6 |
| S5: Mom+SMA | JNJ | 1d | Wk | 2Y | +44.01 | 11 | 45.5% | 4.72 | 1.27 | -12.92 | 78.8 |
| S9: Extreme | JNJ | 1d | Wk | 2Y | +24.52 | 5 | 80.0% | 6.43 | 1.26 | -6.16 | 19.8 |
| S3: Color | AMD | 1d | Wk | 2Y | +51.96 | 10 | 60.0% | 2.77 | 1.19 | -15.62 | 17.8 |
| S2: Zero-Cross | KO | 1d | Wk | 2Y | +28.00 | 5 | 60.0% | 5.08 | 1.14 | -7.12 | 47.3 |
| S2: Zero-Cross | JNJ | 1d | Wk | 2Y | +45.26 | 7 | 57.1% | 8.56 | 1.06 | -11.50 | 50.1 |
| S8: Slope | KO | 1d | Wk | 2Y | +22.29 | 14 | 57.1% | 2.55 | 1.02 | -10.65 | 50.5 |
| S4: Divergence | AAPL | 1d | Wk | 2Y | +10.09 | 4 | 75.0% | 4.47 | 0.97 | -7.18 | 10.2 |
| S10: Sizing | JNJ | 1d | Wk | 2Y | +33.59 | 57 | 54.4% | 2.00 | 0.94 | -14.30 | 99.6 |
| S8: Slope | GLD | 1d | Wk | 2Y | +19.29 | 17 | 52.9% | 2.16 | 0.88 | -10.23 | 47.7 |
| S1: Regime | GLD | 1d | Wk | 2Y | +37.85 | 3 | 66.7% | 7.57 | 0.87 | -19.59 | 99.6 |
| S2: Zero-Cross | XOM | 1d | Wk | 2Y | +10.26 | 6 | 50.0% | 2.14 | 0.81 | -18.77 | 48.7 |
| S5: Mom+SMA | GLD | 1d | Wk | 2Y | +31.90 | 8 | 50.0% | 3.92 | 0.77 | -18.22 | 72.9 |
| S5: Mom+SMA | KO | 1d | Wk | 2Y | +15.51 | 9 | 33.3% | 2.38 | 0.74 | -11.99 | 74.2 |
| S9: Extreme | AMZN | 1d | Wk | 2Y | +17.86 | 7 | 57.1% | 2.47 | 0.65 | -15.66 | 15.0 |
| S4: Divergence | BA | 1d | Wk | 2Y | +13.83 | 10 | 50.0% | 1.89 | 0.62 | -14.82 | 15.2 |
| S9: Extreme | BA | 1d | Wk | 2Y | +13.60 | 5 | 60.0% | 2.59 | 0.62 | -7.40 | 12.2 |
| ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... |
| S5: Mom+SMA | NVDA | 1d | Wk | 2Y | -49.01 | 31 | 19.4% | 0.57 | -0.87 | -64.78 | 57.5 |
| S3: Color | XOM | 1d | Wk | 2Y | -22.89 | 20 | 40.0% | 0.44 | -0.93 | -32.21 | 41.3 |
| S8: Slope | AMZN | 1d | Wk | 2Y | -35.82 | 27 | 33.3% | 0.51 | -0.94 | -38.15 | 52.1 |
| S3: Color | JPM | 1d | Wk | 2Y | -32.15 | 16 | 12.5% | 0.35 | -1.03 | -37.59 | 44.1 |
| S10: Sizing | NVDA | 1d | Wk | 2Y | -66.95 | 87 | 41.4% | 0.52 | -1.07 | -77.16 | 96.4 |
| S1: Regime | AMZN | 1d | Wk | 2Y | -50.59 | 12 | 25.0% | 0.21 | -1.08 | -55.17 | 99.6 |
| S2: Zero-Cross | JPM | 1d | Wk | 2Y | -30.26 | 12 | 16.7% | 0.40 | -1.08 | -31.20 | 51.1 |
| S1: Regime | BA | 1d | Wk | 2Y | -56.69 | 12 | 33.3% | 0.18 | -1.10 | -63.33 | 99.6 |
| S10: Sizing | BA | 1d | Wk | 2Y | -55.82 | 75 | 45.3% | 0.62 | -1.11 | -62.61 | 97.0 |
| S8: Slope | JPM | 1d | Wk | 2Y | -32.40 | 24 | 29.2% | 0.39 | -1.11 | -38.00 | 51.3 |
| S10: Sizing | AMZN | 1d | Wk | 2Y | -53.46 | 72 | 37.5% | 0.62 | -1.19 | -57.52 | 97.4 |
| S4: Divergence | AMD | 1d | Wk | 2Y | -38.38 | 12 | 16.7% | 0.20 | -1.21 | -39.38 | 13.2 |
| S4: Divergence | TSLA | 1d | Wk | 2Y | -27.00 | 9 | 22.2% | 0.22 | -1.23 | -28.84 | 5.8 |
| S3: Color | AAPL | 1d | Wk | 2Y | -32.90 | 13 | 15.4% | 0.25 | -1.27 | -37.78 | 42.1 |
| S4: Divergence | JNJ | 1d | Wk | 2Y | -16.57 | 6 | 16.7% | 0.10 | -1.46 | -16.86 | 12.4 |
| S4: Divergence | XOM | 1d | Wk | 2Y | -10.97 | 3 | 0.0% | 0.00 | -1.55 | -10.97 | 5.0 |

---

## Strategy Entry/Exit Rules

### S1: Regime Filter
**Concept**: Simplest use of MOXIE - pure directional bias
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 (bullish regime) |
| **Entry Short** | MOXIE < 0 (bearish regime) |
| **Exit Long** | MOXIE crosses below 0 |
| **Exit Short** | MOXIE crosses above 0 |
| **Stop Loss** | None |
| **Take Profit** | None |
| **Position Size** | 95% of capital |
| **Notes** | Always in market (long or short). ~99.6% exposure. Tests raw MOXIE filter value vs buy-and-hold. |

---

### S2: Zero-Cross Momentum
**Concept**: Enter on the actual zero-line cross event with urgency window
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE crosses above 0 (within 5-bar trigger window) |
| **Entry Short** | MOXIE crosses below 0 (within 5-bar trigger window) |
| **Exit Long** | MOXIE crosses below 0, OR stop loss hit, OR take profit hit |
| **Exit Short** | MOXIE crosses above 0, OR stop loss hit, OR take profit hit |
| **SMA Filter** | Optional - only long when price > 50 SMA |
| **Stop Loss** | 5% |
| **Take Profit** | 15% |
| **Position Size** | 95% of capital |
| **Notes** | Trigger window prevents entering late. 2D = fresh, 5D = still valid. |

---

### S3: Color Change (Early Warning)
**Concept**: Enter BEFORE zero-cross when momentum direction flips
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE below zero + flips from falling to rising (selling exhaustion) |
| **Entry Short** | MOXIE above zero + flips from rising to falling (momentum fading) |
| **Exit Long** | MOXIE above zero and turns red, OR deeply negative and still falling |
| **Exit Short** | MOXIE below zero and turns green, OR above zero and rising |
| **SMA Filter** | Optional - only long when price > 50 SMA |
| **Stop Loss** | 5% |
| **Take Profit** | 15% |
| **Position Size** | 95% of capital |
| **Notes** | Earliest signal. Higher risk. Best on volatile assets with clear swings (AMD +52%). |

---

### S4: Divergence
**Concept**: Counter-trend on price/MOXIE divergence
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | Bullish divergence (price lower low + MOXIE higher low, below zero) + MOXIE starts rising |
| **Entry Short** | Bearish divergence (price higher high + MOXIE lower high, above zero) + MOXIE starts falling |
| **Exit Long** | MOXIE crosses above zero and rising (divergence played out), OR stop/TP/time exit |
| **Exit Short** | MOXIE crosses below zero and falling, OR stop/TP/time exit |
| **Stop Loss** | 3% (tighter - counter-trend) |
| **Take Profit** | 10% |
| **Max Hold** | 30 bars (time-based exit) |
| **Swing Lookback** | 20 bars for swing high/low detection |
| **Position Size** | 95% of capital |
| **Notes** | Counter-trend = fewer trades, tighter risk. AMZN 100% WR but only 3 trades. Low exposure (~10%). |

---

### S5: Momentum + SMA Confluence
**Concept**: Full alignment required - MOXIE direction + price structure
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 AND rising AND price > 50 SMA (all three must align) |
| **Entry Short** | MOXIE < 0 AND falling AND price < 50 SMA |
| **Exit Long** | MOXIE < 0 OR price < 50 SMA |
| **Exit Short** | MOXIE > 0 OR price > 50 SMA |
| **Stop Loss** | 5% |
| **Take Profit** | 15% |
| **Position Size** | 95% of capital |
| **Notes** | Most selective single-line strategy. Best on trending assets (JNJ Sharpe 1.27, PF 4.72). |

---

### S7: PowerDots Confluence (15m ONLY)
**Concept**: Highest conviction - dual MOXIE lines converging + agreeing direction
**Tested on**: Not yet tested (15m timeframe only - pending lower TF phase)
| | Rule |
|---|------|
| **Entry Long** | PowerDots active + both MOXIE lines > 0 + both rising |
| **Entry Short** | PowerDots active + both MOXIE lines < 0 + both falling |
| **Exit Long** | Either MOXIE line goes below 0 |
| **Exit Short** | Either MOXIE line goes above 0 |
| **SMA Filter** | Optional - only long when price > 50 SMA |
| **Stop Loss** | 5% |
| **Take Profit** | 15% |
| **Position Size** | 95% of capital |
| **Notes** | 15m ONLY. Fewest trades, highest quality. Multi-TF synchronization. |

---

### S8: Slope Strength (Momentum Acceleration)
**Concept**: Only trade when MOXIE is actively accelerating, avoid flat/choppy periods
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 AND slope (moxie - moxie_prev) > 0.1 threshold |
| **Entry Short** | MOXIE < 0 AND slope < -0.1 |
| **Exit Long** | MOXIE < 0 OR slope turns negative (decelerating) |
| **Exit Short** | MOXIE > 0 OR slope turns positive |
| **SMA Filter** | Optional |
| **Stop Loss** | 5% |
| **Take Profit** | 15% |
| **Slope Threshold** | 0.1 (tunable) |
| **Position Size** | 95% of capital |
| **Notes** | BEST SINGLE RESULT: JNJ Sharpe 1.69, PF 5.91, WR 69%. Avoids whipsaw by requiring acceleration. |

---

### S9: Extreme Mean-Reversion
**Concept**: Counter-trend at MOXIE percentile extremes
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE percentile rank < 10% (100-bar window) + starts rising |
| **Entry Short** | MOXIE percentile rank > 90% + starts falling |
| **Exit Long** | Percentile > 50% and above zero (mean reverted), OR stop/TP/time |
| **Exit Short** | Percentile < 50% and below zero, OR stop/TP/time |
| **Stop Loss** | 4% |
| **Take Profit** | 8% |
| **Max Hold** | 25 bars |
| **Position Size** | 95% of capital |
| **Notes** | Best avg max DD (-12.6%). Low exposure (~13%). JNJ: 80% WR, Sharpe 1.26. Conservative counter-trend. |

---

### S10: MOXIE Position Sizing
**Concept**: Variable position sizing based on MOXIE strength (fractional signals)
**Tested on**: All 14 symbols | 1d chart (Weekly MOXIE) | 2Y data (2024-03 to 2026-03)
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 (regime-based, always in market) |
| **Entry Short** | MOXIE < 0 |
| **Sizing: 100%** | MOXIE > 0 + rising + above SMA + steep slope (>0.1) |
| **Sizing: 75%** | MOXIE > 0 + rising + above SMA |
| **Sizing: 50%** | MOXIE > 0 + (rising OR above SMA) |
| **Sizing: 25%** | MOXIE > 0 but weak (not rising, not above SMA) |
| **Stop Loss** | 5% |
| **Position Size** | Variable (25-100% of capital) |
| **Notes** | Highest avg WR (46%) but poor returns overall. Sizing alone doesn't fix bad signals. JNJ: Sharpe 0.94, +33.6%. |

---

## Pending (Lower Timeframes)

| Strategy | TF | Status | Notes |
|----------|----|--------|-------|
| S6: Dual-Line Confluence | 15m | Pending | 15m only, both lines must agree |
| S7: PowerDots | 15m | Pending | 15m only, dual lines + convergence |
| All strategies | 1H | Pending | Daily MOXIE on 1H chart |
| All strategies | 5m | Pending | 15m MOXIE on 5m chart |

---

## Pullback + Squeeze (Big3) continuation scan — Daily, top-100 stocks, 2015-06 to 2026-11 (first pass, UNTUNED)

Rules: impulse >=15% within 40 bars; >=5 sideways bars after high; pullback depth <=50% (A <=38.2%); Big3 squeeze on (BB20/2.0 < KC20/1.75); entry = low touches 21 EMA and close >= EMA. Exit = Big3 hist (24/52/9) crosses below 0 after being positive, or stop. Stop A = close < 21 EMA, stop B = low < pullback low (wick). Entry price = 21 EMA on touch bar. Code: pullback-squeeze-scan/scan.py, compare.py. Squeeze Ultra not included.

| Entry variant | Candidates | Win% (EMA stop) | Mean% | Median% | Stopped <=1 bar | Win% (low stop) | Mean% | Stopped <=1 bar |
|---|---|---|---|---|---|---|---|---|
| Original: touch EMA from above | 1286 | 38 | +1.02 | -0.22 | 29% | 38 | +1.37 | 16% |
| Hist rising + within 1% of EMA | 1490 | 51 | +1.88 | +0.02 | 17% | 52 | +2.39 | 4% |

Notes: mean MFE to hist exit ~+9% (old) / +10% (new). Medians near zero: mean driven by a minority of large winners. No costs/slippage. User eyeballed 16 samples of the original: 15 fit, MO failed (stop hit).

### Pullback + Squeeze — by timeframe (same rules in bars; 114 stocks, data from 2010; original entry; 2D/3D = end-anchored N-day blocks, W = W-FRI)

| TF | Candidates | Win% (EMA stop) | Mean% | Median% | 1-bar stops | Win% (low stop) | Mean% | MFE to hist exit |
|----|-----------|-----------------|-------|---------|-------------|-----------------|-------|------------------|
| D  | 1806 | 38 | +0.92 | -0.22 | 30% | 39 | +1.34 | +9.0% |
| 2D | 1324 | 42 | +1.62 | -0.22 | 26% | 44 | +2.45 | +13.0% |
| 3D | 1001 | 44 | +2.54 | -0.21 | 25% | 45 | +3.22 | +16.4% |
| W  |  631 | 46 | +3.63 | -0.15 | 23% | 48 | +4.87 | +22.9% |

Overlap with a Daily candidate (same symbol, entry within 7 days): 2D 10%, 3D 4%, W 0% -> timeframes catch largely different setups. Returns are per trade, not per time; higher TF trades last longer. No costs. Code: pullback-squeeze-scan/mtf.py.

### Pullback + Squeeze — v2 (depth on BODIES, swing pick = either window-high or window-low, 2D/3D forward-anchored from first bar, history from 1962/IPO, 114 stocks, cap 50%)

| TF | Candidates | Win% (EMA stop) | Mean% | 1-bar stops | Win% (low stop) | Mean% | Grade A share |
|----|-----------|-----------------|-------|-------------|-----------------|-------|---------------|
| D  | 5715 | 40 | +1.31 | 30% | 41 | +1.67 | 67% |
| 2D | 4228 | 43 | +1.98 | 28% | 44 | +2.60 | 64% |
| 3D | 3284 | 44 | +3.15 | 27% | 46 | +4.38 | 61% |
| W  | 2183 | 46 | +4.57 | 26% | 48 | +6.30 | 61% |

Longer history than v1 (more candidates, not comparable 1:1). 15/16 reviewed daily samples still found (MCD 2020-05-19 dropped). Code: pullback-squeeze-scan/scan.py, mtf.py, check_body.py, candidates_mtf_body.csv.

### Pullback + Squeeze — depth bucket test (body depth, all TFs, cap 80%, n=22,651; EMA-stop unless noted)

| Depth | n | Win% | Mean% | Median% | 1-bar stops | Win% (low stop) | Mean% (low stop) | MFE to hist exit |
|---|---|---|---|---|---|---|---|---|
| <=23.6 | 2230 | 44 | +1.93 | -0.15 | 28% | 35 | +2.26 | +12.8% |
| 23.6-38.2 | 7421 | 43 | +2.31 | -0.21 | 29% | 43 | +3.00 | +15.5% |
| 38.2-50 | 5307 | 41 | +2.55 | -0.28 | 28% | 49 | +3.68 | +16.9% |
| 50-61.8 | 3766 | 42 | +3.13 | -0.25 | 27% | 53 | +5.56 | +18.5% |
| 61.8-80 | 3927 | 42 | +3.28 | -0.26 | 29% | 50 | +5.69 | +18.8% |

Cumulative cap: 38.2% n=9651 win 43% mean +2.22 | 50% n=14958 win 42% mean +2.34 | 61.8% n=18724 win 42% mean +2.50. Deeper is NOT worse on these metrics, but: returns are % not R (stop distance differs by bucket; low-stop is already far behind price for deep pullbacks), and "sideways" is not measured yet. Code: pullback-squeeze-scan/depth_buckets.py, candidates_depth80.csv.

### Pullback + Squeeze — depth x sideways in R (all TFs, cap 80%, n=22,660; R = (exit-entry)/(entry - pullback-low wick, risk floored at 1% of entry); mean R winsorized 1/99%)

| Cut | n | Win% (EMA stop) | Mean R (EMA stop) | Win% (low stop) | Mean R (low stop) | Median R (low stop) |
|---|---|---|---|---|---|---|
| Depth <=38.2 | 9660 | 43 | +0.82 | 41 | +0.98 | -0.48 |
| Depth 38.2-50 | 5298 | 42 | +0.50 | 49 | +0.67 | -0.03 |
| Depth 50-61.8 | 3771 | 42 | +0.43 | 53 | +0.69 | +0.07 |
| Depth 61.8-80 | 3931 | 42 | +0.35 | 50 | +0.59 | +0.01 |
| Sideways tight (last-10-bar range / impulse <=0.30) | 7554 | 42 | +0.71 | 44 | +0.89 | -0.22 |
| Sideways loose (>0.40) | 7553 | 42 | +0.49 | 50 | +0.72 | -0.02 |
| Consolidation 5-8 bars | 6042 | 42 | +0.84 | 40 | +0.99 | -0.46 |
| Consolidation 31+ bars | 3054 | 41 | +0.36 | 53 | +0.58 | +0.06 |
| Depth <=38.2 AND tight | 4837 | 43 | +0.91 | 40 | +1.07 | -0.46 |
| Depth 61.8-80 AND tight | 693 | 37 | +0.23 | 47 | +0.51 | -0.06 |

By TF (depth<=50 & tight, EMA-stop mean R): D +0.58, 2D +0.94, 3D +0.97, W +1.30. Shallow/tight/fresh consolidations rank best in mean R; deeper ones win more often but pay less per win (stop further away). Medians ~0 or negative: edge comes from a minority of winners. Overlapping signals, no costs, no significance tests. Code: pullback-squeeze-scan/sideways_test.py, candidates_sideways.csv.

### Pullback + Squeeze — does the overall market (SPY) matter? (113 stocks, D/2D/3D/W, depth<=50% body, n=11,869; SPY state at entry date close; mean R = EMA-stop R, winsorized)

| SPY state at entry | n | Win% | Mean R |
|---|---|---|---|
| Daily squeeze YES / NO | 3527 / 8342 | 42 / 43 | +0.69 / +0.75 |
| Daily above 21 EMA YES / NO | 7943 / 3926 | 43 / 42 | +0.72 / +0.75 |
| Daily Big3 hist >0 YES / NO | 5760 / 6109 | 42 / 43 | +0.66 / +0.80 |
| Daily above 200 SMA YES / NO | 9454 / 2415 | 43 / 42 | +0.76 / +0.60 |
| Weekly Big3 hist >0 YES / NO | 7905 / 3964 | 43 / 42 | +0.77 / +0.65 |
| Weekly squeeze YES / NO | 3346 / 8523 | 41 / 43 | +0.65 / +0.76 |

Winners vs losers: SPY state at entry identical (sqz 30%/30%, above21 67%/67%). SPY return DURING trade: winners +2.70% avg, losers -0.33%; corr(stock trade return, SPY return during trade)=0.54 (hindsight, not usable at entry). Largest spread: SPY above 200 SMA +0.16R; others |<=0.14R|, vs ~0.5R for depth/sideways. Conclusion: market state at entry barely matters. BK has no yfinance data (excluded). Signals cluster on same dates. Code: pullback-squeeze-scan/market_regime.py, market_regime_full.txt, candidates_market.csv.

### Pullback + Squeeze — SPY selloff test (113 stocks, D/2D/3D/W, n=11,831; SPY drawdown = close vs 60-day high at entry; mean R = EMA-stop; se clustered by entry date)

| SPY drawdown at entry | n | Win% | Mean R (se) |
|---|---|---|---|
| < -10% | 573 | 40 | +0.27 (0.09) |
| -10 to -7% | 632 | 42 | +0.84 (0.16) |
| -7 to -5% | 866 | 48 | +0.93 (0.13) |
| -5 to -3% | 1510 | 45 | +0.92 (0.09) |
| -3 to 0% | 8250 | 42 | +0.70 (0.04) |

Selloff (<= -7%) vs normal by TF (mean R): D +0.49 vs +0.51, 2D +0.65 vs +0.76, 3D +0.47 vs +0.89, W +0.85 vs +1.12. Falling vs bouncing inside selloffs: no clear difference. Filter test: skipping selloff entries leaves mean R ~+0.75 (vs +0.73) but cuts total R 8620 -> 7931 (skip <=-7%) -> not worth it. Selloff months (>=10 trades, n=46): 32 positive; worst 2008-06 (-1.29R), 2018-12 (-0.90R), best 2020-09 (+3.39R), 2002-11 (+2.78R). Only a >10% SPY drawdown clearly cuts the edge (+0.27R, still positive). Feb 1-Apr 8 2026 episode (D/2D ~ -0.1R, 28% win) is within normal episode variance. Code: pullback-squeeze-scan/selloff_test.py.

### Pullback + Squeeze — SPY up / sideways / down regimes (113 stocks, D/2D/3D/W, n~11,800; mean R = EMA-stop; se clustered by entry date)
Regime defs: A = SPY 63-day return +-5%; B = SPY vs 50-SMA + 20-day slope +-1%; both USABLE at entry. C = centered +-30 days (HINDSIGHT).

| Regime | A: n / win / mean R | B: n / win / mean R | C (hindsight): n / win / mean R |
|---|---|---|---|
| UP | 5469 / 42% / +0.74 | 6210 / 41% / +0.72 | 4852 / 49% / +1.04 |
| SIDEWAYS | 5417 / 43% / +0.76 | 4649 / 44% / +0.77 | 5741 / 40% / +0.65 |
| DOWN | 941 / 41% / +0.49 | 961 / 41% / +0.57 | 1236 / 30% / -0.11 |

Share of SPY days: UP ~40-46%, SIDEWAYS ~42-49%, DOWN 12%. By TF (A): D +0.47/+0.56/+0.51 (up/side/down); 2D +0.85/+0.65/+0.60; 3D +0.86/+0.92/+0.17; W +1.14/+1.12/+0.67. Regime known at entry predicts the later regime poorly (A=UP at entry: 56% stay UP, 4% flip DOWN; A=DOWN: 40% stay DOWN). Takeaway: the setup works about equally in up and sideways markets and slightly weaker (-0.2R) when SPY is already trending down; outcomes depend mainly on where SPY goes NEXT (hindsight DOWN = -0.11R, 30% win), which cannot be known at entry. Code: pullback-squeeze-scan/regime_test.py.

### ZLEMA Trend Signals (AlgoAlpha clone, L=70, mult 1.2) — ES/GC 1m->2/3/5/10/15m, 2016-2026, 1 tick/side cost
Entry/exit: (flip) stop-and-reverse on ZLEMA trend flip (close crosses outer band), fill next open. (pullback) enter on close crossing basis in trend direction; exit on cross back or trend flip. Roll gaps removed. Code: zlema-trend/zl_test.py, results zlema-trend/zl_results.csv.

| Sym | TF | Mode | Trades | Win% | Avg pts (gross) | PF (net) | Net $ |
|---|---|---|---|---|---|---|---|
| ES | 2 | flip | 38530 | 34.5 | +0.01 | 0.86 | -946k |
| ES | 5 | flip | 14375 | 36.8 | -0.06 | 0.90 | -406k |
| ES | 15 | flip | 5559 | 37.5 | -0.03 | 0.95 | -148k |
| ES | 15 | pullback | 9471 | 22.6 | +0.13 | 0.90 | -177k |
| GC | 5 | flip | 15119 | 38.4 | +0.01 | 0.94 | -295k |
| GC | 15 | flip | 5619 | 39.2 | +0.07 | 0.97 | -76k |
| GC | 15 | pullback | 9770 | 23.8 | +0.12 | 0.96 | -74k |

All 20 combos (2/3/5/10/15 x flip/pullback x ES/GC) have PF<1 net. Gross edge ~0; loses mainly to costs. Longer TF is less bad, none profitable. Takeaway: as a standalone intraday trigger on index/gold futures it has no edge; only worth testing as a regime filter.

### AI-SuperTrend KNN (SatohK clone; ST 10/2.0, K=10, window 1000, thr 0.9) — ES/GC 1m->2/3/5/10/15m, 2016-2026, 1 tick/side cost
Entry/exit: stop-and-reverse on `last_stdir` (KNN-confirmed supertrend flip), fill next open; baseline = plain supertrend(10,2) SAR. Roll gaps removed. Python port, KNN labels = past supertrend direction (no lookahead). Code: knn-supertrend/knn_test.py, results knn-supertrend/knn_results.csv.

| Sym | TF | Base PF | KNN PF | KNN trades | KNN win% | KNN avg pts gross | KNN net $ |
|---|---|---|---|---|---|---|---|
| ES | 2 | 0.76 | 0.88 | 34870 | 30.3 | +0.10 | -706k |
| ES | 5 | 0.86 | 0.97 | 12832 | 32.1 | +0.33 | -106k |
| ES | 15 | 0.98 | 0.97 | 4048 | 32.2 | +0.16 | -68k |
| GC | 5 | 0.89 | 0.93 | 13628 | 32.8 | 0.00 | -267k |
| GC | 10 | 0.94 | 1.05 | 6429 | 34.2 | +0.42 | +141k |
| GC | 15 | 0.99 | 1.07 | 4329 | 33.8 | +0.54 | +147k |

KNN cuts trades ~58% and improves PF vs plain supertrend in 8/10 combos, but only GC 10m/15m are net positive (PF 1.05-1.07, ~$140k over 10y on 1 contract). Not yet checked for year-by-year stability / parameter sensitivity.

### EMA x VWAP v5 @SamB (5/12 EMA cloud + VWAP bias, anchored 5PM CT) — ES/GC 1m->2/3/5/10/15m, 2016-2026, 1 tick/side cost
Entry: long on greenCandle rising edge (bias==1 [close>VWAP] AND EMA5>EMA12, in session 17:00-16:00 CT); short mirror. Exit: signal state ends (flat, no reverse), fill next open. Variants: bias=close vs VWAP or 9EMA vs VWAP; with/without flat before 16:00 CT. Roll gaps removed. Code: ema-vwap/vwap_test.py, results ema-vwap/vwap_results.csv.

| Sym | TF | Bias | Trades | Win% | Avg pts gross | PF net | Net $ |
|---|---|---|---|---|---|---|---|
| ES | 2 | price | 115668 | 18.8 | -0.01 | 0.67 | -2.97M |
| ES | 15 | price | 23410 | 22.1 | +0.11 | 0.88 | -457k |
| ES | 15 | 9EMA | 15235 | 27.8 | +0.06 | 0.90 | -338k |
| GC | 2 | price | 111924 | 21.7 | 0.00 | 0.76 | -2.20M |
| GC | 10 | 9EMA | 21155 | 29.4 | +0.14 | 0.96 | -137k |
| GC | 15 | 9EMA | 15213 | 30.6 | +0.18 | 0.99 | -37k |

All 40 variant/TF/symbol combos PF<1 net (best GC 15m 9EMA PF 0.99). Trade counts huge (every cloud/VWAP flicker = trade); gross edge ~0. EOD flat makes no difference. Worse than KNN-SuperTrend in every cell (KNN GC 10m/15m PF 1.05/1.07).
