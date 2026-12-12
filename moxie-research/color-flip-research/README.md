# Color Flip Research — Summary

## What We Did

### 1. Backtested Moxie Color Flip + EOD Strategy
- **Strategy**: On 5-min chart, use 15-min HTF Moxie. Long when Moxie above zero + color flips GREEN. Short when below zero + flips RED. Exit on opposite flip or 3:00 PM CST.
- **Initial results**: 83% WR, +786% PnL over 2020-2026 — looked incredible.
- **Tested 5 strategy variants** (filtered/unfiltered, scalp, EMA cross) in `compare_all_intraday.py`.
- **Tested realistic fills** (next-bar-open + slippage) — strategy held up.
- **Tested OPEX days** — actually performed better on OPEX.

### 2. Discovered Repainting Invalidates Everything
- **Root cause**: TradingView's `lookahead=barmerge.lookahead_on` shows the current HTF bar's FINAL value at the START of the period on historical data. This is future data.
- **Proof** (`repaint_comparison.py`): With repainting 83.2% WR. Without repainting 43.4% WR. The entire edge was fake.
- **Same-TF Moxie** (`same_tf_backtest.py`): Tested Moxie on same timeframe (no HTF). All fail (35-38% WR).

### 3. Compared TOS vs TradingView vs Alpaca
- **TOS strategy report** parsed in `parse_tos_moxie.py` — extracted Moxie values per 5-min bar.
- **TV export** compared in `compare_tos_vs_tv.py`.
- **Finding**: Values differ (TOS ~1.5x magnitude of TV) but the shape, color pattern, and general behavior match visually. Difference is from different data feeds and EMA warmup history.
- **Zero-cross unreliable** across platforms — TOS was negative while TV was positive for 15+ bars in a row.

### 4. Built Multiple Indicator Versions
- `moxie-indicator.pine` — Original Moxie (repaints)
- `moxie-indicator-norepaint.pine` — `[1] + lookahead_on` fix
- `moxie-indicator-v3-live.pine` — Dual confirmed + developing lines
- `moxie-confirmed-with-preview.pine` — Confirmed step-line + developing + yellow background
- `moxie-true.pine` — Clean confirmed-only with gray window for unconfirmed HTF period
- `moxie-true-tos.ts` — TOS study version
- `moxie-color-flip-eod-tos-strategy.ts` — TOS backtestable strategy

### 5. TOS Backtest Confirmed Repainting
- TOS backtest: 404 trades, 79.2% WR — nearly identical to Python repainting result.
- **Reason**: `close(period=AggregationPeriod.FIFTEEN_MIN)` on historical bars shows the FINAL value, same as TV's `lookahead_on`.

### 6. Four-Way Backtest (`four_way_backtest.py`)
Final definitive test with 4 modes:

| Mode | WR | P/L | Real? |
|---|---|---|---|
| 1. REPAINT (TOS/TV backtest) | 83.9% | +$812 | Fake — uses future data |
| 2. REPAINT + DELAYED entry | 93.9% | +$1,075 | Fake — signal uses future data |
| 3. CONFIRMED (prev closed bar) | 44.0% | +$34 | Honest but one HTF bar late |
| 4. DEVELOPING (live TOS sim) | 36.8% | -$49 | **Reality — what live trading is** |

## Key Findings

1. **Moxie Color Flip as a standalone strategy has no edge.** The 80%+ WR was entirely from lookahead bias in backtesting on both TOS and TradingView.
2. **Moxie is a lagging indicator.** It's just MACD histogram × 3. Adding HTF delay makes it lag even more.
3. **TOS and TV repaint the same way on historical data.** Neither platform can honestly backtest developing HTF data.
4. **The developing value (what you see live) generates too many false signals** — 5,681 trades with 36.8% WR.
5. **Platform values differ but pattern matches.** TOS and TV show different absolute Moxie values but same shape/color pattern visually.

## Unfinished Business

### Could Still Explore
1. **Moxie as a FILTER, not a signal** — Use Moxie direction to confirm regime (bullish/bearish) while using something else for entries (price action, volume, VWAP, support/resistance).
2. **Multi-timeframe confluence** — Only trade when multiple timeframes agree (e.g., 15-min AND 1H Moxie both green).
3. **Zero-cross as a regime filter** — Despite cross-platform value differences, using it as a loose filter (not exact timing) might add value.
4. **Test other chart timeframes** — 1-min/5-min, 15-min/1H, 15-min/2H (from `todo.md`).
5. **Combine with other indicators** — RSI, volume, market structure for entries.

### Known Limitations
- Alpaca free tier can't fetch recent SIP data — couldn't get 2026 ground truth values.
- TOS 5-min data limited to ~6 months of history.
- TradingView does NOT auto-repaint past live bars — only on page reload. This is a platform limitation.

## File Index

### Backtests
- `backtester.py` — Core backtesting engine
- `compare_all_intraday.py` — Compare all 5 strategy variants
- `repaint_comparison.py` — **KEY FILE** Proves repainting invalidity
- `same_tf_backtest.py` — Tests same-TF Moxie (all fail)
- `four_way_backtest.py` — **KEY FILE** Definitive 4-way comparison
- `delayed_entry_backtest.py` — Tests delayed entry after HTF close (had bug in repaint mode)
- `realistic_backtest.py` — Next-bar-open + slippage test
- `opex_analysis.py` — Monthly OPEX performance
- `trades_per_day.py` — Trades per day analysis

### Platform Comparison
- `parse_tos_moxie.py` — Extracts Moxie from TOS strategy report
- `compare_tos_vs_tv.py` — TOS vs TV vs Alpaca comparison
- `moxie_live_values.py` — Alpaca ground truth calculator

### Indicators (TradingView Pine Script)
- `moxie-indicator.pine` — Original (repaints)
- `moxie-indicator-norepaint.pine` — No-repaint fix
- `moxie-indicator-v3-live.pine` — Dual confirmed + developing
- `moxie-confirmed-with-preview.pine` — Confirmed with preview window
- `moxie-true.pine` — Clean confirmed-only with gray unconfirmed window
- `moxie-color-flip-eod-v1.pine` — Strategy indicator (repaints)
- `moxie-color-flip-eod-v2.pine` — Strategy indicator (no-repaint)

### Indicators (TOS ThinkScript)
- `moxie-true-tos.ts` — Moxie study with signals
- `moxie-color-flip-eod-tos-strategy.ts` — Backtestable strategy

### Data
- `data/` — CSV exports of trades, TOS values, comparisons

### Docs
- `indicator-analysis.md`, `missing-pieces.md`, `strategies.md`, `strategy-names.md`
