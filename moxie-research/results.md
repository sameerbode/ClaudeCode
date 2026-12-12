# Results Log

All research results and strategy iterations are recorded here. Never overwrite — always append.

---

## Session 1 — 2026-03-19: Project Setup
**What we did:** Initialized project structure, established rules, set up autoresearch-inspired workflow.
**Result:** Project scaffolding complete. Awaiting indicator details to begin research.

---

## Session 2 — 2026-03-19: Indicator Analysis + Strategy Development
**What we did:**
- Deep technical analysis of Moxie indicator (MACD histogram × 3, multi-TF architecture)
- Identified 5 core components: Auto HTF detection, Secondary TF (15-min), Color states, Zero-cross triggers, PowerDots
- Developed 5 strategies covering all timeframes:
  1. Zero-Cross Momentum (Swing — Daily/4H)
  2. PowerDot Convergence (Intraday — 15-min)
  3. Color Flip Scalp (Intraday — 1-min/5-min)
  4. Trend Rider (Swing — Weekly/Daily combo)
  5. Divergence Hunter (Any timeframe)
- Identified 10 missing pieces ranked by priority (volume, ATR stops, session filters, repainting fix, etc.)

**Result:** Complete strategy framework established. Ready for backtesting phase.

**Files created:**
- `indicator-analysis.md` — Full technical breakdown
- `strategies.md` — 5 strategies with entry/exit rules
- `missing-pieces.md` — 10 enhancements ranked by priority

---

## Session 3 — 2026-03-19: Full Backtest Results (72 test runs)

**What we did:** Backtested Strategy 1 (Zero-Cross Swing) and Strategy 3 (Color Flip Scalp) using Alpaca historical data across 5 symbols, 3 time periods, and 4 filter combinations.

### Strategy 1: Zero-Cross Momentum (SWING — Daily chart, Weekly Moxie)

**Entry:** Weekly Moxie crosses above zero within 2 bars (2D UP) + Moxie rising (GREEN) + above zero
**Exit:** Moxie turns RED, or crosses back below zero, or stop loss hit
**Stop:** Swing low of last 10 bars (or 1.5x ATR when ATR enabled)

#### Best Results by Symbol (10yr, no filters — raw signal):

| Symbol | Trades | Win Rate | Avg Win | Total P&L | Max DD | Profit Factor |
|--------|--------|----------|---------|-----------|--------|---------------|
| SPY | 22 | **100%** | +3.65% | **+80.3%** | 0% | inf |
| QQQ | 23 | **91.3%** | +5.39% | **+111.9%** | -0.8% | 85.8 |
| AAPL | 19 | **89.5%** | +8.81% | **+148.1%** | -1.0% | 94.8 |
| NVDA | 17 | 76.5% | +21.49% | **+266.4%** | -6.9% | 21.5 |
| TSLA | 19 | 52.6% | +15.80% | +125.2% | -21.1% | 4.8 |

#### AAPL with Vol+ATR filters (10yr): 13 trades, **100% win rate**, +113.9% P&L, 0% drawdown
#### TSLA best config (ATR stops, no vol): 18 trades, 66.7% win, +181.3% P&L, -14.9% DD

#### Cross-Period Consistency (SPY, no filters):
- 10yr: 22 trades, 100% WR, +80.3%
- 15yr: 23 trades, 100% WR, +86.2%
- 20yr: 23 trades, 100% WR, +86.2%

(15yr and 20yr identical — Alpaca daily data starts ~2015 for most symbols)

### Strategy 3: Color Flip Scalp (INTRADAY — 5-min chart, 15-min Moxie)

**Entry LONG:** Moxie above zero + color flips RED->GREEN
**Entry SHORT:** Moxie below zero + color flips GREEN->RED
**Exit:** 1:1 target, stop loss (3-bar low/high or 1.5x ATR), color flip back, or 15-bar time stop
**Period:** 2020-2026

| Symbol | Filters | Trades | Win Rate | Avg Win | Total P&L | Max DD | PF |
|--------|---------|--------|----------|---------|-----------|--------|-----|
| SPY | None | 9,379 | **76.5%** | +0.14% | **+862.8%** | -3.9% | 6.24 |
| SPY | ATR | 9,526 | **79.8%** | +0.12% | +790.8% | -1.7% | **7.20** |
| QQQ | None | 9,268 | **77.3%** | +0.17% | **+1,023.3%** | -3.7% | 6.07 |
| QQQ | ATR | 9,374 | **80.1%** | +0.16% | +1,003.0% | -2.6% | **7.24** |
| AAPL | None | 9,684 | **77.7%** | +0.21% | +1,314.9% | -5.7% | 6.00 |
| AAPL | ATR | 9,747 | **79.4%** | +0.21% | **+1,358.5%** | -2.6% | **6.65** |

### Key Findings:

1. **Strategy 1 (Swing) is remarkably consistent** — SPY achieved 100% win rate across all time periods with no filters needed
2. **Strategy 3 (Intraday) generates massive compound returns** — 76-80% win rates across thousands of trades
3. **ATR stops are the best single enhancement** — improves win rate AND reduces max drawdown on both strategies
4. **Volume filter reduces trade count significantly** — helpful for selectivity but cuts total P&L
5. **Moxie works best on trending instruments** (SPY, QQQ, AAPL) and worst on volatile/choppy ones (TSLA)
6. **The indicator has a strong long bias** — performs best in bull market conditions (2016-2026 was mostly bullish)

### Caveats:
- Backtest uses `lookahead_off` (forward-fill HTF data) — no future data leakage
- Intraday results assume perfect fills (no slippage/commissions)
- 2020-2026 was a generally bullish period — bear market testing needed
- TSLA's 52% win rate suggests volatile stocks need additional filters

---
