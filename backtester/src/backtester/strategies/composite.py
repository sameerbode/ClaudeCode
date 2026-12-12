from __future__ import annotations

import pandas as pd

from backtester.core.models import Bar, Signal, SignalType, StrategyDefinition
from backtester.strategies.base import Strategy
from backtester.strategies.conditions import evaluate_condition


class CompositeStrategy(Strategy):
    """A strategy built from a StrategyDefinition with entry/exit conditions.

    Evaluates conditions using AND/OR logic as specified in the definition.
    """

    def __init__(self, definition: StrategyDefinition):
        super().__init__(definition)
        if not definition:
            raise ValueError("CompositeStrategy requires a StrategyDefinition")
        self._in_position = False

    def init(self, df: pd.DataFrame) -> list[str]:
        """Return the list of indicators needed by this strategy."""
        return list(self.definition.indicators_needed)

    def _evaluate_conditions(
        self,
        conditions: list,
        logic: str,
        bar: Bar,
        prev_bar: Bar | None,
    ) -> bool:
        """Evaluate a list of conditions with AND/OR logic."""
        if not conditions:
            return False

        results = [
            evaluate_condition(cond, bar, prev_bar) for cond in conditions
        ]

        if logic.upper() == "AND":
            return all(results)
        else:  # OR
            return any(results)

    def next(self, bar: Bar, history: list[Bar]) -> Signal:
        """Process next bar and return signal based on conditions.

        Evaluates both entry and exit conditions, then returns the
        appropriate signal.  When both fire on the same bar the
        position-aware flag ``self._in_position`` is used to decide:
        if we are in a position exit takes priority, otherwise entry does.
        """
        defn = self.definition
        assert defn is not None

        # prev_bar is the bar BEFORE the current one
        # history includes all bars UP TO AND INCLUDING the current bar
        # (the simulation engine appends bar to history before calling next)
        prev_bar = history[-2] if len(history) >= 2 else None

        # Evaluate both sides
        entry_met = self._evaluate_conditions(
            defn.entry_conditions,
            defn.entry_logic,
            bar,
            prev_bar,
        )
        exit_met = self._evaluate_conditions(
            defn.exit_conditions,
            defn.exit_logic,
            bar,
            prev_bar,
        )

        # When in a position, prefer exit; when flat, prefer entry
        if self._in_position:
            if exit_met:
                self._in_position = False
                reasons = [
                    f"{c.indicator} {c.operator} {c.value}"
                    for c in defn.exit_conditions
                ]
                return Signal(
                    timestamp=bar.timestamp,
                    signal_type=SignalType.SELL,
                    price=bar.close,
                    reason=f"Exit: {' | '.join(reasons)}",
                )
        else:
            if entry_met:
                self._in_position = True
                reasons = [
                    f"{c.indicator} {c.operator} {c.value}"
                    for c in defn.entry_conditions
                ]
                return Signal(
                    timestamp=bar.timestamp,
                    signal_type=SignalType.BUY,
                    price=bar.close,
                    reason=f"Entry: {' & '.join(reasons)}",
                )

        return Signal(
            timestamp=bar.timestamp,
            signal_type=SignalType.HOLD,
            price=bar.close,
        )
