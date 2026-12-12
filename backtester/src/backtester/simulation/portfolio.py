from datetime import datetime
from backtester.core.models import Trade
from backtester.simulation.position import Position


class Portfolio:
    """Manages multiple positions and tracks equity."""

    def __init__(self, initial_capital: float, commission_pct: float = 0.1):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.commission_pct = commission_pct
        self.positions: dict[str, Position] = {}
        self.trades: list[Trade] = []
        self.equity_curve: list[float] = []
        self.equity_dates: list[datetime] = []

    @property
    def has_position(self) -> bool:
        return len(self.positions) > 0

    def get_position(self, symbol: str) -> Position | None:
        return self.positions.get(symbol)

    def open_position(self, symbol: str, side: str, price: float, time: datetime,
                      quantity: float, stop_loss: float | None = None,
                      take_profit: float | None = None) -> Position:
        """Open a new position. Adjusts quantity if insufficient cash."""
        cost = price * quantity
        if cost > self.cash:
            quantity = self.cash / price

        self.cash -= price * quantity
        position = Position(
            symbol=symbol, side=side, entry_price=price,
            entry_time=time, quantity=quantity,
            stop_loss=stop_loss, take_profit=take_profit,
        )
        self.positions[symbol] = position
        return position

    def close_position(self, symbol: str, price: float, time: datetime) -> Trade | None:
        """Close an existing position and record the trade."""
        position = self.positions.pop(symbol, None)
        if position is None:
            return None

        trade = position.close(price, time, self.commission_pct)
        # Return the exit proceeds to cash
        self.cash += price * position.quantity - trade.commission
        self.trades.append(trade)
        return trade

    def update_equity(self, time: datetime, prices: dict[str, float]):
        """Snapshot current equity (cash + market value of open positions)."""
        equity = self.cash
        for symbol, pos in self.positions.items():
            price = prices.get(symbol, pos.entry_price)
            equity += price * pos.quantity
        self.equity_curve.append(equity)
        self.equity_dates.append(time)

    @property
    def total_equity(self) -> float:
        """Current equity based on last recorded value."""
        return self.equity_curve[-1] if self.equity_curve else self.cash
