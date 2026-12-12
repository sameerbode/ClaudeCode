"""
Tr3ndy Edges - Daily Edge Touch Backtest (Alpaca data)
======================================================

For each trading day:
  prior_H, prior_L = yesterday's RTH daily H/L
  LE  = prior_H - (prior_H - prior_L) * 0.887   (near prior_L)
  UE  = prior_L + (prior_H - prior_L) * 0.887   (near prior_H)
  MID = prior_L + (prior_H - prior_L) * 0.5

Walk intraday 5-min bars chronologically. The FIRST time price touches
LE (low <= LE), check whether MID and UE are reached later same session.
Symmetric for UE touches.

Uses Alpaca free IEX feed. ~6 years history available.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.data.enums import DataFeed

# ---- env ----
ENV_PATH = Path(__file__).parent / ".env"
if ENV_PATH.exists():
    for line in ENV_PATH.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

KEY = os.environ["APCA_API_KEY_ID"]
SEC = os.environ["APCA_API_SECRET_KEY"]

# ---- config ----
TICKERS = ["SPY", "QQQ", "AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "META", "AMD", "GOOGL"]
YEARS_BACK = 5
BAR_MINUTES = 5

client = StockHistoricalDataClient(KEY, SEC)


def fetch_5m(symbol):
    end = datetime.utcnow() - timedelta(minutes=20)  # free feed: 15-min delayed
    start = end - timedelta(days=365 * YEARS_BACK)
    req = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame(BAR_MINUTES, TimeFrameUnit.Minute),
        start=start,
        end=end,
        feed=DataFeed.IEX,
        adjustment="all",
    )
    bars = client.get_stock_bars(req).df
    if bars.empty:
        return None
    bars = bars.reset_index()
    bars = bars[bars["symbol"] == symbol].copy()
    bars["timestamp"] = pd.to_datetime(bars["timestamp"], utc=True).dt.tz_convert("US/Eastern")
    # RTH only: 09:30 - 16:00 ET
    bars["t"] = bars["timestamp"].dt.time
    bars = bars[(bars["t"] >= pd.Timestamp("09:30").time()) &
                (bars["t"] <  pd.Timestamp("16:00").time())]
    bars["date"] = bars["timestamp"].dt.date
    bars = bars.set_index("timestamp").sort_index()
    return bars[["open", "high", "low", "close", "date"]]


def backtest_ticker(symbol):
    df = fetch_5m(symbol)
    if df is None or df.empty:
        return None

    daily = df.groupby("date").agg(H=("high", "max"), L=("low", "min"))
    daily["prevH"] = daily["H"].shift(1)
    daily["prevL"] = daily["L"].shift(1)
    daily = daily.dropna()
    rng = daily["prevH"] - daily["prevL"]
    daily["LE"]  = daily["prevH"] - rng * 0.887
    daily["UE"]  = daily["prevL"] + rng * 0.887
    daily["MID"] = daily["prevL"] + rng * 0.5

    rows = []
    for sess_date, lvls in daily.iterrows():
        bars = df[df["date"] == sess_date]
        if bars.empty:
            continue
        LE, MID, UE = lvls["LE"], lvls["MID"], lvls["UE"]

        le_idx = bars.index[bars["low"] <= LE]
        if len(le_idx) > 0:
            after = bars.loc[le_idx[0]:]
            rows.append({"side": "LE",
                         "mid_hit": bool((after["high"] >= MID).any()),
                         "far_hit": bool((after["high"] >= UE).any())})

        ue_idx = bars.index[bars["high"] >= UE]
        if len(ue_idx) > 0:
            after = bars.loc[ue_idx[0]:]
            rows.append({"side": "UE",
                         "mid_hit": bool((after["low"] <= MID).any()),
                         "far_hit": bool((after["low"] <= LE).any())})

    return pd.DataFrame(rows)


def summarize(df):
    out = {}
    for side in ["LE", "UE"]:
        sub = df[df["side"] == side]
        n = len(sub)
        out[side] = (n,
                     sub["mid_hit"].mean() * 100 if n else 0.0,
                     sub["far_hit"].mean() * 100 if n else 0.0)
    return out


def main():
    print(f"Tr3ndy Edges Daily Backtest - 5m Alpaca IEX, {YEARS_BACK}y")
    print(f"{'ticker':<8}{'LE n':>6}{'->MID%':>9}{'->UE%':>9}   "
          f"{'UE n':>6}{'->MID%':>9}{'->LE%':>9}")
    print("-" * 64)
    all_rows = []
    for tkr in TICKERS:
        try:
            res = backtest_ticker(tkr)
        except Exception as e:
            print(f"{tkr:<8} ERROR {e}")
            continue
        if res is None or res.empty:
            print(f"{tkr:<8} no data")
            continue
        all_rows.append(res.assign(ticker=tkr))
        s = summarize(res)
        ln, lm, lf = s["LE"]
        un, um, uf = s["UE"]
        print(f"{tkr:<8}{ln:>6}{lm:>9.1f}{lf:>9.1f}   "
              f"{un:>6}{um:>9.1f}{uf:>9.1f}")

    if all_rows:
        combo = pd.concat(all_rows)
        s = summarize(combo)
        ln, lm, lf = s["LE"]
        un, um, uf = s["UE"]
        print("-" * 64)
        print(f"{'ALL':<8}{ln:>6}{lm:>9.1f}{lf:>9.1f}   "
              f"{un:>6}{um:>9.1f}{uf:>9.1f}")


if __name__ == "__main__":
    main()
