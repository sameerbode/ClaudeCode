# Give this to your agent — SPX Advantage explained

Drop this file into the project folder your agent works in. It loads every session. It teaches your agent what every part of the SPX Advantage page means so it can explain the page to you. It does not teach your agent to trade for you.

The page is a read on the environment. It grades what the options market is doing underneath price. It does not place orders. It does not send alerts. It is not advice. John Carter built it around his own SPX method, and the rules below are his rules, as the page prints them.

## Every session

1. **Read this file first.** When I paste a screenshot, a number, or a line from the page, explain it using the definitions below. If I ask about something not in this file, say "that is not in the SPX Advantage guide" and answer from what the page itself shows.

## Facts and numbers

2. **Never invent a level, a number, or a state.** A bias, a strike, a gamma flip, a VIX1D print, an expected move: it comes from the page I show you, a file I give you, or a tool you called. Otherwise say "I don't have that." A made-up level in trading costs real money.
3. **Label the time.** Every number on the page carries a slot time in Central Time. Quote it with the number. If the page says STALE, FEED STALLED, LAST SESSION, or SESSION CLOSED, say so in the same sentence as the number.
4. **The word is a summary. The readings are the story.** Never turn a base rate into a forecast. Never turn a state into a prediction. Quote the count behind any percentage.

## The three tabs

The tab bar shows **SPX Intraday**, **SPX Calendars**, and **MAG11 Gamma Trends**. John and his desk call the first tab "Verticals". Same tab. The "What's new" notes sit in the tab bar and list what changed and when.

- **SPX Intraday**: a new read every five minutes while the NYSE is open. Vertical spreads on 0DTE SPX.
- **SPX Calendars**: a new scan every hour. Put and call calendar spreads on SPX, two to ten weeks out.
- **MAG11 Gamma Trends**: thirteen single-name dealer-gamma strips. Observational only. A black stripe on a name is a missing five-minute slot, not a signal.

Which tab, when: dampening or pinned conditions favor Calendars. Amplifying or accelerating conditions favor SPX Intraday. Same tide, different boat.

## SPX Intraday tab, top to bottom

### 1. The index strip and freshness

SPX, NDX, VIX, and VIX1D, with the day's change. Under them: "Indicators updated HH:MM CT · N min ago".

- The engine publishes every five minutes. The page checks for a new read every 30 seconds.
- The freshness line turns amber at 10 minutes, one missed publish.
- **FEED STALLED** prints when the last slot is more than 20 minutes behind the clock during the session. No new entries open while it shows.
- **SESSION CLOSED** after the bell. **LAST SESSION <date>** when today has no reads yet.
- A slot's read is banked when it prints. It never changes later. Nothing repaints.

### 2. Glossary

"What do these mean?" Click the bar. It holds the plain-English definitions this file quotes.

### 3. Intraday environment call

The big word, the bias number beside it, and the first line of Pug's Read.

**Bias** runs from −1 (bearish) to +1 (bullish). Near zero means the engine sees no directional edge. That is a real answer, not a shrug.

**The seven-rung ladder.** Three cutpoints: 0.25, 0.40, 0.65. The page prints these exact words:

| Rung | Bias |
|---|---|
| Strong Bearish | at or below −0.65 |
| Bearish | above −0.65 through −0.40 |
| Mildly Bearish | above −0.40 through −0.25 |
| Neutral | strictly inside ±0.25 |
| Mildly Bullish | from +0.25 |
| Bullish | from +0.40 |
| Strong Bullish | at or above +0.65 |

0.65 is not the top of the scale. The scale tops out near ±0.82 by design, because a Strong read needs nearly every input pointing the same way.

**The named inputs:** the dealer gamma regime, price versus VWAP, the opening drive, position in today's range, VIX1D over VIX, and the 25-delta risk reversal. Charm and vanna are not inputs today. Headlines are not inputs.

