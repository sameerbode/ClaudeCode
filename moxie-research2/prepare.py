"""
prepare.py — Fixed infrastructure for MOXIE research (DO NOT EDIT during autoresearch)

Contains:
  1. Data fetching (Alpaca + Yahoo Finance)
  2. Repainting-safe MOXIE indicator calculation
  3. Backtest engine
  4. Evaluation metrics & reporting
"""

import os
import json
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv

# ─── Config ─────────────────────────────────────────────────────────────────

load_dotenv()

ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL = "https://paper-api.alpaca.markets"  # paper trading

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

# Asset universe
ASSETS = {
    "generational": ["AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META"],
    "common": ["JPM", "XOM", "JNJ", "KO", "AMD", "BA"],
    "speculative": ["RKLB", "RCAT", "ASTS", "PLTR", "SMCI", "MSTR"],
    "diverse": ["MRNA", "CAT", "WMT", "GS"],
    "commodities": ["GLD", "USO"],
}
ALL_TICKERS = [t for group in ASSETS.values() for t in group]

# HTF mapping per MOXIE rules (chart_tf -> moxie_htf)
# For backtesting: we compute moxie on the HTF natively
HTF_MAP = {
    "1min": "5min",
    "5min": "15min",
    "15min_high": "2h",  # 15m High mode -> main=2H, alt=1H
    "15min_low": "1h",   # 15m Low mode  -> main=1H, alt=30m
    "1h": "1d",
    "1d": "1wk",
    "1wk": "1mo",
}

# Secondary TF for 15m dual-line
STF_MAP = {
    "15min_high": "1h",
    "15min_low": "30min",
}

# Exit TF mapping: 1 step below the entry HTF
# Entry HTF -> Exit LTF (faster MOXIE for earlier exits)
EXIT_TF_MAP = {
    "1wk": "1d",     # Weekly entry -> Daily exit
    "1d": "1h",      # Daily entry -> 1H exit
    "1h": "15min",   # 1H entry -> 15min exit
    "15min": "5min",  # 15min entry -> 5min exit
    "2h": "1h",      # 2H entry -> 1H exit (for 15m High mode)
    "30min": "15min", # 30min entry -> 15min exit
    "5min": "1min",   # 5min entry -> 1min exit
}

# Transaction costs
COMMISSION_PER_TRADE = 0.001  # 0.1% per side (commission + slippage)


# ─── Data Fetching ──────────────────────────────────────────────────────────

