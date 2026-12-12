from backtester.core.models import BacktestResult


class Scorer:
    """Computes a composite 1-10 score for a backtest run."""

    # Weights for each metric component
    WEIGHTS = {
        "sharpe": 0.30,
        "win_rate": 0.20,
        "drawdown": 0.25,
        "profit_factor": 0.25,
    }

    def score(self, metrics: dict[str, float]) -> float:
        """Compute composite score from 1.0 to 10.0."""
        components = {}

        # Sharpe ratio: map [-2, 4] -> [1, 10]
        sharpe = metrics.get("sharpe_ratio", 0)
        components["sharpe"] = self._normalize(sharpe, -2, 4)

        # Win rate: map [0, 100] -> [1, 10]
        wr = metrics.get("win_rate", 0)
        components["win_rate"] = self._normalize(wr, 20, 80)

        # Max drawdown: map [50, 0] -> [1, 10] (lower is better)
        dd = metrics.get("max_drawdown_pct", 50)
        components["drawdown"] = self._normalize(50 - dd, 0, 50)

        # Profit factor: map [0, 5] -> [1, 10]
        pf = metrics.get("profit_factor", 0)
        if pf == float('inf'):
            pf = 5.0
        components["profit_factor"] = self._normalize(pf, 0, 5)

        # Weighted sum
        total = sum(
            components[k] * self.WEIGHTS[k]
            for k in self.WEIGHTS
        )

        return round(max(1.0, min(10.0, total)), 1)

    def _normalize(self, value: float, low: float, high: float) -> float:
        """Normalize a value from [low, high] range to [1, 10]."""
        if high == low:
            return 5.0
        ratio = (value - low) / (high - low)
        ratio = max(0, min(1, ratio))
        return 1 + ratio * 9
