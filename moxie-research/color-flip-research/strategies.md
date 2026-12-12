# Moxie Trading Strategies

> **RULE: Never delete strategies. Always append new ones below.**

---

## Strategy 1: "Moxie Zero-Cross Momentum" (Swing Trading)
**Date Added:** 2026-03-19
**Timeframes:** Daily chart (Moxie reads Weekly), 4H chart (Moxie reads Daily)
**Instruments:** Stocks, ETFs, Futures (ES, NQ, CL)

### Setup
1. **Trend Filter:** Moxie HTF is above zero = only longs. Below zero = only shorts.
2. **Entry Trigger:** Wait for a **2D UP** label (fresh zero-line cross from below)
3. **Confirmation:** Moxie color must be GREEN (rising momentum)
4. **Entry:** Enter on the close of the bar that prints the 2D UP trigger
5. **Stop Loss:** Below the most recent swing low (for longs)
6. **Target:** 2:1 risk/reward minimum, or hold until Moxie turns RED

### Exit Rules
- **Primary exit:** Moxie turns RED (momentum fading)
- **Trailing stop:** Move stop to breakeven once 1R profit is reached
- **Hard exit:** If Moxie crosses back below zero (5D DOWN), exit immediately

### Why It Works
- Zero-line cross = HTF momentum shift (weekly or daily depending on chart)
- 2D urgency means you're early in the move
- Green color confirms acceleration, not just a cross

### Short Version (Mirror)
- Same rules, flipped: 2D DOWN trigger, Moxie below zero, RED color for entry
- Stop above recent swing high

---

## Strategy 2: "PowerDot Convergence" (Intraday — 15-Min)
**Date Added:** 2026-03-19
**Timeframes:** 15-min chart only (Moxie reads 2H + 1H in High mode)
**Instruments:** Stocks, Futures (ES, NQ)

### Setup
1. **Context:** Moxie HTF (2H) must be above zero for longs, below zero for shorts
2. **Signal:** PowerDots appear (yellow dots on zero line) — both TFs converging
3. **Direction:** Both Moxie lines must be GREEN (both rising)
4. **Entry:** Enter on the bar AFTER PowerDots appear with both lines green
5. **Stop Loss:** Below the low of the last 3 bars (tight intraday stop)
6. **Target:** First target at 1.5R, runner to 3R

### Exit Rules
- **Quick exit:** Either Moxie line turns RED
- **Profit target hit:** Scale out 50% at 1.5R, trail the rest
- **Time stop:** If no movement after 6 bars (1.5 hours), scratch the trade

### Why It Works
- PowerDots = dual timeframe convergence (2H and 1H agree)
- This is the HIGHEST conviction intraday setup
- Both timeframes rising = strong momentum alignment

### Short Version (Mirror)
- Both lines RED, Moxie below zero, PowerDots appear
- Entry on next bar, stop above last 3 bars high

---

## Strategy 3: "Moxie Color Flip Scalp" (Intraday — 1-Min & 5-Min)
**Date Added:** 2026-03-19
**Timeframes:** 1-min (Moxie reads 5-min), 5-min (Moxie reads 15-min)
**Instruments:** High-liquidity stocks (AAPL, TSLA, NVDA), ES, NQ futures

### Setup
1. **Pre-condition:** Identify the current Moxie bias (above/below zero)
2. **Entry Signal:** Moxie color flips from RED to GREEN while above zero (long) or GREEN to RED while below zero (short)
3. **Confirmation:** The color flip bar must have increasing volume (eyeball check)
4. **Entry:** Market order on the color flip
5. **Stop Loss:** 2-3 ticks below the color-flip bar low (very tight)
6. **Target:** 1:1 to 2:1 scalp

### Exit Rules
- **Immediate exit:** Color flips back against you
- **Profit grab:** Take 1R quickly on scalps
- **No holding:** This is a scalp — in and out within 5-15 bars

### Why It Works
- Color = momentum direction on the higher TF
- When Moxie is above zero AND turns green, you're catching a pullback resumption
- The HTF trend (zero-line bias) protects you from counter-trend scalps

---

## Strategy 4: "Moxie Trend Rider" (Swing — Multi-Day to Multi-Week)
**Date Added:** 2026-03-19
**Timeframes:** Weekly chart (Moxie reads Monthly)
**Instruments:** Stocks, ETFs, Sector ETFs, Commodity futures

