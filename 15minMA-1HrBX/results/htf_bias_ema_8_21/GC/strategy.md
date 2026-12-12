# HTF BX Bias + 8/21 EMA Cross

**Entry TF:** 15-minute bars (resampled from 1m Databento)
**Entry signal:** 8/21 EMA cross (stop-and-reverse)
**Execution:** next-bar open (strict no-look-ahead)

**BX formula:** RSI(EMA(close,5) - EMA(close,20), 5) - 50
**BX applied to:** Daily bars (5 PM CT session) and Weekly bars

**BX states per TF:**
- P+: BX > 0 and rising (bullish, strengthening)
- P-: BX > 0 and falling (bullish, weakening)
- N+: BX < 0 and rising (bearish, recovering)
- N-: BX < 0 and falling (bearish, strengthening)

**No look-ahead:** BX from completed bar only (shifted by 1 period)