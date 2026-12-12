# Ripster Indicator Notes

## MTF Cloud 1 — 1H
- EMA lengths: 34 and 50
- Source: HL2 (High + Low) / 2
- Timeframe: 1H

## MTF Cloud 2 — Daily (short)
- EMA lengths: 20 and 21
- Source: HL2
- Timeframe: Daily

## MTF Cloud 3 — Daily (long)
- EMA lengths: 50 and 55
- Source: HL2
- Timeframe: Daily

## Reading the clouds
- Price above cloud = bullish
- Price below cloud = bearish
- Price inside cloud = chop / indecision
- All 3 clouds green + stacked = strong trend
- Cloud cross = potential trend change

## Trade Setup
- **Timeframe**: 5 min
- **Theory**: Cloud-to-cloud move — when price is above but near/touching a cloud, it travels from that cloud to the next cloud above it
- **Entry**: 5 EMA crosses above 12 EMA (on 5 min)
- **Exit**: 5 EMA crosses below 12 EMA (on 5 min)
- **Session**: Extended hours (pre-market + after-hours included)

## Research Parameters (to validate)
- **P1**: Price must be INSIDE or ABOVE the cloud at entry for longs (not below)
- **P1 inverse**: Price must be INSIDE or BELOW the cloud at entry for shorts (not above)
- **near_pct**: Max distance from cloud edge (0 = no limit, tunable)
- **Strategy name**: ripster-cloud-magnet
- **Script**: ripster/cloud_magnet.py

## Strategy 2: Inside Candle Breakout (TODO)
- **Name**: TBD
- **Concept**: Use inside candle as the setup instead of MTF clouds
- **Day 0**: Mother candle (previous day)
- **Day 1**: Inside day — close is inside Day 0's body (open-to-close range)
- **Day 2**: Trade day — both longs and shorts
- **Entry**: 5 EMA crosses 12 EMA on 5 min (cross up = long, cross down = short)
- **Exit**: 5 EMA crosses 12 EMA in opposite direction on 5 min
- **Session**: Cash hours (same rules as cloud magnet)
- **Status**: Not started — pick up next session
