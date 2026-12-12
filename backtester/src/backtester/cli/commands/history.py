import typer
from rich.console import Console
from backtester.store.results import ResultsStore
from backtester.cli.formatters import format_history

console = Console()


def history_command(
    limit: int = typer.Option(20, "--limit", "-n", help="Number of results to show"),
):
    """Browse past backtest runs."""
    store = ResultsStore()
    results = store.list_all()[:limit]

    if not results:
        console.print("[yellow]No past runs found.[/]")
        return

    table = format_history(results)
    console.print(table)
