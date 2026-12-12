# Research Facts — 15m EMA Cross with HTF BX Bias

NQ, 8/21 EMA cross, 2016–2026 (10,852 trades). MNQ $2/pt.

---

## Fact 1: Weekly BX state determines profitability
- [ ] Reviewed
- **N_DOWN** (neg & falling): +10,175 pts — best state, 73% of all profit
- **P_DOWN** (pos & falling): +5,272 pts — second best
- **P_UP** (pos & rising): +422 pts — basically flat
- **N_UP** (neg & rising): -1,823 pts — only losing state, both sides lose

## Fact 2: Falling states = profit, rising states = chop
- [ ] Reviewed
- Volatility drives the edge, not trend alignment
- N_DOWN and P_DOWN have bigger avg wins (+119 and +90 pts) vs P_UP and N_UP (+67 and +81 pts)
- The strategy profits from directional moves, not from being in the "right" trend

## Fact 3: Monthly BX adds real signal to weekly
- [ ] Reviewed
- Weekly N_DOWN + Monthly P_UP: **+7,510 pts, PF 1.273** — best combo (weekly dip in monthly uptrend)
- Weekly N_DOWN + Monthly N_DOWN: +3,679 pts — works but worse DD (-$6,343 vs -$2,842)
- Weekly N_DOWN + Monthly P_DOWN: -2,059 pts — loser (trend rolling over at all levels)

## Fact 4: Daily BX acts as timing filter, not bias
- [ ] Reviewed
- Within Weekly N_DOWN + Monthly P_UP: daily BX < 0 gave +7,380 pts vs daily BX > 0 gave only +130 pts
- Within Jan-Apr 2026 bear window: shorts best when daily BX > 0 (shorting the bounce): PF 2.27, +1,608 pts
- Both sides lose when daily BX < 0 within weekly negative — chop zone, move already happened

## Fact 5: Longs dominate in N_DOWN
- [ ] Reviewed
- Counterintuitive — in the most bearish weekly state, longs made +9,381 pts vs shorts +794 pts
- Mean-reversion snaps are huge in falling markets
- This is with SAR (always in market), not directional filtering

## Fact 6: N_UP = stay out entirely
- [ ] Reviewed
- Weekly negative but rising — nothing works: longs -1,215, shorts -608
- Choppy recovery zone between selloff and next trend
- Both daily splits also lose within N_UP

## Fact 7: Merge bug was corrupting trade data (FIXED)
- [ ] Reviewed
- `pd.merge` on session_date was scrambling row order, misaligning prices across dates
- Fixed by switching to `pd.Series.map` for HTF BX mapping
- Verified: trade exits now match actual EMA cross timing

## Fact 8: Proposed strategy framework (NOT YET BUILT)
- [ ] Reviewed
- Monthly + Weekly BX → set bias direction
- Hourly BX pulling back against bias → entry window opens
- 15min EMA cross → precise entry trigger
- Hourly BX cycle completes (peaks then flips) → exit
- Non-SAR: directional trades with defined exit, not always in market
