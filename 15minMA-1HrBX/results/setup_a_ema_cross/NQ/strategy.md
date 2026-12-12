# Setup A — 8/21 EMA Cross (SAR)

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
  was detected — strict no-look-ahead (decision uses only bars ≤ T,
  execution happens strictly at ts > T). An assertion in the engine
  fails fast if this is ever violated.

**Warmup:** first 21 bars of each contract are treated as flat; the
slow EMA is not yet seeded. This means ~5.2 hours of
the start of every contract are not tradable.

**Roll handling:**
- EMAs are computed per-contract — never across a roll boundary.
- On the last bar of an expiring contract, any open position is
  force-closed at that bar's CLOSE (`exit_reason = "roll"`).
- The new contract starts with a fresh warmup and the first signal
  inside it opens a new trade.

**Not yet modeled:**
- No stop loss
- No commissions
- No slippage
- Fixed size: 1 contract per trade