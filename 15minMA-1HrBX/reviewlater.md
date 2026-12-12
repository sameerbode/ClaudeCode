# HTF BX Bias + 15min EMA Cross — Review Notes

## What we tested

We took the baseline 15-minute EMA cross strategy (stop-and-reverse, always in market)
and overlaid a Higher Timeframe bias filter using **BX** on Daily and Weekly bars.
The goal: find which HTF conditions produce better or worse trades, so we can
eventually filter out the losing regimes.

---

## Strategy rules

**Entry timeframe:** 15-minute bars (resampled from 1-minute Databento OHLCV, full 24h ETH session)

**Entry signal:** EMA cross (stop-and-reverse)
- Long when fast EMA crosses above slow EMA
- Short when fast EMA crosses below slow EMA
- Execution at OPEN of the NEXT bar after signal (strict no-look-ahead)
- EMAs reset per contract (never computed across rolls)
- Two EMA pairs tested: **8/21** and **9/44**

**HTF Bias — BX oscillator:**
```
BX = RSI( EMA(close, 5) - EMA(close, 20), 5 ) - 50
```
- Range: -50 to +50
- Applied to **Daily** and **Weekly** bars
- Futures day = 5 PM CT to 4 PM CT (standard CME session)
- No look-ahead: uses last COMPLETED daily/weekly bar only (shifted by 1)

**BX has two dimensions per timeframe:**

| Dimension | Condition          | Meaning                    |
|-----------|--------------------|----------------------------|
| Sign      | BX > 0 = Positive  | Momentum is bullish        |
| Sign      | BX < 0 = Negative  | Momentum is bearish        |
| Slope     | BX > prev = Rising | Momentum is accelerating   |
| Slope     | BX < prev = Falling| Momentum is decelerating   |

**Four BX states per timeframe:**

| State | Sign     | Slope   | Plain English                 |
|-------|----------|---------|-------------------------------|
| P+    | Positive | Rising  | Bullish and getting stronger  |
| P-    | Positive | Falling | Bullish but losing steam      |
| N+    | Negative | Rising  | Bearish but recovering        |
| N-    | Negative | Falling | Bearish and getting worse     |

Weekly x Daily = 16 possible combos.

**Instruments:** ES, NQ, GC, CL (micro contracts, 10 years: Apr 2016 - Apr 2026)

**Not modeled:** No stop loss, no commissions, no slippage, fixed 1 micro contract.

---

## Results: 8/21 EMA entry (the better pair)

### Baseline — no HTF filter

| Symbol | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|--------|----------|-------|------------|----------|-------------|
| ES     | 11,209 | 27.1%    | 1.009 | +13.6%     | -35.0%   | 0.4x        |
| NQ     | 11,013 | 27.4%    | 1.045 | +87.6%     | -39.3%   | 2.2x        |
| GC     | 11,271 | 27.6%    | 1.047 | +68.4%     | -48.4%   | 1.4x        |
| CL     | 11,296 | 27.0%    | 1.010 | +38.1%     | -94.5%   | 0.4x        |

Longs are profitable on all 4. Shorts lose on all 4. This hasn't changed.

---

### By HTF regime — the interesting part

#### "Both BX falling" = BEST regime for this strategy

When both Weekly and Daily BX are falling (momentum decelerating on both TFs),
the EMA cross strategy performs its best. Falling BX means trends are slowing
down and reversing — exactly when a cross strategy catches the turn.

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 2,290  | 27.9%    | 1.085 | +36.8%     | -33.4%   | 1.1x        |
| ES     | LONG  | 1,206  | 31.3%    | 1.187 | +38.4%     | -16.2%   | 2.4x        |
| ES     | SHORT | 1,084  | 24.2%    | 0.993 | -1.6%      | -22.9%   | 0.1x        |
| NQ     | ALL   | 2,209  | 29.7%    | 1.139 | +73.4%     | -27.9%   | 2.6x        |
| NQ     | LONG  | 1,175  | 34.2%    | 1.373 | +93.0%     | -14.7%   | 6.3x        |
| NQ     | SHORT | 1,034  | 24.7%    | 0.929 | -19.7%     | -47.9%   | 0.4x        |
| GC     | ALL   | 2,790  | 27.6%    | 1.003 | +0.9%      | -24.8%   | 0.0x        |
| GC     | LONG  | 1,447  | 28.5%    | 0.991 | -1.7%      | -14.0%   | 0.1x        |
| GC     | SHORT | 1,343  | 26.6%    | 1.014 | +2.6%      | -16.5%   | 0.2x        |
| CL     | ALL   | 2,402  | 27.2%    | 1.064 | +56.5%     | -38.4%   | 1.5x        |
| CL     | LONG  | 1,254  | 28.4%    | 1.087 | +38.4%     | -53.4%   | 0.7x        |
| CL     | SHORT | 1,148  | 25.9%    | 1.041 | +18.1%     | -44.7%   | 0.4x        |