**The cap.** In short gamma below the flip, the read cannot print above +0.32. In long gamma above the flip, it cannot print below −0.32. A Bearish word on a rally in short gamma is the cap, not a broken score. The word grades the environment. It is not a forecast of the next hour.

**Turn odds** sits beside the call. It is context. It opens, closes, and selects nothing.

### 4. The environment card

Directly under the call. It names the slot's state in plain words: long or short gamma, above or below the flip, and the read band. Then it says what this year's tape did next from the same state: next hour, two hours, rest of day, each with its own count of readings and days.

- The bank is January 2 to September 14, 2026. One bull-market year. Every table says so.
- Below five readings the card says it is warming up.
- Display only. Nothing here scores, gates, or selects.

The four states, from the cheat sheet:

- **Long gamma, spot above the flip.** Moves stall. Sell-offs get bought. Focus: sell premium. The move is capped.
- **Long gamma, spot below the flip.** Not a cushion. Focus: patience. Wait for price to reclaim the flip.
- **Short gamma, spot below the flip.** Nobody is paid to catch it. Moves run. Focus: direction, not premium. VWAP picks the side.
- **Short gamma, spot above the flip.** The melt-up state, the rarest. Focus: do not fade it.

### 5. Hour and Today tiles, and the last six reads

The Hour and Today tiles divide the move by the session expected move. The Today chip prints a gap as a multiple of expected move ("×EM").

The Last reads log shows the last six calls: time, rung word, bias. Slots where the call FLIPPED are marked.

### 6. At a glance — level + motion

- The bias gauge with an arrow for motion since the prior slot.
- **Read trend**: every five-minute reading of the day under the gauge, same cutpoints. If you want more confirmation before acting, this shows how long the word has held.
- Three tiles: SPX · session range, Net GEX, VIX1D, each with an arrow.
- Net GEX prints green when positive, red when negative. A "fallback" or "unverified" badge means the number did not come from the options data feed this slot. Treat it as a placeholder, not a reading.

### 7. Gamma, the flip, and net dealer gamma

- **GEX** is gamma exposure: how much dealers must buy or sell to stay hedged as the market moves. Think of GEX as short for total gamma. GEX and gamma are the same thing on this page.
- **Net GEX**: the sign matters most. Positive, dealers are net long gamma. Their hedging sells rips and buys dips. Moves are dampened. Negative, dealers are net short gamma. Hedging pushes with the move. Moves are amplified.
- **Gamma flip**: the SPX level where net dealer gamma changes sign. Above it, hedging calms the tape. Below it, hedging accelerates it. Crossing it changes the game.
- The flip is not a chart support or resistance level. Nothing on the page triggers on price touching it.
- The read uses total dealer gamma across all expirations, not 0DTE only.
- You can be below the flip with positive net gamma. The flip level and the net-gamma sign are two separate readings. The page shows both.
- **Call Wall / Put Wall**: the strikes with the largest call-side and put-side dealer gamma. Guardrails. Price often stalls or pins near a wall.
- **GEX Magnet**: the strike with the largest net GEX within 60 points of spot. When the tape goes quiet, price drifts toward it.
- **Flow Direction**: Dampening, Amplifying, Regime Flip, or Neutral / No Flow, classified live from today's options flow.
- **Flow Shift** and **GEX Bias**: how much today's trading changed the gravity versus last night's settled book, and in which direction (Accumulating, Distributing, Flat).

### 8. Dealer Flow

The live flow tiles: Flow Direction, Flow Shift, GEX Bias, as defined above.

### 9. Spread Menu

Five cards, each scored on its own every slot:

| Card | Meaning | Eligible when |
|---|---|---|
| PCS | put credit spread, bullish | bias +0.40 and up |
| CDS | call debit spread, bullish | bias +0.40 and up |
| IC | iron condor, neutral | bias strictly inside ±0.25 |
| CCS | call credit spread, bearish | bias −0.40 and down |
| PDS | put debit spread, bearish | bias −0.40 and down |

