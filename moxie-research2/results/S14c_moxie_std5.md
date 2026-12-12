# S14c: EMA 8/21 Cross + MOXIE Regime (5% Std Tolerance)

## Strategy Rules

### Indicator Setup
- **Chart Timeframe**: Daily
- **MOXIE Timeframe**: Weekly (HTF for daily chart)
- **MOXIE Formula**: `(EMA12 - EMA26 - EMA9(MACD)) * 3`, computed on weekly bars
- **MOXIE Shift**: Shifted by 1 completed HTF bar to avoid repainting (lookahead-safe)
- **EMA**: 8-period and 21-period on daily close

### Tolerance
- **Tolerance = 5% of MOXIE standard deviation** (computed per stock over the backtest period)
- This means MOXIE is allowed to dip slightly past zero without disqualifying a trade
- Example: TSLA std=25.78, so tolerance = 1.29 (MOXIE can dip to -1.29 and still count as "positive regime")

### Entry Rules

**Long Entry:**
1. EMA 8 crosses ABOVE EMA 21 (the trigger)
2. During the entire previous SHORT EMA flip period, MOXIE stayed above `-tolerance` (i.e., MOXIE was in positive regime, allowing small dips)
3. Enter on the bar of the EMA cross

**Short Entry:**
1. EMA 8 crosses BELOW EMA 21 (the trigger)
2. During the entire previous LONG EMA flip period, MOXIE stayed below `+tolerance` (i.e., MOXIE was in negative regime, allowing small dips)
3. Enter on the bar of the EMA cross

### Exit Rules
- Exit when EMA 8 crosses back (opposite EMA cross)
- No trailing stop, no fixed target

### Conviction Filter (what makes this different from plain EMA cross)
- We look at the PREVIOUS opposite EMA flip period
- If MOXIE stayed in the trade's required regime the entire time (with tolerance), the trade qualifies
- If MOXIE crossed too far past zero during that period, the trade is skipped
- This filters out trades where the trend had genuinely reversed before the EMA cross

### Why 5% of Std?
- MOXIE scales with stock price (TSLA MOXIE ranges +-70, KO ranges +-3)
- A fixed tolerance (e.g., -1.5) would mean different things for different stocks
- 5% of standard deviation auto-scales: tight enough to filter real regime changes, loose enough to allow noise

---

## Per-Stock Tolerance Values

| Stock | Price | MOXIE Std | 5% Tolerance |
|-------|-------|-----------|--------------|
| TSLA  | $379  | 25.78     | 1.29         |
| PLTR  | $149  | 7.23      | 0.36         |
| AAPL  | $254  | 8.36      | 0.42         |
| NVDA  | $172  | 7.28      | 0.36         |
| KO    | $75   | 1.57      | 0.08         |
| RKLB  | $66   | 3.44      | 0.17         |

---

## Summary Results (Daily, 2Y backtest: 2024-03-26 to 2026-03-26)

| Stock | Return | Trades | L/S  | Win Rate | PF   | Max DD  | Sharpe | Avg Trade | Exposure |
|-------|--------|--------|------|----------|------|---------|--------|-----------|----------|
| TSLA  | +35.1% | 10     | 10/0 | 30.0%    | 1.67 | -41.6%  | 0.59   | +4.9%     | 40.6%    |
| PLTR  | +118.8%| 5      | 2/3  | 60.0%    | 5.50 | -42.5%  | 1.14   | +26.0%    | 40.0%    |
| AAPL  | +12.1% | 9      | 3/6  | 33.3%    | 1.69 | -20.6%  | 0.42   | +1.9%     | 47.6%    |
| NVDA  | -31.2% | 10     | 4/6  | 40.0%    | 0.31 | -36.1%  | -0.67  | -3.3%     | 27.1%    |
| KO    | +3.6%  | 5      | 3/2  | 40.0%    | 2.00 | -5.8%   | 0.31   | +1.0%     | 22.3%    |
| RKLB  | +443.0%| 5      | 4/1  | 80.0%    | 6.25 | -36.3%  | 1.79   | +77.3%    | 49.2%    |

### Aggregate
- **Average Return**: +96.9%
- **Profitable Stocks**: 5/6 (83%)
- **Best**: RKLB +443.0%, PLTR +118.8%
- **Worst**: NVDA -31.2%

---

## Trade Details

### TSLA (MOXIE std=25.78, tolerance=1.29)

| # | Dir  | Entry      | Exit       | Entry $  | Exit $   | P&L    |
|---|------|------------|------------|----------|----------|--------|
| 1 | Long | 2024-06-13 | 2024-08-01 | $182.47  | $216.86  | +18.8% |
| 2 | Long | 2024-08-21 | 2024-08-22 | $223.27  | $210.66  | -5.6%  |
| 3 | Long | 2024-08-23 | 2024-08-27 | $220.32  | $209.21  | -5.0%  |
| 4 | Long | 2024-09-05 | 2024-10-11 | $230.17  | $217.80  | -5.4%  |
| 5 | Long | 2024-10-25 | 2025-01-10 | $269.19  | $394.74  | +46.6% |
| 6 | Long | 2025-01-15 | 2025-01-28 | $428.22  | $398.09  | -7.0%  |
| 7 | Long | 2025-06-16 | 2025-06-17 | $329.13  | $316.35  | -3.9%  |
| 8 | Long | 2025-06-23 | 2025-07-01 | $348.68  | $300.71  | -13.8% |
| 9 | Long | 2025-07-18 | 2025-07-31 | $329.65  | $308.27  | -6.5%  |
|10 | Long | 2025-08-08 | 2025-11-12 | $329.65  | $430.60  | +30.6% |

