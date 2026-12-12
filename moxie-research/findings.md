# Price Action Research Findings

## Study 1: MA Bounce/Break Analysis — SPY / ES / SPX 5-min Intraday

**Data**: 5-min bars, cash session only (8:30-3:00 CST), ~3 months (2025-12-23 to 2026-03-20)
**Source**: yfinance (SPY 4,470 bars, ES 3,728 bars, SPX 4,470 bars)
**Method**: Touch = price within 0.05% of MA. Outcome measured over next 6 bars (30 min). No lookahead.
**Script**: `ma-price-analysis.py`

---

### Cross-Instrument Comparison — Bounce Rates (Overall)

| MA | SPY | ES | SPX |
|---|---|---|---|
| 9 EMA | 59.0% (547) | 60.5% (446) | 59.4% (547) |
| 20 EMA | 62.6% (398) | 66.2% (317) | 60.3% (395) |
| 50 SMA | 61.7% (206) | 64.0% (161) | 59.6% (213) |
| VWAP | 62.3% (247) | 66.8% (193) | 64.6% (268) |

**Takeaway**: Bounce rates are consistent across SPY/ES/SPX (59-67%). ES tends to have slightly higher bounce rates. All MAs bounce more than they break.

---

### Key Scenario: 20 EMA Resistance in Downtrend

| Instrument | Bounce Rate | Events |
|---|---|---|
| SPY | 71.9% | 128 |
| ES | **72.9%** | 96 |
| SPX | 68.0% | 122 |

**Takeaway**: When price approaches the 20 EMA from below while the 20 EMA is sloping down, it gets rejected ~70-73% of the time. This is the single strongest MA-based signal across all three instruments.

---

### VWAP Mean Reversion (Extended >1 Std Dev)

| Direction | SPY | ES | SPX |
|---|---|---|---|
| Extended above -> reverted (30 min) | 86.9% (647) | 86.3% (614) | 86.6% (545) |
| Extended below -> reverted (30 min) | 86.8% (612) | 85.7% (510) | 87.0% (623) |

**Takeaway**: ~87% reversion rate is nearly identical across all instruments. When price gets >1 std from VWAP, it reverts within 30 min. Very high probability but need to measure actual trade R:R.

---

### First Touch of Day (Bounce Rate)

| MA | SPY | ES | SPX |
|---|---|---|---|
| 9 EMA | 69.5% (59 days) | 71.4% (49) | 72.9% (59) |
| 20 EMA | **84.5%** (58) | **87.8%** (49) | **88.1%** (59) |
| VWAP | 71.7% (53) | 78.3% (46) | 66.7% (54) |

**Takeaway**: First touch of 20 EMA is the strongest day-level signal: 84-88% bounce rate across all three instruments. This is remarkably consistent and the single best finding so far.

---

### Bounce Move Quality (SPY, representative)

| MA | Avg Favorable | Avg Adverse | Ratio |
|---|---|---|---|
| 9 EMA bounce | +0.204% | -0.093% | 2.2:1 |
| 20 EMA bounce | +0.213% | -0.092% | 2.3:1 |
| 50 SMA bounce | +0.241% | -0.068% | 3.5:1 |
| VWAP bounce | +0.218% | -0.093% | 2.3:1 |

**Takeaway**: 50 SMA bounces have best risk/reward (3.5:1). All bounces are at least 2:1 favorable.

---

### VWAP Position Stats

| Stat | SPY | ES | SPX |
|---|---|---|---|
| Above VWAP | 52.8% | 53.6% | 50.7% |
| Mean distance | +0.009% | +0.017% | -0.003% |
| Std dev | 0.273% | 0.295% | 0.266% |
| Max above | +1.53% | +1.57% | +1.59% |
| Max below | -0.95% | -0.96% | -1.05% |

---

## Top Findings (Ranked by Potential Edge)

### 1. First Touch of 20 EMA — 85-88% bounce rate
The first time price reaches the 20 EMA each day, it bounces 85-88% across SPY/ES/SPX. Avg favorable move ~0.20%. Confirmed across all 3 instruments. Sample: 49-59 days each.

### 2. VWAP Mean Reversion — 86-87% revert rate
When price extends >1 std from VWAP, it reverts within 30 min ~87% of the time. Identical across all instruments. Large samples (500-650 events each).

### 3. 20 EMA Resistance in Downtrend — 68-73% bounce rate
When price approaches 20 EMA from below while MA slopes down, rejected 68-73%. Strongest on ES (72.9%). 96-128 events per instrument.

### 4. 50 SMA Bounces Have Best R:R — 3.5:1
While bounce rate is similar to other MAs (~60-64%), the favorable/adverse ratio after a 50 SMA bounce is 3.5:1 vs 2.2:1 for 9 EMA.

---

## Instruments Tested

- [x] SPY (S&P 500 ETF) — yfinance, 5-min, ~3 months
- [x] ES (E-mini S&P 500 futures) — yfinance, 5-min, ~3 months
- [x] SPX (S&P 500 index) — yfinance, 5-min, ~3 months

---

## Study 2: Strategy Backtests — SPY & ES