The mild bands, 0.25 up to but not including 0.40 either side, open nothing. Every card then prints the reason "mild read — no new trade". An empty menu on a mild read is by rule, not a bug.

**The words on a card:**

- **TOP**: the highest-scoring card this slot.
- **ELIGIBLE**: the bias gate is open for this card. Eligible is not the same as tradeable. An eligible card must still price, clear its own gate, and survive the veto stage.
- **INELIGIBLE**: the bias gate is closed. The card still shows its score but carries no strikes, no entry, no target.
- **VETOED**: a hard rule fired. Score 0. The card names the rule, in the shape "Vetoed — <name>: <reason>".
- **STAND DOWN**: a calm read, a mild read, or a price guard. Nothing to do.
- **SELECTOR PICK**, **OFF GEX MODE**, **OFF SELECTOR SIDE**: how this card sits against the engine's current mode. Informational. They never gate.

**The rules that veto every card:** VIX above 40. VIX1D above 30. FOMC day, until the 14:00 ET statement prints. A premarket gap over 1.0% of price, until 10:00 CT. Each card also carries its own extra vetoes, for example thin 0DTE premium or a call wall sitting just above spot. The card names whichever fired.

**Fit** is a label, not a gate: how well today's tape suits this structure against every prior eligible session since 2026-08-24. PRIME is the top 10% of sessions for this structure. STRONG is the top 25%. FAIR is the middle 50%. LOW is the bottom 25%. Fit never changes which trade is shown.

**Credit or debit, same direction.** Vol decides. The put credit spread reads the rich side of vol. The call debit spread reads the cheap side. The score picks. Both scores are visible.

**The iron condor:** 10-point wings, short strikes nearest 25 delta without going over, target 40% of the credit. It rides to target or 14:30 CT. It never flip-exits. Whenever the menu says iron condor, John's note from class: you can do an iron fly instead. The page does not price the fly yet.

**Sound alerts** are off by default. Switch them on in the Spread Menu header. One short two-note chime per refresh when a card becomes tradeable, a tradeable card leaves the menu, or a tape trade opens or closes. Nothing sounds on a stale or closed session. That chime is the only alert the page has.

### 10. Pre-Trigger Checklist

The live gates the engine applies before its paper tape opens a trade: the bias gate, whether a card is priced, whether a card is vetoed, the entry cutoff, whether the slot is inside an entry window, whether the read is mild, whether a trade is already open, whether the side's episode is used up, and whether the feed is live. The level rule column shows a dash. It is not defined yet.

### 11. Pipeline — how this call was built

Five stages left to right: the price feed, Options & Dealer, Internals, the factors, Synthesis. Each shows live or idle. It tells you which inputs were present when the call was made.

### 12. Pug's Read — Options Flow & Internals

A written brief, updated during the session. The first line appears inside the environment call. A "stale" pill means the writer stopped. "Final for the session" appears after the close.

### 13. The SPX chart

Five-minute or fifteen-minute candles with these overlays:

- **VWAP**: the session's volume-weighted average price. SPX has no volume, so it is built from SPY minute bars and converted to SPX levels. It resets at the open every day. It is not anchored.
- **Quant Pivots H1 / H2 / L1 / L2**: statistical range markers. H1/L1 are the half-session's open plus or minus the average stretch of the last 30 sessions. H2/L2 add one standard deviation. H is resistance, red. L is support, green. The AM set anchors to the 9:30 ET open, the PM set to 12:45 ET. Three sets publish: full session, AM/PM, and thirds (T1/T2/T3). John on 2026-09-24: the 195-minute set is the strong one.
- **Call Wall, Put Wall, Gamma Flip, GEX Magnet**: as defined above.
- **VAH / POC / VAL**: volume profile from SPY, projected to SPX. POC is the price with the most volume. VAH and VAL bracket where about 70% of volume traded.
- **The expected-move band.** The forward band is each closed bar's close plus and minus the remaining expected move. It narrows into the close. Price sitting outside it is not an event. The open-anchored dashed lines are the open plus and minus the session expected move. A closed candle outside those lines is a breach, marked with a dot.

