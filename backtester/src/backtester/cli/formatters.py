from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from backtester.core.models import BacktestResult

console = Console()


def format_leaderboard(rankings: list[dict]) -> Table:
    """Format leaderboard as a Rich table."""
    table = Table(title="Strategy Leaderboard")
    table.add_column("#", style="bold", justify="right")
    table.add_column("ID")
    table.add_column("Strategy")
    table.add_column("Score", justify="right")
    table.add_column("Return", justify="right")
    table.add_column("Sharpe", justify="right")
    table.add_column("Win Rate", justify="right")
    table.add_column("Max DD", justify="right")
    table.add_column("Trades", justify="right")
    table.add_column("Symbols")
    table.add_column("Date")

    for r in rankings:
        score_color = "green" if r["score"] >= 7 else "yellow" if r["score"] >= 4 else "red"
        table.add_row(
            str(r["rank"]),
            r["id"],
            r["strategy"],
            f"[{score_color}]{r['score']:.1f}[/]",
            f"{r['total_return']:.1f}%",
            f"{r['sharpe']:.2f}",
            f"{r['win_rate']:.1f}%",
            f"{r['max_drawdown']:.1f}%",
            str(int(r.get("total_trades", 0))),
            r["symbols"],
            r["date"],
        )
    return table


def format_comparison(comparison: dict) -> Table:
    """Format side-by-side comparison of two runs."""
    table = Table(title="Run Comparison")
    table.add_column("Metric", style="bold")
    table.add_column(f"Run {comparison['run_1']['id']}", justify="right")
    table.add_column(f"Run {comparison['run_2']['id']}", justify="right")

    table.add_row("Strategy", comparison["run_1"]["strategy"], comparison["run_2"]["strategy"])
    table.add_row("Score", f"{comparison['run_1']['score']:.1f}", f"{comparison['run_2']['score']:.1f}")
    table.add_row("Trades", str(comparison["run_1"]["total_trades"]), str(comparison["run_2"]["total_trades"]))

    # Metrics comparison
    all_keys = set(comparison["run_1"].get("metrics", {}).keys()) | set(comparison["run_2"].get("metrics", {}).keys())
    for key in sorted(all_keys):
        v1 = comparison["run_1"].get("metrics", {}).get(key, 0)
        v2 = comparison["run_2"].get("metrics", {}).get(key, 0)
        table.add_row(key.replace("_", " ").title(), f"{v1:.2f}", f"{v2:.2f}")

    return table


def format_history(results: list[BacktestResult]) -> Table:
    """Format run history as a Rich table."""
    table = Table(title="Run History")
    table.add_column("ID")
    table.add_column("Strategy")
    table.add_column("Score", justify="right")
    table.add_column("Symbols")
    table.add_column("Trades", justify="right")
    table.add_column("P&L", justify="right")
    table.add_column("Date")

    for r in results:
        pnl = r.metrics.get("total_pnl", 0)
        pnl_color = "green" if pnl >= 0 else "red"
        table.add_row(
            r.id,
            r.strategy_name,
            f"{r.score:.1f}",
            ", ".join(r.config.symbols),
            str(int(r.metrics.get("total_trades", 0))),
            f"[{pnl_color}]${pnl:,.2f}[/]",
            r.timestamp.strftime("%Y-%m-%d %H:%M") if r.timestamp else "",
        )
    return table