def fetch_yahoo(ticker: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
    """Fetch OHLCV data from Yahoo Finance."""
    cache_file = DATA_DIR / f"{ticker}_{interval}_{period}.parquet"
    if cache_file.exists():
        df = pd.read_parquet(cache_file)
        # Check if cache is fresh (less than 1 day old for daily, 1 hour for intraday)
        cache_age = dt.datetime.now() - dt.datetime.fromtimestamp(cache_file.stat().st_mtime)
        max_age = dt.timedelta(hours=1) if "m" in interval or "h" in interval else dt.timedelta(days=1)
        if cache_age < max_age:
            return df

    print(f"  Fetching {ticker} ({interval}, {period}) from Yahoo Finance...")
    data = yf.download(ticker, period=period, interval=interval, progress=False)
    if data.empty:
        raise ValueError(f"No data returned for {ticker}")

    # Flatten multi-level columns if present
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    data.index.name = "datetime"
    data.to_parquet(cache_file)
    return data


def fetch_alpaca(ticker: str, start: str, end: str, timeframe: str = "1Min") -> pd.DataFrame:
    """Fetch OHLCV data from Alpaca Markets API."""
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    cache_file = DATA_DIR / f"{ticker}_{timeframe}_{start}_{end}_alpaca.parquet"
    if cache_file.exists():
        cache_age = dt.datetime.now() - dt.datetime.fromtimestamp(cache_file.stat().st_mtime)
        if cache_age < dt.timedelta(hours=1):
            return pd.read_parquet(cache_file)

    tf_map = {
        "1Min": TimeFrame(1, TimeFrameUnit.Minute),
        "5Min": TimeFrame(5, TimeFrameUnit.Minute),
        "15Min": TimeFrame(15, TimeFrameUnit.Minute),
        "30Min": TimeFrame(30, TimeFrameUnit.Minute),
        "1Hour": TimeFrame(1, TimeFrameUnit.Hour),
        "2Hour": TimeFrame(2, TimeFrameUnit.Hour),
        "4Hour": TimeFrame(4, TimeFrameUnit.Hour),
        "1Day": TimeFrame(1, TimeFrameUnit.Day),
    }

    client = StockHistoricalDataClient(ALPACA_API_KEY, ALPACA_SECRET_KEY)
    request = StockBarsRequest(
        symbol_or_symbols=ticker,
        timeframe=tf_map[timeframe],
        start=dt.datetime.fromisoformat(start),
        end=dt.datetime.fromisoformat(end),
    )

    print(f"  Fetching {ticker} ({timeframe}, {start} to {end}) from Alpaca...")
    bars = client.get_stock_bars(request)
    df = bars.df

    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel("symbol")

    df.index.name = "datetime"
    df.to_parquet(cache_file)
    return df


def fetch_data(ticker: str, interval: str = "1d", period: str = "2y",
               source: str = "yahoo", start: str = None, end: str = None) -> pd.DataFrame:
    """Unified data fetcher — routes to Yahoo or Alpaca."""
    if source == "alpaca":
        tf_alpaca_map = {
            "1min": "1Min", "5min": "5Min", "15min": "15Min",
            "30min": "30Min", "1h": "1Hour", "2h": "2Hour",
            "4h": "4Hour", "1d": "1Day",
        }
        alpaca_tf = tf_alpaca_map.get(interval, "1Day")
        if not start:
            start = (dt.datetime.now() - dt.timedelta(days=30)).strftime("%Y-%m-%d")
        if not end:
            end = dt.datetime.now().strftime("%Y-%m-%d")
        return fetch_alpaca(ticker, start, end, alpaca_tf)
    else:
        yf_interval_map = {
            "1min": "1m", "5min": "5m", "15min": "15m",
            "30min": "30m", "1h": "1h", "2h": "2h",
            "4h": "4h", "1d": "1d", "1wk": "1wk", "1mo": "1mo",
        }
        yf_interval = yf_interval_map.get(interval, interval)
        # Yahoo limits: intraday max 60d for 1m, 730d for daily
        if interval in ("1min",):
            period = "7d"
        elif interval in ("5min", "15min", "30min"):
            period = "60d"
        elif interval in ("1h", "2h", "4h"):
            period = "730d"
        return fetch_yahoo(ticker, period=period, interval=yf_interval)


# ─── MOXIE Indicator (Repainting-Safe) ──────────────────────────────────────

def ema(series: pd.Series, span: int) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=span, adjust=False).mean()


def calc_moxie(df: pd.DataFrame, fast: int = 12, slow: int = 26, sig: int = 9,
               multiplier: float = 3.0) -> pd.Series:
    """
    Calculate MOXIE on the given dataframe's close prices.
    MOXIE = (MACD_line - Signal_line) * multiplier

    This must be called on HTF data directly (not projected to lower TF).
    """
    close = df["Close"] if "Close" in df.columns else df["close"]
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line, sig)
    moxie = (macd_line - signal_line) * multiplier
    return moxie


def calc_sma(df: pd.DataFrame, period: int = 50) -> pd.Series:
    """Simple Moving Average on close price."""
    close = df["Close"] if "Close" in df.columns else df["close"]
    return close.rolling(window=period).mean()


