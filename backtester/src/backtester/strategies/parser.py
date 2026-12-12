from __future__ import annotations

import re

from backtester.core.models import StrategyCondition, StrategyDefinition


def parse_strategy_text(text: str) -> StrategyDefinition:
    """Parse a natural language strategy description into a StrategyDefinition.

    Recognises simple patterns such as:
        - "buy when RSI below 30"
        - "sell when RSI above 70"
        - "buy when price above SMA 20"
        - "sell when MACD crosses below signal"
        - "buy when price touches lower bollinger"
        - "sell when price touches upper bollinger"

    Args:
        text: Free-form strategy description.

    Returns:
        A StrategyDefinition with parsed entry/exit conditions.
    """
    entry_conditions: list[StrategyCondition] = []
    exit_conditions: list[StrategyCondition] = []
    indicators_needed: set[str] = set()

    # Normalise whitespace, lowercase
    text_lower = text.lower().strip()
    # Split into sentences / clauses
    clauses = re.split(r"[;.\n]+", text_lower)

    for clause in clauses:
        clause = clause.strip()
        if not clause:
            continue

        # Determine if this is an entry (buy) or exit (sell) clause
        is_entry = bool(re.search(r"\bbuy\b", clause))
        is_exit = bool(re.search(r"\bsell\b", clause))
        if not is_entry and not is_exit:
            continue

        conditions = _extract_conditions(clause)
        for cond in conditions:
            indicators_needed.add(cond.indicator)

        if is_entry:
            entry_conditions.extend(conditions)
        if is_exit:
            exit_conditions.extend(conditions)

    # Derive a name from the text
    name = _derive_name(text, indicators_needed)

    return StrategyDefinition(
        name=name,
        description=text.strip(),
        entry_conditions=entry_conditions,
        exit_conditions=exit_conditions,
        entry_logic="AND",
        exit_logic="OR",
        indicators_needed=sorted(indicators_needed),
    )


def _extract_conditions(clause: str) -> list[StrategyCondition]:
    """Extract StrategyConditions from a single clause."""
    conditions: list[StrategyCondition] = []

    # RSI patterns: "rsi below 30", "rsi above 70"
    rsi_match = re.search(r"rsi\s+(below|above|under|over)\s+(\d+(?:\.\d+)?)", clause)
    if rsi_match:
        op = rsi_match.group(1)
        val = float(rsi_match.group(2))
        operator = "below" if op in ("below", "under") else "above"
        conditions.append(
            StrategyCondition(indicator="rsi", operator=operator, value=val)
        )

    # SMA / price-vs-SMA: "price above sma 20", "price below sma 50"
    sma_match = re.search(
        r"price\s+(above|below|over|under)\s+sma\s*(\d+)?", clause
    )
    if sma_match:
        op = sma_match.group(1)
        period = int(sma_match.group(2)) if sma_match.group(2) else 20
        operator = "above" if op in ("above", "over") else "below"
        conditions.append(
            StrategyCondition(
                indicator="price",
                operator=operator,
                value=f"sma_{period}",
            )
        )

    # MACD crossover: "macd crosses above signal", "macd crosses below signal"
    macd_match = re.search(
        r"macd\s+cross(?:es)?\s+(above|below)\s+signal", clause
    )
    if macd_match:
        direction = macd_match.group(1)
        operator = (
            "crosses_above" if direction == "above" else "crosses_below"
        )
        conditions.append(
            StrategyCondition(
                indicator="macd", operator=operator, value="signal"
            )
        )

    # Bollinger Band: "touches lower bollinger", "touches upper bollinger"
    bb_match = re.search(r"touch(?:es)?\s+(lower|upper)\s+bollinger", clause)
    if bb_match:
        side = bb_match.group(1)
        operator = f"touches_{side}"
        conditions.append(
            StrategyCondition(indicator="bb", operator=operator, value=0)
        )

    return conditions


def _derive_name(text: str, indicators: set[str]) -> str:
    """Create a short name from the strategy description."""
    if not indicators:
        # Fallback: first few words
        words = text.split()[:4]
        return "_".join(w.lower() for w in words)

    parts = sorted(indicators)
    return "_".join(parts) + "_strategy"
