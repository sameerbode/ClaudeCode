# S14c: EMA 8/21 + MOXIE Regime (5% Std) — Next Steps

## Status: Extended testing done (378 stocks), scanner built ("Regime Rider"), hourly tested (not viable)

## TODO

### 1. Extended Stock Testing — DONE
- [x] Tested S14c (5% std) across TECH (41), IBD50 (51), GROWTH FOCUS (293)
- [x] Results: 42% of stocks profitable, but winners are big enough to pull average positive
- [x] Top performers: SNDK +679%, CIEN +515%, AU +233%, COHR +211%
- [x] Works best on trending stocks, worst on choppy/range-bound
- [x] Full results: `results/S14c_extended_test.md`

### 2. Daily Scanner — DONE
- [x] Built "Regime Rider" scan in `moxie_scanner.py`
- [x] Shows active signals: ticker, LONG/SHORT, entry date, entry price, P&L, MOXIE, EMA state
- [x] All 24 symbol lists from Symbols folder auto-loaded as universes
- [x] Watchlist feature: star symbols from any scan, view separately
- [x] Running at http://localhost:5051

### 3. Hourly Timeframe Test — DONE (not viable)
- [x] Tested on PLTR and TSLA — EMA 8/21 is too fast on hourly (34-92 trades vs 5-10 on daily)
- [x] ~23% win rate on hourly vs ~50%+ on daily
- [x] Extended hours even worse — 2.5x more trades, all noise from thin pre/post-market volume
- [x] Strategy is fundamentally daily-only

### 4. Production Website Launch
- [ ] Turn Regime Rider scanner into a polished, professional web app
- [ ] Clean UI/UX: responsive design, mobile-friendly, loading states, error handling
- [ ] Deploy independently (Vercel, Railway, or VPS) with a real domain
- [ ] Auth/login if needed for private use, or public with rate limiting
- [ ] Persistent database instead of JSON files (PostgreSQL or SQLite)
- [ ] Scheduled scans that run automatically (not just on-demand)

### 5. Pre-Close Alert Scanner (2:30 PM ET daily)
- [ ] Scheduled scan at ~2:30 PM ET (30 min before close) across all symbol lists
- [ ] Detect stocks where: if the current price holds through close, an EMA 8/21 crossover would trigger
- [ ] Logic: simulate today's close at current price → compute EMA 8/21 → check if cross happens today + MOXIE conviction passes
- [ ] Send alert/notification with the list of "about to trigger" symbols
- [ ] Delivery: push notification, email, Slack webhook, or SMS (Twilio)
- [ ] Benefit: enter the trade same-day at close instead of chasing next morning's open

---

## MOXIE Research (broader, not S14c-specific)

### 6. MOXIE Divergence Indicator
- [ ] Fix `moxie_divergence.pine` — currently catches minor pivots, misses major divergences
- [ ] Add ATR-based pivot significance filter (1-2x ATR from surrounding bars)
- [ ] Highest-of-pivots approach — connect dominant peaks, not just nearest ones
- [ ] Tested on AMD daily — two major bearish divergence peaks missed, caught insignificant one instead
- [ ] Consider: build divergence scan into moxie_scanner.py (detect price making new highs while MOXIE makes lower highs)
- [ ] Reference: `indicators/moxie_divergence.pine`, memory: `project_divergence_improvements.md`

### 7. MOXIE 15-Minute Timeframe
- [ ] Research MOXIE behavior on 15-min charts — does it produce usable signals intraday?
- [ ] Key questions: what HTF should MOXIE reference? (1H? Daily?)
- [ ] Test on liquid stocks (TSLA, NVDA, SPY) — is there enough signal-to-noise?
- [ ] If viable: build intraday scan/alert — "MOXIE just flipped bullish on 15min"
- [ ] If not viable: document why (same reason hourly Regime Rider failed? or different?)
- [ ] Consider: 15-min MOXIE crossover as a day-trade entry filter

## How to Invoke
Run any of these from the moxie-research2 directory:
- "What's next for S14c?" → shows this file
- "Launch Regime Rider as a production website" → triggers #4
- "Build the pre-close alert scanner" → triggers #5
- "Fix MOXIE divergence indicator" → triggers #6
- "Research MOXIE on 15 min" → triggers #7

## Strategy Reference
- **File**: `strategy.py` → `strategy_s14c_relaxed()` (with tolerance as % of std, needs update)
- **Results**: `results/S14c_moxie_std5.md`, `results/S14c_moxie_std8.md`
- **Entry**: EMA 8 crosses 21 + MOXIE regime conviction (5% std tolerance)
- **Exit**: EMA 8 crosses back
- **Best on**: Trending stocks (RKLB, PLTR, TSLA)
- **Worst on**: Choppy stocks (NVDA)
