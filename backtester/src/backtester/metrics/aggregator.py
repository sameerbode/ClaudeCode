from backtester.core.models import BacktestResult


class MetricsAggregator:
    """Aggregate metrics across multiple symbols or runs."""

    def aggregate(self, results: list[BacktestResult]) -> dict[str, float]:
        """Compute aggregate metrics across multiple results."""
        if not results:
            return {}

        all_trades = []
        combined_equity = []

        for r in results:
            all_trades.extend(r.trades)
            if r.equity_curve:
                combined_equity = r.equity_curve  # Simple: use last one for now

        from backtester.metrics.engine import MetricsEngine
        # Create a synthetic result for aggregation
        combined = BacktestResult(
            config=results[0].config,
            strategy_name=results[0].strategy_name,
            trades=all_trades,
            equity_curve=combined_equity,
            equity_dates=results[-1].equity_dates if results else [],
        )

        engine = MetricsEngine()
        return engine.compute(combined)
