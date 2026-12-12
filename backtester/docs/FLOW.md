# Data Flow

## The Orchestrator Pipeline

The orchestrator drives the entire backtest from user input to visual results. Each step feeds into the next. If any step fails, the pipeline stops and reports why.

```
 USER INPUT
     |
     v
 +-------------------+
 | 1. Strategy Builder|  "I want to test RSI + SMA crossover on AAPL, daily, last 2 years"
 +-------------------+
     |
     | StrategyDefinition
     v
 +----------------------+
 | 2. Pre-flight        |  Check: Is AAPL data available? Is 2 years enough after warmup?
 |    Validator          |  --> Show summary, ask user to confirm
 +----------------------+
     |
     | ValidationReport (PASS) + User Confirmation
     v
 +-------------------+
 | 3. Data Engine     |  Fetch AAPL daily OHLCV from Yahoo Finance (or cache)
 +-------------------+  Normalize columns, handle gaps
     |
     | DataFrame [Date, Open, High, Low, Close, Volume]
     v
 +-------------------+
 | 4. Indicator       |  Compute RSI(14), SMA(50), SMA(200)
 |    Engine          |  Attach as new columns
 +-------------------+
     |
     | DataFrame + [RSI_14, SMA_50, SMA_200]
     v
 +-------------------+
 | 5. Strategy Engine |  Walk each bar:
 |                    |    BUY when RSI < 30 AND SMA_50 crosses above SMA_200
 +-------------------+    SELL when RSI > 70 OR price drops below SMA_200
     |
     | Signal Series [BUY, HOLD, HOLD, SELL, HOLD, ...]
     v
 +-------------------+
 | 6. Simulation      |  Entry at next bar open, $10k starting capital
 |    Engine          |  Commission: $1/trade, Position size: 100% of equity
 +-------------------+  Stop-loss: 5%, Take-profit: 15%
     |
     | TradeLog + Equity Curve
     v
 +-------------------+
 | 7. Metrics Engine  |  Total Return: +23.4%    Sharpe: 1.42
 |                    |  Max Drawdown: -8.7%     Win Rate: 62%
 +-------------------+  Composite Score: 78.3
     |
     | MetricsReport + Score
     v
 +-------------------+
 | 8. Results Store   |  Save full run: strategy def + trades + metrics + score
 |                    |  Assign leaderboard rank: #3 of 47 runs
 +-------------------+
     |
     | Saved Run ID + Leaderboard Position
     v
 +-------------------+
 | 9. Visualization   |  Display:
 |                    |    - Equity curve chart
 |                    |    - Price chart with trade markers (entry/exit arrows)
 |                    |    - Drawdown chart
 |                    |    - Metrics summary table
 |                    |    - Leaderboard position highlight
 +-------------------+
     |
     v
 RESULTS DISPLAYED
```

---

## Step-by-Step Detail

### Step 1: Strategy Builder --> Confirmed Strategy Definition

The user is guided through an interactive session:

1. **Select asset** — Type a ticker symbol (AAPL, BTC-USD, EURUSD)
2. **Select timeframe** — Daily, hourly, 15-min, etc.
3. **Select date range** — Start and end dates
4. **Define entry conditions** — Pick indicators, set thresholds, combine with AND/OR
5. **Define exit conditions** — Same as above, plus optional SL/TP
6. **Set simulation parameters** — Starting capital, position sizing, commission
7. **Review and confirm** — Full strategy summary displayed; user says "go"

Output: A `StrategyDefinition` object containing all the above.

### Step 2: Pre-flight Validator --> Data Check + User Agreement

Before fetching any data or running any computation:

1. **Check data source** — Can we get data for this asset from Yahoo Finance? Is a CSV provided?
2. **Check date range** — Does the source cover the requested dates?
3. **Calculate warmup** — RSI(14) needs 14 bars, SMA(200) needs 200 bars. Total warmup = max(14, 200) = 200 bars.
4. **Calculate effective window** — Requested range minus warmup. Is it long enough to be meaningful?
5. **Flag issues** — Warn about weekends/holidays in daily data, low liquidity assets, etc.
6. **Present and confirm** — Show the validation summary. User confirms to proceed.

If deal-breakers exist, stop here with a clear explanation.

### Step 3: Data Engine --> Fetch + Normalize

1. **Check cache** — Is this data already stored locally?
2. **Fetch if needed** — Call yfinance or read CSV
3. **Normalize** — Standardize column names (open, high, low, close, volume), set datetime index, handle timezone
4. **Validate** — Check for gaps, duplicates, zero-volume bars
5. **Cache** — Save to local parquet for next time

### Step 4: Indicator Engine --> Compute Indicators

1. **Read strategy requirements** — Which indicators and what parameters?
2. **Compute each indicator** — Vectorized operations on the DataFrame
3. **Attach to DataFrame** — Each indicator becomes a new column
4. **Mark warmup zone** — First N rows where indicators are NaN are excluded from signal generation

### Step 5: Strategy Engine --> Generate Signals

1. **Skip warmup bars** — Start evaluating after all indicators have valid values
2. **Evaluate entry conditions** — For each bar, check if all entry conditions are met
3. **Evaluate exit conditions** — For each bar, check if any exit condition is met
4. **Handle state** — Track whether we're currently in a position (avoid duplicate entries)
5. **Output signal series** — One signal per bar: BUY, SELL, or HOLD

### Step 6: Simulation Engine --> Execute Trades

1. **Initialize portfolio** — Starting capital, no open positions
2. **Process signals in order** — BUY opens a position at next bar's open price, SELL closes it
3. **Apply position sizing** — How much capital to allocate per trade
4. **Apply commission** — Deduct per-trade cost
5. **Check SL/TP** — On each bar, check if stop-loss or take-profit was hit intra-bar
6. **Record everything** — Each trade logged with entry/exit price, dates, P&L
7. **Build equity curve** — Portfolio value at each bar

### Step 7: Metrics Engine --> Calculate Metrics + Score

1. **Return metrics** — Total return, CAGR from equity curve
2. **Risk metrics** — Max drawdown, Sharpe ratio, Sortino ratio from returns
3. **Trade metrics** — Win rate, profit factor from trade log
4. **Benchmark comparison** — Calculate buy-and-hold return for same period
5. **Composite score** — Weighted formula combining key metrics into a single number
6. **Leaderboard rank** — Compare score against all saved runs

### Step 8: Results Store --> Save Run

1. **Serialize everything** — Strategy definition, trade log, metrics, score
2. **Assign run ID** — Unique identifier for this backtest
3. **Save to storage** — JSON file or SQLite record
4. **Update leaderboard** — Insert new score, recalculate rankings

### Step 9: Visualization --> Always Show Charts + Leaderboard Position

Every backtest ends with visuals. No silent runs.

1. **Equity curve** — Portfolio value over time with benchmark overlay
2. **Price chart** — Asset price with entry/exit markers (green up-arrows, red down-arrows)
3. **Drawdown chart** — Drawdown percentage over time
4. **Metrics table** — Formatted summary of all calculated metrics
5. **Leaderboard highlight** — Where this run ranks among all previous runs
