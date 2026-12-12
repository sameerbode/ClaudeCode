# Moxie Indicator — Deep Technical Analysis

## What Moxie Is

Moxie is a **multi-timeframe MACD histogram** indicator with several unique enhancements:

### Core Formula
```
macdLine = EMA(close, 12) - EMA(close, 26)
signalLine = EMA(macdLine, 9)
Moxie = (macdLine - signalLine) × 3
```

This is the standard MACD histogram **multiplied by 3** for visual amplification. The key differentiator is NOT the formula — it's the **multi-timeframe architecture**.

---

## Component Breakdown

### 1. Auto Higher Timeframe Detection (mTF — Main Timeframe)

Moxie automatically calculates on a **higher timeframe** relative to your chart:

| Your Chart TF | Moxie Calculates On (mTF) |
|---|---|
| 1-min | 5-min |
| 5-min | 15-min |
| 15-min | 2-hour (High mode) / 1-hour (Low mode) |
| 1-hour | Daily |
| Daily | Weekly |
| Weekly | Monthly |

**Why this matters:** You're seeing the momentum of the timeframe ABOVE you. This gives you the "trend of the bigger picture" while trading on your execution timeframe.

### 2. Secondary Timeframe (sTF) — 15-Min Only

On the 15-min chart specifically, a second Moxie line is plotted:

| 15-Min Moxie Mode | mTF (Main) | sTF (Secondary) |
|---|---|---|
| High | 2-hour | 1-hour |
| Low | 1-hour | 30-min |

This dual-line setup on 15-min is a deliberate design choice — the 15-min is treated as a **key decision timeframe**.

### 3. Moxie Color States

- **Green (dark green #006400):** Moxie value is RISING (current > previous)
- **Red:** Moxie value is FALLING (current < previous)

This is NOT about above/below zero — it's about the **direction of momentum change**.

### 4. Zero-Line Crosses & Trigger System

The trigger system fires when Moxie crosses the zero line:

- **triggerUp:** Moxie crosses from negative to positive (bullish momentum shift)
- **triggerDown:** Moxie crosses from positive to negative (bearish momentum shift)

Then urgency labels:
- **2D UP/DOWN:** Cross happened within the last 2 bars (FRESH signal)
- **5D UP/DOWN:** Cross happened within the last 5 bars (still active but aging)

### 5. PowerDots (15-Min Exclusive)

Yellow dots appear on the zero line when:
- You're on the 15-min chart
- The main Moxie (mTF) and secondary Moxie (sTF) are within `proximityPercent` of each other

**What this means:** Both timeframes agree on momentum magnitude — **convergence signal**. When two timeframes align, the move has higher conviction.

---

## Signal Hierarchy (Most to Least Powerful)

1. **Zero-line cross + PowerDots + Green color** = Strongest signal (multi-TF alignment + fresh cross + rising momentum)
2. **2D UP/DOWN trigger** = Fresh directional shift, high urgency
3. **5D UP/DOWN trigger** = Confirmed direction, moderate urgency
4. **Color change (red→green or green→red)** = Momentum shift within existing trend
5. **PowerDots alone** = Convergence without directional change

---

## Strengths of the Design

1. **Built-in multi-timeframe analysis** — no need to flip between charts
2. **Zero-line as trend filter** — above zero = bullish bias, below = bearish bias
3. **Trigger urgency system** — distinguishes fresh vs. aging signals
4. **15-min gets special treatment** — recognized as key intraday decision TF
5. **PowerDots convergence** — unique dual-TF agreement detection

## Inherent Limitations

1. **MACD-based = lagging** — all EMA-based indicators lag price
2. **No volume consideration** — momentum without volume context
3. **No volatility filter** — treats all market conditions equally
4. **No divergence detection** — price/Moxie divergences not built in
5. **No overbought/oversold levels** — unbounded oscillator
6. **Single source (close)** — doesn't consider OHLC dynamics
7. **Lookahead enabled** — `barmerge.lookahead_on` means it repaints on live bars (fine for direction, risky for exact entries)
