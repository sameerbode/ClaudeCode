# RESEARCH LOG

## 2026-03-20 — Session 1: Project Setup

### Decisions Made
- **Assets**: Stocks + Gold + CL (Crude Oil) futures
- **Timeframes**: All (1m, 5m, 15m, 1H, 4H, Daily)
- **Data sources**: Alpaca API (primary for stocks/intraday), Yahoo Finance (supplementary for gold/CL)
- **Indicator**: MOXIE (custom) — awaiting description from user

### Actions
- Created project structure
- Set up RULES.md, GOALS.md, LOG.md, SUMMARY.md
- Awaiting MOXIE indicator definition from user

### Autoresearch Analysis
- Reviewed Karpathy's autoresearch project (https://github.com/karpathy/autoresearch)
- Core pattern: AI agent autonomously iterates on a single file, runs experiments with fixed budget, evaluates metrics, repeats
- 3-file architecture: prepare.py (fixed infra), train.py (agent edits), program.md (human directions)
- **Adaptation plan**: Mirror this for trading — prepare.py (data + backtest engine), strategy.py (agent edits), program.md (research directions)
- Key metrics to optimize: Sharpe ratio, profit factor, win rate, max drawdown

### MOXIE Indicator Analysis
- Received full Pine Script source code
- **Core**: Scaled MACD histogram (×3) computed on auto-detected higher timeframe
- **Formula**: `(EMA(close,12) - EMA(close,26) - EMA(macdLine,9)) × 3`
- **Unique features**:
  - Auto HTF detection (e.g., 15m chart → 2H moxie)
  - Dual moxie lines on 15m (main + alt timeframe)
  - PowerDots: confluence signal when both moxie values converge
  - Zero-cross triggers with 2D/5D urgency windows
- **CRITICAL: Repainting issue** — uses `lookahead=barmerge.lookahead_on`
  - Historical values are retroactively perfect (uses final HTF close)
  - Live values change until HTF bar closes
  - **Backtest solution**: Only evaluate signals at HTF bar close boundaries
- Analyzed relationship with price action and 50 SMA
- Saved full breakdown to `analysis/moxie_indicator_breakdown.md`

### Asset Selection
- **Generational/Explosive**: AAPL, TSLA, MSFT, NVDA, AMZN, META
- **Common/Diverse**: JPM, XOM, JNJ, KO, AMD, BA
- **Commodities**: GLD (gold), USO (crude oil)
- 14 total across tech, financials, energy, healthcare, staples, industrials, semis + commodities
- Mix ensures we test MOXIE on: parabolic movers, steady grinders, defensive names, range-bound choppers, and commodities

### Feature Availability Clarification
- **15m chart ONLY**: Dual moxie lines (main + alt) + PowerDots + zero-cross signals
- **All other timeframes**: Single moxie line + zero-cross signals ONLY
- This means we need TWO strategy families:
  - **15m strategies**: Can exploit dual-line confluence, PowerDots convergence
  - **Non-15m strategies**: Must rely on single-line momentum direction + zero-cross entries
- Updated RULES.md with feature availability table

### Framework Built
- `prepare.py` — data fetching (Yahoo + Alpaca), repainting-safe MOXIE calc, backtest engine, metrics
- `strategy.py` — 3 strategies: zero_cross, momentum_sma, power_dots
- `program.md` — autoresearch directions with research ideas
- `run.py` — runner with modes: single, sweep, full, compare

### Initial Test Results (Daily TF, baseline params)
| Ticker | Strategy | Return | WR | PF | Sharpe | Max DD |
|--------|----------|--------|-----|------|--------|--------|
| AAPL | zero_cross | -16.15% | 12.5% | 0.35 | -0.48 | -35.37% |
| NVDA | momentum_sma | -49.01% | 19.4% | 0.57 | -0.87 | -64.78% |
| GLD | zero_cross | **+35.07%** | **50%** | **3.41** | **1.47** | **-8.63%** |

**Key finding**: Baseline strategies are poor on stocks but promising on GLD.
GLD zero_cross PASSES all validation criteria. Stocks need parameter tuning or better filters.

