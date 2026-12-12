"""
MA Price Analysis — How does price behave around key moving averages?

Instruments: SPY, ES (E-mini S&P 500 futures), SPX (S&P 500 index)
MAs tested: 9 EMA, 20 EMA, 50 SMA, VWAP on 5-min intraday
Cash session only: 8:30-3:00 CST

Research questions:
1. When price touches a moving average, how often does it bounce vs break through?
2. What's the average move size after a bounce vs a break?
3. Which MAs are most reliable as support/resistance?
4. Does MA slope (trend direction) affect bounce/break rates?
5. Do findings hold across SPY / ES / SPX?
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def fetch_data(symbol, period="60d"):
    """Fetch 5-min data and filter to cash session."""
    print(f"\n  Fetching {symbol} 5-min data...")
    df = yf.download(symbol, interval="5m", period=period, progress=False)
    df = df.droplevel(1, axis=1) if isinstance(df.columns, pd.MultiIndex) else df

    if len(df) == 0:
        print(f"  WARNING: No data for {symbol}")
        return None

    df.index = df.index.tz_convert("US/Central")
    print(f"  Raw: {len(df)} bars from {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")

    # Cash session only: 8:30 AM to 2:55 PM CST
    df = df.between_time("08:30", "14:55")
    print(f"  Cash session: {len(df)} bars")
    return df


def add_indicators(df):
    """Calculate MAs and VWAP."""
    df["ema9"] = df["Close"].ewm(span=9, adjust=False).mean()
    df["ema20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["sma50"] = df["Close"].rolling(50).mean()
    df["sma200"] = df["Close"].rolling(200).mean()

    # VWAP per day (skip if no volume — SPX has no volume)
    if df["Volume"].sum() > 0:
        df["typical_price"] = (df["High"] + df["Low"] + df["Close"]) / 3
        df["cum_vol"] = df.groupby(df.index.date)["Volume"].cumsum()
        df["cum_tp_vol"] = df.groupby(df.index.date).apply(
            lambda g: (g["typical_price"] * g["Volume"]).cumsum()
        ).droplevel(0)
        df["vwap"] = df["cum_tp_vol"] / df["cum_vol"]
    else:
        df["vwap"] = np.nan

    # Drop warmup bars (200 for SMA200)
    df = df.iloc[200:]
    print(f"  After warmup: {len(df)} bars")
    return df


def analyze_ma_touches(df, ma_col, touch_threshold_pct=0.05):
    """Analyze what happens when price touches a moving average."""
    results = []
    close = df["Close"].values
    ma = df[ma_col].values
    high = df["High"].values
    low = df["Low"].values
    dates = df.index

    ma_slope = np.diff(ma, prepend=ma[0])

    i = 0
    while i < len(close) - 6:
        price = close[i]
        ma_val = ma[i]

        if np.isnan(ma_val):
            i += 1
            continue

        distance_pct = abs(price - ma_val) / ma_val * 100

        if distance_pct <= touch_threshold_pct:
            came_from_above = close[i-1] > ma[i-1] if i > 0 else True
            slope = ma_slope[i]

            future_closes = close[i+1:i+7]
            future_highs = high[i+1:i+7]
            future_lows = low[i+1:i+7]

            if len(future_closes) < 6:
                break

            if came_from_above:
                bounced = max(future_closes) > ma_val + (ma_val * 0.05 / 100)
                broke_through = min(future_closes) < ma_val - (ma_val * 0.10 / 100)
            else:
                bounced = min(future_closes) < ma_val - (ma_val * 0.05 / 100)
                broke_through = max(future_closes) > ma_val + (ma_val * 0.10 / 100)

            net_move_pct = (future_closes[-1] - price) / price * 100

            if came_from_above:
                max_favorable = (max(future_highs) - price) / price * 100
                max_adverse = (price - min(future_lows)) / price * 100
            else:
                max_favorable = (price - min(future_lows)) / price * 100
                max_adverse = (max(future_highs) - price) / price * 100

            results.append({
                "datetime": dates[i],
                "price": price,
                "ma_value": ma_val,
                "distance_pct": distance_pct,
                "came_from_above": came_from_above,
                "ma_slope_up": slope > 0,
                "bounced": bounced,
                "broke_through": broke_through,
                "net_move_pct": net_move_pct,
                "max_favorable_pct": max_favorable,
                "max_adverse_pct": max_adverse,
            })
            i += 6
        else:
            i += 1

    return pd.DataFrame(results)


def analyze_vwap_reversion(df):
    """Analyze VWAP mean reversion."""
    if df["vwap"].isna().all():
        return None

    close_arr = df["Close"].values
    vwap_arr = df["vwap"].values
    vwap_dist = (close_arr - vwap_arr) / vwap_arr * 100
    vwap_std = np.nanstd(vwap_dist)

    above_count = np.sum(close_arr > vwap_arr)
    below_count = np.sum(close_arr < vwap_arr)

    revert_up = 0
    revert_down = 0
    total_up = 0
    total_down = 0

    for i in range(len(df) - 6):
        if np.isnan(vwap_dist[i]):
            continue
        if vwap_dist[i] > vwap_std:
            total_up += 1
            future_dist = abs(close_arr[i+1:i+7] - vwap_arr[i+1:i+7]) / vwap_arr[i+1:i+7] * 100
            if np.nanmin(future_dist) < abs(vwap_dist[i]):
                revert_up += 1
        elif vwap_dist[i] < -vwap_std:
            total_down += 1
            future_dist = abs(close_arr[i+1:i+7] - vwap_arr[i+1:i+7]) / vwap_arr[i+1:i+7] * 100
            if np.nanmin(future_dist) < abs(vwap_dist[i]):
                revert_down += 1

    return {
        "above_pct": above_count / len(df) * 100,
        "below_pct": below_count / len(df) * 100,
        "mean_dist": np.nanmean(vwap_dist),
        "std_dist": vwap_std,
        "max_above": np.nanmax(vwap_dist),
        "max_below": np.nanmin(vwap_dist),
        "ext_above_total": total_up,
        "ext_above_reverted": revert_up,
        "ext_above_pct": revert_up / total_up * 100 if total_up > 0 else 0,
        "ext_below_total": total_down,
        "ext_below_reverted": revert_down,
        "ext_below_pct": revert_down / total_down * 100 if total_down > 0 else 0,
    }


def analyze_first_touch(df, ma_col):
    """Analyze first touch of day for an MA."""
    first_touches = []

    for date, day_data in df.groupby(df.index.date):
        if len(day_data) < 20:
            continue

        close = day_data["Close"].values
        ma = day_data[ma_col].values
        high = day_data["High"].values
        low = day_data["Low"].values

        for j in range(5, len(close) - 6):
            if np.isnan(ma[j]):
                continue

            dist = abs(close[j] - ma[j]) / ma[j] * 100
            if dist <= 0.05:
                came_from_above = close[j-1] > ma[j-1]
                future_closes = close[j+1:j+7]

                if len(future_closes) < 6:
                    break

                if came_from_above:
                    max_fav = (max(high[j+1:j+7]) - close[j]) / close[j] * 100
                else:
                    max_fav = (close[j] - min(low[j+1:j+7])) / close[j] * 100

                net_pct = (future_closes[-1] - close[j]) / close[j] * 100
                bounced = (came_from_above and max(future_closes) > ma[j]) or \
                          (not came_from_above and min(future_closes) < ma[j])

                first_touches.append({
                    "date": date,
                    "bounced": bounced,
                    "max_fav_pct": max_fav,
                    "net_pct": net_pct,
                })
                break

    return pd.DataFrame(first_touches)


def print_report(symbol, touches_by_ma, vwap_info, first_touch_by_ma, period_str):
    """Print full report for one symbol."""
    print(f"\n{'#'*70}")
    print(f"#  {symbol} 5-MIN PRICE ACTION AROUND MOVING AVERAGES")
    print(f"#  Cash session 8:30-3:00 CST | {period_str}")
    print(f"{'#'*70}")

    # --- MA Bounce/Break ---
    for ma_name, touches in touches_by_ma.items():
        if len(touches) == 0:
            print(f"\n  {ma_name}: No touches found")
            continue

        print(f"\n{'='*60}")
        print(f"  {ma_name} -- {len(touches)} touches")
        print(f"{'='*60}")

        bounce_rate = touches["bounced"].mean() * 100
        break_rate = touches["broke_through"].mean() * 100

        print(f"\n  Overall:")
        print(f"    Bounce rate:  {bounce_rate:.1f}%")
        print(f"    Break rate:   {break_rate:.1f}%")
        print(f"    Neither:      {100 - bounce_rate - break_rate:.1f}%")

        bounced = touches[touches["bounced"]]
        broken = touches[touches["broke_through"]]

        if len(bounced) > 0:
            print(f"\n  After BOUNCE ({len(bounced)} events):")
            print(f"    Avg max favorable: +{bounced['max_favorable_pct'].mean():.3f}%")
            print(f"    Avg max adverse:   -{bounced['max_adverse_pct'].mean():.3f}%")
            print(f"    Avg net move (6 bars): {bounced['net_move_pct'].mean():+.3f}%")

        if len(broken) > 0:
            print(f"\n  After BREAK ({len(broken)} events):")
            print(f"    Avg max favorable: +{broken['max_favorable_pct'].mean():.3f}%")
            print(f"    Avg max adverse:   -{broken['max_adverse_pct'].mean():.3f}%")
            print(f"    Avg net move (6 bars): {broken['net_move_pct'].mean():+.3f}%")

        uptrend = touches[touches["ma_slope_up"]]
        downtrend = touches[~touches["ma_slope_up"]]

        print(f"\n  By trend (MA slope):")
        if len(uptrend) > 0:
            print(f"    Uptrend:   {len(uptrend)}, bounce {uptrend['bounced'].mean()*100:.1f}%, break {uptrend['broke_through'].mean()*100:.1f}%")
        if len(downtrend) > 0:
            print(f"    Downtrend: {len(downtrend)}, bounce {downtrend['bounced'].mean()*100:.1f}%, break {downtrend['broke_through'].mean()*100:.1f}%")

        from_above = touches[touches["came_from_above"]]
        from_below = touches[~touches["came_from_above"]]

        print(f"\n  By approach direction:")
        if len(from_above) > 0:
            print(f"    From above: {len(from_above)}, bounce {from_above['bounced'].mean()*100:.1f}%, break {from_above['broke_through'].mean()*100:.1f}%")
        if len(from_below) > 0:
            print(f"    From below: {len(from_below)}, bounce {from_below['bounced'].mean()*100:.1f}%, break {from_below['broke_through'].mean()*100:.1f}%")

        support_up = touches[(touches["came_from_above"]) & (touches["ma_slope_up"])]
        resist_down = touches[(~touches["came_from_above"]) & (~touches["ma_slope_up"])]

        print(f"\n  Key scenarios:")
        if len(support_up) > 0:
            print(f"    Support in uptrend:        {len(support_up)} events, bounce {support_up['bounced'].mean()*100:.1f}%")
        if len(resist_down) > 0:
            print(f"    Resistance in downtrend:   {len(resist_down)} events, bounce {resist_down['bounced'].mean()*100:.1f}%")

    # --- VWAP ---
    if vwap_info:
        print(f"\n{'='*60}")
        print(f"  VWAP MEAN REVERSION")
        print(f"{'='*60}")
        print(f"    Above VWAP: {vwap_info['above_pct']:.1f}% | Below: {vwap_info['below_pct']:.1f}%")
        print(f"    Mean dist: {vwap_info['mean_dist']:+.3f}% | Std: {vwap_info['std_dist']:.3f}%")
        print(f"    Max above: +{vwap_info['max_above']:.3f}% | Max below: {vwap_info['max_below']:.3f}%")
        if vwap_info["ext_above_total"] > 0:
            print(f"    Extended above -> reverted (30 min): {vwap_info['ext_above_reverted']}/{vwap_info['ext_above_total']} ({vwap_info['ext_above_pct']:.1f}%)")
        if vwap_info["ext_below_total"] > 0:
            print(f"    Extended below -> reverted (30 min): {vwap_info['ext_below_reverted']}/{vwap_info['ext_below_total']} ({vwap_info['ext_below_pct']:.1f}%)")

    # --- First touch ---
    print(f"\n{'='*60}")
    print(f"  FIRST TOUCH OF DAY")
    print(f"{'='*60}")
    for ma_name, ft in first_touch_by_ma.items():
        if len(ft) > 0:
            print(f"    {ma_name}: {len(ft)} days, bounce {ft['bounced'].mean()*100:.1f}%, avg fav +{ft['max_fav_pct'].mean():.3f}%, avg net {ft['net_pct'].mean():+.3f}%")
        else:
            print(f"    {ma_name}: no data")


def build_comparison_table(all_results):
    """Print side-by-side comparison across symbols."""
    print(f"\n\n{'#'*70}")
    print(f"#  CROSS-INSTRUMENT COMPARISON")
    print(f"{'#'*70}")

    # Bounce rates table
    print(f"\n  BOUNCE RATES (overall)")
    print(f"  {'MA':<10} ", end="")
    for sym in all_results:
        print(f"{'':>2}{sym:>10}", end="")
    print()
    print(f"  {'-'*10} ", end="")
    for _ in all_results:
        print(f"  {'-'*10}", end="")
    print()

    ma_names = ["9 EMA", "20 EMA", "50 SMA", "200 SMA", "VWAP"]
    for ma_name in ma_names:
        print(f"  {ma_name:<10} ", end="")
        for sym, res in all_results.items():
            t = res["touches"].get(ma_name)
            if t is not None and len(t) > 0:
                br = t["bounced"].mean() * 100
                n = len(t)
                print(f"  {br:>5.1f}% ({n:>3})", end="")
            else:
                print(f"  {'N/A':>10}", end="")
        print()

    # Key scenarios
    print(f"\n  KEY SCENARIOS")
    print(f"  {'Scenario':<35} ", end="")
    for sym in all_results:
        print(f"  {sym:>10}", end="")
    print()
    print(f"  {'-'*35} ", end="")
    for _ in all_results:
        print(f"  {'-'*10}", end="")
    print()

    for ma_name in ["9 EMA", "20 EMA", "50 SMA", "VWAP"]:
        # Resistance in downtrend
        print(f"  {ma_name + ' resist in downtrend':<35} ", end="")
        for sym, res in all_results.items():
            t = res["touches"].get(ma_name)
            if t is not None and len(t) > 0:
                rd = t[(~t["came_from_above"]) & (~t["ma_slope_up"])]
                if len(rd) > 0:
                    print(f"  {rd['bounced'].mean()*100:>5.1f}% ({len(rd):>2})", end="")
                else:
                    print(f"  {'N/A':>10}", end="")
            else:
                print(f"  {'N/A':>10}", end="")
        print()

    # VWAP reversion
    print(f"\n  VWAP MEAN REVERSION (>1 std)")
    print(f"  {'Direction':<20} ", end="")
    for sym in all_results:
        print(f"  {sym:>10}", end="")
    print()
    for direction in ["above", "below"]:
        print(f"  {'Extended ' + direction:<20} ", end="")
        for sym, res in all_results.items():
            v = res.get("vwap_info")
            if v and v[f"ext_{direction}_total"] > 0:
                print(f"  {v[f'ext_{direction}_pct']:>5.1f}% ({v[f'ext_{direction}_total']:>3})", end="")
            else:
                print(f"  {'N/A':>10}", end="")
        print()

    # First touch
    print(f"\n  FIRST TOUCH OF DAY (bounce rate)")
    print(f"  {'MA':<10} ", end="")
    for sym in all_results:
        print(f"  {sym:>10}", end="")
    print()
    for ma_name in ["9 EMA", "20 EMA", "VWAP"]:
        print(f"  {ma_name:<10} ", end="")
        for sym, res in all_results.items():
            ft = res["first_touch"].get(ma_name)
            if ft is not None and len(ft) > 0:
                print(f"  {ft['bounced'].mean()*100:>5.1f}% ({len(ft):>2})", end="")
            else:
                print(f"  {'N/A':>10}", end="")
        print()


# ===== MAIN =====
symbols = {
    "SPY": "SPY",       # S&P 500 ETF
    "ES": "ES=F",       # E-mini S&P 500 futures
    "SPX": "^GSPC",     # S&P 500 index
}

all_results = {}

for label, ticker in symbols.items():
    df = fetch_data(ticker)
    if df is None or len(df) < 100:
        print(f"  Skipping {label} - insufficient data")
        continue

    df = add_indicators(df)
    period_str = f"{df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}"

    # MA touches
    ma_list = [("ema9", "9 EMA"), ("ema20", "20 EMA"), ("sma50", "50 SMA"), ("sma200", "200 SMA"), ("vwap", "VWAP")]
    touches_by_ma = {}
    for ma_col, ma_name in ma_list:
        if df[ma_col].isna().all():
            touches_by_ma[ma_name] = pd.DataFrame()
            continue
        touches_by_ma[ma_name] = analyze_ma_touches(df, ma_col)

    # VWAP analysis
    vwap_info = analyze_vwap_reversion(df)

    # First touch
    first_touch_by_ma = {}
    for ma_col, ma_name in [("ema9", "9 EMA"), ("ema20", "20 EMA"), ("sma50", "50 SMA"), ("sma200", "200 SMA"), ("vwap", "VWAP")]:
        if df[ma_col].isna().all():
            first_touch_by_ma[ma_name] = pd.DataFrame()
            continue
        first_touch_by_ma[ma_name] = analyze_first_touch(df, ma_col)

    # Print individual report
    print_report(label, touches_by_ma, vwap_info, first_touch_by_ma, period_str)

    # Store for comparison
    all_results[label] = {
        "touches": touches_by_ma,
        "vwap_info": vwap_info,
        "first_touch": first_touch_by_ma,
    }

# Cross-instrument comparison
if len(all_results) > 1:
    build_comparison_table(all_results)

print(f"\n{'#'*70}")
print(f"#  DONE")
print(f"{'#'*70}")
