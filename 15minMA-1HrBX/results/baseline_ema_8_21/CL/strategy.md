# baseline_ema_8_21 — 8/21 EMA Cross (SAR)

**Timeframe:** 15-minute bars resampled from 1-minute Databento OHLCV
(full 24h ETH session).

**Indicator:**
- Fast EMA length: 8
- Slow EMA length: 21
- Both computed on the 15m close price

**Rules:**
- **Long entry:** fast EMA crosses above slow EMA
- **Short entry:** fast EMA crosses below slow EMA
- **Exit:** opposite cross (stop-and-reverse, always in the market)
- **Execution:** at the OPEN of the bar AFTER the one where the cross
  was detected — strict no-look-ahead (decision uses only bars <= T,
  execution happens strictly at ts > T).

**Warmup:** first 21 bars of each contract are treated as flat.

**Roll handling:**
- EMAs computed per-contract — never across a roll boundary.
- On the last bar of an expiring contract, any open position is
  force-closed at that bar's CLOSE.
- The new contract starts fresh warmup.

**Not yet modeled:**
- No stop loss
- No commissions
- No slippage
- Fixed size: 1 micro contract per trade