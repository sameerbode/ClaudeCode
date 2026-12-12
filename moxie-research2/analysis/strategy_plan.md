# Strategy Plan — Converting Each MOXIE Usage Method to a Testable Strategy

Each method from `moxie_usage_methods.md` becomes a strategy we can backtest.
We test them individually first, then combine the winners.

---

## Strategy Map

| # | Method | Strategy Name | Timeframes | Status |
|---|--------|--------------|------------|--------|
| S1 | Zero-Line Regime Filter | `regime_filter` | All | Pending |
| S2 | Zero-Cross Entry | `zero_cross` | All | Built ✅ (baseline) |
| S3 | Color Change Warning | `color_change` | All | Pending |
| S4 | Divergence | `divergence` | All | Pending |
| S5 | MOXIE + 50 SMA Confluence | `momentum_sma` | All | Built ✅ (baseline) |
| S6 | Dual-Line Confluence | `dual_line` | 15m only | Pending |
| S7 | PowerDots Confluence | `power_dots` | 15m only | Built ✅ (baseline) |
| S8 | Slope/Steepness | `slope_strength` | All | Pending |
| S9 | Extreme Mean-Reversion | `extreme_revert` | All | Pending |
| S10 | Position Sizing Overlay | `moxie_sizing` | All | Pending |

---

## S1: Regime Filter
**Logic**: MOXIE > 0 = long-only bias, MOXIE < 0 = short-only or cash.
Not a full strategy alone — tests whether MOXIE as a *filter* adds value on top of a simple buy-and-hold or SMA crossover.
- **Entry**: Buy when MOXIE turns positive, sell when negative
- **No stop loss / take profit** — pure regime following
- **Test vs**: Buy-and-hold as benchmark

## S2: Zero-Cross Entry ✅
**Already built**. Enter on cross, exit on reverse cross. Add trigger window (2D/5D).

## S3: Color Change
**Logic**: Use MOXIE direction (rising/falling) as early entry/exit.
- **Long entry**: MOXIE below zero, turns from falling to rising (red → green below zero = selling exhaustion)
- **Long exit**: MOXIE above zero, turns from rising to falling (green → red above zero = momentum fading)
- This enters EARLIER than zero-cross (catching the turn before it crosses zero)
- Higher risk, higher reward potential

## S4: Divergence
**Logic**: Compare price highs/lows with MOXIE highs/lows.
- **Bullish div**: Price makes lower low, MOXIE makes higher low → long
- **Bearish div**: Price makes higher high, MOXIE makes lower high → short
- Needs lookback window to detect swing highs/lows (20-50 bars)
- Counter-trend — needs tight stops

## S5: MOXIE + SMA Confluence ✅
**Already built**. Requires MOXIE above zero + rising + price above SMA50.
- **Enhancement**: Add the "golden setup" — zero-cross while price is within X% of SMA50

## S6: Dual-Line Confluence (15m only)
**Logic**: Both MOXIE main and alt must agree.
- **Long**: Both above zero + both rising
- **Short**: Both below zero + both falling
- **Exit**: When either line disagrees
- Filters out noisy single-line signals

## S7: PowerDots ✅
**Already built**. Highest conviction — dual lines converging + agreeing direction.

## S8: Slope/Steepness
**Logic**: Measure MOXIE rate of change. Only enter when momentum is accelerating.
- **MOXIE slope** = moxie - moxie_prev (or rate of change over N bars)
- **Long**: MOXIE above zero + slope positive + slope > threshold
- **Short**: MOXIE below zero + slope negative + slope < -threshold
- **Exit**: Slope flattens or reverses
- Avoids choppy sideways MOXIE periods

## S9: Extreme Mean-Reversion
**Logic**: Counter-trend entries when MOXIE hits extreme levels.
- **Long**: MOXIE at lowest point in last 50-100 bars + starts turning up
- **Short**: MOXIE at highest point in last 50-100 bars + starts turning down
- Percentile-based: enter when MOXIE is below 10th percentile or above 90th percentile
- Combine with divergence for confirmation
- Tight stops — counter-trend is risky

## S10: Position Sizing Overlay
**Logic**: Not a separate strategy — applies variable position sizing to any strategy above.
- **Full size**: MOXIE above zero + rising + steep slope
- **75% size**: MOXIE above zero + rising + flat slope
- **50% size**: MOXIE above zero + falling
- **25% size**: MOXIE near zero (either side)
- **0%**: MOXIE below zero + falling (for long-only)
- Test by applying to the best-performing strategy from S1-S9

---

## Testing Order (recommended)

### Phase 1 — Simple methods first (all timeframes)
1. S1: Regime Filter (simplest — establishes baseline value of MOXIE)
2. S2: Zero-Cross (already have results)
3. S3: Color Change (early warning version)
4. S8: Slope/Steepness (momentum strength)

### Phase 2 — Structural methods
5. S5: MOXIE + SMA (with golden setup enhancement)
6. S4: Divergence (needs swing detection logic)
7. S9: Extreme Reversion (counter-trend)

### Phase 3 — 15m specific
8. S6: Dual-Line Confluence
9. S7: PowerDots

### Phase 4 — Combination
10. S10: Apply position sizing to best strategy
11. Combine winning methods (e.g., regime filter + color change + SMA)
12. Optimize parameters via autoresearch loop

---

## After Individual Testing
- Rank all strategies by Sharpe ratio
- Identify which methods work on which asset types (trending vs choppy)
- Combine complementary methods into a "master" strategy
- Run autoresearch loop for parameter optimization