### PLTR (MOXIE std=7.23, tolerance=0.36)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L     |
|---|-------|------------|------------|----------|----------|---------|
| 1 | Short | 2024-05-08 | 2024-06-05 | $21.56   | $22.96   | -6.5%   |
| 2 | Long  | 2024-08-08 | 2025-01-10 | $29.28   | $67.26   | +129.7% |
| 3 | Long  | 2025-01-23 | 2025-02-27 | $78.98   | $84.77   | +7.3%   |
| 4 | Short | 2025-03-31 | 2025-04-14 | $84.40   | $92.62   | -9.7%   |
| 5 | Short | 2026-01-02 | 2026-03-05 | $167.86  | $152.67  | +9.0%   |

### AAPL (MOXIE std=8.36, tolerance=0.42)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L    |
|---|-------|------------|------------|----------|----------|--------|
| 1 | Long  | 2024-08-15 | 2024-09-09 | $223.25  | $219.47  | -1.7%  |
| 2 | Long  | 2024-09-20 | 2024-11-01 | $226.71  | $221.46  | -2.3%  |
| 3 | Short | 2024-11-01 | 2024-11-20 | $221.46  | $227.76  | -2.8%  |
| 4 | Short | 2025-03-05 | 2025-04-29 | $234.72  | $210.29  | +10.4% |
| 5 | Short | 2025-05-06 | 2025-05-13 | $197.65  | $212.28  | -7.4%  |
| 6 | Short | 2025-05-22 | 2025-06-30 | $200.75  | $204.55  | -1.9%  |
| 7 | Long  | 2025-08-07 | 2025-12-18 | $219.36  | $271.94  | +24.0% |
| 8 | Short | 2026-02-19 | 2026-02-24 | $260.58  | $272.14  | -4.4%  |
| 9 | Short | 2026-03-04 | 2026-03-26 | $262.52  | $253.54  | +3.4%  |

### NVDA (MOXIE std=7.28, tolerance=0.36)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L    |
|---|-------|------------|------------|----------|----------|--------|
| 1 | Long  | 2024-12-05 | 2024-12-10 | $145.01  | $135.03  | -6.9%  |
| 2 | Short | 2025-01-13 | 2025-01-22 | $133.19  | $147.02  | -10.4% |
| 3 | Short | 2025-01-27 | 2025-02-14 | $118.38  | $138.80  | -17.3% |
| 4 | Short | 2025-02-26 | 2025-05-01 | $131.24  | $111.58  | +15.0% |
| 5 | Long  | 2025-09-15 | 2025-09-17 | $177.73  | $170.27  | -4.2%  |
| 6 | Long  | 2025-09-19 | 2025-10-22 | $176.65  | $180.26  | +2.0%  |
| 7 | Long  | 2025-10-24 | 2025-11-17 | $186.24  | $186.58  | +0.2%  |
| 8 | Short | 2026-01-20 | 2026-01-23 | $178.06  | $187.66  | -5.4%  |
| 9 | Short | 2026-02-04 | 2026-02-11 | $174.18  | $190.04  | -9.1%  |
|10 | Short | 2026-02-27 | 2026-03-26 | $177.18  | $172.16  | +2.8%  |

### KO (MOXIE std=1.57, tolerance=0.08)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L   |
|---|-------|------------|------------|----------|----------|-------|
| 1 | Long  | 2025-05-21 | 2025-06-05 | $69.83   | $68.91   | -1.3% |
| 2 | Long  | 2025-06-09 | 2025-06-17 | $69.75   | $68.14   | -2.3% |
| 3 | Short | 2025-07-09 | 2025-08-08 | $68.00   | $68.84   | -1.2% |
| 4 | Short | 2025-08-26 | 2025-10-14 | $67.27   | $66.58   | +1.0% |
| 5 | Long  | 2026-01-13 | 2026-03-12 | $70.75   | $77.08   | +8.9% |

### RKLB (MOXIE std=3.44, tolerance=0.17)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L     |
|---|-------|------------|------------|----------|----------|---------|
| 1 | Long  | 2024-05-03 | 2024-08-02 | $4.00    | $4.81    | +20.2%  |
| 2 | Long  | 2024-08-13 | 2025-01-17 | $5.23    | $24.00   | +358.9% |
| 3 | Long  | 2025-01-21 | 2025-02-19 | $31.27   | $25.93   | -17.1%  |
| 4 | Long  | 2025-08-25 | 2025-11-05 | $47.22   | $56.42   | +19.5%  |
| 5 | Short | 2026-03-18 | 2026-03-26 | $69.48   | $65.89   | +5.2%   |

---

## Analysis

### Strengths
- Catches big trend trades (RKLB +358.9%, PLTR +129.7%, TSLA +46.6%)
- Conviction filter prevents entering when trend has genuinely reversed
- 5% std tolerance auto-scales across different price levels
- Simple rules — only 2 indicators (EMA cross + MOXIE regime)

### Weaknesses
- NVDA was the only loser (-31.2%) — choppy price action with frequent EMA whipsaws
- No stop loss means some trades give back significant gains before EMA crosses back
- Longs dominate on trending stocks (TSLA: 10 longs, 0 shorts) — the conviction filter is harder to satisfy for shorts in bull markets

### Key Observation
- The strategy works best on stocks with strong directional trends (RKLB, PLTR, TSLA)
- Underperforms on range-bound or choppy stocks (NVDA, KO)
- The 5% tolerance successfully caught the big Oct 2024 TSLA trade (+46.6%) that strict (0%) missed
