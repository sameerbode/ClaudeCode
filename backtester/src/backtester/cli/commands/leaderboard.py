import typer
from rich.console import Console
from backtester.store.leaderboard import Leaderboard
from backtester.cli.formatters import format_leaderboard

console = Console()


def leaderboard_command(
    limit: int = typer.Option(20, "--limit", "-n", help="Number of results to show"),
):
    """Show strategy leaderboard ranked by composite score."""
    lb = Leaderboard()
    rankings = lb.get_rankings()[:limit]

    if not rankings:
        console.print("[yellow]No runs found. Run a backtest first![/]")
        return

    table = format_leaderboard(rankings)
    console.print(table)
