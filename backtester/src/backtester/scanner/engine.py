from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

from backtester.core.models import Bar, StrategyCondition, StrategyDefinition
from backtester.data.router import DataRouter
from backtester.data.normalize import normalize
from backtester.indicators.registry import compute
from backtester.strategies.conditions import evaluate_condition


@dataclass
class ScanResult:
    symbol: str
    price: float
    signal: str  # "BUY" or ""
    indicator_values: dict[str, float]
    reason: str
    bars_ago: int = 0  # how many consecutive bars the signal has been true


class ScannerEngine:
    """Scan a universe of symbols for current entry signals."""

    def __init__(self):
        self.data_source = DataRouter()

    def scan(
        self,
        symbols: list[str],
        strategy_def: StrategyDefinition,
        timeframe: str = "1d",
        on_progress: callable = None,
    ) -> list[ScanResult]:
        """Scan symbols and return those matching entry conditions today."""
        results: list[ScanResult] = []

        # Determine how many bars we need for indicators
        warmup = self._calc_warmup(strategy_def)
        # Multiply warmup by days-per-bar so weekly/monthly get enough calendar days
        tf_multiplier = {"1wk": 7, "1mo": 30, "4h": 0.25, "1h": 0.1}.get(timeframe, 1)
        lookback_days = int(warmup * max(tf_multiplier, 1) * 2.5) + 60
        end = datetime.now()
        start = end - timedelta(days=lookback_days)

        for i, symbol in enumerate(symbols):
            if on_progress:
                on_progress(i, len(symbols), symbol)

            try:
                result = self._check_symbol(
                    symbol, start, end, timeframe, strategy_def
                )
                if result:
                    results.append(result)
            except Exception:
                continue

        # Sort: signals first, then alphabetical
        results.sort(key=lambda r: (r.signal != "BUY", r.symbol))
        return results

    def _check_symbol(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str,
        strategy_def: StrategyDefinition,
    ) -> ScanResult | None:
        """Check a single symbol for entry signal on latest bar."""
        df = self.data_source.fetch(symbol, start, end, timeframe)

        # Compute indicators
        if strategy_def.indicators_needed:
            df = compute(df, strategy_def.indicators_needed, strategy_def.parameters)

        if len(df) < 2:
            return None

        # Build Bar objects for last 2 rows (current + previous)
        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]

        def row_to_bar(row, ts) -> Bar:
            indicators = {}
            for col in df.columns:
                if col not in ("open", "high", "low", "close", "volume"):
                    val = row[col]
                    if pd.notna(val):
                        indicators[col] = float(val)
            return Bar(
                timestamp=ts,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume", 0)),
                indicators=indicators,
            )

        bar = row_to_bar(last_row, df.index[-1])
        prev_bar = row_to_bar(prev_row, df.index[-2])

        # Evaluate entry conditions
        entry_met = self._evaluate_conditions(
            strategy_def.entry_conditions,
            strategy_def.entry_logic,
            bar,
            prev_bar,
        )

        # Collect key indicator values for display
        indicator_values = {}
        for key, val in bar.indicators.items():
            indicator_values[key] = round(val, 4)

        signal = "BUY" if entry_met else ""
        reason = ""
        bars_ago = 0
        if entry_met:
            reason = " & ".join(
                f"{c.indicator} {c.operator} {c.value}"
                for c in strategy_def.entry_conditions
            )
            # Walk backwards to find how many consecutive bars the signal has been true
            bars_ago = 1  # current bar counts as 1
            for j in range(len(df) - 2, 0, -1):
                row_j = df.iloc[j]
                row_prev = df.iloc[j - 1]
                bar_j = row_to_bar(row_j, df.index[j])
                bar_prev_j = row_to_bar(row_prev, df.index[j - 1])
                if self._evaluate_conditions(
                    strategy_def.entry_conditions,
                    strategy_def.entry_logic,
                    bar_j,
                    bar_prev_j,
                ):
                    bars_ago += 1
                else:
                    break

        return ScanResult(
            symbol=symbol,
            price=bar.close,
            signal=signal,
            indicator_values=indicator_values,
            reason=reason,
            bars_ago=bars_ago,
        )

    def _evaluate_conditions(
        self,
        conditions: list[StrategyCondition],
        logic: str,
        bar: Bar,
        prev_bar: Bar | None,
    ) -> bool:
        if not conditions:
            return False
        results = [evaluate_condition(c, bar, prev_bar) for c in conditions]
        if logic.upper() == "AND":
            return all(results)
        return any(results)

    def _calc_warmup(self, strategy_def: StrategyDefinition) -> int:
        from backtester.core.preflight import PreflightValidator
        validator = PreflightValidator()
        return validator._calculate_warmup(strategy_def)
