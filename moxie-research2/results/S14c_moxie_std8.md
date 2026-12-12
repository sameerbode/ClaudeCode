# S14c: EMA 8/21 Cross + MOXIE Regime (8% Std Tolerance)

## Strategy Rules

### Indicator Setup
- **Chart Timeframe**: Daily
- **MOXIE Timeframe**: Weekly (HTF for daily chart)
- **MOXIE Formula**: `(EMA12 - EMA26 - EMA9(MACD)) * 3`, computed on weekly bars
- **MOXIE Shift**: Shifted by 1 completed HTF bar to avoid repainting (lookahead-safe)
- **EMA**: 8-period and 21-period on daily close

### Tolerance
- **Tolerance = 8% of MOXIE standard deviation** (computed per stock over the backtest period)
- More relaxed than 5% — allows larger MOXIE dips past zero before disqualifying
- Example: TSLA std=25.78, so tolerance = 2.06 (MOXIE can dip to -2.06 and still count as "positive regime")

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

### Conviction Filter
- Same as 5% variant — look at the PREVIOUS opposite EMA flip period
- If MOXIE stayed in the trade's required regime the entire time (with 8% tolerance), the trade qualifies
- 8% allows more trades to qualify than 5%, but risks admitting lower-quality setups

### Why 8% of Std?
- Catches everything 5% catches, plus trades where MOXIE dipped slightly further past zero
- For TSLA: 8% = tolerance of 2.06 vs 5% = tolerance of 1.29
- For PLTR: 8% = tolerance of 0.58 vs 5% = tolerance of 0.36

---

## Per-Stock Tolerance Values

| Stock | Price | MOXIE Std | 8% Tolerance | vs 5% Tolerance |
|-------|-------|-----------|--------------|-----------------|
| TSLA  | $379  | 25.78     | 2.06         | 1.29            |
| PLTR  | $149  | 7.23      | 0.58         | 0.36            |
| AAPL  | $254  | 8.36      | 0.67         | 0.42            |
| NVDA  | $172  | 7.28      | 0.58         | 0.36            |
| KO    | $75   | 1.57      | 0.13         | 0.08            |
| RKLB  | $66   | 3.44      | 0.28         | 0.17            |

---

## Summary Results (Daily, 2Y backtest: 2024-03-26 to 2026-03-26)

| Stock | Return | Trades | L/S   | Win Rate | PF   | Max DD  | Sharpe | Avg Trade | Exposure |
|-------|--------|--------|-------|----------|------|---------|--------|-----------|----------|
| TSLA  | +36.3% | 11     | 11/0  | 36.4%    | 1.70 | -41.6%  | 0.60   | +4.5%     | 44.8%    |
| PLTR  | +112.2%| 7      | 4/3   | 57.1%    | 3.92 | -42.5%  | 1.06   | +18.4%    | 48.2%    |
| AAPL  | +12.1% | 9      | 3/6   | 33.3%    | 1.69 | -20.6%  | 0.42   | +1.9%     | 47.6%    |
| NVDA  | -31.2% | 10     | 4/6   | 40.0%    | 0.31 | -36.1%  | -0.67  | -3.3%     | 27.1%    |
| KO    | +1.6%  | 6      | 3/3   | 33.3%    | 1.43 | -7.7%   | 0.15   | +0.5%     | 24.3%    |
| RKLB  | +443.0%| 5      | 4/1   | 80.0%    | 6.25 | -36.3%  | 1.79   | +77.3%    | 49.2%    |

### Aggregate
- **Average Return**: +95.7%
- **Profitable Stocks**: 5/6 (83%)
- **Best**: RKLB +443.0%, PLTR +112.2%
- **Worst**: NVDA -31.2%

---

## Trade Details

### TSLA (MOXIE std=25.78, tolerance=2.06)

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
|11 | Long | 2025-12-03 | 2026-01-05 | $446.74  | $451.67  | +1.1%  |

### PLTR (MOXIE std=7.23, tolerance=0.58)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L     |
|---|-------|------------|------------|----------|----------|---------|
| 1 | Long  | 2024-05-06 | 2024-05-08 | $25.21   | $21.56   | -14.5%  |
| 2 | Short | 2024-05-08 | 2024-06-05 | $21.56   | $22.96   | -6.5%   |
| 3 | Long  | 2024-06-05 | 2024-08-01 | $22.96   | $26.08   | +13.6%  |
| 4 | Long  | 2024-08-08 | 2025-01-10 | $29.28   | $67.26   | +129.7% |
| 5 | Long  | 2025-01-23 | 2025-02-27 | $78.98   | $84.77   | +7.3%   |
| 6 | Short | 2025-03-31 | 2025-04-14 | $84.40   | $92.62   | -9.7%   |
| 7 | Short | 2026-01-02 | 2026-03-05 | $167.86  | $152.67  | +9.0%   |

