from dataclasses import dataclass
from datetime import datetime
from backtester.core.models import Trade


@dataclass
class Position:
    """Tracks an open position."""
    symbol: str
    side: str  # "long" or "short"
    entry_price: float
    entry_time: datetime
    quantity: float
    stop_loss: float | None = None
    take_profit: float | None = None

    @property
    def is_long(self) -> bool:
        return self.side == "long"

    def unrealized_pnl(self, current_price: float) -> float:
        if self.is_long:
            return (current_price - self.entry_price) * self.quantity
        return (self.entry_price - current_price) * self.quantity

    def should_stop_loss(self, current_price: float) -> bool:
        if self.stop_loss is None:
            return False
        if self.is_long:
            return current_price <= self.stop_loss
        return current_price >= self.stop_loss

    def should_take_profit(self, current_price: float) -> bool:
        if self.take_profit is None:
            return False
        if self.is_long:
            return current_price >= self.take_profit
        return current_price <= self.take_profit

    def close(self, exit_price: float, exit_time: datetime, commission_pct: float = 0.0) -> Trade:
        """Close position and return completed Trade."""
        pnl = self.unrealized_pnl(exit_price)
        commission = (self.entry_price * self.quantity + exit_price * self.quantity) * commission_pct / 100
        pnl -= commission
        # pnl_pct reflects net P&L (after commission) as % of invested capital
        invested = self.entry_price * self.quantity
        pnl_pct = (pnl / invested * 100) if invested > 0 else 0.0

        exit_reason = "signal"
        if self.should_stop_loss(exit_price):
            exit_reason = "stop_loss"
        elif self.should_take_profit(exit_price):
            exit_reason = "take_profit"

        return Trade(
            entry_time=self.entry_time,
            exit_time=exit_time,
            entry_price=self.entry_price,
            exit_price=exit_price,
            quantity=self.quantity,
            side=self.side,
            pnl=pnl,
            pnl_pct=pnl_pct,
            commission=commission,
            stop_loss=self.stop_loss,
            take_profit=self.take_profit,
            exit_reason=exit_reason,
        )
