# SUMMARY

## Project: MOXIE Indicator Research & Strategy Development

**Status**: Phase 1 — Foundation
**Started**: 2026-03-20

---

## Indicator
- **Name**: MOXIE @ SamB
- **Type**: HTF Momentum (scaled MACD histogram)
- **Formula**: `(EMA(close,12) - EMA(close,26) - EMA(that_macd,9)) × 3` on auto-detected HTF
- **Key Feature**: Auto higher-timeframe detection + dual-line confluence on 15m
- **Repainting**: YES — uses lookahead_on. Must only backtest at HTF bar close boundaries

## Strategies Tested
| # | Strategy | Assets | Timeframe | Win Rate | PF | Sharpe | Max DD | Status |
|---|----------|--------|-----------|----------|----|--------|--------|--------|
| — | — | — | — | — | — | — | — | — |

## Key Findings
*(None yet — analysis in progress)*

## Best Performing
*(TBD after backtesting)*

## Refinements from Autoresearch
*(TBD)*