def build_moxie_signals(chart_df: pd.DataFrame, htf_df: pd.DataFrame,
                        stf_df: pd.DataFrame = None,
                        exit_tf_df: pd.DataFrame = None,
                        fast: int = 12, slow: int = 26, sig: int = 9,
                        multiplier: float = 3.0,
                        proximity_pct: float = 10.0) -> pd.DataFrame:
    """
    Build repainting-safe MOXIE signals mapped from HTF to chart timeframe.

    CRITICAL: Follows RULES.md backtest rules:
    1. MOXIE computed natively on HTF bars
    2. Signals generated only at HTF bar close
    3. Values mapped to chart TF using last COMPLETED HTF bar only
    4. No future data leakage

    Args:
        chart_df: OHLCV on the chart timeframe (what we trade on)
        htf_df: OHLCV on the main higher timeframe
        stf_df: OHLCV on the secondary higher timeframe (15m only, else None)
        exit_tf_df: OHLCV on the exit timeframe (1 step below HTF, for dual-TF exit)
        fast, slow, sig: MOXIE EMA parameters
        multiplier: MOXIE scaling factor
        proximity_pct: PowerDot proximity threshold

    Returns:
        chart_df with added columns: moxie, moxie_prev, moxie_rising,
        moxie_above_zero, zero_cross_up, zero_cross_down,
        sma50, price_above_sma50,
        and optionally: moxie_alt, power_dots
    """
    # Step 0: Normalize timezones — HTF data (daily/weekly) from Yahoo is tz-naive,
    # but intraday data is tz-aware (UTC). Must align before reindex/union.
    def _tz_align(htf_index, chart_index):
        """Make HTF index tz-compatible with chart index."""
        htf_has_tz = htf_index.tz is not None
        chart_has_tz = chart_index.tz is not None
        if chart_has_tz and not htf_has_tz:
            return htf_index.tz_localize("UTC")
        elif not chart_has_tz and htf_has_tz:
            return htf_index.tz_localize(None)
        return htf_index

    htf_df = htf_df.copy()
    htf_df.index = _tz_align(htf_df.index, chart_df.index)
    if stf_df is not None:
        stf_df = stf_df.copy()
        stf_df.index = _tz_align(stf_df.index, chart_df.index)
    if exit_tf_df is not None:
        exit_tf_df = exit_tf_df.copy()
        exit_tf_df.index = _tz_align(exit_tf_df.index, chart_df.index)

    # Step 1: Calculate MOXIE on HTF natively
    htf_moxie = calc_moxie(htf_df, fast, slow, sig, multiplier)
    htf_moxie.name = "moxie_htf"

    # Step 2: Map HTF MOXIE to chart timeframe using LAST COMPLETED HTF bar
    # reindex to chart_df's index using forward-fill (last known value)
    # shift(1) ensures we only use the PREVIOUS completed HTF bar's value
    htf_moxie_shifted = htf_moxie.shift(1)  # Only use completed bars

    # Create a combined index, reindex, forward fill, then select chart times
    combined = htf_moxie_shifted.reindex(
        htf_moxie_shifted.index.union(chart_df.index)
    ).ffill()
    chart_moxie = combined.reindex(chart_df.index)

    # Also get the previous moxie value for direction detection
    htf_moxie_prev = htf_moxie.shift(2)
    combined_prev = htf_moxie_prev.reindex(
        htf_moxie_prev.index.union(chart_df.index)
    ).ffill()
    chart_moxie_prev = combined_prev.reindex(chart_df.index)

    # Step 3: Build signals
    result = chart_df.copy()
    result["moxie"] = chart_moxie
    result["moxie_prev"] = chart_moxie_prev
    result["moxie_rising"] = result["moxie"] > result["moxie_prev"]
    result["moxie_above_zero"] = result["moxie"] > 0
    result["moxie_below_zero"] = result["moxie"] < 0

    # Zero-cross detection (using HTF bar closes only)
    result["zero_cross_up"] = (result["moxie"] > 0) & (result["moxie_prev"] <= 0)
    result["zero_cross_down"] = (result["moxie"] < 0) & (result["moxie_prev"] >= 0)

    # Bars since trigger (for 2D/5D signals)
    result["bars_since_cross_up"] = _bars_since(result["zero_cross_up"])
    result["bars_since_cross_down"] = _bars_since(result["zero_cross_down"])
    result["trigger_2d_up"] = (result["bars_since_cross_up"] <= 2) & result["moxie_above_zero"]
    result["trigger_5d_up"] = (result["bars_since_cross_up"] <= 5) & result["moxie_above_zero"]
    result["trigger_2d_down"] = (result["bars_since_cross_down"] <= 2) & result["moxie_below_zero"]
    result["trigger_5d_down"] = (result["bars_since_cross_down"] <= 5) & result["moxie_below_zero"]

    # Moxie slope (rate of change) — for S8 slope strategy
    result["moxie_slope"] = result["moxie"] - result["moxie_prev"]

    # Color change detection — for S3 color change strategy
    # "was_rising" = the bar before current was rising (need moxie 3 bars back)
    htf_moxie_prev2 = htf_moxie.shift(3)
    combined_prev2 = htf_moxie_prev2.reindex(
        htf_moxie_prev2.index.union(chart_df.index)
    ).ffill()
    result["moxie_prev2"] = combined_prev2.reindex(chart_df.index)
    result["moxie_was_rising"] = result["moxie_prev"] > result["moxie_prev2"]
    # Color flips
    result["color_flip_to_green"] = result["moxie_rising"] & ~result["moxie_was_rising"]
    result["color_flip_to_red"] = ~result["moxie_rising"] & result["moxie_was_rising"]

    # Moxie percentile (rolling 100-bar) — for S9 extreme reversion
    result["moxie_pct_rank"] = result["moxie"].rolling(100, min_periods=20).apply(
        lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False
    )

    # SMA 50 on chart timeframe
    close_col = "Close" if "Close" in result.columns else "close"
    result["sma50"] = result[close_col].rolling(50).mean()
    result["price_above_sma50"] = result[close_col] > result["sma50"]
    # Price proximity to SMA50 (% distance) — for S5 golden setup
    result["price_sma50_dist_pct"] = ((result[close_col] - result["sma50"]) / result["sma50"]) * 100

    # Swing high/low detection + divergence — for S4
    swing_lookback = 20
    close_series = result[close_col]
    # Rolling min/max of price
    result["price_rolling_low"] = close_series.rolling(swing_lookback, min_periods=5).min()
    result["price_rolling_high"] = close_series.rolling(swing_lookback, min_periods=5).max()
    # Rolling min/max of moxie
    result["moxie_rolling_low"] = result["moxie"].rolling(swing_lookback, min_periods=5).min()
    result["moxie_rolling_high"] = result["moxie"].rolling(swing_lookback, min_periods=5).max()
    # Previous rolling lows/highs (shifted by lookback to compare swing points)
    result["price_prev_low"] = close_series.rolling(swing_lookback, min_periods=5).min().shift(swing_lookback)
    result["price_prev_high"] = close_series.rolling(swing_lookback, min_periods=5).max().shift(swing_lookback)
    result["moxie_prev_low"] = result["moxie"].rolling(swing_lookback, min_periods=5).min().shift(swing_lookback)
    result["moxie_prev_high"] = result["moxie"].rolling(swing_lookback, min_periods=5).max().shift(swing_lookback)
    # Bullish divergence: price makes lower low, moxie makes higher low
    result["bullish_div"] = (
        (result["price_rolling_low"] < result["price_prev_low"]) &
        (result["moxie_rolling_low"] > result["moxie_prev_low"]) &
        (result["moxie"] < 0)  # divergence is meaningful when moxie is negative
    )
    # Bearish divergence: price makes higher high, moxie makes lower high
    result["bearish_div"] = (
        (result["price_rolling_high"] > result["price_prev_high"]) &
        (result["moxie_rolling_high"] < result["moxie_prev_high"]) &
        (result["moxie"] > 0)  # divergence is meaningful when moxie is positive
    )

    # Step 4: 15m-only features (dual line + PowerDots)
    if stf_df is not None:
        stf_moxie = calc_moxie(stf_df, fast, slow, sig, multiplier)
        stf_moxie_shifted = stf_moxie.shift(1)
        combined_stf = stf_moxie_shifted.reindex(
            stf_moxie_shifted.index.union(chart_df.index)
        ).ffill()
        result["moxie_alt"] = combined_stf.reindex(chart_df.index)

        stf_moxie_prev = stf_moxie.shift(2)
        combined_stf_prev = stf_moxie_prev.reindex(
            stf_moxie_prev.index.union(chart_df.index)
        ).ffill()
        result["moxie_alt_prev"] = combined_stf_prev.reindex(chart_df.index)
        result["moxie_alt_rising"] = result["moxie_alt"] > result["moxie_alt_prev"]

        # PowerDots: both moxie lines converging
        moxie_highest = result["moxie"].rolling(100, min_periods=1).max()
        proximity = np.where(
            moxie_highest != 0,
            100 * (result["moxie"] - result["moxie_alt"]).abs() / moxie_highest.abs(),
            100
        )
        result["power_dots"] = proximity < proximity_pct
    else:
        result["moxie_alt"] = np.nan
        result["moxie_alt_prev"] = np.nan
        result["moxie_alt_rising"] = False
        result["power_dots"] = False

    # Step 5: Exit TF MOXIE (1 step below HTF — for dual-TF exit strategy)
    if exit_tf_df is not None:
        exit_moxie = calc_moxie(exit_tf_df, fast, slow, sig, multiplier)
        exit_moxie_shifted = exit_moxie.shift(1)  # Last completed bar only
        combined_exit = exit_moxie_shifted.reindex(
            exit_moxie_shifted.index.union(chart_df.index)
        ).ffill()
        result["moxie_exit"] = combined_exit.reindex(chart_df.index)

        exit_moxie_prev = exit_moxie.shift(2)
        combined_exit_prev = exit_moxie_prev.reindex(
            exit_moxie_prev.index.union(chart_df.index)
        ).ffill()
        result["moxie_exit_prev"] = combined_exit_prev.reindex(chart_df.index)
        result["moxie_exit_above_zero"] = result["moxie_exit"] > 0
        result["moxie_exit_rising"] = result["moxie_exit"] > result["moxie_exit_prev"]
        result["moxie_exit_cross_down"] = (result["moxie_exit"] < 0) & (result["moxie_exit_prev"] >= 0)
    else:
        result["moxie_exit"] = np.nan
        result["moxie_exit_prev"] = np.nan
        result["moxie_exit_above_zero"] = True  # Default: no exit signal
        result["moxie_exit_rising"] = True
        result["moxie_exit_cross_down"] = False

    return result