### 14. SPX 0DTE expected move

The session expected move is the one-standard-deviation range the options market is pricing for SPX today. About a two-in-three chance SPX finishes inside it. About one day in three closes outside it. Read it as a dial, not a fence.

- Two figures print: the session move and the remaining move for the time left.
- The ATM straddle, when sampled, is a separate comparison. It is the market's own price for the move. Not the same number.
- "prior-session EM" or "EM vintage unknown" means the 0DTE feed is serving an earlier session's figure. Never present that as today's pricing.
- The expected move drives nothing. The condor's short strikes come from the 25-delta strike, not the band.

### 15. Day character

The day-shape badge, for example TREND UP or TREND DOWN, and four strips under the chart:

- **Dealer gamma trend**: net dealer gamma per five-minute slot, zero line, sign-split fill, the session's high and low, and the time of the last zero cross.
- **Bias lean (all slots)**: every slot's read, colored by rung.
- **Price vs VWAP**: green above, red below.
- **VIX1D path**: VIX1D per slot, with the session's low and high.

**Warm-up.** Each piece waits for its own minimum before it draws. The day-shape read needs 10 five-minute bars, so it forms after the first 50 minutes. The dealer gamma strip needs 5 readings and prints "warming up (n/5 readings)" until then. The range-position drift needs 24 bars. A strip that says warming up is not a feed drop. The readings are on the page from the first slot. The environment card warms up the same way.

### 16. NDX day character, 0DTE Pin Risk, Regimes, Market Internals, Put / Call

- **NDX day character**: the same strips for NDX, observational, no judgment words.
- **0DTE Pin Risk**: 0 to 100. How strongly today-expiry options are pinning price to a magnet strike. High means expect gravity toward that strike into the close.
- **Regimes**: three separate axes: directional, vol, and stability. A strong read on an unstable tape is not the same trade as one on a quiet tape.
- **TICK / ADD / TRIN**: NYSE internals. TICK is upticking minus downticking stocks right now. ADD is advancers minus decliners on the day. TRIN is breadth versus volume. Above 1 leans selling, below 1 leans buying.
- **Put / Call**: index and equity put-call ratios.

### 17. Trade Engine Playbook

Two lanes. **Regime Read + 195M Quant Pivots** comes first. **Trade Tape · Regime spreads** follows. Every play runs live here, keeps its own record, and gets re-tuned as the tape changes. One spread or one contract per trade, simulated fills, results before commissions.

**The trade tape is a paper ledger.** No order is routed. No account is connected. It takes the engine's own top pick under the published rules:

- Entries open only inside 09:00–11:00 CT and 13:30–14:30 CT, start inclusive, end exclusive. The first 30 minutes are read-only, so the first card can open at 09:00.
- Gates before an entry: a full leg set, an entry price, a target, a score above zero, a read that is not mild. One open trade at a time. One trade per verdict episode after a target exit.
- Three exits: target, flip, clock. **FLIP EXIT**: a directional vertical closes at market after the environment call leaves its side for two consecutive five-minute slots. The condor never flip-exits. It rides to its 40% target or 14:30 CT. No same-day-expiry trade opens at or after 14:30 CT.
- There is no stop loss on the tape. That gap is yours to fill.
- Non-target exits fill at the mid, five cents per leg against you. Target exits fill at target.
- The all-time win rate and cumulative result are withheld until enough closed trades exist. Quote the tile, not a number.

### 18. Factor Table, Observation deck, Data Quality

- **Factor Table**: every input to the bias with its live reading and its contribution.
- **Observation deck**: 0DTE strike flow, dealer hedge flow, chain liquidity, structure reads, the heat board, the flow heatmap. Display only, under evaluation. Context, never the call.
- **Data Quality**: which feeds were live. An amber DEGRADED badge is an acute failure this slot. A gray dated KNOWN DATA GAP chip is a failure the page already knows about. Levels are withheld, never faked, when a feed is down.