### MOXIE Usage Methods Analysis
- Identified 10 distinct ways to use the indicator (saved to analysis/moxie_usage_methods.md)
- Key insight: MOXIE works best as a FILTER + CONFIRMATION, not standalone signal generator
- 15m timeframe is the richest (all 10 methods available due to dual lines + PowerDots)
- Other timeframes limited to single-line methods but still powerful for bias + management

### Strategy Plan Created
- Mapped all 10 MOXIE usage methods to testable strategies (S1-S10)
- 3 already built (S2, S5, S7), 7 to build
- Testing order: simple first (S1,S3,S8) → structural (S4,S5,S9) → 15m (S6,S7) → combine (S10)
- Saved to analysis/strategy_plan.md

## 2026-03-21 — Phase 1 Sweep Results (Daily TF, 5 strategies x 14 assets = 70 backtests)

### Average Performance by Strategy
| Strategy | Avg Return | Avg WR | Avg PF | Avg Sharpe | Avg Max DD |
|----------|-----------|--------|--------|------------|------------|
| S1: Regime Filter | -3.49% | 28.4% | 0.75 | 0.01 | -38.8% |
| S2: Zero-Cross | +2.18% | 35.2% | 2.06 | 0.05 | -29.9% |
| S3: Color Change | -9.34% | 31.9% | 0.85 | -0.30 | -26.5% |
| S5: Momentum+SMA | -15.09% | 23.5% | 1.07 | -0.19 | -37.7% |
| S8: Slope Strength | -10.20% | 39.2% | 1.31 | -0.12 | -33.6% |

### 5 Results Passing ALL Validation Criteria (WR>50 OR PF>1.5, DD>-20%, Sharpe>1)
| Strategy | Ticker | Return | WR | PF | Sharpe | Max DD |
|----------|--------|--------|-----|------|--------|--------|
| S8: Slope Strength | JNJ | +46.13% | 69.2% | 5.91 | 1.69 | -9.62% |
| S2: Zero-Cross | GLD | +35.07% | 50.0% | 3.41 | 1.47 | -8.63% |
| S1: Regime Filter | JNJ | +49.06% | 57.1% | 1.08 | 1.28 | -11.60% |
| S5: Momentum+SMA | JNJ | +44.01% | 45.5% | 4.72 | 1.27 | -12.92% |
| S3: Color Change | AMD | +51.96% | 60.0% | 2.77 | 1.19 | -15.62% |

### Key Findings
1. **JNJ is the standout** - passes with 3 different strategies (S1, S5, S8). Defensive, low-vol stocks with clean trends suit MOXIE well
2. **GLD also strong** - zero-cross works on trending commodities
3. **AMD color change** - early entry works on volatile semi with clear momentum swings
4. **Explosive stocks (TSLA, NVDA, AMZN) fail across ALL strategies** - too choppy, MOXIE gets whipsawed
5. **Color Change (S3) worst overall** - entering before zero-cross is too early on most assets
6. **Regime Filter (S1) most stable** - simple but highest avg drawdowns due to 99.6% exposure
7. **Slope Strength (S8) best win rate** (39.2% avg) and best single result (JNJ, Sharpe 1.69)

### Observations
- MOXIE works best on **clean trending assets** (JNJ, GLD, KO) not on volatile momentum stocks
- The HTF nature means it's SLOW — by the time it signals on NVDA/TSLA, the move is often done or reversed
- Defensive/low-vol stocks give MOXIE time to be right
- Need better filters for volatile stocks or accept MOXIE isn't the right tool for them

## 2026-03-21 -- Phase 1b: S4, S9, S10 Daily Sweep (42 more backtests)

### New Strategies Built & Tested
- **S4: Divergence** -- counter-trend, 3% SL, 10% TP, 30-bar max hold
- **S9: Extreme Revert** -- percentile-based mean reversion, 4% SL, 8% TP, 25-bar max hold
- **S10: MOXIE Sizing** -- variable 25-100% position sizing by MOXIE strength

