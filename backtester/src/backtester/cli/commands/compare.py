import typer
from rich.console import Console
from backtester.store.leaderboard import Leaderboard
from backtester.cli.formatters import format_comparison

console = Console()


def compare_command(
    run1: str = typer.Argument(..., help="First run ID"),
    run2: str = typer.Argument(..., help="Second run ID"),
):
    """Compare two backtest runs side by side."""
    leaderboard = Leaderboard()
    comparison = leaderboard.compare(run1, run2)

    if "error" in comparison:
        console.print(f"[red]{comparison['error']}[/]")
        raise typer.Exit(1)

    table = format_comparison(comparison)
    console.print(table)
