import typer
from rich.console import Console
from backtester.strategies.builder import StrategyBuilder
from backtester.core.orchestrator import Orchestrator

console = Console()


def new_command():
    """Interactive strategy builder — walks you through creating and running a backtest."""
    console.print("[bold]Welcome to the Backtester Strategy Builder![/]\n")

    builder = StrategyBuilder()
    strategy_def, config = builder.build()

    console.print("\n[bold green]Strategy confirmed! Starting backtest...[/]\n")

    orchestrator = Orchestrator(console=console)
    result = orchestrator.run(config, strategy_def)

    # Open charts
    try:
        from backtester.dashboard.app import open_charts
        open_charts(result)
    except ImportError:
        console.print("[yellow]Dashboard not available. Install dash/plotly for charts.[/]")
