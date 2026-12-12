from backtester.core.models import BacktestResult
from backtester.metrics import trade_metrics, risk_metrics


class MetricsEngine:
    """Computes all metrics for a backtest result."""

    def compute(self, result: BacktestResult) -> dict[str, float]:
        """Compute all metrics and return as dict."""
        metrics = {}

        # Trade metrics
        metrics["total_trades"] = trade_metrics.total_trades(result.trades)
        metrics["win_rate"] = trade_metrics.win_rate(result.trades)
        metrics["avg_win"] = trade_metrics.avg_win(result.trades)
        metrics["avg_loss"] = trade_metrics.avg_loss(result.trades)
        metrics["profit_factor"] = trade_metrics.profit_factor(result.trades)
        metrics["total_pnl"] = trade_metrics.total_pnl(result.trades)
        metrics["avg_trade_duration_days"] = trade_metrics.avg_trade_duration(result.trades)

        # Risk metrics
        metrics["sharpe_ratio"] = risk_metrics.sharpe_ratio(result.equity_curve)
        metrics["sortino_ratio"] = risk_metrics.sortino_ratio(result.equity_curve)
        metrics["max_drawdown_pct"] = risk_metrics.max_drawdown(result.equity_curve)
        metrics["calmar_ratio"] = risk_metrics.calmar_ratio(result.equity_curve)
        metrics["total_return_pct"] = risk_metrics.total_return_pct(result.equity_curve)

        return metrics
