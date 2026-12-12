from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from backtester.core.models import BacktestConfig, StrategyDefinition


def load_config(path: str | Path) -> BacktestConfig:
    """Load a YAML file and validate it into a BacktestConfig.

    Args:
        path: Path to the YAML configuration file.

    Returns:
        A validated BacktestConfig instance.

    Raises:
        FileNotFoundError: If the config file does not exist.
        ValueError: If the YAML content fails validation.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc

    if raw is None:
        raise ValueError(f"Config file is empty: {path}")

    try:
        return BacktestConfig.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(
            f"Config validation failed for {path}:\n{exc}"
        ) from exc


def load_strategy(path: str | Path) -> StrategyDefinition:
    """Load a YAML file and validate it into a StrategyDefinition.

    Args:
        path: Path to the YAML strategy file.

    Returns:
        A validated StrategyDefinition instance.

    Raises:
        FileNotFoundError: If the strategy file does not exist.
        ValueError: If the YAML content fails validation.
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

    try:
        return StrategyDefinition.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(
            f"Strategy validation failed for {path}:\n{exc}"
        ) from exc
