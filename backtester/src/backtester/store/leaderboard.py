from backtester.core.models import BacktestResult
from backtester.store.results import ResultsStore


class Leaderboard:
    """Ranks all historical runs by composite score."""

    def __init__(self, store: ResultsStore | None = None):
        self.store = store or ResultsStore()

    def get_rankings(self) -> list[dict]:
        """Get all runs ranked by score descending."""
        results = self.store.list_all()
        rankings = []
        for r in results:
            rankings.append({
                "id": r.id,
                "rank": 0,  # filled below
                "strategy": r.strategy_name,
                "score": r.score,
                "total_return": r.metrics.get("total_return_pct", 0),
                "sharpe": r.metrics.get("sharpe_ratio", 0),
                "win_rate": r.metrics.get("win_rate", 0),
                "max_drawdown": r.metrics.get("max_drawdown_pct", 0),
                "total_trades": r.metrics.get("total_trades", 0),
                "symbols": ", ".join(r.config.symbols),
                "timeframe": r.config.timeframe.value if hasattr(r.config.timeframe, 'value') else str(r.config.timeframe),
                "date": r.timestamp.strftime("%Y-%m-%d %I:%M %p") if r.timestamp else "",
            })

        # Sort by score descending
        rankings.sort(key=lambda x: x["score"], reverse=True)
        for i, entry in enumerate(rankings, 1):
            entry["rank"] = i

        return rankings

    def get_rank(self, result_id: str) -> int | None:
        """Get the rank of a specific run."""
        rankings = self.get_rankings()
        for r in rankings:
            if r["id"] == result_id:
                return r["rank"]
        return None

    def compare(self, id1: str, id2: str) -> dict:
        """Side-by-side comparison of two runs."""
        r1 = self.store.load(id1)
        r2 = self.store.load(id2)
        if not r1 or not r2:
            return {"error": "One or both results not found"}

        comparison = {"run_1": {}, "run_2": {}}
        for label, result in [("run_1", r1), ("run_2", r2)]:
            comparison[label] = {
                "id": result.id,
                "strategy": result.strategy_name,
                "score": result.score,
                "symbols": result.config.symbols,
                "metrics": result.metrics,
                "total_trades": len(result.trades),
            }

        return comparison
