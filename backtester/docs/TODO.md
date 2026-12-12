# TODO — Prioritized Task List

## Phase 0: Documentation
- [x] Write GOAL.md — project vision and scope
- [x] Write TODO.md — prioritized task list
- [x] Write ARCHITECTURE.md — system architecture and engine descriptions
- [x] Write FLOW.md — data flow from input to results

## Phase 1: Foundation (Core Models + Data Layer)
- [ ] Define core data models with Pydantic (Strategy, Signal, Trade, Position, BacktestResult)
- [ ] Implement OHLCV data schema and normalization
- [ ] Build Yahoo Finance data fetcher (yfinance wrapper)
- [ ] Build CSV data importer
- [ ] Implement local data cache (parquet or SQLite)
- [ ] Write data normalization pipeline (column naming, timezone handling, missing data)
- [ ] Add unit tests for models and data layer

## Phase 2: Indicators
- [ ] Implement indicator registry (name -> compute function mapping)
- [ ] Add core indicators: SMA, EMA, RSI, MACD, Bollinger Bands
- [ ] Add secondary indicators: ATR, Stochastic, OBV, VWAP, ADX
- [ ] Implement vectorized computation using pandas/numpy
- [ ] Handle warmup period calculation per indicator
- [ ] Add unit tests for all indicators against known values

## Phase 3: Strategy Engine (Interactive)
- [ ] Define strategy definition schema (entry conditions, exit conditions, parameters)
- [ ] Build interactive strategy builder (CLI wizard using Typer + Rich)
- [ ] Implement condition parser (e.g., "RSI crosses below 30")
- [ ] Support AND/OR logic for combining conditions
- [ ] Add strategy validation (are referenced indicators valid? do parameters make sense?)
- [ ] Implement strategy serialization (save/load strategy definitions)
- [ ] Add unit tests for strategy parsing and validation

## Phase 4: Pre-flight Validator
- [ ] Check data availability for requested asset + date range
- [ ] Calculate total warmup period from all required indicators
- [ ] Validate strategy parameters against data constraints
- [ ] Flag deal-breakers (insufficient data, missing columns, gaps)
- [ ] Present validation summary to user and get confirmation
- [ ] Add unit tests for validation logic

## Phase 5: Simulation Engine
- [ ] Implement bar-by-bar walk-forward loop
- [ ] Process entry signals into positions (market orders)
- [ ] Process exit signals to close positions
- [ ] Implement stop-loss and take-profit mechanics
- [ ] Add commission/slippage modeling
- [ ] Support position sizing (fixed, percentage, risk-based)
- [ ] Track portfolio equity curve over time
- [ ] Add unit tests with known trade sequences

## Phase 6: Metrics + Scoring Engine
- [ ] Calculate return metrics: total return, CAGR, daily/monthly returns
- [ ] Calculate risk metrics: max drawdown, volatility, Sharpe ratio, Sortino ratio
- [ ] Calculate trade metrics: win rate, profit factor, avg win/loss, max consecutive losses
- [ ] Calculate exposure metrics: time in market, number of trades, avg holding period
- [ ] Implement composite scoring formula (weighted combination of key metrics)
- [ ] Add benchmark comparison (buy-and-hold)
- [ ] Add unit tests for all metric calculations

## Phase 7: Results Store + Leaderboard
- [ ] Design results storage schema (JSON or SQLite)
- [ ] Save every backtest run with full metadata
- [ ] Implement leaderboard ranking by composite score
- [ ] Support filtering leaderboard by asset, strategy type, date range
- [ ] Add ability to load and re-display past results
- [ ] Add unit tests for storage and retrieval

## Phase 8: CLI + Orchestrator (MVP Complete)
- [ ] Build orchestrator pipeline (chains all engines in sequence)
- [ ] Implement main CLI entry point with Typer
- [ ] Add `run` command — full interactive backtest flow
- [ ] Add `leaderboard` command — display ranked results
- [ ] Add `show` command — re-display a past result
- [ ] Add `list` command — list saved strategies
- [ ] Add Rich-formatted output tables and progress bars
- [ ] Generate equity curve chart (matplotlib or plotly export)
- [ ] End-to-end integration tests

## Phase 9: Web Dashboard
- [ ] Set up Dash application scaffold
- [ ] Build strategy configuration form
- [ ] Build backtest execution page with progress indicator
- [ ] Build results page with interactive Plotly charts (equity curve, drawdown, trades on price)
- [ ] Build leaderboard page with sortable table
- [ ] Add strategy comparison view (overlay multiple equity curves)
- [ ] Connect dashboard to orchestrator backend

## Phase 10: Polish
- [ ] Add logging throughout (structured, configurable level)
- [ ] Add CLI help text and usage examples
- [ ] Error handling and user-friendly error messages
- [ ] Performance optimization for large datasets
- [ ] Add more indicator types based on usage
- [ ] Add strategy templates (pre-built common strategies)
- [ ] Write user guide
