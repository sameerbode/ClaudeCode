# Indicators Reference

## BX (Box Oscillator)

**Formula:**
```
diff = EMA(close, L1) - EMA(close, L2)
BX   = RSI(diff, L3) - 50
```

**Default parameters:**
- L1 = 5  (fast EMA length)
- L2 = 20 (slow EMA length)
- L3 = 5  (RSI length on the EMA difference)

**Range:** -50 to +50 (centered at 0)

**Interpretation:**
- BX > 0 → Positive (bullish territory)
- BX < 0 → Negative (bearish territory)
- BX increasing vs previous bar → Rising
- BX decreasing vs previous bar → Falling

**HTF bias uses both sign AND slope together:**

Each timeframe's BX has 4 possible states:
| State | Sign   | Slope   | Meaning                        |
|-------|--------|---------|--------------------------------|
| P↑    | BX > 0 | Rising  | Bullish and strengthening      |
| P↓    | BX > 0 | Falling | Bullish but weakening           |
| N↑    | BX < 0 | Rising  | Bearish but recovering          |
| N↓    | BX < 0 | Falling | Bearish and strengthening       |

Weekly × Daily = 16 possible regime combos. Extremes:
- W(P↑) D(P↑) — strongest bull (both positive & rising)
- W(N↓) D(N↓) — strongest bear (both negative & falling)

---

## EMA Cloud (Entry Signal)

**Formula:**
```
fast_ema = EMA(close, fast)
slow_ema = EMA(close, slow)
```

**Pairs tested:**
- 8/21
- 9/44

**Entry rules (stop-and-reverse):**
- Long: fast EMA crosses above slow EMA
- Short: fast EMA crosses below slow EMA
- Execution: next-bar open (strict no-look-ahead)
- EMAs reset per contract (never computed across roll boundaries)
