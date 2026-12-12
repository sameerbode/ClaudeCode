# Tr3ndy Edges — Backtest Insights

Running log of edge-related backtests. Append a new section after each test.

---

## Test 1 — Daily Edge Touch → MID / Opposite Edge

**Date:** 2026-04-08
**Script:** `backtest_daily_edges.py`
**Universe:** SPY, QQQ, AAPL, TSLA, NVDA, MSFT, AMZN, META, AMD, GOOGL
**Data:** 30-min bars, last 60 days (yfinance)
**Levels:** prior daily H/L → LE = 0.887, MID = 0.5, UE = 0.887

**Question:** After the first intraday touch of an edge, what % of sessions reach MID and the opposite edge same day?

### Results (combined)

| From | n | → MID | → Opposite Edge |
|---|---:|---:|---:|
| Lower Edge (LE) | 347 | **42.7%** | 18.7% |
| Upper Edge (UE) | 319 | **42.6%** | 17.2% |

Per-ticker table in conversation log / script output.

### Insights
- Symmetric — no directional bias from edge touches.
- Reaching MID after an edge touch is ~coin flip (~43%).
- Full traverse to the opposite edge is rare (~18%).
- Touch frequency: ~58% of sessions touch LE, ~53% touch UE — these levels get tested often, so they're meaningful reference points.
- **Implication:** edge-touch alone is not a high-conviction reversal signal. Needs a filter (trend zone, time-of-day, or confluence with another indicator).

