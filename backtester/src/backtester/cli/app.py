import typer
from backtester.cli.commands.new import new_command
from backtester.cli.commands.run import run_command
from backtester.cli.commands.compare import compare_command
from backtester.cli.commands.history import history_command
from backtester.cli.commands.leaderboard import leaderboard_command

app = typer.Typer(
    name="backtester",
    help="Trading strategy backtester with interactive setup, metrics, and leaderboard.",
    add_completion=False,
)

app.command("new")(new_command)
app.command("run")(run_command)
app.command("compare")(compare_command)
app.command("history")(history_command)
app.command("leaderboard")(leaderboard_command)


@app.command("web")
def web_command(
    port: int = typer.Option(8050, help="Port to run the web dashboard on"),
):
    """Start the web dashboard (strategy builder, results, leaderboard, compare)."""
    from backtester.dashboard.app import open_web
    open_web(port=port)


@app.command("api")
def api_command(
    port: int = typer.Option(8000, help="Port to run API on"),
    host: str = typer.Option("0.0.0.0", help="Host to bind to"),
):
    """Start the REST API server."""
    import uvicorn
    from rich.console import Console
    console = Console()
    console.print(f"\n[bold green]Starting Backtester API...[/bold green]")
    console.print(f"  Docs:    http://localhost:{port}/docs")
    console.print(f"  OpenAPI: http://localhost:{port}/openapi.json\n")
    uvicorn.run("backtester.api.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()