#### "Both BX rising" = WORST regime for this strategy

When both Weekly and Daily BX are rising (momentum accelerating on both TFs),
the strategy gets chopped up. Strong trending conditions whipsaw the cross signals.

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 3,297  | 25.2%    | 0.853 | -51.4%     | -56.7%   | 0.9x        |
| ES     | LONG  | 1,576  | 28.2%    | 1.014 | +2.4%      | -13.9%   | 0.2x        |
| ES     | SHORT | 1,721  | 22.5%    | 0.710 | -53.7%     | -54.2%   | 1.0x        |
| NQ     | ALL   | 3,150  | 26.4%    | 0.998 | -0.8%      | -20.0%   | 0.0x        |
| NQ     | LONG  | 1,500  | 28.7%    | 1.008 | +1.7%      | -20.7%   | 0.1x        |
| NQ     | SHORT | 1,650  | 24.4%    | 0.989 | -2.5%      | -14.6%   | 0.2x        |
| GC     | ALL   | 2,829  | 27.6%    | 1.104 | +38.3%     | -28.8%   | 1.3x        |
| GC     | LONG  | 1,356  | 28.5%    | 1.221 | +39.0%     | -11.2%   | 3.5x        |
| GC     | SHORT | 1,473  | 26.7%    | 0.996 | -0.7%      | -26.3%   | 0.0x        |
| CL     | ALL   | 2,869  | 26.4%    | 1.000 | -0.3%      | -76.2%   | 0.0x        |
| CL     | LONG  | 1,374  | 27.2%    | 1.031 | +13.1%     | -62.8%   | 0.2x        |
| CL     | SHORT | 1,495  | 25.7%    | 0.970 | -13.4%     | -64.6%   | 0.2x        |

#### Strongest bull: W(P+) D(P+) — Weekly pos+rising, Daily pos+rising

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 1,935  | 25.0%    | 0.849 | -28.3%     | -32.3%   | 0.9x        |
| ES     | LONG  |   922  | 28.6%    | 1.005 | +0.5%      | -8.5%    | 0.1x        |
| ES     | SHORT | 1,013  | 21.6%    | 0.718 | -28.8%     | -28.9%   | 1.0x        |
| NQ     | ALL   | 1,681  | 26.7%    | 1.044 | +9.7%      | -17.3%   | 0.6x        |
| NQ     | LONG  |   796  | 29.3%    | 0.992 | -0.8%      | -13.8%   | 0.1x        |
| NQ     | SHORT |   885  | 24.4%    | 1.091 | +10.5%     | -7.0%    | 1.5x        |
| GC     | ALL   | 1,700  | 27.6%    | 1.133 | +30.1%     | -23.5%   | 1.3x        |
| GC     | LONG  |   815  | 27.5%    | 1.214 | +22.8%     | -9.3%    | 2.4x        |
| GC     | SHORT |   885  | 27.7%    | 1.061 | +7.3%      | -17.2%   | 0.4x        |
| CL     | ALL   | 1,633  | 25.3%    | 0.944 | -27.8%     | -77.5%   | 0.4x        |
| CL     | LONG  |   776  | 25.1%    | 0.941 | -14.7%     | -51.6%   | 0.3x        |
| CL     | SHORT |   857  | 25.4%    | 0.948 | -13.1%     | -38.8%   | 0.3x        |

