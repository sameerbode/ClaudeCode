# Strategy Master List

> Single source of truth for all strategy names and results.

---

## SWING STRATEGIES (Daily/Weekly)

### Moxie Swing
- **Chart:** Daily | **Moxie TF:** Weekly
- **Entry:** Weekly Moxie crosses above zero (2D UP) + rising (GREEN)
- **Exit:** Moxie turns RED or crosses below zero
- **Stop:** Swing low of last 10 bars
- **Tested:** SPY, QQQ, AAPL, NVDA, TSLA | 10/15/20 years

---

## INTRADAY STRATEGIES (5-min chart, Moxie on 15-min)

All intraday strategies share the same entry:
> **Entry:** Moxie color flips — RED to GREEN above zero = long, GREEN to RED below zero = short
> **Session:** Cash only 8:30a-3p CST

### Moxie Scalp (Filtered)
- **Exit:** 1:1 R:R target OR color flip back OR stop loss (3-bar low/high) OR 15-bar time stop
- **Filters:** Vol + ATR enabled
- **Result:** 1,547 trades (2020-2026) | 82.6% WR | +165% total PnL | 15 trades in March 2026

### Moxie Scalp (Unfiltered)
- **Exit:** Same as Moxie Scalp Filtered (1:1 target + flip + stop + time stop)
- **Filters:** NONE
- **Result:** More trades because no filters. 40 trades in March 2026. 80% WR, +4.86%

### Moxie Color Flip + EOD (Unfiltered)
- **Exit:** Color flip back OR EOD (3pm CST). No fixed target. No stop loss. No time stop.
- **Filters:** NONE
- **Result:** Lets winners run instead of capping at 1:1. 40 trades in March 2026. 77.5% WR, +5.52%

### Moxie Color Flip + EOD (Filtered) — BEST PERFORMER
- **Exit:** Color flip back OR EOD (3pm CST)
- **Filters:** Vol + ATR enabled
- **Result:** 1,525 trades (2020-2026) | 81.7% WR | **+269% total PnL** | 15 trades in March 2026, +1.34%
- **+63% more profit than Moxie Scalp Filtered with nearly identical drawdown**

### EMA Cross + Moxie
- **Entry:** 8 EMA crosses 21 EMA + Moxie above/below zero as filter
- **Exit:** EMA cross back OR Moxie flips zero OR EOD
- **Result:** Underperformed. 41.5% WR. Not recommended.

---

## COMPARISON TABLE

| Strategy | Filters | Exit Style | March 2026 Trades | WR% | PnL% | 6yr Total PnL |
|----------|---------|------------|-------------------|-----|-------|----------------|
| Moxie Scalp (Filtered) | Vol+ATR | 1:1 target + flip + stop + time stop | 15 | 66.7% | +0.87% | +165% |
| Moxie Scalp (Unfiltered) | None | 1:1 target + flip + stop + time stop | 40 | 80.0% | +4.86% | — |
| Moxie Color Flip + EOD (Unfiltered) | None | Color flip OR EOD | 40 | 77.5% | +5.52% | — |
| **Moxie Color Flip + EOD (Filtered)** | **Vol+ATR** | **Color flip OR EOD** | **15** | **66.7%** | **+1.34%** | **+269%** |
| EMA Cross + Moxie | None | EMA cross + Moxie flip + EOD | — | 41.5% | — | — |
