# Price Action & Moving Average Fundamentals

First principles approach — understand the building blocks before building strategies.

---

## 1. Price Action Basics

### What price tells you
- **Price is the only real-time consensus** of all market participants
- Everything else (indicators, moving averages, oscillators) is DERIVED from price — they are always lagging
- Price leads, indicators follow

### Key price action concepts
- **Higher highs + higher lows** = uptrend
- **Lower highs + lower lows** = downtrend
- **Equal highs/lows** = consolidation/range
- **Break of structure** = when the pattern of HH/HL or LH/LL is violated

### Candle anatomy matters
- **Wicks/shadows** = rejection of a price level (buyers or sellers stepped in)
- **Large body, small wicks** = conviction move
- **Small body, large wicks** = indecision (doji, spinning top)
- **Volume confirms** — big move on big volume = real, big move on low volume = suspect

---

## 2. Moving Averages — What They Actually Are

### The math
- **SMA(n)** = simple average of last n closes. Equal weight to all bars.
- **EMA(n)** = exponential average. More weight on recent bars. Reacts faster.
- **The "lag" problem**: An MA with period n is roughly n/2 bars behind current price. EMA(20) lags ~10 bars behind.

### What an MA tells you
- **Direction of MA** = trend direction (slope up = bullish, slope down = bearish)
- **Price above MA** = bullish bias
- **Price below MA** = bearish bias
- **Price AT the MA** = decision point / potential support or resistance

### MAs are NOT magic lines
- They are the AVERAGE of where price has been
- They don't "cause" bounces — traders watching them cause bounces (self-fulfilling)
- The more traders watch a specific MA, the more it "works" (200 SMA on daily is widely watched)

---

## 3. Key Moving Averages & Why They Matter

### Intraday (commonly watched)
- **9 EMA** — fast, scalpers use this
- **20 EMA** — short-term trend. If price is above 20 EMA, bulls are in control short-term
- **50 SMA** — medium-term trend on intraday
- **VWAP** — volume-weighted average price. Institutional benchmark. THE most important intraday level

### Swing / Daily
- **20 SMA/EMA** — roughly 1 month of trading
- **50 SMA** — roughly 1 quarter
- **100 SMA** — roughly half a year
- **200 SMA** — roughly 1 year. THE most watched MA on daily charts. Institutional dividing line

### Why these specific numbers?
- They correspond to real trading periods (20 trading days/month, 50/quarter, 200/year)
- Institutional algos and large funds use them as reference points
- Self-fulfilling: because many watch them, they become support/resistance

---

## 4. Price Relative to Moving Averages — Key Situations

### Trending (price respects the MA)
- **Strong uptrend**: price stays above 9 or 20 EMA, pulls back TO the EMA and bounces
- **Normal uptrend**: price stays above 50 SMA, may dip below 20 EMA briefly
- **Weak uptrend**: price between 50 and 200 SMA

### Mean reversion
- Price always reverts toward the mean (MA)
- **Extended above** = likely to pull back toward MA
- **Extended below** = likely to bounce toward MA
- The question is WHICH MA it reverts to (9 EMA? 20 EMA? 50 SMA?)

### MA as support/resistance
- First touch of an MA after a move = high probability bounce (support/resistance)
- Multiple touches of same MA = weakening, eventually breaks through
- Once broken, old support becomes new resistance (and vice versa)

### MA crossovers
- **Golden cross**: 50 SMA crosses above 200 SMA (bullish, but very lagging)
- **Death cross**: 50 SMA crosses below 200 SMA (bearish, but very lagging)
- **Faster crosses** (9/20 EMA): more signals but more noise
- Crossovers are LATE by definition — the move already happened

---

## 5. VWAP — The Most Important Intraday Level

### What it is
- Volume-Weighted Average Price — average price weighted by volume
- Resets every day
- Shows where the AVERAGE participant bought/sold today

### Why it matters
- **Institutional benchmark** — funds measure execution quality against VWAP
- **Above VWAP** = buyers in control today, longs have profit
- **Below VWAP** = sellers in control today, shorts have profit
- **At VWAP** = fair value, decision point

### VWAP bands
- Standard deviation bands around VWAP (like Bollinger bands but volume-weighted)
- +1 SD = overbought relative to today's average
- -1 SD = oversold relative to today's average
- Price tends to oscillate between bands

---

## 6. Key Price Levels (Not MA-based)

### Support & Resistance
- **Previous day high/low** — widely watched
- **Previous week high/low** — swing traders watch these
- **Round numbers** ($650, $660) — psychological levels
- **Gap fills** — unfilled gaps act as magnets
- **Opening range** (first 15-30 min) — defines the day's battlefield

### Volume profile
- **Point of Control (POC)** — price level with highest volume. Magnet level.
- **Value Area High/Low** — where 70% of volume traded. Price tends to stay within or revert to this range
- **Low volume nodes** — price moves fast through these (no interest)
- **High volume nodes** — price consolidates here (lots of interest)

---

## 7. First Principles for Strategy Building

### What actually creates edge?
1. **Asymmetric information/speed** — not available to retail
2. **Behavioral patterns** — humans are predictable (panic selling, FOMO buying, mean reversion)
3. **Structural mechanics** — options expiry, rebalancing, margin calls create predictable flows
4. **Self-fulfilling levels** — enough people watching the same thing makes it work

### What does NOT create edge?
- Indicators alone (they are derived from price, always late)
- Backtests with lookahead bias (as we proved with Moxie)
- Complex combinations of lagging indicators

### The honest framework
- **Context first**: What is the trend? Where is price relative to key levels?
- **Catalyst**: What would cause price to move from here?
- **Entry**: At a level where you're proven wrong quickly if it doesn't work (tight stop)
- **Edge**: Risk/reward must be asymmetric (risk 1 to make 2+)

---

## Research Questions to Explore

1. **How does price behave around the 9, 20, 50 EMA on SPY intraday?** — bounce rate, break-through rate, move size after bounce vs break
2. **VWAP as entry trigger** — does buying first touch of VWAP in an uptrend day work?
3. **Opening range breakout** — does breaking the first 15-min high/low predict direction?
4. **MA slope as trend filter** — is the slope of the 20 EMA a better trend filter than Moxie?
5. **Volume confirmation** — do moves with above-average volume follow through more?
6. **Mean reversion to VWAP** — when price extends >1 SD from VWAP, how often does it revert?
7. **Key levels as entries** — previous day high/low, round numbers, gap fills as entry points

---

## What We'll Build
- Start with data analysis, not strategies
- Understand HOW price moves around these levels
- Quantify bounce rates, break rates, move sizes
- THEN build strategies based on what the data shows
- Test everything without lookahead bias
