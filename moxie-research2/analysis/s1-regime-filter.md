# S1: Regime Filter — Deep Dive

---

## v1.0 — Baseline (Long + Short)
**Date**: 2026-03-21
**Chart**: 1d | **MOXIE HTF**: Weekly | **Data**: 2Y (2024-03 to 2026-03) | **Symbols**: All 14

### Entry/Exit Rules
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 |
| **Entry Short** | MOXIE < 0 |
| **Exit** | Reverse signal only (long->short or short->long) |
| **Stop Loss** | None |
| **Take Profit** | None |
| **SMA Filter** | None |
| **Position Size** | 95% of capital |

### Results (all 14 symbols)
| Metric | Value |
|--------|-------|
| **Avg Return** | -3.49% |
| **Avg Win Rate** | 28.4% |
| **Avg Profit Factor** | 0.75 |
| **Avg Sharpe** | 0.01 |
| **Avg Max Drawdown** | -38.8% |
| **Avg Exposure** | 99.6% |
| **Passing Validation** | 1/14 (JNJ only) |

### Observations
- Only JNJ passes (Sharpe 1.28)
- Short side is destructive — shorting trending stocks during brief dips causes massive losses
- BA (-57%), NVDA (-54%), AMZN (-51%) worst performers
- 99.6% exposure = riding every drawdown with no escape
- Average DD of -38.8% is unacceptable for any real trading

### Verdict: POOR. Short side kills it. Need to remove shorts.

---

## v1.1 — Long-Only (No Shorts)
**Date**: 2026-03-21
**Change**: Disabled short side (`allow_short: False`). Flat when MOXIE < 0 instead of shorting.
**Chart**: 1d | **MOXIE HTF**: Weekly | **Data**: 2Y | **Symbols**: All 14

### Entry/Exit Rules
| | Rule |
|---|------|
| **Entry Long** | MOXIE > 0 |
| **Entry Short** | DISABLED |
| **Exit** | MOXIE crosses below 0 -> go flat (cash) |
| **Stop Loss** | None |
| **Take Profit** | None |
| **SMA Filter** | None |
| **Position Size** | 95% of capital |

### Results (all 14 symbols)
| Metric | v1.0 (Long+Short) | v1.1 (Long-Only) | Change |
|--------|--------------------|-------------------|--------|
| **Avg Return** | -3.49% | +18.13% | +21.62% |
| **Avg Win Rate** | 28.4% | 41.6% | +13.2% |
| **Avg Sharpe** | 0.01 | 0.46 | +0.45 |
| **Avg Max Drawdown** | -38.8% | -24.4% | +14.4% better |
| **Passing Validation** | 1/14 | 4/14 | +3 more |

### Passing Symbols (Sharpe>1 AND (WR>50 OR PF>1.5) AND DD>-20%)
| Ticker | Return% | Trades | WR | PF | Sharpe | Max DD% |
|--------|---------|--------|-----|------|--------|---------|
| JNJ | +53.47 | 3 | 66.7% | 1.73 | 1.61 | -10.82 |
| GLD | +59.26 | 3 | 100% | inf | 1.27 | -16.07 |
| AAPL | +33.71 | 4 | 50.0% | 4.16 | 1.06 | -16.60 |

### Near-Passing (Sharpe 0.5-1.0)
| Ticker | Return% | Trades | WR | PF | Sharpe | Max DD% |
|--------|---------|--------|-----|------|--------|---------|
| KO | +16.87 | 3 | 66.7% | 5.44 | 0.73 | -8.13 |
| TSLA | +54.72 | 7 | 57.1% | 3.22 | 0.72 | -41.41 |
| AMD | +43.53 | 5 | 20.0% | 2.60 | 0.68 | -33.33 |
| USO | +18.66 | 6 | 0.0% | 0.00 | 0.50 | -31.61 |
| XOM | +13.79 | 5 | 0.0% | 0.00 | 0.44 | -25.16 |

### Still Failing
| Ticker | Return% | Sharpe | Max DD% | Why |
|--------|---------|--------|---------|-----|
| BA | -28.55 | -0.64 | -34.49 | Choppy, no trend |
| AMZN | -22.58 | -0.50 | -27.19 | Volatile reversals |
| MSFT | -4.93 | -0.16 | -23.22 | Weak trend in test period |

### Key Findings
1. **Removing shorts is transformative**: Avg return -3.49% -> +18.13%, avg Sharpe 0.01 -> 0.46
2. **AAPL now passes** — was -8.26% short+long, now +33.71% long-only
3. **GLD goes from good to great** — +37.85% -> +59.26%, fewer trades but all winners
4. **TSLA becomes positive** — +6.19% -> +54.72%, the bullish regimes captured big moves
5. **KO near-passing** with only -8.13% DD — very stable, just needs slightly better entries
6. **Drawdowns still too high on volatile names** — TSLA -41%, AMD -33%, BA -34%
7. **XOM and USO show 0% WR but positive returns** — single large winning trade dominates

### Why Long-Only Works
- Most stocks have a bullish bias over 2Y (2024-2026 was generally bullish)
- The short side was fighting the underlying trend
- Going flat during bearish MOXIE preserves capital instead of actively losing it
- Fewer trades = fewer chances to be wrong

### Remaining Problems
- Drawdowns still brutal on volatile names (no stop loss)
- Very few trades (3-7) — hard to trust statistically
- 0% WR on XOM/USO yet positive returns — fragile, depends on 1 trade

### What to Test Next
- v1.2: Add stop loss to reduce drawdowns
- v1.3: Add SMA50 filter (only enter bullish regime if price > SMA50)
- v1.4: Test on 1H timeframe (Daily MOXIE — faster regime changes)

