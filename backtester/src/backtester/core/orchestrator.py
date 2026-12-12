from __future__ import annotations

from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from backtester.core.models import BacktestConfig, BacktestResult, StrategyDefinition
from backtester.core.preflight import PreflightValidator, CheckStatus
from backtester.core.config import load_config, load_strategy
from backtester.data.router import DataRouter
from backtester.data.normalize import normalize
from backtester.data.cache import ParquetCache
from backtester.indicators.registry import compute
from backtester.strategies.registry import from_definition
from backtester.simulation.engine import SimulationEngine
from backtester.metrics.engine import MetricsEngine
from backtester.metrics.scorer import Scorer
from backtester.store.results import ResultsStore
from backtester.store.leaderboard import Leaderboard

import io

import pandas as pd

# Silent console for API/non-TTY contexts — avoids Windows cp1252 encoding errors
_null_console = Console(file=io.StringIO())


class Orchestrator:
    """Coordinates the full backtest pipeline."""

    def __init__(self, console: Console | None = None):
        self.console = console or _null_console
        self.data_source = DataRouter()
        self.cache = ParquetCache()
        self.validator = PreflightValidator()
        self.metrics_engine = MetricsEngine()
        self.scorer = Scorer()
        self.store = ResultsStore()
        self.leaderboard = Leaderboard(self.store)

    def run(self, config: BacktestConfig, strategy_def: StrategyDefinition,
            skip_confirm: bool = False) -> BacktestResult:
        """Execute full pipeline."""

        # Calculate warmup bars needed
        warmup_bars = self.validator._calculate_warmup(strategy_def)

        # Step 1: Fetch data (with extra warmup period)
        source_name = getattr(self.data_source, 'source_name', 'Yahoo Finance')
        self.console.print(f"\n[bold cyan]Step 1:[/] Fetching data via {source_name}...")
        data = self._fetch_data(config, warmup_bars=warmup_bars)

        # Step 2: Pre-flight validation
        self.console.print("[bold cyan]Step 2:[/] Running pre-flight checks...")
        report = self.validator.validate(config, data, strategy_def)
        self._display_preflight(report)

        if report.has_deal_breakers:
            self.console.print("[bold red]Cannot proceed — deal-breakers found.[/]")
            raise SystemExit(1)

        if not skip_confirm:
            from rich.prompt import Confirm
            if not Confirm.ask("\nProceed with backtest?"):
                self.console.print("[yellow]Aborted.[/]")
                raise SystemExit(0)

        # Step 3: Compute indicators (on full data including warmup)
        self.console.print("[bold cyan]Step 3:[/] Computing indicators...")
        indicators_needed = strategy_def.indicators_needed
        for symbol in data:
            if indicators_needed:
                data[symbol] = compute(data[symbol], indicators_needed, strategy_def.parameters)

        # Step 3b: Multi-timeframe indicators
        mtf_specs = strategy_def.parameters.get("mtf", [])
        if mtf_specs:
            self.console.print("[bold cyan]Step 3b:[/] Computing multi-timeframe indicators...")
            data = self._apply_mtf_indicators(config, data, mtf_specs)

        # Trim warmup bars — indicators are now valid from config.start_date
        if warmup_bars > 0:
            for symbol in list(data.keys()):
                df = data[symbol]
                trimmed = df[df.index >= pd.Timestamp(config.start_date)]
                if not trimmed.empty:
                    data[symbol] = trimmed
                    self.console.print(
                        f"  [green]OK[/] {symbol}: trimmed {len(df) - len(trimmed)} "
                        f"warmup bars, {len(trimmed)} tradeable bars remain"
                    )

        # Step 4: Create strategy and run simulation
        self.console.print("[bold cyan]Step 4:[/] Running simulation...")
        strategy = from_definition(strategy_def)
        strategy.init(next(iter(data.values())))  # Init with first symbol's data

        sim = SimulationEngine(config)
        result = sim.run(strategy, data)

        # Step 5: Calculate metrics + score
        self.console.print("[bold cyan]Step 5:[/] Calculating metrics...")
        result.metrics = self.metrics_engine.compute(result)
        result.score = self.scorer.score(result.metrics)

        # Step 6: Save results
        result_id = self.store.save(result)
        result.id = result_id
        self.console.print(f"[bold cyan]Step 6:[/] Results saved (ID: {result_id})")

        # Step 7: Display results
        self._display_results(result)

        return result

    def _apply_mtf_indicators(
        self,
        config: BacktestConfig,
        data: dict[str, pd.DataFrame],
        mtf_specs: list[dict],
    ) -> dict[str, pd.DataFrame]:
        """Fetch higher-timeframe data, compute indicators, and forward-fill merge."""
        from dateutil.relativedelta import relativedelta

        # Group MTF specs by timeframe to avoid redundant fetches
        by_tf: dict[str, list[dict]] = {}
        for spec in mtf_specs:
            by_tf.setdefault(spec["timeframe"], []).append(spec)

        for tf_val, specs in by_tf.items():
            self.console.print(f"  Fetching {tf_val} data for MTF indicators...")

            # Use a fixed anchor start date for weekly/monthly data so that
            # yfinance always returns bars aligned to the same weekday,
            # regardless of the backtest start date.  This prevents weekly
            # candle boundaries (and therefore indicator values) from
            # shifting between runs with different start dates.
            if tf_val in ("1wk", "1mo"):
                from datetime import datetime as _dt
                anchor = _dt(2000, 1, 3)  # Monday Jan 3 2000
                warmup_start = anchor
            else:
                warmup_start = config.start_date - relativedelta(years=1)

            for symbol in list(data.keys()):
                # Fetch the higher-timeframe data with extended start
                try:
                    mtf_df = self.data_source.fetch(
                        symbol, warmup_start, config.end_date, tf_val
                    )
                    mtf_df = normalize(mtf_df)
                except Exception as e:
                    self.console.print(f"  [red]X[/] MTF {tf_val} {symbol}: {e}")
                    continue

                # Compute standard indicators on the MTF data
                standard_specs = [s for s in specs if not s.get("custom")]
                ind_names = list({s["indicator"] for s in standard_specs})
                if ind_names:
                    mtf_df = compute(mtf_df, ind_names)

                # For custom indicators, try loading from CSV
                custom_specs = [s for s in specs if s.get("custom")]
                if custom_specs:
                    csv_dir = Path.home() / ".backtester" / "data"
                    for cs in custom_specs:
                        col = cs["column"]
                        if col not in mtf_df.columns:
                            csv_path = csv_dir / f"{symbol}_{tf_val}.csv"
                            if csv_path.exists():
                                custom_df = pd.read_csv(csv_path, parse_dates=[0], index_col=0)
                                custom_df.index.name = None
                                if col in custom_df.columns:
                                    mtf_df[col] = custom_df[col].reindex(mtf_df.index).ffill()
                                    self.console.print(f"  [green]OK[/] Loaded '{col}' from {csv_path.name}")
                                else:
                                    self.console.print(
                                        f"  [yellow]![/] Column '{col}' not found in {csv_path.name}. "
                                        f"Available: {list(custom_df.columns)}"
                                    )
                            else:
                                self.console.print(
                                    f"  [yellow]![/] Custom indicator '{col}' needs a CSV file.\n"
                                    f"      Place it at: [bold]{csv_path}[/bold]\n"
                                    f"      Format: date column + '{col}' column"
                                )

                # For each spec, grab the column and merge with prefix
                for spec in specs:
                    col = spec["column"]
                    prefix = spec["prefix"]
                    target_col = f"{prefix}_{col}"

                    if col not in mtf_df.columns:
                        self.console.print(
                            f"  [yellow]![/] Column '{col}' not found in "
                            f"{tf_val} data for {symbol}"
                        )
                        continue

                    mtf_series = mtf_df[[col]].rename(columns={col: target_col})
                    primary_idx = data[symbol].index
                    combined_idx = primary_idx.union(mtf_series.index).sort_values()
                    mtf_reindexed = mtf_series.reindex(combined_idx).ffill()
                    mtf_reindexed = mtf_reindexed.reindex(primary_idx)

                    data[symbol][target_col] = mtf_reindexed[target_col]
                    non_null = data[symbol][target_col].notna().sum()
                    self.console.print(
                        f"  [green]OK[/] {symbol}: {target_col} "
                        f"({non_null}/{len(primary_idx)} bars filled)"
                    )

        return data

    def _fetch_data(self, config: BacktestConfig, warmup_bars: int = 0) -> dict[str, pd.DataFrame]:
        """Fetch and normalize data for all symbols.

        If *warmup_bars* > 0, fetches extra history before
        ``config.start_date`` so indicators are valid from day one.
        """
        from datetime import timedelta

        # Extend start date to include warmup period
        # Multiply by ~1.5 to account for weekends/holidays in calendar days
        if warmup_bars > 0:
            extra_days = int(warmup_bars * 1.5) + 10  # generous padding
            fetch_start = config.start_date - timedelta(days=extra_days)
            self.console.print(
                f"  Fetching {warmup_bars} extra bars for indicator warmup "
                f"(from {fetch_start.date()} instead of {config.start_date.date()})"
            )
        else:
            fetch_start = config.start_date

        data = {}
        for symbol in config.symbols:
            # Try cache with the extended range
            cached = self.cache.get(symbol, config.timeframe.value, fetch_start, config.end_date)
            if cached is not None:
                self.console.print(f"  [green]OK[/] {symbol} (cached, {len(cached)} bars)")
                data[symbol] = cached
            else:
                try:
                    df = self.data_source.fetch(symbol, fetch_start, config.end_date, config.timeframe.value)
                    df = normalize(df)
                    self.cache.put(symbol, config.timeframe.value, fetch_start, config.end_date, df)
                    self.console.print(f"  [green]OK[/] {symbol} ({len(df)} bars incl. warmup)")
                    data[symbol] = df
                except Exception as e:
                    self.console.print(f"  [red]X[/] {symbol}: {e}")
        return data

    def _display_preflight(self, report):
        """Display pre-flight check results."""
        table = Table(title="Pre-flight Checks")
        table.add_column("Check", style="bold")
        table.add_column("Status")
        table.add_column("Message")

        for check in report.checks:
            if check.status == CheckStatus.OK:
                status = "[green]OK[/]"
            elif check.status == CheckStatus.WARNING:
                status = "[yellow]WARN[/]"
            else:
                status = "[red]FAIL[/]"
            table.add_row(check.name, status, check.message)

        self.console.print(table)
        self.console.print(f"\n{report.summary()}")

    def _display_results(self, result: BacktestResult):
        """Display backtest results."""
        table = Table(title=f"Backtest Results -- {result.strategy_name}")
        table.add_column("Metric", style="bold")
        table.add_column("Value", justify="right")

        fmt_map = {
            "total_trades": "{:.0f}",
            "win_rate": "{:.1f}%",
            "avg_win": "${:.2f}",
            "avg_loss": "${:.2f}",
            "profit_factor": "{:.2f}",
            "total_pnl": "${:.2f}",
            "sharpe_ratio": "{:.2f}",
            "sortino_ratio": "{:.2f}",
            "max_drawdown_pct": "{:.1f}%",
            "calmar_ratio": "{:.2f}",
            "total_return_pct": "{:.1f}%",
            "avg_trade_duration_days": "{:.1f} days",
        }

        for key, value in result.metrics.items():
            fmt = fmt_map.get(key, "{:.2f}")
            formatted = fmt.format(value) if not (value == float('inf') or value == float('-inf')) else str(value)
            table.add_row(key.replace("_", " ").title(), formatted)

        self.console.print(table)

        # Score
        rank = self.leaderboard.get_rank(result.id)
        total = len(self.leaderboard.get_rankings())
        score_color = "green" if result.score >= 7 else "yellow" if result.score >= 4 else "red"
        self.console.print(Panel(
            f"[bold {score_color}]Score: {result.score}/10[/]  |  "
            f"Leaderboard: #{rank} of {total}",
            title="Composite Score",
        ))