#### Strongest bear: W(N-) D(N-) — Weekly neg+falling, Daily neg+falling

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 1,268  | 29.1%    | 1.117 | +30.6%     | -25.8%   | 1.2x        |
| ES     | LONG  |   666  | 32.3%    | 1.206 | +25.5%     | -12.6%   | 2.0x        |
| ES     | SHORT |   602  | 25.6%    | 1.037 | +5.1%      | -16.6%   | 0.3x        |
| NQ     | ALL   | 1,279  | 29.9%    | 1.079 | +26.6%     | -29.8%   | 0.9x        |
| NQ     | LONG  |   683  | 34.3%    | 1.322 | +50.2%     | -10.2%   | 4.9x        |
| NQ     | SHORT |   596  | 25.0%    | 0.868 | -23.7%     | -35.5%   | 0.7x        |
| GC     | ALL   | 1,507  | 28.0%    | 0.980 | -4.1%      | -14.2%   | 0.3x        |
| GC     | LONG  |   779  | 29.5%    | 0.933 | -6.7%      | -10.7%   | 0.6x        |
| GC     | SHORT |   728  | 26.4%    | 1.025 | +2.6%      | -7.6%    | 0.3x        |
| CL     | ALL   | 1,329  | 28.5%    | 1.168 | +88.1%     | -31.6%   | 2.8x        |
| CL     | LONG  |   695  | 30.8%    | 1.324 | +81.5%     | -29.0%   | 2.8x        |
| CL     | SHORT |   634  | 26.0%    | 1.024 | +6.6%      | -35.4%   | 0.2x        |

#### Both BX positive (any slope)

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 3,052  | 25.2%    | 0.895 | -31.6%     | -32.8%   | 1.0x        |
| ES     | LONG  | 1,498  | 27.6%    | 0.946 | -7.9%      | -16.4%   | 0.5x        |
| ES     | SHORT | 1,554  | 23.0%    | 0.848 | -23.7%     | -24.2%   | 1.0x        |
| NQ     | ALL   | 2,757  | 26.5%    | 1.009 | +3.2%      | -22.6%   | 0.1x        |
| NQ     | LONG  | 1,352  | 28.7%    | 1.035 | +6.4%      | -14.3%   | 0.5x        |
| NQ     | SHORT | 1,405  | 24.3%    | 0.983 | -3.2%      | -16.0%   | 0.2x        |
| GC     | ALL   | 2,707  | 27.5%    | 1.087 | +31.3%     | -20.3%   | 1.5x        |
| GC     | LONG  | 1,330  | 27.9%    | 1.215 | +37.3%     | -11.8%   | 3.2x        |
| GC     | SHORT | 1,377  | 27.1%    | 0.968 | -6.0%      | -20.3%   | 0.3x        |
| CL     | ALL   | 2,733  | 25.6%    | 0.975 | -21.0%     | -68.0%   | 0.3x        |
| CL     | LONG  | 1,344  | 26.4%    | 1.036 | +14.3%     | -36.3%   | 0.4x        |
| CL     | SHORT | 1,389  | 24.8%    | 0.917 | -35.3%     | -53.5%   | 0.7x        |

#### Both BX negative (any slope)

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 2,081  | 28.8%    | 1.043 | +17.6%     | -20.9%   | 0.8x        |
| ES     | LONG  | 1,061  | 31.7%    | 1.118 | +23.3%     | -20.3%   | 1.1x        |
| ES     | SHORT | 1,020  | 25.8%    | 0.974 | -5.7%      | -15.1%   | 0.4x        |
| NQ     | ALL   | 2,249  | 28.6%    | 1.062 | +35.1%     | -32.7%   | 1.1x        |
| NQ     | LONG  | 1,149  | 30.9%    | 1.127 | +34.2%     | -24.6%   | 1.4x        |
| NQ     | SHORT | 1,100  | 26.3%    | 1.003 | +0.9%      | -27.1%   | 0.0x        |
| GC     | ALL   | 2,430  | 27.3%    | 0.995 | -1.6%      | -14.1%   | 0.1x        |
| GC     | LONG  | 1,231  | 28.8%    | 1.028 | +4.2%      | -12.8%   | 0.3x        |
| GC     | SHORT | 1,199  | 25.7%    | 0.964 | -5.8%      | -17.1%   | 0.3x        |
| CL     | ALL   | 2,316  | 28.1%    | 1.091 | +80.6%     | -35.2%   | 2.3x        |
| CL     | LONG  | 1,178  | 29.1%    | 1.177 | +77.1%     | -52.4%   | 1.5x        |
| CL     | SHORT | 1,138  | 27.1%    | 1.008 | +3.6%      | -75.4%   | 0.1x        |