### Setup
1. **Weekly Moxie above zero AND green** = strong bullish trend
2. **Drop to Daily:** Wait for a Daily 2D UP trigger (daily Moxie crosses above zero)
3. **Entry:** Buy on the daily close of the 2D UP signal
4. **Position size:** Normal swing size (1-2% risk per trade)
5. **Stop Loss:** Below the weekly swing low

### Exit Rules
- **Hold as long as Weekly Moxie stays above zero**
- **Reduce size:** If Weekly Moxie turns RED but stays above zero (momentum slowing)
- **Full exit:** Weekly Moxie crosses below zero

### Why It Works
- Weekly above zero = major uptrend confirmed
- Daily cross gives you a precise entry within the larger trend
- This is a "zoom in for entry, zoom out for management" approach

---

## Strategy 5: "Moxie Divergence Hunter" (Swing + Intraday)
**Date Added:** 2026-03-19
**Timeframes:** Any (but best on 15-min, 1H, Daily)
**Instruments:** All

### Setup (Bullish Divergence)
1. **Price makes a lower low**
2. **Moxie makes a higher low** (momentum improving despite price drop)
3. **Wait for:** Moxie zero-line cross UP (2D UP trigger)
4. **Entry:** On the 2D UP trigger after divergence is confirmed
5. **Stop Loss:** Below the divergence low

### Setup (Bearish Divergence)
1. **Price makes a higher high**
2. **Moxie makes a lower high**
3. **Wait for:** Moxie zero-line cross DOWN (2D DOWN trigger)
4. **Entry:** Short on the 2D DOWN trigger
5. **Stop Loss:** Above the divergence high

### Why It Works
- Divergence = momentum exhaustion before price confirms
- Waiting for the zero-cross AFTER divergence = confirmation (avoids early divergence traps)
- HTF Moxie divergence is more reliable than current-TF divergence

---

## Timeframe Quick Reference

| Timeframe | Best Strategy | Signal Speed | Hold Time |
|---|---|---|---|
| 1-min | Strategy 3 (Color Flip Scalp) | Fast | 5-15 bars (5-15 min) |
| 5-min | Strategy 3 (Color Flip Scalp) | Fast | 5-15 bars (25-75 min) |
| 15-min | Strategy 2 (PowerDot) | Medium | 6-20 bars (1.5-5 hours) |
| 1-hour | Strategy 1 (Zero-Cross) | Medium | 5-20 bars (5-20 hours) |
| Daily | Strategy 1 or 5 (Zero-Cross / Divergence) | Slow | 5-20 bars (1-4 weeks) |
| Weekly | Strategy 4 (Trend Rider) | Slowest | 4-12 bars (1-3 months) |

---

## Strategy 6: "EMA Cross + Moxie Filter" (Intraday)
**Date Added:** 2026-03-19
**Timeframes:** 5-min chart (Moxie reads 15-min)
**Instruments:** SPY, QQQ, futures
**Session:** Cash only — 8:30 AM to 3:00 PM CST

### Setup (LONG)
1. **Entry:** 8 EMA crosses ABOVE 21 EMA on the 5-min chart
2. **Filter:** Moxie HTF (15-min) must be above zero
3. **Both conditions must be true simultaneously**

### Exit (LONG) — whichever comes FIRST:
1. 8 EMA crosses BELOW 21 EMA (trend reversal)
2. Moxie closes below zero (momentum lost)
3. End of day / 3:00 PM CST (no overnight holds)

### Setup (SHORT)
1. **Entry:** 8 EMA crosses BELOW 21 EMA on the 5-min chart
2. **Filter:** Moxie HTF (15-min) must be below zero
3. **Both conditions must be true simultaneously**

### Exit (SHORT) — whichever comes FIRST:
1. 8 EMA crosses ABOVE 21 EMA
2. Moxie closes above zero
3. End of day / 3:00 PM CST

### Why It Should Work
- EMA cross gives precise entry timing on the execution timeframe
- Moxie above/below zero acts as a higher timeframe trend filter
- Combines price action (EMA) with momentum (Moxie) — two different data points
- EOD exit prevents overnight gap risk
