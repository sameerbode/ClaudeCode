# Future Research TODO

---

## Intraday Strategies (Tabled for Now)

### First Touch of 20 EMA Bounce (Best intraday finding so far)
- **Result so far**: PF 1.34-1.35 on SPY/ES, 49-50% WR, winners > losers
- **To do**: Optimize stop/target ratios (current 0.15% stop / 0.20% target may be too tight)
- **To do**: Test wider stops, trailing exits
- **To do**: Add filters (volume, time of day, volatility regime)
- **To do**: Test on QQQ/NQ, IWM to validate outside S&P 500

### VWAP Mean Reversion
- **Result so far**: 87% reversion rate but barely profitable (PF 1.01 SPY, 1.36 ES)
- **To do**: Wider stops — price whips through stop before reverting
- **To do**: Time-based exit instead of fixed stop
- **To do**: Combine with volume or other filters

### 20 EMA Resistance Short (Downtrend)
- **Result so far**: Breakeven (PF 1.00-1.03). 72% bounce rate doesn't survive tight stops
- **To do**: May not be viable standalone — consider as filter only

### Other Intraday Ideas
- Opening range breakout analysis
- MA slope as trend filter
- Volume confirmation research
- Combine first-touch + VWAP position as filter

## Old Moxie Research (Completed — see color-flip-research/)

### Zero-Cross Entry Signal
- **Idea:** Test adding Moxie zero-line cross as an additional entry trigger
- **Status**: Likely not worth pursuing — Moxie proven to have no edge without repainting

### Test Other Chart Timeframes
- **Idea:** Run Color Flip + EOD on different chart/Moxie TF combos (1-min/5-min, 15-min/1H, 15-min/2H)
- **Status**: Likely not worth pursuing — core Moxie signal has no edge
