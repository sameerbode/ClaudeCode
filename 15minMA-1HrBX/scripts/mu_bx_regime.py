"""
MU: test whether 15m 8/21 EMA cross trades well
inside the regime: Weekly BX rising AND Daily BX > 35.

- Data: Alpaca IEX, 15m bars, extended hours included
- Indicators (BX) computed on RTH daily & weekly closes
- Entries on 8/21 cross are RTH-only (09:30-16:00 ET)
"""
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

load_dotenv()

SYMBOL = "MU"
START = datetime(2021, 1, 4, tzinfo=timezone.utc)
END = datetime(2026, 4, 14, tzinfo=timezone.utc)
OUT_DIR = Path(__file__).parent.parent / "data" / "mu_bx"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_15m():
    client = StockHistoricalDataClient(os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_API_SECRET"))
    req = StockBarsRequest(
        symbol_or_symbols=SYMBOL,
        timeframe=TimeFrame(15, TimeFrameUnit.Minute),
        start=START,
        end=END,
        feed="iex",
    )
    df = client.get_stock_bars(req).df
    df = df.reset_index()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.set_index("timestamp").sort_index()
    df = df[["open", "high", "low", "close", "volume"]]
    df.index = df.index.tz_convert("America/New_York")
    return df


def rma(series: pd.Series, length: int) -> pd.Series:
    # Wilder-style RMA used by RSI
    alpha = 1.0 / length
    return series.ewm(alpha=alpha, adjust=False).mean()


def rsi(series: pd.Series, length: int) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0.0)
    dn = -delta.clip(upper=0.0)
    avg_up = rma(up, length)
    avg_dn = rma(dn, length)
    rs = avg_up / avg_dn.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def bx(close: pd.Series, l1=5, l2=20, l3=5) -> pd.Series:
    diff = close.ewm(span=l1, adjust=False).mean() - close.ewm(span=l2, adjust=False).mean()
    return rsi(diff, l3) - 50.0


def rth_mask(idx: pd.DatetimeIndex) -> pd.Series:
    t = idx.tz_convert("America/New_York").time
    start = pd.Timestamp("09:30").time()
    end = pd.Timestamp("16:00").time()
    return pd.Series([(x >= start) and (x < end) for x in t], index=idx)


def resample_daily_rth(df15: pd.DataFrame) -> pd.DataFrame:
    rth = df15[rth_mask(df15.index).values].copy()
    daily = rth.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    return daily


def resample_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    # Friday-ending weeks (W-FRI uses label at Friday)
    w = daily.resample("W-FRI").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    return w


