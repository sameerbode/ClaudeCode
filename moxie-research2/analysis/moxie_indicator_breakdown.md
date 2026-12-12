# MOXIE Indicator — Full Breakdown

## 1. Core Formula

MOXIE is a **scaled MACD histogram computed on a higher timeframe (HTF)**.

```
MACD Line   = EMA(close, 12) - EMA(close, 26)
Signal Line = EMA(MACD Line, 9)
MOXIE       = (MACD Line - Signal Line) × 3
```

The `× 3` amplifies the histogram, making divergences between MACD and signal more visually pronounced. This is the **only** calculation — everything else is about *which timeframe* it's calculated on and *how the value is displayed*.

## 2. Multi-Timeframe Architecture

MOXIE doesn't run on the chart's timeframe. It auto-selects a **higher timeframe (HTF)** based on what you're viewing:

| Chart TF | Main Moxie TF (mTF) | Alt Moxie TF (sTF) | Notes |
|----------|---------------------|---------------------|-------|
| 1m       | 5m                  | 5m                  | 5× higher |
| 5m       | 15m                 | 15m                 | 3× higher |
| 15m (High)| **2H**             | **1H**              | 8× / 4× higher |
| 15m (Low) | **1H**             | **30m**             | 4× / 2× higher |
| 1H       | Daily               | Daily               | ~6.5× higher |
| Daily    | Weekly              | Weekly              | 5× higher |
| Weekly   | Monthly             | Monthly             | ~4× higher |

**Key insight**: On the 15-min chart, you get TWO moxie lines (main + alt), controlled by the "High/Low" mode. This is the only timeframe with dual readings.

## 3. Components Explained

### 3a. Main Moxie Line (all timeframes)
- HTF MACD histogram × 3
- **Green** when rising (val > val[1]) — momentum accelerating
- **Red** when falling (val < val[1]) — momentum decelerating
- Color tells you **direction of momentum change**, not whether momentum is positive/negative

### 3b. Alternate Moxie Line (15-min only)
- Same formula but on a *lower* HTF (sTF)
- Gives a faster-reacting momentum read alongside the main
- Only visible on 15m charts

### 3c. PowerDots (15-min only)
- Yellow dots on the zero line
- Appear when: `|moxieHTF - moxie15Alt| / highest(moxieHTF, 100) < proximityPercent`
- Meaning: **the two moxie timeframes are converging** — both momentum readings agree
- This is a **confluence signal** — when fast and slow momentum align, moves tend to be stronger

### 3d. Zero-Line Triggers
- **triggerUp**: Moxie crosses above zero (bullish momentum shift)
- **triggerDown**: Moxie crosses below zero (bearish momentum shift)
- **2D UP/DOWN**: Within 2 bars of the trigger (strong/fresh signal)
- **5D UP/DOWN**: Within 5 bars of the trigger (signal still active but aging)

### 3e. Background Colors
- Bright green: 2D UP (fresh bullish)
- Dark green: 5D UP (aging bullish)
- Bright red: 2D DOWN (fresh bearish)
- Dark red: 5D DOWN (aging bearish)
- Gray: No active trigger

## 4. Relationship with Price

Since MOXIE = scaled MACD histogram on HTF:

| MOXIE State | Price Behavior |
|-------------|---------------|
| Above zero & rising (green) | Strong uptrend — HTF momentum accelerating up |
| Above zero & falling (red) | Uptrend weakening — price may still rise but momentum fading |
| Below zero & falling (red) | Strong downtrend — HTF momentum accelerating down |
| Below zero & rising (green) | Downtrend weakening — potential reversal brewing |
| Crossing above zero | **Bullish regime change** — HTF trend turning up |
| Crossing below zero | **Bearish regime change** — HTF trend turning down |

### Divergences with Price
- **Bullish divergence**: Price makes lower low, MOXIE makes higher low → reversal likely
- **Bearish divergence**: Price makes higher high, MOXIE makes lower high → top forming

## 5. Relationship with 50 SMA

The 50 SMA is a widely-watched trend filter. Here's how MOXIE interacts:

| MOXIE | Price vs 50 SMA | Interpretation |
|-------|-----------------|----------------|
| Above zero + rising | Price above 50 SMA | **Full bull** — trend and momentum aligned |
| Above zero + rising | Price below 50 SMA | Momentum turning but price hasn't caught up — early entry potential |
| Above zero + falling | Price above 50 SMA | Trend intact but losing steam — tighten stops |
| Below zero + falling | Price below 50 SMA | **Full bear** — trend and momentum aligned down |
| Below zero + rising | Price below 50 SMA | Momentum recovering, potential bottom |
| Zero cross UP | Price near 50 SMA | **High-probability long** — momentum + mean reversion align |
| Zero cross DOWN | Price near 50 SMA | **High-probability short** — momentum + mean reversion align |

**Key relationship**: MOXIE zero-crosses that happen when price is near the 50 SMA tend to produce the strongest, cleanest moves because you get both momentum shift AND price structure alignment.

## 6. The Repainting Problem ⚠️

### What's happening
```pine
lookahead=barmerge.lookahead_on
```

This is the critical flag. It means:
- **On historical bars**: MOXIE uses the **final closed value** of the HTF bar, even for chart bars that occurred *before* the HTF bar closed
- **On live bars**: MOXIE shows the **current incomplete** HTF value, which changes with every tick

### What this means for backtesting
1. **Historical chart looks perfect** — every signal appears at the "right" moment because it uses the final HTF close value retroactively
2. **In real-time**, the value fluctuates until the HTF bar closes
3. A signal that appears at bar 5 of a 15-bar HTF candle might disappear by bar 15

### Example
On a 15m chart with 2H moxie (mTF="120"):
- The 2H candle covers eight 15m bars
- On bar 1 of the 2H candle, MOXIE shows the *final* 2H value (historically) but the *incomplete* 2H value (live)
- A zero-cross signal on bar 1 might not actually exist when the 2H candle closes

### Backtesting Solution
**We must only evaluate MOXIE signals at HTF bar boundaries.** In our Python backtest:
- Calculate MOXIE on the HTF timeframe natively
- Only generate signals when a HTF bar closes
- Map those signals to the lower timeframe for execution
- This eliminates lookahead bias entirely

## 7. Signal Summary

| Signal | Type | Strength | Condition |
|--------|------|----------|-----------|
| Zero cross UP | Trend change | High | moxie crosses 0 upward |
| Zero cross DOWN | Trend change | High | moxie crosses 0 downward |
| 2D UP | Entry window | Highest | Within 2 bars of cross up |
| 5D UP | Entry window | Medium | Within 5 bars of cross up |
| 2D DOWN | Exit/short window | Highest | Within 2 bars of cross down |
| 5D DOWN | Exit/short window | Medium | Within 5 bars of cross down |
| PowerDots | Confluence | Very High | Both moxie lines converge (15m only) |
| Green → Red (above zero) | Warning | Medium | Momentum fading in uptrend |
| Red → Green (below zero) | Early reversal | Medium | Momentum building for potential reversal |
| Bullish divergence | Reversal | High | Price lower low + MOXIE higher low |
| Bearish divergence | Reversal | High | Price higher high + MOXIE lower high |
