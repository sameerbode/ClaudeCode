# HANDOFF - Heatseeker rules applied to Bullflow GEX (as of Mon 2026-11-23, ~5:35 PM CT)

## 1. Goal
Use the rules from "A complete guide to Heatseeker" on Bullflow's GEX heatmap to find trades,
turn them into explicit if-then rules, and validate them with a train/test backtest using
Bullflow's heatmap Replay (no API access - everything is read from the web UI).

## 2. Files (all in C:\Users\sambo\Projects\ClaudeCode\han-heatseeker\)
| File | What it is |
|---|---|
| HANDOFF.md | This document |
| RULEBOOK.md | Draft rules v0.1 + routine + expiry rules + test protocol |
| backtest_log.csv | One row per ticker-day: 8:30/9:30 CT calls, path, grades, notes (16 rows) |
| splits.csv | 45 replay dates assigned to sets A_train / B_test / C_test / D_test |
| node_timeline_SPX_2026-11-20.csv | SPX OPEX-day node sizes every 30 min (lead/lag study) |
| .claude/settings.local.json | Pre-existing; untouched |

Source guide (not copied, read-only): C:\Users\sambo\OneDrive\Documents\A complete guide to Heatseeker.docx

## 3. Heatseeker guide - key rules (summary)
- Map = dealer gamma by strike x expiry. Yellow/green = long gamma (dealers dampen, pin, mean-revert).
  Purple/red = short gamma (dealers amplify, momentum, squeezes/cascades).
- Cell value = delta-adjusted gamma notional ($), not OI/volume. Bigger |value| = stronger magnet.
- King node = largest |exposure| (star). Read columns left->right; nearest expiry rules intraday,
  later expiries = background bias. If columns conflict, prioritize closest expiry with largest magnitude.
- Vanna (NetVEX): positive vanna + falling IV = dealer buying; negative vanna + rising IV = dealer selling.
  GEX times the move; VEX says whether volatility fuels or dampens it.
  +GEX/+VEX = stable, low vol; -GEX/-VEX = unstable, trending. Mixed: GEX governs price, VEX follow-through.
- Basic rules: find king on nearest expiry; big purple below = fast downside magnet; big yellow above =
  pin/resistance. Stacked adjacent nodes = stronger. Growing node = strengthening magnet; shrinking = fading.
- Targeting: two similar nodes bracketing price = range/chop. Closer + larger node wins.
  Dominant long gamma just above = drift up, pin, fade breakouts. Dominant short gamma just below = drop,
  acceleration, overshoots.
- OPEX: near-term nodes dominate; pinning strengthens in long gamma; short gamma hunts nodes.
  Reshuffles 30-60 min after open and last 30 min. Author sometimes sits OPEX out.
- Advice: don't chase after 80-90% of distance to node is done; a Monday king may matter only late week.
- Plays: buy below yellow king / short above yellow king; short-gamma: enter on rejection/bounce off purple
  king (e.g. reject purple 50 -> puts to yellow 43; hold purple 40 -> long to yellow 50); chase big short-gamma
  nodes below when good long gamma above caps it.
- Patterns: Whipsaw (big nodes at edges, gamma desert in middle - trade only at edges);
  Rainbow Road (many mixed nodes, no king - trade with move or stay out);
  Rug (long gamma above a big short node with a short stack below - short until a long node appears).

## 4. Bullflow access & mechanics
- Login: user already signed in, in the Claude desktop app's BUILT-IN browser pane (sites bullflow.io and
  app.bullflow.io approved "site"). app.bullflow.io = 404; use https://www.bullflow.io/app/home and /app/gex.
- No API (user has no API plan). Do NOT capture the data feed / hook network or websockets - attempted once
  and was blocked as unauthorized; respect that.
- USER DECISION: heatmap only. Do NOT use the Chart view/legend method for the backtest.
  (Chart view has a hover legend with OHLC + top-3 GEX nodes as text, but GEX history there only starts ~Nov 17.)
- TradingView OHLCV for price bars was declined by the user - get price path from the replay highlight row.
- Heatmap is canvas-rendered (numbers only readable via screenshots). Strike labels are DOM text.
- Header numbers (Gamma Flip, Net GEX, Max +/-GEX, price) are LIVE even in replay - don't use them historically.
- Replay: highlighted row on the strike axis = spot at that replay time (~1 strike resolution).
  Blue-highlighted cell = current king. Replay covers 45 sessions: 2026-09-22 .. 2026-11-23.
- Vanna tab exits replay (live only).

### UI coordinates (default pane, 800x600 screenshot frame)
- Gamma (197,56) Vanna (249,56) Heatmap (318,56) Chart (468,56) Levels (546,56)
- Replay / Back to live (605,94); Session date picker (302,515)
- Replay slider y=540: 9:30ET x=65, 9:50 x=92, 10:30 x=172, 11:30 x=286, 12:30 x=399, 1:30 x=515,
  2:30 x=629, 3:50(end) x=770. ~1.9 px per minute.