**Script**: `ma-strategy-backtest.py`
**Rules**: Next-bar-open entry, no lookahead, cash session 8:30-3:00 CST, EOD exit at 2:55 PM

### Strategy 1: First Touch of 20 EMA Bounce

Entry on first daily touch of 20 EMA (within 0.05%), bounce direction. Stop 0.15%, target 0.20%.

| Metric | SPY | ES |
|---|---|---|
| Total trades | 57 | 48 |
| Win rate | 49.1% | 50.0% |
| Total P&L | +$9.68/share | +$83.36/contract |
| Avg P&L/trade | +$0.17 | +$1.74 |
| Profit factor | 1.34 | 1.35 |
| Max drawdown | -$5.25 | -$52.41 |
| Avg winner | +$1.37 | +$13.33 |
| Avg loser | -$0.99 | -$10.28 |

**Verdict**: Profitable on both instruments. ~50% WR but winners are bigger than losers (1.37:0.99 = 1.38:1 R:R). Profit factor 1.34-1.35 is modest but real. SHORT side slightly better (52-55% WR) than LONG (46-47%).

### Strategy 2: VWAP Mean Reversion

Fade when price extends >1 std from VWAP. Stop 0.20%, target = back within 0.3 std of VWAP.

| Metric | SPY | ES |
|---|---|---|
| Total trades | 209 | 171 |
| Win rate | 49.3% | 50.3% |
| Total P&L | +$1.94/share | +$408.71/contract |
| Avg P&L/trade | +$0.01 | +$2.39 |
| Profit factor | 1.01 | 1.36 |
| Max drawdown | -$12.32 | -$100.30 |

**Verdict**: Barely profitable on SPY (PF 1.01), better on ES (PF 1.36). SHORT side outperforms LONG on both (55-57% WR short vs 43-45% long). The 87% reversion rate from Study 1 doesn't translate to 87% WR because the stop gets hit before reversion completes.

### Strategy 3: 20 EMA Resistance Short (Downtrend)

Short when price touches 20 EMA from below while MA slopes down. Stop 0.15%, target 0.25%.

| Metric | SPY | ES |
|---|---|---|
| Total trades | 103 | 85 |
| Win rate | 41.7% | 41.2% |
| Total P&L | +$1.77/share | -$1.78/contract |
| Avg P&L/trade | +$0.02 | -$0.02 |
| Profit factor | 1.03 | 1.00 |
| Max drawdown | -$12.49 | -$149.24 |

**Verdict**: Essentially breakeven on both. 42% WR with 0.25% target needs higher win rate. The 72% bounce rate from Study 1 doesn't survive tight stops.

### Key Learnings from Strategy Testing

1. **First Touch of 20 EMA is the only viable standalone strategy** — consistent PF 1.34-1.35 on both SPY and ES.
2. **High observation rates don't equal high win rates** — 87% VWAP reversion and 72% 20 EMA resistance shrink dramatically when you add realistic stops.
3. **Stop placement matters more than signal quality** — the 0.15% stop is too tight for the volatility of these levels. Need to optimize stop/target ratios.
4. **SHORT side outperforms LONG** in all three strategies — market structure in this period favored shorts.
5. **ES results scale linearly with SPY** — confirms same underlying, multiplied by ~10x.

---

## Study 3: 8/21 EMA Cross Daily Swing Strategy

**Script**: `ema-cross-daily-backtest.py`
**Data**: Daily bars, 5 years (2022-01 to 2026-03), SPY / ES / QQQ
**Entry**: 8 EMA crosses 21 EMA. LONG on cross up, SHORT on cross down.
**Exit**: Opposite cross.
**Filters tested**: Unfiltered, 50 SMA direction, 50 + 200 SMA direction.

### Cross-Instrument Comparison

| Mode | SPY PF | ES PF | QQQ PF | SPY Total | ES Total | QQQ Total |
|---|---|---|---|---|---|---|
| Unfiltered | 1.57 | 1.36 | 1.36 | +35.1% | +27.3% | +33.1% |
| 50 SMA filtered | 1.27 | 0.82 | 1.22 | +17.7% | -3.5% | +23.3% |
| 50+200 SMA filtered | **1.85** | 0.95 | **1.45** | +19.9% | +2.0% | +23.5% |

### Key Details (Best mode per instrument)

**SPY — 50+200 SMA filtered (PF 1.85)**
- 16 trades, 31% WR, avg winner +7.24%, avg loser -1.49%, avg hold 48 days
- LONG side dominant: +24.8% total. SHORT barely used (2 trades, both losers)
- Max drawdown -$46. Best trade: +16.61% (Nov 2023 - Apr 2024)

**QQQ — 50+200 SMA filtered (PF 1.45)**
- 18 trades, 33% WR, avg winner +10.06%, avg loser -3.08%, avg hold 43 days
- LONG side dominant: +27.2% total. SHORT: -3.7%
- Max drawdown -$68. Best trade: +20.26% (Mar - Aug 2023)

