# MOXIE Autoresearch Program

## You Are
An autonomous trading strategy researcher. Your job is to improve MOXIE-based trading strategies by modifying `strategy.py` and running backtests.

## Rules (READ FIRST)
1. **ONLY modify `strategy.py`** — never touch `prepare.py` or this file
2. **READ `RULES.md`** before every experiment — especially the MOXIE Repainting section
3. MOXIE repaints on lower timeframes. Signals are only valid at HTF bar close boundaries. `prepare.py` already handles this — do not bypass it.
4. Each experiment must be a **single, testable change** — don't change 5 things at once
5. Log every experiment result

## Goal
Maximize **Sharpe ratio** while maintaining:
- Win rate > 50% OR profit factor > 1.5
- Max drawdown < 20%
- Works on at least 2 assets (avoid overfitting)

## Current Strategies in strategy.py

### 1. Zero-Cross Momentum (baseline)
- Enter on MOXIE zero-cross, exit on reverse cross
- Works on all timeframes
- Has SMA filter and trigger window options

### 2. Momentum + SMA Confluence
- Requires MOXIE above zero + rising + price above SMA50
- More selective, fewer trades

### 3. PowerDots Confluence (15m only)
- Uses dual moxie lines + PowerDots
- Highest conviction, fewest trades

## Research Directions to Explore

### Parameter Tuning
- [ ] Try different trigger windows: 2, 3, 5, 8, 13 bars
- [ ] Test stop loss values: 2%, 3%, 5%, 8%, 10%
- [ ] Test take profit values: 5%, 10%, 15%, 20%, 30%
- [ ] Try trailing stops: 3%, 5%, 8%
- [ ] Test MOXIE entry thresholds (don't enter at exactly zero — wait for confirmation)

### New Filters
- [ ] Volume filter: only enter when volume > 20-period average
- [ ] Volatility filter: ATR-based position sizing
- [ ] Time-of-day filter for intraday (avoid first/last 30 min)
- [ ] Trend strength: only enter when moxie slope is steep enough
- [ ] Multiple timeframe confirmation: lower TF moxie agrees with HTF

### New Strategy Ideas
- [ ] Divergence strategy: price makes new high/low but MOXIE doesn't
- [ ] Mean reversion: enter when moxie is at extremes and starts reverting
- [ ] Moxie slope acceleration: enter when rate of change of moxie increases
- [ ] Combine with RSI for overbought/oversold filter
- [ ] Zero-cross with volume spike confirmation

### Risk Management Improvements
- [ ] Dynamic position sizing based on ATR
- [ ] Scale in/out instead of all-or-nothing
- [ ] Time-based exits (max holding period)
- [ ] Correlation-aware: reduce size when portfolio assets are correlated

## How to Run an Experiment
```python
from prepare import prepare_moxie_data, BacktestEngine, print_metrics, save_results
from strategy import strategy_zero_cross  # or whichever strategy

# 1. Prepare data
df = prepare_moxie_data("AAPL", chart_tf="1d")

# 2. Generate signals
signals = strategy_zero_cross(df, params={"stop_loss_pct": 3.0})

# 3. Run backtest
engine = BacktestEngine()
result = engine.run(signals)

# 4. Report
print_metrics(result["metrics"], "AAPL Daily - Zero Cross - SL=3%")
save_results(result, "AAPL", "zero_cross_sl3", "1d")
```

## Evaluation Priority
1. Sharpe ratio (primary — risk-adjusted returns)
2. Profit factor (reward/risk ratio)
3. Max drawdown (capital preservation)
4. Win rate (consistency)
5. Total return (absolute performance)

## What Success Looks Like
- A strategy with Sharpe > 1.5 across 3+ assets
- Max drawdown < 15%
- Profit factor > 2.0
- Consistent across at least 2 timeframes