### Caveats
- Only 60 days of data (yfinance 30m limit).
- First-touch timing not bucketed (9:31 vs 3:30 are very different setups).
- No trend-zone filter (Tr3ndy's bullish/bearish classification not applied).
- No stop logic — doesn't measure how often LE→MID happens *before* breaking below LE.

### Follow-ups to test
- [x] Extend sample size — done in Test 2 via Alpaca 5y.
- [ ] Bucket first-touch by time-of-day (morning vs midday vs afternoon).
- [ ] Filter by prior-day trend zone (EXTREME BULLISH / NEUTRAL / EXTREME BEARISH etc.).
- [ ] Add stop: how often does LE→MID succeed before price breaks N% below LE?
- [ ] Add weekly/monthly edge confluence — does an LE that aligns with weekly LE have a higher hit rate?

---

## Test 2 — Same Test, 5-Year Sample (Alpaca 5m IEX)

**Date:** 2026-04-08
**Script:** `backtest_daily_edges.py` (now uses Alpaca 5m bars, IEX feed)
**Universe:** Same 10 tickers
**Data:** 5-min RTH bars, ~5 years (~6,500 LE events, ~7,400 UE events)

### Results (combined)

| From | n | → MID | → Opposite Edge |
|---|---:|---:|---:|
| Lower Edge (LE) | 6554 | **38.9%** | 15.5% |
| Upper Edge (UE) | 7426 | **38.7%** | 16.7% |

### Insights
- Bigger sample brought hit rates **down ~4 points** vs the 60-day test (42.7% → 38.9%). The short-window result was optimistic.
- **Symmetry confirmed** at scale — LE and UE behave nearly identically. No directional edge from touching alone.
- **UE touches outnumber LE touches** in 9/10 tickers (7426 vs 6554). Past 5y bull-market regime — stocks pressed upper edges more often.
- Per-ticker MID hit rate is tight (35–42%). Pattern is robust across names; not a quirk of one stock.
- Headline number to remember: **after touching an edge, ~39% chance of reaching MID, ~16% chance of reaching the opposite edge, same session.**

### Trading implication
- Edge touch alone is **not** an actionable reversal signal — base rate to MID is below 50%.
- The 16% opposite-edge rate is the realistic ceiling for a "fade the edge, target the other side" trade with no filter. Need filters (trend zone, time of day, confluence) to push this to a tradeable hit rate.

### Caveats
- Free IEX feed only (lower volume than SIP) — fine for these 10 mega-caps but level precision could differ slightly from full-market data.
- Still no time-of-day, trend-zone, or stop-loss filtering.

---

## Test 3 — Weekly / Monthly / Yearly Edges (20y daily bars)

**Date:** 2026-04-08
**Script:** `backtest_htf_edges.py`
**Universe:** Same 10 tickers
**Data:** Daily bars, 20 years (yfinance). Levels = prior W/M/Y H/L → 0.887 / 0.5 / 0.887.

### Combined results

| Timeframe | LE n | LE→MID | LE→UE | UE n | UE→MID | UE→LE |
|---|---:|---:|---:|---:|---:|---:|
| **Weekly** | 5026 | **57.6%** | 25.1% | 6442 | 45.6% | 18.5% |
| **Monthly** | 1044 | **51.6%** | 21.1% | 1560 | 38.3% | 16.3% |
| **Yearly** | 64 | **65.6%** | 39.1% | 157 | 31.2% | 10.2% |

### Cross-timeframe LE→MID hit rates

| Timeframe | LE→MID | UE→MID | Asymmetry |
|---|---:|---:|---:|
| Daily (Test 2)  | 38.9% | 38.7% | none |
| Weekly  | 57.6% | 45.6% | **+12 pts LE** |
| Monthly | 51.6% | 38.3% | **+13 pts LE** |
| Yearly  | 65.6% | 31.2% | **+34 pts LE** |

### Insights — KEY FINDING
- **Higher timeframes show a strong bull-side asymmetry** that does NOT exist on the daily.
- **Lower edges become tradeable on weekly+:** touching weekly LE → 58% to MID, 25% all the way to UE. n=5,026, robust.
- **Upper edge fades do not work on HTF:** UE→MID hit rates stay around the daily baseline (38–46%). No edge.
- Daily-edge results were symmetric because intraday noise dominates. HTF strips the noise and exposes the directional bias of the underlying regime.
- **Likely cause:** the 20y sample is dominated by a bull market — HTF dips into structural support get bought, HTF rallies don't mean-revert. Worth re-running on a bear-only subset to confirm.
- **Yearly** results are suggestive only (n=64 LE events).

### Trading takeaways
1. **Weekly LE bounce** is the cleanest setup discovered so far — 58% to MID, 25% to UE, n=5k.
2. **Don't fade UE on HTF** — no statistical edge.
3. Daily edges = noise; HTF edges = signal.
4. Tr3ndy's "lower edges are buyable" intuition is empirically supported, but only on weekly+.

### Caveats
- 20y sample is heavily bull-biased. Need to bucket by macro regime (uptrend vs downtrend) to know if the LE bounce edge survives in bear markets.
- Yearly sample too small for confident stats.
- 10-ticker universe is all mega-cap US tech-heavy. Generalization to small caps / sectors / international not tested.

### Follow-ups
- [ ] Re-run weekly on bear-market years only (2008, 2022) to test regime dependence.
- [x] Extend universe to ETFs — done in Test 4.
- [ ] Test "weekly LE bounce" as an actual entry: enter on touch, target MID, stop X% below LE → realized R/R and equity curve.
- [ ] Combine HTF LE confluence with daily LE — does daily LE bouncing AT a weekly LE jump above 60%?

---

## Test 4 — Weekly Edges, Indices/ETFs vs Single Stocks

**Date:** 2026-04-08
**Question:** Do diversified baskets show stronger weekly LE bounce than single stocks?
**New universe:** IWM, RSP, XLE, XLP, XLF, KRE (compared to MSFT, AMZN, AMD, TSLA from Test 3)

### Combined results (sorted by LE→MID)

| Bucket | Symbol | LE n | LE→MID% | LE→UE% | UE→MID% | LE asym |
|---|---|---:|---:|---:|---:|---:|
| Index | SPY | 503 | 67.4 | 30.4 | 44.6 | +22.8 |
| Sector | XLP | 540 | 66.3 | 27.4 | 49.9 | +16.4 |
| Index | IWM | 555 | 63.2 | 26.8 | 49.8 | +13.4 |
| Index | QQQ | 503 | 63.0 | 28.4 | 43.7 | +19.3 |
| Index | RSP | 515 | 61.6 | 26.6 | 44.9 | +16.7 |
| Sector | XLF | 540 | 61.1 | 25.0 | 48.9 | +12.2 |
| Sector | XLE | 558 | 58.1 | 23.1 | 47.4 | +10.7 |
| Stock | MSFT | 531 | 58.0 | 27.1 | 51.5 | +6.5 |
| Stock | AMZN | 536 | 56.3 | 25.4 | 47.2 | +9.1 |
| Sector | KRE | 577 | 55.1 | 24.1 | 51.3 | +3.8 |
| Stock | AMD | 573 | 51.7 | 20.8 | 48.8 | +2.9 |
| Stock | TSLA | 439 | 50.3 | 22.1 | 45.5 | +4.8 |

### Insights — KEY FINDING
- **Indices > sectors > single stocks.** All 6 ETFs land *above* all 4 single stocks on LE→MID. KRE is the only "ETF" that behaves like a single stock — narrow regional banks lack diversification.
- **Best LE bounces:** SPY 67.4%, XLP 66.3%, IWM 63.2%, QQQ 63.0%, RSP 61.6%. These are the high-conviction names.
- **Defensive sectors strongest:** XLP (consumer staples) is #2 overall — low-beta basket = strong mean reversion at weekly LE.
- **The "indices > stocks" pattern is mechanical:** weekly LE acts as support more reliably as idiosyncratic risk falls. Diversification damps single-name shocks that would otherwise blow through the level.
- **UE→MID base rate (44–51%) is stable across the entire universe** — upper-edge fades remain useless regardless of diversification.

### Trading takeaway
**Weekly LE bounce strategy should trade broad index/sector ETFs only.** Best targets: SPY, XLP, IWM, QQQ, RSP, XLF. Avoid: single stocks, narrow sector ETFs (KRE).