def _bars_since(condition: pd.Series) -> pd.Series:
    """Count bars since condition was last True. Returns large number if never True."""
    groups = condition.cumsum()
    result = condition.groupby(groups).cumcount()
    # Where condition has never been True, set to a large number
    result[groups == 0] = 9999
    return result


# ─── Backtest Engine ────────────────────────────────────────────────────────

class BacktestEngine:
    """
    Event-driven backtest engine.

    The strategy provides generate_signals() which returns a DataFrame with
    'signal' column: 1=long, -1=short, 0=flat.
    """

    def __init__(self, initial_capital: float = 100_000, commission: float = COMMISSION_PER_TRADE):
        self.initial_capital = initial_capital
        self.commission = commission

    def run(self, signals_df: pd.DataFrame, price_col: str = None) -> dict:
        """
        Run backtest on a signals DataFrame.

        Expects columns: price data + 'signal' (1=long, -1=short, 0=flat)
        Returns dict with equity curve, trades, and metrics.
        """
        df = signals_df.copy()

        # Determine price column
        if price_col is None:
            price_col = "Close" if "Close" in df.columns else "close"

        price = df[price_col].values
        signal = df["signal"].values.astype(float)

        # Track positions and equity
        n = len(df)
        position = np.zeros(n)
        equity = np.zeros(n)
        cash = self.initial_capital
        shares = 0.0
        trades = []
        entry_price = 0.0
        entry_idx = 0

        for i in range(n):
            current_price = price[i]
            desired_pos = signal[i]

            # Position change
            if desired_pos != position[max(0, i - 1)] if i > 0 else desired_pos != 0:
                prev_pos = position[i - 1] if i > 0 else 0

                # Close existing position
                if prev_pos != 0 and shares != 0:
                    exit_value = abs(shares) * current_price
                    commission_cost = exit_value * self.commission
                    if prev_pos > 0:  # was long
                        cash += exit_value - commission_cost
                    else:  # was short
                        cash += (2 * abs(shares) * entry_price - exit_value) - commission_cost

                    pnl = (current_price - entry_price) * shares
                    trades.append({
                        "entry_idx": entry_idx,
                        "exit_idx": i,
                        "entry_time": df.index[entry_idx],
                        "exit_time": df.index[i],
                        "entry_price": entry_price,
                        "exit_price": current_price,
                        "direction": "long" if prev_pos > 0 else "short",
                        "pnl": pnl,
                        "pnl_pct": (current_price / entry_price - 1) * (1 if prev_pos > 0 else -1),
                        "commission": commission_cost * 2,  # entry + exit
                    })
                    shares = 0.0

                # Open new position
                if desired_pos != 0:
                    position_size = cash * 0.95  # Use 95% of capital
                    shares_to_buy = position_size / current_price
                    commission_cost = position_size * self.commission
                    cash -= (position_size + commission_cost)

                    if desired_pos > 0:
                        shares = shares_to_buy
                    else:
                        shares = -shares_to_buy

                    entry_price = current_price
                    entry_idx = i

            position[i] = desired_pos

            # Mark to market
            if shares > 0:
                equity[i] = cash + shares * current_price
            elif shares < 0:
                equity[i] = cash + (2 * abs(shares) * entry_price - abs(shares) * current_price)
            else:
                equity[i] = cash

        df["position"] = position
        df["equity"] = equity

        # Calculate metrics
        metrics = self._calc_metrics(df, trades)

        return {
            "df": df,
            "trades": pd.DataFrame(trades) if trades else pd.DataFrame(),
            "metrics": metrics,
        }

    def _calc_metrics(self, df: pd.DataFrame, trades: list) -> dict:
        """Calculate performance metrics."""
        equity = df["equity"]

        if len(trades) == 0:
            return {
                "total_return_pct": 0.0,
                "total_trades": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "sharpe_ratio": 0.0,
                "max_drawdown_pct": 0.0,
                "avg_trade_pnl_pct": 0.0,
                "avg_win_pct": 0.0,
                "avg_loss_pct": 0.0,
                "max_consecutive_losses": 0,
                "exposure_pct": 0.0,
            }

        # Returns
        total_return = (equity.iloc[-1] / self.initial_capital - 1) * 100

        # Win rate
        pnls = [t["pnl"] for t in trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p <= 0]
        win_rate = len(wins) / len(trades) * 100 if trades else 0

        # Profit factor
        gross_profit = sum(wins) if wins else 0
        gross_loss = abs(sum(losses)) if losses else 0.0001
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

        # Sharpe ratio (annualized)
        daily_returns = equity.pct_change().dropna()
        if len(daily_returns) > 1 and daily_returns.std() > 0:
            sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)
        else:
            sharpe = 0.0

        # Max drawdown
        cummax = equity.cummax()
        drawdown = (equity - cummax) / cummax
        max_dd = drawdown.min() * 100

        # Average trade
        pnl_pcts = [t["pnl_pct"] for t in trades]
        avg_trade = np.mean(pnl_pcts) * 100 if pnl_pcts else 0
        avg_win = np.mean([t["pnl_pct"] for t in trades if t["pnl"] > 0]) * 100 if wins else 0
        avg_loss = np.mean([t["pnl_pct"] for t in trades if t["pnl"] <= 0]) * 100 if losses else 0

        # Max consecutive losses
        max_consec = 0
        consec = 0
        for p in pnls:
            if p <= 0:
                consec += 1
                max_consec = max(max_consec, consec)
            else:
                consec = 0

        # Exposure (% of time in market)
        exposure = (df["position"] != 0).sum() / len(df) * 100

        return {
            "total_return_pct": round(total_return, 2),
            "total_trades": len(trades),
            "win_rate": round(win_rate, 2),
            "profit_factor": round(profit_factor, 2),
            "sharpe_ratio": round(sharpe, 2),
            "max_drawdown_pct": round(max_dd, 2),
            "avg_trade_pnl_pct": round(avg_trade, 2),
            "avg_win_pct": round(avg_win, 2),
            "avg_loss_pct": round(avg_loss, 2),
            "max_consecutive_losses": max_consec,
            "exposure_pct": round(exposure, 2),
        }


