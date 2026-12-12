# Heatseeker-on-Bullflow Rulebook (draft v0.1)

Source: "A complete guide to Heatseeker" + Bullflow GEX heatmap replay backtest
(see backtest_log.csv). Sample so far: 16 ticker-days (Nov 20 + Nov 23, 2026).
Thresholds below are provisional until more days are logged.

## Routine (times CT)
1. 8:30 - open snapshot. Form a hypothesis only. Do NOT trade the first ~20 min
   (in the sample, nearly every index flushed through its 8:30 levels by ~8:50).
2. 9:30 - decision snapshot (after the open reshuffle). This is the read you trade.
3. 10:30 / 12:30 - check whether the target node is GROWING (keep) or SHRINKING (exit).
4. Grade at close: where did price finish vs. the 9:30 king?

## Which expiry
- Use the nearest expiry column (0DTE for SPX/SPY/QQQ/IWM; nearest weekly for stocks).
- If the nearest column is thin (largest node < ~10M on a stock, or DIA-type maps),
  look at the next big weekly column instead (MSFT Nov 23: 0DTE empty, Nov 27 red king did the pulling).
- DIA is EXCLUDED: weekly (Friday-only) expiries, nodes ~5-18M even on its expiry day vs 100M-1B+ on SPX/SPY/QQQ.
- Bullflow header totals (Gamma Flip, Net GEX, Max +/-GEX) are LIVE even in replay - don't use them historically.

## Step 1 - Regime (from the nearest column around spot)
- Mostly GREEN near spot -> long gamma: expect pins / mean reversion.
- Mostly RED near spot -> short gamma: expect trend / acceleration.

## Step 2 - Pattern -> Play
| Map at 9:30 CT | Play | Sample result |
|---|---|---|
| Green king at/within 1 strike of spot | PIN: fade moves away from king, sell premium | GOOGL, NVDA, SPY - hits |
| Green king 1-3 strikes away, nothing big between | MAGNET: trade toward king | META hit; QQQ 660 miss (king faded) |
| Spot ABOVE green king, red overhead | FADE back to king | SPX Nov 23 hit |
| All red, red king just below spot | SHORT: target red king, expect OVERSHOOT | SPX/NVDA/META/TSLA Nov 20 - all hit |
| Red below + green cap above (guide 11.6) | SHORT toward red | TSLA Nov 20 hit; AAPL partial |
| Nodes tiny / no dominant king | SKIP | DIA, AMZN (<10M king) missed |

## Step 3 - Overrides
1. King moved after the open -> trade the NEW king (TSLA Nov 23).
2. Green kings PIN (price stays); red kings MIGRATE (each new red king below becomes the next target - SPX Nov 20: 7100 -> 7000 -> 6925).
3. Growing node = valid target. Shrinking node = exit (QQQ 660 faded -> miss).
4. Don't enter after ~80% of the move to target is done (guide rule 10).
5. OPEX / holiday half-days: pins strengthen; size down or sit out (guide rule 9).

## Known gaps
- Only 2 sessions: one big up-gap day (Nov 23) and one sell-off day (Nov 20).
- Path read from hourly replay snapshots; intraday extremes between snapshots are missed.
- Size thresholds (what counts as "dominant") still need calibration.

## Test protocol (train / test split - see splits.csv)
- 45 replay sessions split into 4 consecutive blocks:
  - A_train: Nov 06 - Nov 23 (12 days) -> rules are written/tuned here ONLY.
  - B_test:  Oct 22 - Nov 05 (11 days)
  - C_test:  Oct 07 - Oct 21 (11 days)
  - D_test:  Sep 22 - Oct 06 (11 days)
- After A is done, the rulebook is FROZEN (v1.0). No edits while testing B/C/D.
- Test days: log the 8:30 and 9:30 CT call from the snapshot FIRST, then pull the path and grade.
- Grade mechanically: Pin = close within 1 strike of king; Magnet/Short = target touched before close.
- Tickers: SPX, SPY, QQQ, IWM, AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA (DIA excluded).
