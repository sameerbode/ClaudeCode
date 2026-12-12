"""
Big3 Score Calculator
Implements ST_Big3_APlus_Signals scoring across 8 SPY timeframes.
Score per timeframe = BullScore - BearScore, range -15 to +15.
"""

from pathlib import Path
import pandas as pd
import numpy as np

DATA_DIR = Path(__file__).parent

CSV_FILES = {
    "Weekly": "AMEX_SPY, 1W_029b3.csv",
    "3D":     "AMEX_SPY, 3D_4712f.csv",
    "2D":     "AMEX_SPY, 2D_f137f.csv",
    "Daily":  "AMEX_SPY, 1D_827fd.csv",
    "4H":     "AMEX_SPY, 240_505a7.csv",
    "2H":     "AMEX_SPY, 120_7d71d.csv",
    "1H":     "AMEX_SPY, 60_1db8c.csv",
    "30m":    "AMEX_SPY, 30_8d011.csv",
}


def ema(series: pd.Series, length: int) -> pd.Series:
    return series.ewm(span=length, adjust=False).mean()


def sma(series: pd.Series, length: int) -> pd.Series:
    return series.rolling(window=length, min_periods=length).mean()


def true_range(df: pd.DataFrame) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)


def atr_trailing_stop(df: pd.DataFrame, period: int = 9, factor: float = 2.4) -> pd.Series:
    # ThinkScript ATRTrailingStop, EXPONENTIAL average type.
    tr = true_range(df)
    atr = ema(tr, period)
    loss = (factor * atr).to_numpy()
    close = df["close"].to_numpy()
    n = len(close)
    stop = np.full(n, np.nan)
    stop[0] = close[0]
    for i in range(1, n):
        prev_stop = stop[i - 1]
        c, c_prev, L = close[i], close[i - 1], loss[i]
        if np.isnan(L):
            stop[i] = prev_stop
            continue
        if c > prev_stop and c_prev > prev_stop:
            stop[i] = max(prev_stop, c - L)
        elif c < prev_stop and c_prev < prev_stop:
            stop[i] = min(prev_stop, c + L)
        elif c > prev_stop:
            stop[i] = c - L
        else:
            stop[i] = c + L
    return pd.Series(stop, index=df.index)


def compute_score(df: pd.DataFrame) -> dict:
    close = df["close"]

    ema5   = ema(close, 5)
    ema8   = ema(close, 8)
    ema21  = ema(close, 21)
    ema34  = ema(close, 34)
    sma50  = sma(close, 50)
    sma200 = sma(close, 200)

    # MACD 24/52/9 EMA
    macd_value = ema(close, 24) - ema(close, 52)
    macd_avg = ema(macd_value, 9)
    diff = macd_value - macd_avg
    diff_prev = diff.shift(1)

    ats = atr_trailing_stop(df, period=9, factor=2.4)

    sma50_up  = sma50  > sma50.shift(1)
    sma50_dn  = sma50  < sma50.shift(1)
    ema21_up  = ema21  > ema21.shift(1)
    ema21_dn  = ema21  < ema21.shift(1)
    sma200_up = sma200 > sma200.shift(1)
    sma200_dn = sma200 < sma200.shift(1)

    SP = (ema5 > ema8) & (ema8 > ema21) & (ema21 > ema34) & (ema21 > sma50)
    SN = (ema5 < ema8) & (ema8 < ema21) & (ema21 < ema34) & (ema21 < sma50)

    bull = {
        1:  (diff > 0) & (diff > diff_prev),
        2:  sma50_up,
        3:  ema21_up,
        4:  sma200_up,
        5:  SP,
        6:  close > ema21,
        7:  close > sma50,
        8:  close > sma200,
        9:  ema8 > ema21,
        10: ema8 > sma50,
        11: ema8 > sma200,
        12: ema21 > sma50,
        13: ema21 > sma200,
        14: sma50 > sma200,
        15: close > ats,
    }
    bear = {
        1:  (diff < 0) & (diff < diff_prev),
        2:  sma50_dn,
        3:  ema21_dn,
        4:  sma200_dn,
        5:  SN,
        6:  close < ema21,
        7:  close < sma50,
        8:  close < sma200,
        9:  ema8 < ema21,
        10: ema8 < sma50,
        11: ema8 < sma200,
        12: ema21 < sma50,
        13: ema21 < sma200,
        14: sma50 < sma200,
        15: close < ats,
    }

    def as_bool(s):
        v = s.iloc[-1]
        return bool(v) if pd.notna(v) else False

    bull_last = {k: as_bool(v) for k, v in bull.items()}
    bear_last = {k: as_bool(v) for k, v in bear.items()}

    return {
        "as_of": df["time"].iloc[-1],
        "close": float(close.iloc[-1]),
        "bull_score": sum(bull_last.values()),
        "bear_score": sum(bear_last.values()),
        "b3_score": sum(bull_last.values()) - sum(bear_last.values()),
        "bull_flags": bull_last,
        "bear_flags": bear_last,
    }


# Plain-English labels for the 15 conditions (in script order).
COND_LABELS = {
    1:  "MACD histogram > 0 & rising",
    2:  "50SMA sloping up",
    3:  "21EMA sloping up",
    4:  "200SMA sloping up",
    5:  "Stack: 5>8>21>34 & 21>50",
    6:  "Close > 21EMA",
    7:  "Close > 50SMA",
    8:  "Close > 200SMA",
    9:  "8EMA > 21EMA",
    10: "8EMA > 50SMA",
    11: "8EMA > 200SMA",
    12: "21EMA > 50SMA",
    13: "21EMA > 200SMA",
    14: "50SMA > 200SMA",
    15: "Close > ATR trailing stop",
}


def main():
    rows = []
    detail = {}
    for tf, fname in CSV_FILES.items():
        df = pd.read_csv(DATA_DIR / fname)
        df["time"] = pd.to_datetime(df["time"], utc=True)
        df = df.sort_values("time").reset_index(drop=True)
        r = compute_score(df)
        rows.append({
            "Timeframe": tf,
            "As of": r["as_of"],
            "Close": round(r["close"], 2),
            "Bull": r["bull_score"],
            "Bear": r["bear_score"],
            "B3": r["b3_score"],
        })
        detail[tf] = r

    summary = pd.DataFrame(rows)
    print("=" * 70)
    print("SPY Big3 Score - current bar per timeframe")
    print("=" * 70)
    print(summary.to_string(index=False))
    print(f"\nSum of B3 across all 8 timeframes: {summary['B3'].sum():+d}  (range: -120 to +120)")

    print("\n" + "=" * 70)
    print("Per-condition detail (B = bull hit, b = bear hit, . = neither)")
    print("=" * 70)
    header = f"{'#':>2}  {'Condition':<32}  " + "  ".join(f"{tf:>6}" for tf in CSV_FILES)
    print(header)
    print("-" * len(header))
    for i in range(1, 16):
        cells = []
        for tf in CSV_FILES:
            bl = detail[tf]["bull_flags"][i]
            br = detail[tf]["bear_flags"][i]
            if bl:
                cells.append("B")
            elif br:
                cells.append("b")
            else:
                cells.append(".")
        print(f"{i:>2}  {COND_LABELS[i]:<32}  " + "  ".join(f"{c:>6}" for c in cells))


if __name__ == "__main__":
    main()