# ─── Reporting ──────────────────────────────────────────────────────────────

def print_metrics(metrics: dict, label: str = ""):
    """Pretty print backtest metrics."""
    if label:
        print(f"\n{'='*60}")
        print(f"  {label}")
        print(f"{'='*60}")
    print(f"  Total Return:       {metrics['total_return_pct']:>8.2f}%")
    print(f"  Total Trades:       {metrics['total_trades']:>8d}")
    print(f"  Win Rate:           {metrics['win_rate']:>8.2f}%")
    print(f"  Profit Factor:      {metrics['profit_factor']:>8.2f}")
    print(f"  Sharpe Ratio:       {metrics['sharpe_ratio']:>8.2f}")
    print(f"  Max Drawdown:       {metrics['max_drawdown_pct']:>8.2f}%")
    print(f"  Avg Trade:          {metrics['avg_trade_pnl_pct']:>8.2f}%")
    print(f"  Avg Win:            {metrics['avg_win_pct']:>8.2f}%")
    print(f"  Avg Loss:           {metrics['avg_loss_pct']:>8.2f}%")
    print(f"  Max Consec Losses:  {metrics['max_consecutive_losses']:>8d}")
    print(f"  Exposure:           {metrics['exposure_pct']:>8.2f}%")
    print()


def save_results(result: dict, ticker: str, strategy_name: str, timeframe: str):
    """Save backtest results to JSON."""
    output = {
        "ticker": ticker,
        "strategy": strategy_name,
        "timeframe": timeframe,
        "timestamp": dt.datetime.now().isoformat(),
        "metrics": result["metrics"],
        "num_trades": len(result["trades"]) if not result["trades"].empty else 0,
    }
    fname = RESULTS_DIR / f"{strategy_name}_{ticker}_{timeframe}.json"
    with open(fname, "w") as f:
        json.dump(output, f, indent=2)
    print(f"  Results saved to {fname}")


