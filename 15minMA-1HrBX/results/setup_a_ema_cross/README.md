# setup_a_ema_cross — cross-symbol comparison

Run timestamp (UTC): 2026-04-12T03:26:10+00:00
Timeframe: 15min, EMAs: 8/21, session: ETH 24h
Execution: next-bar open (strict no-look-ahead).
Rolls: per-contract segments, force-exit at last bar close of expiring contract.
Point values reflect mini/micro contracts — see each symbol's `params.json`.

## Raw points + micro contract $ (1 contract each — NOT equal footing)

| Sym | Micro | $/pt | Trades | WR% | PF | Net(pts) | Net($) | MaxDD($) |
|-----|-------|------|--------|-----|-----|----------|--------|----------|
| ES | MES | $5 | 11,209 | 27.1% | 1.02 | +982 | +$4,910 | -$7,978 |
| NQ | MNQ | $2 | 11,013 | 27.4% | 1.07 | +16,774 | +$33,548 | -$9,503 |
| GC | MGC | $10 | 11,271 | 27.6% | 1.08 | +2,370 | +$23,699 | -$8,578 |
| CL | MCL | $100 | 11,296 | 27.0% | 1.01 | +34 | +$3,370 | -$7,056 |

## Normalized — % return on notional (equal dollar exposure)

| Sym | Trades | WR% | PF | Exp(%/tr) | Net(%) | MaxDD(%) | Net/DD |
|-----|--------|-----|-----|-----------|--------|----------|--------|
| NQ | 11,013 | 27.4% | 1.05 | +0.0080% | +87.62% | -39.32% | 2.2x |
| GC | 11,271 | 27.5% | 1.05 | +0.0061% | +68.42% | -48.40% | 1.4x |
| CL | 11,296 | 27.0% | 1.01 | +0.0034% | +38.14% | -94.48% | 0.4x |
| ES | 11,209 | 27.1% | 1.01 | +0.0012% | +13.57% | -35.04% | 0.4x |

## Longs vs Shorts — normalized % return

| Sym | Dir | Trades | WR% | PF | Net(%) | MaxDD(%) | Net/DD |
|-----|-----|--------|-----|-----|--------|----------|--------|
| ES | LONG | 5,605 | 29.7% | 1.09 | +69.55% | -21.13% | 3.3x |
| ES | SHORT | 5,604 | 24.4% | 0.93 | -55.98% | -63.84% | 0.9x |
| NQ | LONG | 5,510 | 30.2% | 1.14 | +133.24% | -28.75% | 4.6x |
| NQ | SHORT | 5,503 | 24.7% | 0.95 | -45.62% | -66.80% | 0.7x |
| GC | LONG | 5,635 | 28.7% | 1.13 | +95.04% | -22.82% | 4.2x |
| GC | SHORT | 5,636 | 26.4% | 0.96 | -26.62% | -52.52% | 0.5x |
| CL | LONG | 5,659 | 28.2% | 1.06 | +102.94% | -74.94% | 1.4x |
| CL | SHORT | 5,637 | 25.8% | 0.97 | -64.81% | -179.62% | 0.4x |

## Key insight
Longs are profitable across ALL four instruments (PF 1.06–1.14). Shorts LOSE money
across all four (PF 0.93–0.97). The HTF bias filter (Setup C) should cut the
counter-trend shorts that are dragging every instrument.
