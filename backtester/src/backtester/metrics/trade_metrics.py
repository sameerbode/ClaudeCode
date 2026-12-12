from backtester.core.models import Trade


def win_rate(trades: list[Trade]) -> float:
    """Percentage of winning trades."""
    if not trades:
        return 0.0
    winners = sum(1 for t in trades if t.pnl > 0)
    return winners / len(trades) * 100


def avg_win(trades: list[Trade]) -> float:
    """Average profit of winning trades."""
    winners = [t.pnl for t in trades if t.pnl > 0]
    return sum(winners) / len(winners) if winners else 0.0


def avg_loss(trades: list[Trade]) -> float:
    """Average loss of losing trades (returned as positive number)."""
    losers = [abs(t.pnl) for t in trades if t.pnl < 0]
    return sum(losers) / len(losers) if losers else 0.0


def profit_factor(trades: list[Trade]) -> float:
    """Gross profit / gross loss."""
    gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
    gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
    if gross_loss == 0:
        return float('inf') if gross_profit > 0 else 0.0
    return gross_profit / gross_loss


def total_pnl(trades: list[Trade]) -> float:
    """Total profit/loss across all trades."""
    return sum(t.pnl for t in trades)


def total_trades(trades: list[Trade]) -> int:
    return len(trades)


def avg_trade_duration(trades: list[Trade]) -> float:
    """Average trade duration in days."""
    if not trades:
        return 0.0
    durations = [(t.exit_time - t.entry_time).total_seconds() / 86400 for t in trades]
    return sum(durations) / len(durations)
