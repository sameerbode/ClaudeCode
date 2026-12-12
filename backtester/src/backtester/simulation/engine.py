from datetime import datetime
import pandas as pd
from backtester.core.models import (
    BacktestConfig, BacktestResult, Bar, Signal, SignalType, StrategyDefinition
)
from backtester.strategies.base import Strategy
from backtester.simulation.portfolio import Portfolio


class SimulationEngine:
    """Converts signals into trades by walking through bars."""

    def __init__(self, config: BacktestConfig):
        self.config = config
        self.portfolio = Portfolio(
            initial_capital=config.initial_capital,
            commission_pct=config.commission_pct,
        )

    def run(self, strategy: Strategy, data: dict[str, pd.DataFrame]) -> BacktestResult:
        """Run simulation across all symbols."""
        all_signals: list[Signal] = []

        for symbol in self.config.symbols:
            if symbol not in data:
                continue

            df = data[symbol]
            bars = self._df_to_bars(df)

            if not bars:
                continue

            # Reset strategy position tracking for each symbol
            if hasattr(strategy, '_in_position'):
                strategy._in_position = False

            # Walk through bars
            history: list[Bar] = []
            for bar in bars:
                history.append(bar)

                # Check stop loss / take profit first
                pos = self.portfolio.get_position(symbol)
                if pos:
                    if pos.should_stop_loss(bar.low if pos.is_long else bar.high):
                        sl_price = pos.stop_loss if pos.stop_loss else bar.close
                        self.portfolio.close_position(symbol, sl_price, bar.timestamp)
                        # Sync strategy position state after SL/TP close
                        if hasattr(strategy, '_in_position'):
                            strategy._in_position = False
                    elif pos.should_take_profit(bar.high if pos.is_long else bar.low):
                        tp_price = pos.take_profit if pos.take_profit else bar.close
                        self.portfolio.close_position(symbol, tp_price, bar.timestamp)
                        if hasattr(strategy, '_in_position'):
                            strategy._in_position = False

                # Get strategy signal
                signal = strategy.next(bar, history)
                all_signals.append(signal)

                # Execute signal
                self._execute_signal(signal, symbol, bar)

                # Update equity
                self.portfolio.update_equity(bar.timestamp, {symbol: bar.close})

            # Close any open position at end of data
            last_bar = bars[-1] if bars else None
            if last_bar and self.portfolio.get_position(symbol):
                self.portfolio.close_position(symbol, last_bar.close, last_bar.timestamp)

        return BacktestResult(
            config=self.config,
            strategy_name=strategy.name,
            trades=self.portfolio.trades,
            signals=all_signals,
            equity_curve=self.portfolio.equity_curve,
            equity_dates=self.portfolio.equity_dates,
        )

    def _execute_signal(self, signal: Signal, symbol: str, bar: Bar):
        """Execute a trading signal."""
        pos = self.portfolio.get_position(symbol)

        if signal.signal_type == SignalType.BUY and pos is None:
            # Calculate position size
            size_pct = self.config.position_size_pct / 100
            capital_to_use = self.portfolio.cash * size_pct
            quantity = capital_to_use / bar.close

            if quantity > 0:
                # Calculate stop loss / take profit prices
                sl = None
                tp = None
                if self.config.stop_loss_pct:
                    sl = bar.close * (1 - self.config.stop_loss_pct / 100)
                if self.config.take_profit_pct:
                    tp = bar.close * (1 + self.config.take_profit_pct / 100)

                self.portfolio.open_position(
                    symbol=symbol, side="long", price=bar.close,
                    time=bar.timestamp, quantity=quantity,
                    stop_loss=sl, take_profit=tp,
                )

        elif signal.signal_type == SignalType.SELL and pos is not None:
            self.portfolio.close_position(symbol, bar.close, bar.timestamp)

    def _df_to_bars(self, df: pd.DataFrame) -> list[Bar]:
        """Convert DataFrame to list of Bar objects."""
        bars = []
        for timestamp, row in df.iterrows():
            indicators = {}
            # Collect indicator columns (anything that's not OHLCV)
            for col in df.columns:
                if col not in ("open", "high", "low", "close", "volume"):
                    val = row[col]
                    if pd.notna(val):
                        indicators[col] = float(val)

            bars.append(Bar(
                timestamp=timestamp,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume", 0)),
                indicators=indicators,
            ))
        return bars