### AAPL (MOXIE std=8.36, tolerance=0.67)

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

### NVDA (MOXIE std=7.28, tolerance=0.58)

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

### KO (MOXIE std=1.57, tolerance=0.13)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L   |
|---|-------|------------|------------|----------|----------|-------|
| 1 | Long  | 2025-05-21 | 2025-06-05 | $69.83   | $68.91   | -1.3% |
| 2 | Long  | 2025-06-09 | 2025-06-17 | $69.75   | $68.14   | -2.3% |
| 3 | Short | 2025-06-17 | 2025-07-02 | $68.14   | $69.40   | -1.9% |
| 4 | Short | 2025-07-09 | 2025-08-08 | $68.00   | $68.84   | -1.2% |
| 5 | Short | 2025-08-26 | 2025-10-14 | $67.27   | $66.58   | +1.0% |
| 6 | Long  | 2026-01-13 | 2026-03-12 | $70.75   | $77.08   | +8.9% |

### RKLB (MOXIE std=3.44, tolerance=0.28)

| # | Dir   | Entry      | Exit       | Entry $  | Exit $   | P&L     |
|---|-------|------------|------------|----------|----------|---------|
| 1 | Long  | 2024-05-03 | 2024-08-02 | $4.00    | $4.81    | +20.2%  |
| 2 | Long  | 2024-08-13 | 2025-01-17 | $5.23    | $24.00   | +358.9% |
| 3 | Long  | 2025-01-21 | 2025-02-19 | $31.27   | $25.93   | -17.1%  |
| 4 | Long  | 2025-08-25 | 2025-11-05 | $47.22   | $56.42   | +19.5%  |
| 5 | Short | 2026-03-18 | 2026-03-26 | $69.48   | $65.89   | +5.2%   |

---

## Comparison: 5% vs 8% Tolerance

| Stock | 5% Return | 8% Return | 5% Trades | 8% Trades | Difference |
|-------|-----------|-----------|-----------|-----------|------------|
| TSLA  | +35.1%    | +36.3%    | 10        | 11        | 8% adds Dec 3 trade (+1.1%) |
| PLTR  | +118.8%   | +112.2%   | 5         | 7         | 8% adds 2 losers (May 6 -14.5%, Jun 5 +13.6%) |
| AAPL  | +12.1%    | +12.1%    | 9         | 9         | Identical |
| NVDA  | -31.2%    | -31.2%    | 10        | 10        | Identical |
| KO    | +3.6%     | +1.6%     | 5         | 6         | 8% adds Jun 17 short (-1.9%) |
| RKLB  | +443.0%   | +443.0%   | 5         | 5         | Identical |

### Key Differences
- **TSLA**: 8% picks up 1 extra marginal trade (Dec 3, +1.1%) — negligible
- **PLTR**: 8% adds 2 extra trades — one big loser (-14.5%) and one winner (+13.6%), net slightly worse
- **KO**: 8% adds 1 extra losing short (-1.9%)
- **AAPL, NVDA, RKLB**: Identical at both levels

### Verdict
**5% is the better choice.** The extra trades from 8% tolerance are mostly noise — small winners or losers that dilute the strategy's edge. The 5% level catches the big missed trades (TSLA Oct 2024, TSLA Aug 2025) without admitting low-quality setups.

---

## Analysis

### Strengths
- Slightly more trades than 5% on some stocks
- Still catches all the same big moves as 5%
- TSLA marginally better (+36.3% vs +35.1%)

### Weaknesses
- PLTR worse than 5% (-6.6% less return due to extra noise trades)
- KO worse than 5% (-2% less return)
- Extra trades add exposure without improving risk-adjusted returns
- More is not always better — the conviction filter loses its edge when tolerance is too wide

### Recommendation
Use **5% of MOXIE std** as the default tolerance. Only consider 8% if:
- You want more trade frequency at the cost of slightly lower quality
- The stock has very clean trends where extra trades are likely winners