---

## v1.2 — Dual-TF Exit (Weekly Entry / Daily Exit)
**Date**: 2026-03-21
**Change**: Enter on Weekly MOXIE > 0, exit when Daily MOXIE crosses below 0. Re-enter when Weekly still > 0 AND Daily crosses back above 0.
**Chart**: 1d | **Entry MOXIE HTF**: Weekly | **Exit MOXIE TF**: Daily | **Data**: 2Y | **Symbols**: All 14

### Entry/Exit Rules
| | Rule |
|---|------|
| **Entry Long** | Weekly MOXIE > 0 AND Daily MOXIE crosses above 0 |
| **Entry Short** | DISABLED (long-only) |
| **Exit** | Daily MOXIE crosses below 0 → go flat |
| **Re-Entry** | Weekly MOXIE still > 0 AND Daily MOXIE crosses back above 0 |
| **Stop Loss** | None |
| **Take Profit** | None |
| **SMA Filter** | None |
| **Position Size** | 95% of capital |

### Results (all 14 symbols)
| Metric | v1.0 (L+S) | v1.1 (Long-Only) | v1.2 (Dual-TF Exit) | v1.1→v1.2 Change |
|--------|------------|-------------------|----------------------|------------------|
| **Avg Return** | -3.49% | +18.13% | +15.85% | -2.28% |
| **Avg Win Rate** | 28.4% | 41.6% | 45.3% | +3.7% |
| **Avg Sharpe** | 0.01 | 0.46 | 0.27 | -0.19 |
| **Avg Max Drawdown** | -38.8% | -24.4% | -18.98% | +5.4% better |
| **Avg Exposure** | 99.6% | ~50% | 27.5% | -22.5% less |
| **Passing Validation** | 1/14 | 4/14 | 3/14 | -1 |

### Passing Symbols (Sharpe>1 AND (WR>50 OR PF>1.5) AND DD>-20%)
| Ticker | Return% | Trades | WR | PF | Sharpe | Max DD% | Exposure% |
|--------|---------|--------|-----|------|--------|---------|-----------|
| JNJ | +37.36 | — | — | — | 1.67 | — | — |
| TSLA | +138.44 | — | — | — | 1.55 | — | — |
| AMD | +70.40 | — | — | — | 1.06 | — | — |

### Key Changes from v1.1 → v1.2
1. **TSLA breakthrough**: From near-passing (Sharpe 0.72, DD -41%) to **best performer** (Sharpe 1.55, +138%). Faster daily exits let it capture explosive moves while dodging drawdowns.
2. **Exposure dropped massively**: 27.5% vs ~50% (v1.1) vs 99.6% (v1.0). In market only ~1/4 of the time.
3. **Drawdowns improved**: Avg -18.98% vs -24.4% — approaching acceptable range for more assets.
4. **GLD dropped out**: Was passing in v1.1 (Sharpe 1.27) — daily exit may be too fast for slow-trending gold.
5. **AAPL dropped out**: Was passing in v1.1 (Sharpe 1.06) — same issue, daily exit cuts steady trends too quickly.
6. **AMD still passing**: Volatile stocks benefit from faster exits.
7. **Lower avg return**: +15.85% vs +18.13% — faster exits cut some winning trades short.
8. **Higher win rate**: 45.3% vs 41.6% — cutting losers faster improves WR even if total return drops slightly.

### Observations
- Dual-TF exit is a **volatility filter**: helps volatile stocks (TSLA, AMD) enormously, but hurts clean trending assets (GLD, AAPL)
- The tradeoff is clear: faster exits = less drawdown + higher WR, but also cuts winners short on steady trends
- TSLA going from failing everything to Sharpe 1.55 is the single biggest improvement in the project so far
- Suggests MOXIE works on explosive stocks IF you have a faster exit mechanism
- GLD/AAPL need the slower single-TF exit (v1.1) — they don't need the daily "panic button"

### Verdict: MIXED. Great for volatile stocks, harmful for steady trends. Strategy should be asset-type dependent.

---

## Future Tests (Pending)

| Version | Change | Why |
|---------|--------|-----|
| v1.2a | v1.2 + cash-only intraday data | Test if filtering to cash sessions changes results |
| v1.2b | v1.2 + extended hours intraday data | Compare against cash-only |
| v1.3 | v1.2 + SMA50 filter | Only long when MOXIE > 0 AND price > SMA50. Double confirmation. |
| v1.4 | v1.2 on 1H chart (Daily entry / 15min exit) | Faster regime changes — may help volatile stocks. |
| v1.5 | Short-only test | Test shorts in isolation — does shorting with MOXIE have ANY edge? |
| v1.6 | Long vs Short split analysis | Run long-only and short-only separately, compare capital allocation. |

---

## Summary So Far
| Version | Avg Return | Avg Sharpe | Avg DD | Passing | Key Change |
|---------|-----------|------------|--------|---------|------------|
| v1.0 | -3.49% | 0.01 | -38.8% | 1/14 | Baseline (long+short) |
| v1.1 | +18.13% | 0.46 | -24.4% | 4/14 | Long-only |
| v1.2 | +15.85% | 0.27 | -18.98% | 3/14 | Dual-TF exit (Weekly/Daily) |
| v1.2a | — | — | — | — | + cash-only (pending) |
| v1.2b | — | — | — | — | + extended hours (pending) |
| v1.3 | — | — | — | — | + SMA filter (pending) |
| v1.4 | — | — | — | — | 1H chart (pending) |
| v1.5 | — | — | — | — | Short-only (pending) |
| v1.6 | — | — | — | — | Long vs Short split (pending) |
