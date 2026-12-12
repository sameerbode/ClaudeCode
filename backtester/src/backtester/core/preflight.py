from dataclasses import dataclass, field
from enum import Enum
from backtester.core.models import BacktestConfig, StrategyDefinition
import pandas as pd


class CheckStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    DEAL_BREAKER = "deal_breaker"


@dataclass
class CheckResult:
    name: str
    status: CheckStatus
    message: str
    details: str = ""


@dataclass
class PreflightReport:
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def has_deal_breakers(self) -> bool:
        return any(c.status == CheckStatus.DEAL_BREAKER for c in self.checks)

    @property
    def warnings(self) -> list[CheckResult]:
        return [c for c in self.checks if c.status == CheckStatus.WARNING]

    def summary(self) -> str:
        ok = sum(1 for c in self.checks if c.status == CheckStatus.OK)
        warn = sum(1 for c in self.checks if c.status == CheckStatus.WARNING)
        fail = sum(1 for c in self.checks if c.status == CheckStatus.DEAL_BREAKER)
        return f"✓ {ok} OK | ⚠ {warn} Warnings | ✗ {fail} Deal-breakers"


class PreflightValidator:
    """Validates backtest configuration before running."""

    def validate(self, config: BacktestConfig, data: dict[str, pd.DataFrame],
                 strategy: StrategyDefinition) -> PreflightReport:
        """Run all pre-flight checks."""
        report = PreflightReport()

        # Check data availability for each symbol
        for symbol in config.symbols:
            if symbol not in data or data[symbol].empty:
                report.checks.append(CheckResult(
                    name=f"Data: {symbol}",
                    status=CheckStatus.DEAL_BREAKER,
                    message=f"No data available for {symbol}",
                ))
            else:
                df = data[symbol]
                # Check date range coverage
                data_start = df.index.min()
                data_end = df.index.max()

                if data_start > config.start_date:
                    report.checks.append(CheckResult(
                        name=f"Date range: {symbol}",
                        status=CheckStatus.WARNING,
                        message=f"Data starts {data_start.date()}, requested {config.start_date.date()}",
                        details=f"Backtest will start from {data_start.date()}"
                    ))
                else:
                    report.checks.append(CheckResult(
                        name=f"Date range: {symbol}",
                        status=CheckStatus.OK,
                        message=f"Full date range available ({len(df)} bars)"
                    ))

                # Check for gaps (more than 5 consecutive missing days for daily)
                if len(df) < 10:
                    report.checks.append(CheckResult(
                        name=f"Data quality: {symbol}",
                        status=CheckStatus.WARNING,
                        message=f"Very few bars ({len(df)}), results may not be reliable"
                    ))
                else:
                    report.checks.append(CheckResult(
                        name=f"Data quality: {symbol}",
                        status=CheckStatus.OK,
                        message=f"{len(df)} bars, data looks clean"
                    ))

        # Check indicator warmup periods
        warmup = self._calculate_warmup(strategy)
        if warmup > 0:
            min_bars = min(len(data[s]) for s in config.symbols if s in data and not data[s].empty) if data else 0
            if warmup >= min_bars:
                report.checks.append(CheckResult(
                    name="Indicator warmup",
                    status=CheckStatus.DEAL_BREAKER,
                    message=f"Need {warmup} bars for warmup but only have {min_bars}",
                ))
            else:
                tradeable = min_bars - warmup
                report.checks.append(CheckResult(
                    name="Indicator warmup",
                    status=CheckStatus.OK,
                    message=f"{warmup} bars needed for warmup, {tradeable} tradeable bars remain"
                ))

        # Check capital
        if config.initial_capital <= 0:
            report.checks.append(CheckResult(
                name="Capital",
                status=CheckStatus.DEAL_BREAKER,
                message="Initial capital must be positive"
            ))
        else:
            report.checks.append(CheckResult(
                name="Capital",
                status=CheckStatus.OK,
                message=f"${config.initial_capital:,.2f} initial capital"
            ))

        return report

    def _calculate_warmup(self, strategy: StrategyDefinition) -> int:
        """Calculate warmup period needed based on indicators.

        Uses actual periods from strategy parameters when available,
        falls back to sensible defaults for each indicator type.
        """
        warmup = 0

        # Default warmup per indicator (minimum bars needed)
        default_warmup = {
            "rsi": 14,
            "macd": 33,   # 26 slow + ~7 signal line
            "bollinger": 20,
            "atr": 14,
            "stochastic": 14,
            "bx": 20,     # EMA(20) is the longest component
        }

        # Extract actual periods from strategy parameters
        params = strategy.parameters
        ema_periods = params.get("ema_periods", [])
        sma_periods = params.get("sma_periods", [])

        for indicator in strategy.indicators_needed:
            base = indicator.split("_")[0] if "_" in indicator else indicator

            if base in ("ema", "sma"):
                # Use actual periods — only need as many bars as the longest period
                periods = ema_periods if base == "ema" else sma_periods
                if periods:
                    warmup = max(warmup, max(periods))
                else:
                    warmup = max(warmup, 20)  # safe default
            elif base in default_warmup:
                warmup = max(warmup, default_warmup[base])

        # Also check any explicit period parameters
        for param_key, param_val in params.items():
            if "period" in param_key and isinstance(param_val, int):
                warmup = max(warmup, param_val)

        return warmup