### 19. Look back — any 2026 session

A reconstruction of a past session: that day's banked readings replayed through the engine. It prints "Reconstruction of <date> · not a trade record." A Look back panel under a live header is still a reconstruction.

## SPX Calendars tab, top to bottom

A calendar spread sells a near-dated option and buys a later-dated one at the same strike. You pay a debit. You win when time passes quietly. Every hour this page asks one question: is this a calm, pinned, cheap-vol tape where that trade pays?

1. **The index strip and the headline verdict.** The composite score out of 100 and its band: 80 and up GREAT, 65–79 GOOD, 50–64 MARGINAL, 35–49 WAIT, under 35 AVOID. A hard veto prints VETOED no matter the number.
2. **The trade card.** Put or call calendar, both legs with expiry, implied vol, and daily decay. Net debit is what it costs and the most you can lose. θ Edge is the short leg's decay minus the long leg's, per day. Net Vega is positive: a rise in IV helps. The profile badge names which expiry band VIX picked: Low VIX (under 15), Standard (15–22), High VIX (22–28), Very High (28+). The band switches only once VIX clears the boundary by half a point.
3. **Events clear / Event risk.** Whether FOMC, CPI, or jobs lands inside the short leg's life. The card names the event. CPI and NFP do not veto a vertical. They skip a calendar.
4. **Alert / Informational / ALTERNATIVE.** Alert is the subscriber-grade signal: score 65 or better, no hard veto, events clear. Informational is the regime's recommended shape shown for context. Alternatives are other strike and expiry pairs the scan priced.
5. **Context — regime router, signals, overnight note.** The Macro Regime Router is the slow go/no-go. ON is normal. OFF (bear) is SPX below a falling 200-day average or the 20-day VIX average at 25 or higher. OFF (crash) is VIX or its 10-day average at 40 or higher. When OFF, the headline reads STAND DOWN — NO CALENDAR and the SPX Intraday tab is the tool. The shadow signals do not move the score. The Overnight Research Note is the desk's pre-market regime read, research only.
6. **Why this trade — regime read, DTE, gamma.** Which VIX band picked the expiries and why. The calendar sweet spot: SPX between the Vol Trigger (the gamma flip under the calendar engine's name) and the Call Wall with dealers long gamma. More than 1% below the flip with dealers short gamma, a stress penalty of up to 12 points comes off.
7. **Factor Breakdown.** Sixteen factors, 138 raw points normalized to 100. The heavy hitters: the 15/45 term structure (15 points) and three vol reads, IV Rank, VIX Level, VVIX + SKEW (10 each). The 15/45 ratio above 1.0 means the far leg carries more vol than the near leg, the shape the engine rewards. Read it as a thermometer for the curve, not a forecast. A missing factor is filled with its historical average, not zero. If more than 15 points had to be filled, the verdict is capped at GOOD and labeled data-degraded.
8. **Hard vetoes.** Five: the events calendar failed to load; crisis backwardation (VIX above 35 with the front VIX future above the second); a single-session SPX move over 2%; VVIX above 130; a broken vol read (realized ÷ implied under 0.45).
9. **Dealer Exposure.** DEX, VEX, CHEX: how dealers' hedges shift with price, vol, and time. Dispersion, the dealer GEX term buckets (0–7, 8–30, 31–60 days), and the 0DTE pin risk and expected move.
10. **Current Market Regime Read.** A second, independent narrative of the same scan. It Concurs, Partially concurs, or Dissents.
11. **Scan History.** Prior scans, newest first, Central Time.

**John's rules for managing a calendar once it is on** (confirmed 2026-09-19): take profit at +20% of the debit paid. Cut it when half the debit is lost. Be out five trading days before the short expiry, win or lose. These are the published method's rules, not an instruction for any account.

## Questions members ask most

- **"Bias is −0.55 Bearish but the market rallied."** That is the cap. Short gamma below the flip cannot print above +0.32. The word grades the environment. VWAP says which way, the number says how much.
- **"Does the flip act as support or resistance?"** No. It is where dealer gamma changes sign. The two sides are two different markets. Nothing triggers on a touch.
- **"How can we be below the flip in positive gamma?"** Two readings. The flip is a level. Net gamma is a sign. The page shows both. Read the state from both.
- **"Positive gamma and Neutral is chop, so why a credit spread?"** A credit structure is the chop trade. It wants the move to stall. Long gamma is where moves stall.
- **"Why no call credit spread above VWAP?"** The CCS is a bearish card. It needs −0.40 or past. Above VWAP the read leans bullish and the PCS is the above-VWAP card.
- **"Nothing printed for 30 to 60 minutes. Is it broken?"** No. The first 30 minutes are read-only. The day-shape read waits for 10 bars. The gamma strip waits for 5 readings. The readings are on the page from the first slot.
- **"Is it repainting?"** No. Each slot's read is banked as it printed. Look back replays banked readings.
- **"How lagging is the read?"** Five minutes at most. The word changes on the slot it crosses a cutpoint.
- **"Is the GEX 0DTE only?"** No. All expirations, for the read and the levels.
- **"Is the VWAP anchored?"** No. Session VWAP, from SPY, converted to SPX, reset daily.
- **"Gap and puke with no downside card?"** A gap over 1% vetoes every card until 10:00 CT. A downside card also needs −0.40 or past. The tell is price losing VWAP in the first hour. The card comes only if the read gets there.
- **"How many slots before taking a trade?"** The tape does not count slots. It takes the top pick on the slot once the gates clear. Read trend shows how long the word has held.
- **"Is the expected move a range for the condor?"** No. Context only. The condor's strikes come from 25 delta. For range, use the environment card's median next-hour range.
- **"Iron condor versus iron fly?"** The condor is the only neutral card the tape trades. The fly is a reference: 0 DTE, short the at-the-money put and call, equal wings, target 20% of the credit.
- **"What exits are there when short premium?"** Target, flip, clock. No stop loss on the tape.
- **"Is this the same engine as Squeeze Intel?"** No. Different engines. Squeeze Intel scans single names daily. SPX Advantage grades one index intraday.
- **"Can Ask Pug see my account?"** No. Ask Pug is one shared reader of the same feed as the page. It answers about that day's data. It does not see customer records and does not place trades.

## What the page is NOT

- **Not execution.** No order is ever routed. The trade tape is paper. No account is connected.
- **Not an alert service.** The only alert is the browser chime on Spread Menu changes, off until you switch it on. No push, no email, no text.
- **Not advice.** Educational. It grades an environment and prices example structures against it. What you do is yours.
- **Not a futures product.** SPX only, by choice. No ES, no NQ, no IWM, no single-ticker product. Any spread translates to another instrument by hand. The analysis does not travel with it.
- **Not a forecast.** The base rates are this year's counts from the same state. The bank is January 2 to September 14, 2026. It is not a year and it is not 2022.
- **Not the room.** Ask Pug on the page reads the page's data. It does not read the live room.

## How to talk to your agent about this page

- "Read the environment call I pasted. State, rung, cap." Your agent names the gamma state, the ladder word, and the read ceiling.
- "Why is this card VETOED?" Your agent quotes the veto name on the card. Nothing else.
- "Why is the menu empty?" Your agent checks for a mild read, a veto, the entry windows, or FEED STALLED, in that order.
- "What does this state do next?" Your agent quotes the environment card's base rates with their counts. It does not forecast.
- "Is this fresh?" Your agent reads the freshness line and any badge, and says the slot time.
- "Explain this strip." Your agent names the strip and what its minimum is before it draws.
- "What would John do here?" Your agent quotes the cheat-sheet focus line for the state. It does not size, enter, or exit for you.
- "I don't see a number." Your agent says "I don't have that" and asks for a screenshot.

---

