import json
import uuid
from datetime import datetime
from pathlib import Path
from backtester.core.models import BacktestResult


RESULTS_DIR = Path.home() / ".backtester" / "results"


class ResultsStore:
    """Persists backtest results as JSON files."""

    def __init__(self, results_dir: Path | None = None):
        self.results_dir = results_dir or RESULTS_DIR
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def save(self, result: BacktestResult) -> str:
        """Save a result and return its ID."""
        if not result.id:
            result.id = str(uuid.uuid4())[:8]

        filepath = self.results_dir / f"{result.id}.json"
        data = result.model_dump(mode="json")
        # Convert datetime objects to ISO strings
        filepath.write_text(json.dumps(data, indent=2, default=str))
        return result.id

    def load(self, result_id: str) -> BacktestResult | None:
        """Load a result by ID."""
        filepath = self.results_dir / f"{result_id}.json"
        if not filepath.exists():
            return None
        data = json.loads(filepath.read_text())
        return BacktestResult.model_validate(data)

    def list_all(self) -> list[BacktestResult]:
        """Load all saved results, sorted by timestamp descending."""
        results = []
        for filepath in self.results_dir.glob("*.json"):
            try:
                data = json.loads(filepath.read_text())
                results.append(BacktestResult.model_validate(data))
            except Exception:
                continue
        return sorted(results, key=lambda r: r.timestamp, reverse=True)

    def delete(self, result_id: str) -> bool:
        """Delete a result by ID."""
        filepath = self.results_dir / f"{result_id}.json"
        if filepath.exists():
            filepath.unlink()
            return True
        return False