- Ticker search: find "Search GEX by ticker" -> combobox ref (was ref_235); triple_click, type, Return.
  Changing ticker exits replay and resets session to today.
- Crop for path reads: zoom region [40,130,200,495] scale 0.9 (strike labels + nearest-expiry column).
- Tall view for whole-day node tracking: resize_window 900x1500 -> slider at y=1264,
  x = 72 + 1.78*(minutes since 9:30 ET); crop [40,130,200,1240]. Reset with preset "desktop" afterwards.
- browser_batch max 25 actions. javascript_tool times out at 45 s.

### Page helpers (must be re-pasted after any page reload)
```js
window.__toStrike=async function(target){
 const sc=[...document.querySelectorAll('div')].filter(d=>d.scrollHeight>d.clientHeight+200 && /auto|scroll/.test(getComputedStyle(d).overflowY)).sort((a,b)=>b.scrollHeight-a.scrollHeight)[0];
 const vis=()=>{const sr=sc.getBoundingClientRect(); return [...sc.querySelectorAll('*')].filter(e=>e.children.length==0&&/^\d{1,5}(\.\d+)?$/.test(e.textContent.trim())).filter(e=>{const y=e.getBoundingClientRect().top; return y>sr.top+20&&y<sr.bottom-20})};
 let lo=0, hi=sc.scrollHeight-sc.clientHeight;
 for(let i=0;i<16;i++){ const mid=Math.round((lo+hi)/2); sc.scrollTop=mid; sc.dispatchEvent(new Event('scroll')); await new Promise(r=>setTimeout(r,600)); const V=vis(); if(!V.length) continue; const top=+V[0].textContent, bot=+V[V.length-1].textContent; if(target<=top && target>=bot){ const e=V.reduce((m,x)=>Math.abs(+x.textContent-target)<Math.abs(+m.textContent-target)?x:m); const sr=sc.getBoundingClientRect(); sc.scrollTop+= e.getBoundingClientRect().top-(sr.top+sc.clientHeight/2); sc.dispatchEvent(new Event('scroll')); await new Promise(r=>setTimeout(r,600)); return 'centered '+e.textContent;} if(bot>target) lo=mid; else hi=mid; }
 return 'fail';};
window.__center=async function(off){ const t=document.body.innerText.match(/Heatmap\s*\n\s*\$([\d,]+\.\d+)/); if(!t) return 'no price'; const p=+t[1].replace(/,/g,'')*(1+(off||0)); return 'price '+p.toFixed(2)+' -> '+await window.__toStrike(Math.round(p)); };
// select a replay session (after clicking the Session picker at (302,515)):
const it=[...document.querySelectorAll('*')].filter(e=>e.children.length==0&&e.textContent.trim()=='11/20/26'); it[it.length-1].click();
```
Tip: __center uses the LIVE header price; for past days centre on a known prior close instead
(prior close = live price - live change; or use the previous day's logged close).

## 5. Decisions made with the user
1. Heatmap-only analysis (no chart legend, no TradingView bars, no data-feed capture).
2. Tickers: SPX, SPY, QQQ, IWM, AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA (11).
   DIA EXCLUDED (Friday-only expiries, nodes ~5-18M even on its expiry day). IWM KEPT (log thinness).
   SPX and SPY both kept.
3. Train/test split (splits.csv), consecutive blocks:
   A_train Nov 06-Nov 23 (12 days) | B_test Oct 22-Nov 05 (11) | C_test Oct 07-Oct 21 (11) | D_test Sep 22-Oct 06 (11).
   Rules written/tuned on A only, then FROZEN as v1.0 before testing B, C, D.
4. Test-set discipline: record the 8:30 and 9:30 CT call from the snapshot BEFORE pulling the path.
5. Reading cadence (proposed, user did not object): decision snapshots 8:30, 9:30 (+10:30 trial) CT;
   tracking every 30 min; switch to 15 min after a king breaks and in the last hour (2:00-3:00 CT).
   Keep 10:30 / 30-min tracking in B-D only if Set A shows they add value.
6. Tag every day: OPEX (3rd Fri) / weekly Friday / normal. Nov 20 = monthly OPEX.

## 6. Results so far (backtest_log.csv, 16 rows)
Days covered: Nov 23 (all 12 incl. DIA), Nov 20 (SPX, NVDA, TSLA, META).
| Read | HIT | PARTIAL | MISS | N/A |
|---|---|---|---|---|
| 8:30 CT | 8 | 5 | 2 | 1 |
| 9:30 CT | 12 | 1 | 2 | 1 |

Per row (8:30 / 9:30):
- 11-23 NVDA HIT/HIT (range 160-170, pin 165) | TSLA MISS/HIT (ran 377.5->390, pinned, slid to 385)
- 11-23 SPX PARTIAL/HIT | SPY PARTIAL/HIT | QQQ PARTIAL/MISS (660 magnet faded) | IWM HIT/HIT (low conviction)
- 11-23 DIA N/A/N/A (excluded) | AAPL PARTIAL/PARTIAL | MSFT HIT/HIT (via Nov27 red node, 0DTE thin) | AMZN MISS/MISS (king <10M)
- 11-23 GOOGL HIT/HIT | META HIT/HIT
- 11-20 META PARTIAL/HIT | SPX HIT/HIT | NVDA HIT/HIT | TSLA HIT/HIT
Caveat: Nov 23 + Nov 20 were read at ~hourly cadence (path snapshots 9:50/10:30/11:30/1:30/3:50 ET), and
these 2 days informed the draft rules (in-sample). The spot_1030/1230/1400 columns are approximate; the
'notes' column holds the exact ET path. Consider redoing them at the new 30-min cadence for consistency.

## 7. Findings so far
1. 9:30 CT read beats 8:30 (12 vs 8 hits of 15 graded). Nearly every index broke its 8:30 levels by ~8:50 CT on Nov 23.
2. Green kings PIN and keep growing (GOOGL 14.5M->84M, META 10.8M->89M, SPY 134M->347M, NVDA 7.3M->59.5M).
3. Red kings are WAYPOINTS: price overshoots and the king migrates lower (SPX 7100->7000->6925; NVDA 140->135->130).
4. Thin maps fail: AMZN (king <10M) missed both; DIA unreadable; MSFT 0DTE empty but next weekly red node pulled price.
5. SPX OPEX timeline (node_timeline_SPX_2026-11-20.csv):
   - 7100 and 7000 were already top nodes at the open; 7000 grew -597M -> king (-1.7B) by 11:00 CT, price arrived ~1:30 CT (~2.5 h lead).
   - Next targets (6925/6900) SHRANK while price stalled above 7000, then tripled within 30 min after 7000 broke.
     => Enter toward the next red node only after the current king breaks.
   - Map changes slowly mid-morning, in bursts after a king breaks and in the last hour.
6. OPEX nodes ~5-10x larger than a normal Monday (SPX -1B..-3B vs ~200-400M). Whether lead/lag behavior is the
   same on normal days is UNKNOWN - Set A (weekly Fridays Nov 6, Nov 13 + normal days) must answer.

## 8. Live reads given today (verify tomorrow, Tue Nov 24)
- SPY (after close 11/23): spot ~723.6, gamma flip 726 (short gamma below), net GEX -4.64B,
  Max -GEX -1.01B @700, Max +GEX +480M @775; green 720-730 cluster (Nov 25: +122.6M @730, +107.1M @720),
  red -129M @734, Nov 30 red -216M @727 -> read: Whipsaw 720-730 inside short-gamma backdrop.
- TSLA (after close): 385.72, flip 387.50, net GEX +418M, king +69.6M @400; Nov 27 green stack 380-410
  (+10-15M each); vanna + above 387.5 / - below 385. Scenarios: (1) hold >387.5 -> 395-400 (fade 400);
  (2) reject 387.5 + lose 385 -> 380-382.5 (dip-buy zone); (3) break 380 with rising IV -> 375/370.
  No Nov 24 TSLA expiry. Thanksgiving week; Fri Nov 27 half day.
- NVDA: closed ~164-165 after +31%; Nov 27 cluster 160-170 keeps range bias into Thanksgiving week.

## 9. Next steps (in order)
1. Re-paste page helpers (sec. 4). Confirm still logged in.
2. Finish Set A at the new cadence:
   - Nov 20 remaining: SPY, QQQ, IWM, AAPL, MSFT, AMZN, GOOGL (7)
   - Nov 19, 18, 17, 16, 13, 12, 11, 10, 09, 06: all 11 tickers (110)
   - Optional: redo Nov 23 + Nov 20 at 30-min cadence. Total ~117 ticker-days remaining in A.
   Per ticker-day: full screenshots at 8:30, 9:30, 10:30 CT; crops every 30 min (15 after a king break /
   last hour); log one row; tag day type.
3. Calibrate thresholds on A (min king size per ticker, "near" = strikes, growth %), finalize RULEBOOK v1.0, freeze.
4. Test B, then C, then D (predict-first protocol). Report hit rates per set, per pattern, per day type.
5. Answer open questions: is lead time similar on non-OPEX days? does the 10:30 read add value?
   do 30/15-min reads change grades vs hourly?

## 10. Suggested log schema for Set A onward (extend backtest_log.csv)
date, day_type, ticker, expiry_used, spot/king/size/pattern/call at 8:30, 9:30, 10:30 CT,
path_ET (spot@king every 30 min as "time:spot:king:size;..."), close, king_close, grade_0830, grade_0930,
grade_1030, target_touch_time, notes.