def load_all_results() -> pd.DataFrame:
    """Load all saved results into a comparison DataFrame."""
    results = []
    for f in RESULTS_DIR.glob("*.json"):
        with open(f) as fh:
            data = json.load(fh)
            row = {"ticker": data["ticker"], "strategy": data["strategy"],
                   "timeframe": data["timeframe"], **data["metrics"]}
            results.append(row)
    return pd.DataFrame(results) if results else pd.DataFrame()


# ─── Convenience: Full Pipeline for One Ticker ──────────────────────────────

def _filter_cash_session(df: pd.DataFrame) -> pd.DataFrame:
    """Filter intraday DataFrame to cash session only (9:30-16:00 ET)."""
    if df.index.tz is None:
        idx_et = df.index.tz_localize("UTC").tz_convert("US/Eastern")
    else:
        idx_et = df.index.tz_convert("US/Eastern")
    mask = (idx_et.hour * 60 + idx_et.minute >= 9 * 60 + 30) & \
           (idx_et.hour * 60 + idx_et.minute < 16 * 60)
    return df[mask]


def prepare_moxie_data(ticker: str, chart_tf: str = "15min",
                       moxie_mode: str = "high",
                       source: str = "yahoo",
                       fast: int = 12, slow: int = 26, sig: int = 9,
                       multiplier: float = 3.0,
                       proximity_pct: float = 10.0,
                       use_exit_tf: bool = False,
                       cash_only: bool = False,
                       start: str = None, end: str = None) -> pd.DataFrame:
    """
    Full pipeline: fetch data at chart TF + HTF, compute MOXIE, return signals DataFrame.

    Args:
        ticker: Stock/ETF ticker symbol
        chart_tf: Chart timeframe ('1min','5min','15min','1h','1d','1wk')
        moxie_mode: For 15min only - 'high' or 'low'
        source: 'yahoo' or 'alpaca'
        fast, slow, sig: MOXIE EMA parameters
        multiplier: MOXIE scaling factor
        proximity_pct: PowerDot threshold
        use_exit_tf: If True, also compute exit MOXIE on 1-step-lower TF
        cash_only: If True, filter intraday data to 9:30-16:00 ET only

    Returns:
        DataFrame with OHLCV + all MOXIE signals ready for strategy
    """
    is_intraday = chart_tf in ("1min", "5min", "15min", "30min", "1h")
    session_label = "cash" if (cash_only and is_intraday) else "extended"
    print(f"\n[{ticker}] Preparing MOXIE data - chart={chart_tf}, mode={moxie_mode}, exit_tf={use_exit_tf}, session={session_label}")

    # Determine HTF
    if chart_tf == "15min":
        htf_key = f"15min_{moxie_mode}"
    else:
        htf_key = chart_tf

    main_htf = HTF_MAP.get(htf_key, "1d")
    secondary_htf = STF_MAP.get(htf_key, None)

    # Determine exit TF (1 step below HTF)
    exit_tf = EXIT_TF_MAP.get(main_htf, None) if use_exit_tf else None

    print(f"  Entry HTF: {main_htf}, Exit LTF: {exit_tf or 'N/A'}, Secondary: {secondary_htf or 'N/A'}")

    # Fetch chart data
    chart_df = fetch_data(ticker, interval=chart_tf, source=source, start=start, end=end)

    # Fetch HTF data
    htf_df = fetch_data(ticker, interval=main_htf, source=source, start=start, end=end)

    # Fetch secondary HTF data (15m only)
    stf_df = None
    if secondary_htf:
        stf_df = fetch_data(ticker, interval=secondary_htf, source=source, start=start, end=end)

    # Fetch exit TF data
    exit_tf_df = None
    if exit_tf:
        exit_tf_df = fetch_data(ticker, interval=exit_tf, source=source, start=start, end=end)

    # Filter to cash session if requested (apply to all intraday data)
    if cash_only and is_intraday:
        chart_df = _filter_cash_session(chart_df)
        htf_df = _filter_cash_session(htf_df)
        if stf_df is not None:
            stf_df = _filter_cash_session(stf_df)
        if exit_tf_df is not None:
            exit_tf_df = _filter_cash_session(exit_tf_df)

    # Build signals
    signals_df = build_moxie_signals(
        chart_df, htf_df, stf_df, exit_tf_df,
        fast=fast, slow=slow, sig=sig,
        multiplier=multiplier,
        proximity_pct=proximity_pct,
    )

    print(f"  Data ready: {len(signals_df)} bars, {signals_df['zero_cross_up'].sum()} up-crosses, "
          f"{signals_df['zero_cross_down'].sum()} down-crosses")

    return signals_df


# ─── Main (for testing) ────────────────────────────────────────────────────

if __name__ == "__main__":
    # Quick test: AAPL daily with weekly MOXIE
    df = prepare_moxie_data("AAPL", chart_tf="1d", source="yahoo")
    print(df[["Close", "moxie", "moxie_rising", "moxie_above_zero",
              "zero_cross_up", "zero_cross_down", "sma50"]].tail(20))
