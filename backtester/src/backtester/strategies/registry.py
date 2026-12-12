from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from backtester.core.models import StrategyDefinition
from backtester.strategies.base import Strategy
from backtester.strategies.composite import CompositeStrategy

_REGISTRY: dict[str, type[Strategy]] = {}


def register(name: str):
    """Decorator to register a strategy class under a given name.

    Usage:
        @register("my_strategy")
        class MyStrategy(Strategy):
            ...
    """
    def decorator(cls: type[Strategy]) -> type[Strategy]:
        _REGISTRY[name] = cls
        return cls
    return decorator


def get_strategy(name: str) -> type[Strategy]:
    """Retrieve a registered strategy class by name.

    Raises:
        KeyError: If the strategy name is not found in the registry.
    """
    if name not in _REGISTRY:
        available = ", ".join(_REGISTRY.keys()) or "(none)"
        raise KeyError(
            f"Strategy '{name}' not found. Available: {available}"
        )
    return _REGISTRY[name]


def list_strategies() -> list[str]:
    """Return a sorted list of all registered strategy names."""
    return sorted(_REGISTRY.keys())


def from_definition(definition: StrategyDefinition) -> Strategy:
    """Create a CompositeStrategy from a StrategyDefinition."""
    return CompositeStrategy(definition)


def from_yaml(path: str | Path) -> Strategy:
    """Load a YAML strategy file and create a Strategy.

    The YAML file is parsed into a StrategyDefinition, then wrapped
    in a CompositeStrategy.

    Raises:
        FileNotFoundError: If the YAML file does not exist.
        ValueError: If the YAML content is invalid.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Strategy file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc

    if raw is None:
        raise ValueError(f"Strategy file is empty: {path}")

    definition = StrategyDefinition.model_validate(raw)
    return from_definition(definition)