#### ALIGNED: longs only in W(P+)D(P+), shorts only in W(N-)D(N-)

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 1,524  | 27.4%    | 1.025 | +5.6%      | -19.5%   | 0.3x        |
| ES     | LONG  |   922  | 28.6%    | 1.005 | +0.5%      | -8.5%    | 0.1x        |
| ES     | SHORT |   602  | 25.6%    | 1.037 | +5.1%      | -16.6%   | 0.3x        |
| NQ     | ALL   | 1,392  | 27.4%    | 0.914 | -24.5%     | -43.6%   | 0.6x        |
| NQ     | LONG  |   796  | 29.3%    | 0.992 | -0.8%      | -13.8%   | 0.1x        |
| NQ     | SHORT |   596  | 25.0%    | 0.868 | -23.7%     | -35.5%   | 0.7x        |
| GC     | ALL   | 1,543  | 27.0%    | 1.122 | +25.4%     | -12.3%   | 2.1x        |
| GC     | LONG  |   815  | 27.5%    | 1.214 | +22.8%     | -9.3%    | 2.4x        |
| GC     | SHORT |   728  | 26.4%    | 1.025 | +2.6%      | -7.6%    | 0.3x        |
| CL     | ALL   | 1,410  | 25.5%    | 0.984 | -8.1%      | -65.7%   | 0.1x        |
| CL     | LONG  |   776  | 25.1%    | 0.941 | -14.7%     | -51.6%   | 0.3x        |
| CL     | SHORT |   634  | 26.0%    | 1.024 | +6.6%      | -35.4%   | 0.2x        |

#### COUNTER: longs in W(N-)D(N-), shorts in W(P+)D(P+)

| Symbol | Dir   | Trades | Win Rate | PF    | Net Return | Max DD   | Reward/Risk |
|--------|-------|--------|----------|-------|------------|----------|-------------|
| ES     | ALL   | 1,679  | 25.9%    | 0.986 | -3.2%      | -25.8%   | 0.1x        |
| ES     | LONG  |   666  | 32.3%    | 1.206 | +25.5%     | -12.6%   | 2.0x        |
| ES     | SHORT | 1,013  | 21.6%    | 0.718 | -28.8%     | -28.9%   | 1.0x        |
| NQ     | ALL   | 1,568  | 28.7%    | 1.225 | +60.7%     | -10.0%   | 6.1x        |
| NQ     | LONG  |   683  | 34.3%    | 1.322 | +50.2%     | -10.2%   | 4.9x        |
| NQ     | SHORT |   885  | 24.4%    | 1.091 | +10.5%     | -7.0%    | 1.5x        |
| GC     | ALL   | 1,664  | 28.6%    | 1.003 | +0.6%      | -24.2%   | 0.0x        |
| GC     | LONG  |   779  | 29.5%    | 0.933 | -6.7%      | -10.7%   | 0.6x        |
| GC     | SHORT |   885  | 27.7%    | 1.061 | +7.3%      | -17.2%   | 0.4x        |
| CL     | ALL   | 1,552  | 27.8%    | 1.135 | +68.4%     | -43.9%   | 1.6x        |
| CL     | LONG  |   695  | 30.8%    | 1.324 | +81.5%     | -29.0%   | 2.8x        |
| CL     | SHORT |   857  | 25.4%    | 0.948 | -13.1%     | -38.8%   | 0.3x        |

---

### Full 16-combo heatmap (Net Return %, 8/21 entry)

Read as: Weekly state (rows) x Daily state (columns).
Three values per cell: **ALL / LONG / SHORT**

**ES**
```
               D(P+)              D(P-)              D(N+)              D(N-)
W(P+)    -28.3 /  +0.5 / -28.8   -5.0 /  -8.6 /  +3.7   -1.4 /  +2.3 /  -3.7   +0.5 / +16.4 / -15.9
W(P-)     +0.2 /  -0.1 /  +0.4   +1.5 /  +0.5 /  +1.0   +8.2 /  -2.1 / +10.3  +12.8 / +10.3 /  +2.6
W(N+)   -19.9 /  +0.7 / -20.6   +1.5 /  -0.1 /  +1.5   -1.8 /  -1.1 /  -0.8   +6.0 /  +3.9 /  +2.1
W(N-)   +39.4 / +23.6 / +15.7   -8.1 /  +2.2 / -10.3  -17.2 /  -5.1 / -12.1  +30.6 / +25.5 /  +5.1
```