def main():
    print(f"Fetching {SYMBOL} 15m IEX {START.date()} -> {END.date()} ...")
    df15 = fetch_15m()
    print(f"  15m bars: {len(df15)}   range: {df15.index[0]} -> {df15.index[-1]}")

    daily = resample_daily_rth(df15)
    weekly = resample_weekly(daily)
    print(f"  daily bars: {len(daily)}   weekly bars: {len(weekly)}")

    # BX on each TF
    daily["bx"] = bx(daily["close"])
    daily["bx_prev"] = daily["bx"].shift(1)
    daily["bx_rising"] = daily["bx"] > daily["bx_prev"]

    weekly["bx"] = bx(weekly["close"])
    weekly["bx_prev"] = weekly["bx"].shift(1)
    weekly["bx_rising"] = weekly["bx"] > weekly["bx_prev"]

    # 15m EMAs on ALL bars (including extended hours) per requirement
    df15 = df15.copy()
    df15["ema8"] = df15["close"].ewm(span=8, adjust=False).mean()
    df15["ema21"] = df15["close"].ewm(span=21, adjust=False).mean()
    df15["cross_up"] = (df15["ema8"] > df15["ema21"]) & (df15["ema8"].shift(1) <= df15["ema21"].shift(1))
    df15["cross_dn"] = (df15["ema8"] < df15["ema21"]) & (df15["ema8"].shift(1) >= df15["ema21"].shift(1))
    df15["rth"] = rth_mask(df15.index).values

    # Map daily/weekly BX (confirmed: use prior closed bar) onto 15m
    # daily bar indexed at date -> valid for 15m bars on NEXT session onward
    # weekly bar indexed at Friday -> valid for 15m bars on MONDAY onward
    daily_map = daily[["bx", "bx_rising"]].rename(columns={"bx": "d_bx", "bx_rising": "d_bx_rising"}).copy()
    daily_map.index = daily_map.index + pd.Timedelta(days=1)  # becomes valid next calendar day

    weekly_map = weekly[["bx", "bx_rising"]].rename(columns={"bx": "w_bx", "bx_rising": "w_bx_rising"}).copy()
    # Friday label valid from following Monday open onward
    weekly_map.index = weekly_map.index + pd.Timedelta(days=3)

    # asof merge on date
    df15["date_et"] = df15.index.tz_convert("America/New_York").normalize()
    daily_map.index = daily_map.index.tz_convert("America/New_York").normalize() if daily_map.index.tz is not None else daily_map.index.tz_localize("America/New_York")
    weekly_map.index = weekly_map.index.tz_convert("America/New_York").normalize() if weekly_map.index.tz is not None else weekly_map.index.tz_localize("America/New_York")

    df15 = df15.merge(
        daily_map, how="left", left_on="date_et", right_index=True
    )
    # weekly: asof merge (last available Monday onward)
    df15 = df15.sort_values("date_et")
    wm = weekly_map.sort_index().reset_index().rename(columns={"index": "wdate"})
    df15 = pd.merge_asof(
        df15.reset_index().rename(columns={"timestamp": "ts"}).sort_values("date_et"),
        wm.rename(columns={wm.columns[0]: "wdate"}),
        left_on="date_et",
        right_on="wdate",
        direction="backward",
    ).set_index("ts").sort_index()

    df15["d_bx_rising"] = df15["d_bx_rising"].fillna(False).astype(bool)
    df15["w_bx_rising"] = df15["w_bx_rising"].fillna(False).astype(bool)

    # Regime
    df15["regime"] = df15["w_bx_rising"] & (df15["d_bx"] > 25)

    # --- Backtest 8/21 cross, LONG-ONLY, next-bar open ---
    # Entries: cross_up during RTH (and regime if filter on)
    # Exits:   cross_dn (any time of day)
    def backtest(df, regime_filter: bool):
        pos = 0  # 1 long, 0 flat
        entry_price = 0.0
        entry_ts = None
        entry_reg_dbx = None
        entry_reg_wbx_rising = None
        trades = []
        opens = df["open"].values
        cross_up = df["cross_up"].values
        cross_dn = df["cross_dn"].values
        rth = df["rth"].values
        reg = df["regime"].values
        d_bx = df["d_bx"].values
        w_rising = df["w_bx_rising"].values
        ts = df.index
        n = len(df)
        for i in range(n - 1):
            exec_price = opens[i + 1]
            if pos == 0:
                # Entry: long-only, RTH-only, regime-gated (if enabled)
                in_reg = reg[i] if regime_filter else True
                if rth[i] and in_reg and cross_up[i]:
                    pos = 1
                    entry_price = exec_price
                    entry_ts = ts[i + 1]
                    entry_reg_dbx = d_bx[i]
                    entry_reg_wbx_rising = w_rising[i]
            else:
                # Exit on cross_dn any time
                if cross_dn[i]:
                    ret = (exec_price - entry_price) / entry_price
                    trades.append({
                        "entry_ts": entry_ts, "entry": entry_price,
                        "exit_ts": ts[i + 1], "exit": exec_price, "ret": ret,
                        "d_bx_at_entry": entry_reg_dbx,
                        "w_bx_rising_at_entry": entry_reg_wbx_rising,
                    })
                    pos = 0
        return pd.DataFrame(trades)

    all_trades = backtest(df15, regime_filter=False)
    reg_trades = backtest(df15, regime_filter=True)

    def summarize(name, trades):
        if trades.empty:
            print(f"{name}: 0 trades")
            return None
        wins = trades[trades["ret"] > 0]
        losses = trades[trades["ret"] <= 0]
        pf = wins["ret"].sum() / -losses["ret"].sum() if not losses.empty and losses["ret"].sum() != 0 else float("inf")
        print(f"{name}:")
        print(f"  trades:   {len(trades)}")
        print(f"  winrate:  {len(wins)/len(trades):.1%}")
        print(f"  avg ret:  {trades['ret'].mean()*100:.2f}%  (median {trades['ret'].median()*100:.2f}%)")
        print(f"  total ret sum: {trades['ret'].sum()*100:.1f}%")
        print(f"  profit factor: {pf:.2f}")
        print(f"  avg win:  {wins['ret'].mean()*100:.2f}%  |  avg loss: {losses['ret'].mean()*100:.2f}%")
        return {"trades": len(trades), "winrate": len(wins)/len(trades), "avg_ret_pct": trades['ret'].mean()*100, "total_ret_pct": trades['ret'].sum()*100, "pf": pf}

    print("\n=== Full sample (all RTH crosses) ===")
    s_all = summarize("ALL", all_trades)
    print("\n=== Regime only: Weekly BX rising AND Daily BX > 35 ===")
    s_reg = summarize("REGIME", reg_trades)

    # Save
    df15_out = df15[["open","high","low","close","volume","ema8","ema21","cross_up","cross_dn","rth","d_bx","w_bx","d_bx_rising","w_bx_rising","regime"]]
    df15_out.to_parquet(OUT_DIR / "mu_15m_with_bx.parquet")
    daily.to_parquet(OUT_DIR / "mu_daily.parquet")
    weekly.to_parquet(OUT_DIR / "mu_weekly.parquet")
    all_trades.to_csv(OUT_DIR / "trades_all.csv", index=False)
    reg_trades.to_csv(OUT_DIR / "trades_regime.csv", index=False)
    print(f"\nSaved to {OUT_DIR}")


if __name__ == "__main__":
    main()
