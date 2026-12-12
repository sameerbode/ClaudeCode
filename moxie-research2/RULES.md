# RULES

## Hard Rules
1. **DO NOT read/look at other projects or files outside this project directory** (`moxie-research2/`)
2. All code, data, and analysis stays within this project
3. Every strategy must be backtested before being considered valid
4. Record every experiment, result, and decision in the log

## MOXIE Repainting Problem & Backtest Rules ⚠️ (MUST READ BEFORE ANY MOXIE TEST)

### The Problem
MOXIE uses `request.security()` with `lookahead=barmerge.lookahead_on` to fetch Higher Timeframe (HTF) data.
- **On historical bars**: Pine Script retroactively assigns the FINAL closed HTF value to ALL lower-TF bars within that HTF period. This makes historical charts look artificially perfect.
- **On live bars**: The value updates every tick and is only accurate when the HTF bar closes.
- A zero-cross signal appearing at bar 1 of an 8-bar HTF candle may vanish by bar 8 in real-time.

### The HTF Mapping (what "higher timeframe" means for each chart TF)
| Chart TF | Main Moxie HTF (mTF) | Alt Moxie HTF (sTF) |
|----------|----------------------|----------------------|
| 1m       | 5m                   | 5m                   |
| 5m       | 15m                  | 15m                  |
| 15m High | 2H                   | 1H                   |
| 15m Low  | 1H                   | 30m                  |
| 1H       | Daily                | Daily                |
| Daily    | Weekly               | Weekly               |
| Weekly   | Monthly              | Monthly              |

### Timeframe Feature Availability
| Feature | 15m Chart | All Other Charts |
|---------|-----------|-----------------|
| Main Moxie line (mTF) | ✅ | ✅ |
| Alt Moxie line (sTF) | ✅ | ❌ |
| PowerDots (convergence) | ✅ | ❌ |
| Zero-cross triggers (2D/5D) | ✅ | ✅ |
| Background color signals | ✅ | ✅ |

**15m is the ONLY timeframe with dual moxie lines and PowerDots.**
All other timeframes have: single moxie line + zero-cross signals only.
This means strategies differ by timeframe — 15m strategies can use confluence/PowerDots, others rely on single-line momentum + zero-cross.

### Mandatory Backtest Solution (NON-NEGOTIABLE)
1. **Compute MOXIE natively on HTF bars** — e.g., if testing a 15m strategy, calculate MOXIE on 2H candles directly, NOT by projecting 2H values onto 15m bars
2. **Generate signals ONLY at HTF bar close** — a signal is valid only when the HTF candle has fully closed
3. **Execute trades on the NEXT lower-TF bar AFTER the HTF close** — no same-bar entries
4. **Never use future HTF data** — at any given bar, only the last *completed* HTF bar's MOXIE value is known
5. **For the 15m dual-line setup**: Both mTF and sTF values must be from their respective last closed bars
6. **PowerDots**: Only valid when both HTF and sTF bars have closed and their values converge

### How to Validate Correctness
- Compare Python backtest MOXIE values against TradingView at known HTF close boundaries
- If values match at HTF closes but differ mid-HTF-bar, the backtest is correct (TradingView repaints mid-bar)
- Any strategy showing >80% win rate should be scrutinized for lookahead leak

## Dual-TF Entry/Exit Hierarchy (Applies to All Strategies)

Entry uses the higher (slower) MOXIE for direction. Exit uses 1-step-lower (faster) MOXIE to detect momentum loss earlier.

| Entry MOXIE (HTF) | Exit MOXIE (LTF) |
|-------------------|-------------------|
| Weekly | Daily |
| Daily | 1H (cash sessions only) |
| 1H | 15min |
| 15min | 5min |

Each exit TF is exactly ONE natural step below the entry TF.

### Cash Session vs Extended Hours (ALL Intraday Data)
This applies to ALL intraday timeframes (1H, 15m, 5m, 1m) — not just exit TFs but ALL data, entries, exits, MOXIE calculation, everything.
- **Cash-only**: 9:30 AM - 4:00 PM ET bars only. Pre/post market bars excluded from data entirely.
- **Extended hours**: All bars including pre-market (4:00 AM) and after-hours (to 8:00 PM).
- **Must test both variants** for any strategy using intraday data. Extended hours have different volume, spreads, and behavior — MOXIE values will differ.
- Daily and Weekly data are inherently cash-session (close = 4:00 PM) so this rule only applies to sub-daily timeframes.

## ATR Trailing Stop Rule
- **ATR trailing stop (e.g. length 9, factor 2.9) is ONLY for intraday strategies**
- On daily bars it does nothing — the trail is too wide to trigger during normal trends
- Tested across 9 strategies × 24 symbols: DD improvement was 0-0.5% (noise level)
- Only apply ATR trailing stop when chart TF is 1H or lower

## General Testing Rules
- Every strategy must be tested on at least 2 different timeframes
- Minimum 1 year of daily data for swing strategies
- Minimum 1 month of intraday data for scalping strategies
- Report: win rate, profit factor, max drawdown, Sharpe ratio, total return
- No lookahead bias in backtests
- Include transaction costs (commissions + slippage)

## Strategy Validation Criteria
- Win rate > 50% OR profit factor > 1.5
- Max drawdown < 20%
- Sharpe ratio > 1.0
- Must work on at least 2 assets to avoid overfitting

## Data Sources
- Alpaca API (stocks, intraday + daily)
- Yahoo Finance (gold, CL futures, supplementary data)

## Assets

### Stocks — Generational / Explosive
| Ticker | Name | Why |
|--------|------|-----|
| AAPL   | Apple | Mega-cap, steady grinder, gold standard |
| TSLA   | Tesla | Volatile, momentum-driven, retail favorite |
| MSFT   | Microsoft | Mega-cap, AI narrative, strong trend |
| NVDA   | NVIDIA | Explosive AI run, parabolic moves |
| AMZN   | Amazon | Mega-cap, multi-sector exposure |
| META   | Meta | Comeback story, big swings |

### Stocks — Common / Diverse (to avoid overfitting)
| Ticker | Name | Why |
|--------|------|-----|
| JPM    | JPMorgan | Financials, different cycle behavior |
| XOM    | ExxonMobil | Energy, correlated with CL |
| JNJ    | Johnson & Johnson | Defensive, low-vol, healthcare |
| KO     | Coca-Cola | Consumer staples, boring/stable |
| AMD    | AMD | Semi, volatile but not parabolic |
| BA     | Boeing | Industrial, choppy/range-bound |

### Commodities
| Ticker | Name | Why |
|--------|------|-----|
| GLD    | Gold ETF | Safe haven, commodity exposure |
| USO    | Crude Oil ETF | Energy commodity, volatile |

### Total: 14 assets across 7 sectors + 2 commodities

## Timeframes
- Intraday: 1m, 5m, 15m
- Swing: 1H, 4H, Daily