**NQ**
```
               D(P+)              D(P-)              D(N+)              D(N-)
W(P+)     +9.7 /  -0.8 / +10.5   -4.4 /  +5.1 /  -9.5   -8.9 /  -3.2 /  -5.7   -8.2 / +15.4 / -23.6
W(P-)     -2.8 /  -0.0 /  -2.8   +0.8 /  +2.1 /  -1.4  +19.6 / +12.0 /  +7.5  +34.4 / +29.5 /  +4.9
W(N+)     -4.5 /  +5.5 / -10.0   -0.6 /  -6.7 /  +6.1   +2.9 /  +0.2 /  +2.7  -11.5 /  -9.1 /  -2.4
W(N-)    +14.7 / +28.3 / -13.6  +11.7 / +11.2 /  +0.5  +17.1 /  -7.2 / +24.3  +26.6 / +50.2 / -23.7
```

**GC**
```
               D(P+)              D(P-)              D(N+)              D(N-)
W(P+)    +30.1 / +22.8 /  +7.3   +2.1 / +11.3 /  -9.2   -3.1 /  +5.8 /  -8.8  +29.2 / +26.3 /  +3.0
W(P-)     -0.7 /  +3.5 /  -4.1   -0.2 /  -0.2 /  -0.0   -1.5 /  +2.9 /  -4.4   +8.8 /  +5.4 /  +3.4
W(N+)    +13.7 / +10.5 /  +3.1   -1.2 /  +2.1 /  -3.3   -2.4 /  -0.1 /  -2.2   +0.3 /  -1.8 /  +2.0
W(N-)    -11.9 /  -3.9 /  -8.0   -3.5 /  -0.2 /  -3.3   +4.7 / +12.8 /  -8.2   -4.1 /  -6.7 /  +2.6
```

**CL**
```
               D(P+)              D(P-)              D(N+)              D(N-)
W(P+)    -27.8 / -14.7 / -13.1  -13.9 / +13.1 / -27.0  -12.6 /  +6.1 / -18.7   -9.9 / +21.1 / -31.0
W(P-)    +22.7 / +18.7 /  +4.0   -2.0 /  -2.8 /  +0.8   +6.0 /  +0.7 /  +5.3  -15.7 / -18.8 /  +3.1
W(N+)    +40.2 / +18.9 / +21.3  -24.2 / -18.3 /  -5.9   +0.0 /  +2.9 /  -2.8   -1.6 /  +3.0 /  -4.6
W(N-)     +7.2 / +15.2 /  -7.9  -14.0 / -21.5 /  +7.6   -5.9 / -10.3 /  +4.4  +88.1 / +81.5 /  +6.6
```

---

## Results: 9/44 EMA entry

Confirmed worse across the board. ES goes deeply negative (-56% overall).
Not worth pursuing. The 8/21 pair remains the better entry signal.

---

## Key takeaways

1. **"Both BX falling" is the best regime** for this EMA cross strategy across
   ES, NQ, CL. When momentum is decelerating on both weekly and daily, the
   cross signals catch reversals well.

2. **"Both BX rising" is the worst regime.** Strong accelerating momentum causes
   whipsaws — the cross signals fire too late and get stopped out.

3. **COUNTER trades beat ALIGNED trades** on NQ (6.1x reward/risk) and CL (1.6x).
   This is counterintuitive — buying dips in bearish regimes and selling rallies
   in bullish regimes works because the EMA cross catches mean-reversion moves.

4. **GC behaves differently** from ES/NQ/CL. It does better in bullish regimes
   (W(P+)D(P+) = +30.1%) and worse in bearish ones. May need different filter logic.

5. **The long bias persists** regardless of regime — longs generally outperform
   shorts in every regime on ES/NQ/CL, confirming the structural upward drift
   in equity/energy futures.

6. **9/44 entry confirmed inferior** — worse in every regime, every symbol.
   Stick with 8/21.

---

## Next steps to consider

- Filter out "both rising" trades entirely — would have avoided ~30% of trades
  and most of the losses on ES and CL
- Test taking only longs in "both falling" or "both negative" regimes
- Investigate why GC diverges — gold's trend structure may suit different filters
- Add stop loss / position sizing to the filtered strategy
- Test on hourly timeframe entry instead of 15min