### Phase 1b Averages
| Strategy | Avg Return | Avg WR | Avg Sharpe | Avg Max DD |
|----------|-----------|--------|------------|------------|
| S9: Extreme Revert | +0.23% | 40.6% | 0.00 | -12.6% |
| S10: MOXIE Sizing | -19.06% | 46.0% | -0.29 | -43.8% |
| S4: Divergence | -8.13% | 35.8% | -0.44 | -15.4% |

### New Passing Results
- S4 Divergence / AMZN: +17.59%, 100% WR, Sharpe 1.29 (3 trades only)
- S9 Extreme Revert / JNJ: +24.52%, 80% WR, PF 6.43, Sharpe 1.26

### DAILY TF COMPLETE: 112 backtests, 7 pass validation
- JNJ: passes 4 strategies (S1, S5, S8, S9)
- GLD: passes S2
- AMZN: passes S4 (low trade count)
- AMD: passes S3

## 2026-03-21 -- S1 Deep Dive & Dual-TF Exit Discovery

### S1 v1.1 Long-Only Results
- Removing shorts transformed S1: avg return -3.49% -> +18.13%, avg Sharpe 0.01 -> 0.46
- Passing went from 1/14 to 4/14 (JNJ, GLD, AAPL)
- Short side was actively destructive across most assets

### Dual-TF Entry/Exit Hierarchy (NEW RULE - applies to all strategies)
- Entry on HTF MOXIE, exit on 1-step-lower TF MOXIE crossing below 0
- Weekly -> Daily -> 1H -> 15min -> 5min (each exit is one step below entry)
- Must test cash-only vs extended hours on intraday exit TFs
- Added to RULES.md as project-wide rule

### S1 v1.2 Dual-TF Exit Results
- **Entry**: Weekly MOXIE > 0 AND Daily MOXIE > 0. **Exit**: Daily MOXIE < 0.
- Avg Return +15.85%, Avg WR 45.3%, Avg Sharpe 0.27, Avg DD -18.98%, Avg Exposure 27.5%
- **3/14 passing**: TSLA (+138.44%, Sharpe 1.55), JNJ (+37.36%, Sharpe 1.67), AMD (+70.40%, Sharpe 1.06)
- **TSLA breakthrough**: Failed ALL previous tests, now best performer. Faster daily exits capture moves while dodging drawdowns.
- **GLD and AAPL dropped out**: Daily exit too fast for slow-trending assets. They need the simpler v1.1 exit.
- **Exposure 27.5%** — only in market ~1/4 of the time vs 99.6% in v1.0
- **Key insight**: Dual-TF exit is a volatility filter. Helps volatile stocks, hurts steady trends. Should be asset-type dependent.

### ATR Trailing Stop Test (All Strategies)
- Tested ATR(9, 2.9) trailing stop on all 9 strategies (8 MOXIE + EMA 8/21) × 24 symbols on daily TF
- **Result: Does nothing on daily bars.** DD improvement 0-0.5%, Sharpe slightly worse.
- ATR stop is too wide on daily candles — rarely triggers during normal trends
- **Rule added**: ATR trailing stop is ONLY for intraday strategies (1H or lower)

### Full Sweep Results (576 MOXIE + 96 EMA backtests)
- Expanded symbol basket to 24 (added RKLB, RCAT, ASTS, PLTR, SMCI, MSTR, MRNA, CAT, WMT, GS)
- Tested all strategies on Daily + 1H (cash + extended hours)
- **1H timeframe**: Zero passes across ALL strategies (MOXIE and EMA). Daily is strictly better.
- **EMA 8/21 long-only dominates**: Sharpe 0.733, 5/24 passing vs MOXIE best at 0.142, 1/24 passing
- **EMA passes on**: JNJ, GLD, WMT, GS, KO — steady trending stocks
- **Cash vs extended hours**: Cash slightly better on 1H (less noise)
- **Conclusion**: MOXIE as standalone signal generator is weak. Simple EMA cross outperforms across the board.

### Next Steps
- Test MOXIE as filter on top of EMA (only take EMA crosses when MOXIE agrees)
- Continue S1 deep dive or pivot direction
- Explore combining strategies
