from pathlib import Path
import typer
from rich.console import Console
from backtester.core.config import load_config, load_strategy
from backtester.core.orchestrator import Orchestrator

console = Console()


def run_command(
    config_path: Path = typer.Argument(..., help="Path to backtest config YAML"),
    strategy_path: Path = typer.Option(None, "--strategy", "-s", help="Path to strategy YAML"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """Run a backtest from a config file."""
    config = load_config(config_path)

    if strategy_path:
        strategy_def = load_strategy(strategy_path)
    elif config.strategy:
        strategy_def = config.strategy
    else:
        console.print("[red]No strategy specified. Use --strategy or include in config.[/]")
        raise typer.Exit(1)

    orchestrator = Orchestrator(console=console)
    result = orchestrator.run(config, strategy_def, skip_confirm=yes)

    try:
        from backtester.dashboard.app import open_charts
        open_charts(result)
    except ImportError:
        pass