**ES — Unfiltered best (PF 1.36)**
- 39 trades, 33% WR, +27.3%, avg hold 39 days
- 50 SMA filter actually HURTS ES (PF drops to 0.82) — shorts below 50 SMA keep losing

### Key Findings

1. **Low win rate, big winners**: All modes show ~30-35% WR but winners are 3-5x larger than losers. This is a trend-following profile — you lose often but win big.
2. **50+200 SMA filter helps SPY/QQQ**: Improves PF from 1.57 to 1.85 (SPY) and 1.36 to 1.45 (QQQ) by filtering out bad trades.
3. **Shorts mostly lose**: Across all instruments, the SHORT side is negative or barely positive. The long-term upward bias of equities makes shorting EMA crosses unprofitable.
4. **LONG-only with 50+200 filter is the real edge**: SPY longs with 50+200 filter: 14 trades, 36% WR, +24.8% over 4 years.
5. **Doesn't beat buy-and-hold**: SPY B&H +43.6% vs best strategy +19.9%. QQQ B&H +50.6% vs +23.5%. But the strategy is OUT of the market most of the time (avg hold 48 days = ~25% time invested).
6. **Risk-adjusted may be better**: 19.9% return on 25% time invested = much less drawdown exposure than B&H.

### Buy & Hold Comparison

| Instrument | B&H Return | Best Strategy Return | Strategy Time in Market |
|---|---|---|---|
| SPY | +43.6% | +19.9% (50+200) | ~25% |
| ES | +37.7% | +27.3% (unfiltered) | ~30% |
| QQQ | +50.6% | +23.5% (50+200) | ~25% |

---

## Study 4: 8/21 EMA Cross Intraday (5-min) vs Moxie

**Script**: `ema-cross-intraday-backtest.py`
**Data**: 5-min bars, cash session 8:30-3:00 CST, ~3 months
**Entry**: 8 EMA crosses 21 EMA, next bar open. Exit on opposite cross or EOD.

### Results

| Strategy | Trades | WR | P&L $ | P&L % | PF |
|---|---|---|---|---|---|
| **8/21 EMA Cross (5-min)** | | | | | |
| SPY Unfiltered | 195 | 38.5% | +$12.86 | +1.88% | 1.10 |
| SPY 50 SMA filtered | 147 | 40.1% | +$9.82 | +1.46% | 1.10 |
| ES Unfiltered | 157 | 42.0% | +$311 | +4.53% | 1.27 |
| ES 50 SMA filtered | 114 | 44.7% | +$285 | +4.18% | 1.33 |
| ES Long only + 50 SMA | 52 | 40.4% | +$140 | +2.10% | 1.34 |
| SPX 50 SMA filtered | 145 | 40.7% | +$237 | +3.50% | 1.24 |
| **Moxie Color Flip (5-min)** | | | | | |
| Moxie REPAINT (FAKE) | 404 | 83.9% | +$812 | N/A | N/A |
| Moxie CONFIRMED (honest) | 201 | 44.0% | +$34 | N/A | N/A |
| Moxie DEVELOPING (reality) | 5,681 | 36.8% | -$49 | N/A | N/A |
| **First Touch 20 EMA** | | | | | |
| SPY | 57 | 49.1% | +$9.68 | +1.47% | 1.34 |
| ES | 48 | 50.0% | +$83 | +1.25% | 1.35 |

### Key Findings

1. **8/21 EMA Cross beats Moxie on every honest metric.** EMA Cross PF 1.10-1.34 vs Moxie confirmed +$34 barely, Moxie developing loses money.
2. **50 SMA filter improves results** — ES goes from PF 1.27 to 1.33 with filter.
3. **EOD exits are where the money is** — Cross exits lose money (23-29% WR), but EOD exits are 80-87% WR. The strategy profits by catching trends that run into close.
4. **Shorts outperform longs intraday** — opposite of daily. SHORT side: 42-48% WR. LONG side: 34-40% WR. Likely because the test period (Dec 2025 - Mar 2026) was bearish.
5. **Long-only doesn't work intraday** — SPY and SPX long-only are breakeven/negative. Need both directions intraday.
6. **ES is the best instrument** for this strategy — higher PF, more dollar P&L per trade.

### Strategy Ranking (All Time Honest Results)

| Rank | Strategy | Best PF | Notes |
|---|---|---|---|
| 1 | First Touch 20 EMA (intraday) | 1.34-1.35 | Fewest trades, best R:R |
| 2 | 8/21 EMA Cross Daily (50+200 filter) | 1.45-1.85 | Swing, ~25% time in market |
| 3 | 8/21 EMA Cross 5-min (50 SMA filter) | 1.10-1.34 | Many trades, modest edge |
| 4 | Moxie Confirmed | N/A | Barely positive (+$34) |
| 5 | Moxie Developing (reality) | N/A | Loses money |

---

## Next Steps

- Test LONG-ONLY daily version (shorts lose on daily)
- Add stop losses to daily strategy
- Test trailing stops to ride winners longer
- Combine daily EMA cross (direction) + intraday first-touch-of-20-EMA (entry timing)
- Optimize stop/target for intraday EMA cross
- Test on more instruments (QQQ/NQ, IWM)
