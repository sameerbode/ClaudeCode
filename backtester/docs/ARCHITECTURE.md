# System Architecture

## Overview

The backtester is composed of **7 engines** that form a pipeline. Each engine has a single responsibility, takes a well-defined input, and produces a well-defined output. The orchestrator chains them together.

```
User Input
    |
    v
[1. Strategy Builder] --> Strategy Definition
    |
    v
[2. Pre-flight Validator] --> Validation Report + Go/No-Go
    |
    v
[3. Data Engine] --> Normalized OHLCV DataFrame
    |
    v
[4. Indicator Engine] --> DataFrame + Indicator Columns
    |
    v
[5. Strategy Engine] --> Signal Series (BUY/SELL/HOLD per bar)
    |
    v
[6. Simulation Engine] --> Trade Log + Equity Curve
    |
    v
[7. Metrics + Scoring Engine] --> Metrics Report + Composite Score + Leaderboard Rank
```

---

## Engine Descriptions

### 1. Strategy Builder

**Purpose:** Interactive strategy setup — turn user intent into a structured strategy definition.

**Responsibilities:**
- Walk the user through asset selection, timeframe, date range
- Present available indicators and let user define entry/exit conditions
- Parse natural-language-style conditions (e.g., "RSI crosses below 30")
- Confirm the full strategy back to the user before proceeding
- Serialize the strategy definition for reuse

**Input:** User interaction (CLI prompts or web form)
**Output:** `StrategyDefinition` (Pydantic model)

---

### 2. Pre-flight Validator

**Purpose:** Catch problems before they waste time — validate that the requested backtest can actually run.

**Responsibilities:**
- Check if data is available for the requested asset and date range
- Calculate the warmup period required by all indicators in the strategy
- Verify the effective test window (date range minus warmup) is long enough
- Flag deal-breakers: missing data sources, unsupported assets, impossible parameters
- Present a summary and get user confirmation to proceed

**Input:** `StrategyDefinition`
**Output:** `ValidationReport` (pass/fail with details) + user confirmation

---

### 3. Data Engine

**Purpose:** Fetch, normalize, and cache historical market data.

**Responsibilities:**
- Fetch OHLCV data from Yahoo Finance (via yfinance) or load from CSV
- Normalize column names, handle timezones, fill or flag gaps
- Cache fetched data locally (parquet format) to avoid redundant API calls
- Return a clean, validated pandas DataFrame

**Input:** Asset symbol, date range, timeframe
**Output:** Normalized `pandas.DataFrame` with OHLCV columns

---

### 4. Indicator Engine

**Purpose:** Compute technical indicators and attach them to the price data.

**Responsibilities:**
- Maintain a registry of available indicators and their compute functions
- Compute requested indicators using vectorized pandas/numpy operations
- Use the `ta` library for standard indicator implementations
- Handle warmup periods (NaN rows at the start) correctly
- Add computed indicator values as new columns on the DataFrame

**Input:** Normalized OHLCV DataFrame + list of required indicators with parameters
**Output:** DataFrame with additional indicator columns

---

### 5. Strategy Engine

**Purpose:** Walk through the data bar by bar and generate trading signals based on strategy conditions.

**Responsibilities:**
- Evaluate entry conditions against each bar's indicator values
- Evaluate exit conditions against each bar's indicator values
- Support AND/OR logic for combining multiple conditions
- Handle crossover detection (e.g., "fast MA crosses above slow MA")
- Produce a signal for each bar: BUY, SELL, or HOLD

**Input:** DataFrame with indicators + `StrategyDefinition` (conditions)
**Output:** Signal series aligned to the DataFrame index

---

### 6. Simulation Engine

**Purpose:** Turn signals into simulated trades — model realistic execution with commissions, slippage, and position management.

**Responsibilities:**
- Process BUY signals into position entries (at next bar's open for realism)
- Process SELL signals into position exits
- Apply stop-loss and take-profit levels if configured
- Model commission costs and slippage
- Support position sizing: fixed amount, percentage of equity, risk-based
- Track portfolio value over time to produce the equity curve

**Input:** Signal series + OHLCV DataFrame + simulation parameters (commission, sizing, SL/TP)
**Output:** `TradeLog` (list of executed trades) + equity curve series

---

### 7. Metrics + Scoring Engine

**Purpose:** Calculate comprehensive performance metrics, compute a composite score, and rank against historical runs.

**Responsibilities:**
- Calculate return metrics: total return, CAGR, daily/monthly returns
- Calculate risk metrics: max drawdown, volatility, Sharpe ratio, Sortino ratio
- Calculate trade metrics: win rate, profit factor, average win/loss, max consecutive losses
- Calculate exposure metrics: time in market, trade count, average holding period
- Compare against buy-and-hold benchmark
- Compute a composite score (weighted combination of Sharpe, return, drawdown, win rate)
- Rank the current run on the all-time leaderboard

**Input:** Trade log + equity curve + OHLCV data (for benchmark)
**Output:** `MetricsReport` + composite score + leaderboard position

---

## Tech Stack

| Component         | Technology                |
|-------------------|---------------------------|
| Language          | Python 3.11+              |
| Data manipulation | pandas, numpy             |
| Indicators        | ta (technical analysis)   |
| Data fetching     | yfinance                  |
| CLI framework     | Typer + Rich              |
| Web dashboard     | Dash + Plotly             |
| Data validation   | Pydantic                  |
| Testing           | pytest                    |
| Data caching      | Parquet files (local)     |
| Results storage   | JSON or SQLite            |

---

## Project Structure (Planned)

```
backtester/
├── docs/                   # Documentation
│   ├── GOAL.md
│   ├── TODO.md
│   ├── ARCHITECTURE.md
│   └── FLOW.md
├── src/
│   └── backtester/
│       ├── __init__.py
│       ├── models/         # Pydantic models (Strategy, Trade, etc.)
│       ├── data/           # Data engine (fetch, normalize, cache)
│       ├── indicators/     # Indicator engine (registry + compute)
│       ├── strategy/       # Strategy engine (builder + signal generation)
│       ├── simulation/     # Simulation engine (fills, equity curve)
│       ├── metrics/        # Metrics + scoring engine
│       ├── store/          # Results storage + leaderboard
│       ├── cli/            # Typer CLI commands
│       ├── web/            # Dash web dashboard
│       └── orchestrator.py # Pipeline orchestrator
├── tests/                  # pytest test suite
├── data/                   # Cached market data
├── results/                # Saved backtest results
├── pyproject.toml
└── README.md
```
