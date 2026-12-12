# Goal & Vision

## What We're Building

A **greenfield trading strategy backtesting tool** that lets users define, test, and compare trading strategies against historical market data — then see exactly how they would have performed.

## Core Capabilities

### Multi-Asset Support
- **Stocks** (US equities via ticker symbol)
- **Crypto** (major pairs like BTC-USD, ETH-USD)
- **Forex** (currency pairs like EUR/USD, GBP/USD)

### Multiple Strategy Types
- **Technical Indicators** — Moving averages, RSI, MACD, Bollinger Bands, etc.
- **Price Action** — Support/resistance, candlestick patterns, breakouts
- **Custom Signals** — User-defined entry/exit logic combining any conditions

### Dual Interface
- **CLI** — Interactive terminal experience using Typer + Rich for guided strategy setup, execution, and results display
- **Web Dashboard** — Visual interface using Dash + Plotly for charting, configuration, and leaderboard browsing

## What Makes This Different

### Comprehensive Metrics
Every backtest run produces a full suite of performance metrics: total return, Sharpe ratio, max drawdown, win rate, profit factor, and more — not just a P&L number.

### Flexible Testing Scope
Users pick the asset, timeframe, date range, and strategy parameters. The tool handles data fetching, indicator computation, and trade simulation automatically.

### Interactive Strategy Setup
No config files to hand-edit. The CLI walks users through strategy creation step by step, confirming understanding before executing.

### Data Validation Before Running
A pre-flight validator checks data availability, calculates indicator warmup periods, and flags deal-breakers before any simulation runs — so users never waste time on a doomed backtest.

### Historical Comparison & Scoring
Every backtest result is saved and scored with a composite metric. A leaderboard ranks all tested strategies so users can see which approaches actually performed best across different conditions.

## Key Design Principles

1. **Interactive First** — Guide the user; don't make them read docs to get started
2. **Data Validation** — Catch problems before they waste compute time
3. **Always Visual** — Every result gets a chart, every metric gets context
4. **Historical Scoring** — Past runs are never lost; they feed the leaderboard
