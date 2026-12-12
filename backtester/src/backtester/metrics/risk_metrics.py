import numpy as np


def sharpe_ratio(equity_curve: list[float], risk_free_rate: float = 0.02) -> float:
    """Annualized Sharpe ratio from equity curve."""
    if len(equity_curve) < 2:
        return 0.0
    returns = np.diff(equity_curve) / equity_curve[:-1]
    if len(returns) == 0 or np.std(returns) == 0:
        return 0.0
    excess_returns = np.mean(returns) - risk_free_rate / 252
    return float(excess_returns / np.std(returns) * np.sqrt(252))


def sortino_ratio(equity_curve: list[float], risk_free_rate: float = 0.02) -> float:
    """Annualized Sortino ratio (only downside deviation)."""
    if len(equity_curve) < 2:
        return 0.0
    returns = np.diff(equity_curve) / equity_curve[:-1]
    downside = returns[returns < 0]
    if len(downside) == 0:
        return float('inf') if np.mean(returns) > 0 else 0.0
    downside_std = np.std(downside)
    if downside_std == 0:
        return 0.0
    excess_returns = np.mean(returns) - risk_free_rate / 252
    return float(excess_returns / downside_std * np.sqrt(252))


def max_drawdown(equity_curve: list[float]) -> float:
    """Maximum drawdown as a percentage."""
    if len(equity_curve) < 2:
        return 0.0
    peak = equity_curve[0]
    max_dd = 0.0
    for val in equity_curve:
        if val > peak:
            peak = val
        dd = (peak - val) / peak * 100
        if dd > max_dd:
            max_dd = dd
    return max_dd


def calmar_ratio(equity_curve: list[float]) -> float:
    """Calmar ratio: annualized return / max drawdown."""
    if len(equity_curve) < 2:
        return 0.0
    total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0]
    # Annualize (assume daily)
    n_days = len(equity_curve)
    annual_return = (1 + total_return) ** (252 / n_days) - 1 if n_days > 0 else 0
    mdd = max_drawdown(equity_curve)
    if mdd == 0:
        return float('inf') if annual_return > 0 else 0.0
    return annual_return / (mdd / 100)


def total_return_pct(equity_curve: list[float]) -> float:
    """Total return as percentage."""
    if len(equity_curve) < 2:
        return 0.0
    return (equity_curve[-1] - equity_curve[0]) / equity_curve[0] * 100
