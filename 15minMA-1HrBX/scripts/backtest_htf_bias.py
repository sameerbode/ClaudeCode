"""
HTF Bias EMA Cross backtest — filters 15m EMA cross trades by Daily/Weekly BX.

BX = RSI(EMA(close,5) - EMA(close,20), 5) - 50

Each TF's BX has 4 states based on sign + slope:
  P_UP   = BX > 0 and rising  (bullish, strengthening)
  P_DOWN = BX > 0 and falling (bullish, weakening)
  N_UP   = BX < 0 and rising  (bearish, recovering)
  N_DOWN = BX < 0 and falling (bearish, strengthening)

Weekly x Daily = 16 regime combos.

Futures trading day: 5 PM CT -> 4 PM CT (CME session).
No look-ahead: HTF BX uses last COMPLETED daily/weekly bar only.

Usage:
  python scripts/backtest_htf_bias.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from textwrap import dedent

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_ROOT = PROJECT_ROOT / "results"

TIMEFRAME = "15min"
CT = "America/Chicago"

POINT_VALUES: dict[str, dict] = {
    "ES": {"contract": "Micro E-mini S&P 500 (MES)", "usd_per_point": 5.0},
    "NQ": {"contract": "Micro E-mini Nasdaq-100 (MNQ)", "usd_per_point": 2.0},
    "GC": {"contract": "Micro Gold (MGC)", "usd_per_point": 10.0},
    "CL": {"contract": "Micro Crude Oil (MCL)", "usd_per_point": 100.0},
}

# BX parameters
BX_L1 = 5   # fast EMA
BX_L2 = 20  # slow EMA
BX_L3 = 5   # RSI length

# Entry EMA pairs to test
ENTRY_PAIRS = [(8, 21), (9, 44)]

# BX states per timeframe
BX_STATES = ["P_UP", "P_DOWN", "N_UP", "N_DOWN"]
BX_LABELS = {"P_UP": "P+", "P_DOWN": "P-", "N_UP": "N+", "N_DOWN": "N-"}
# For markdown output (supports unicode)
BX_LABELS_MD = {"P_UP": "P↑", "P_DOWN": "P↓", "N_UP": "N↑", "N_DOWN": "N↓"}


# ---------------------------------------------------------------------------
# RSI helper
# ---------------------------------------------------------------------------

def rsi(series: pd.Series, length: int) -> pd.Series:
    """Wilder RSI — matches TradingView's ta.rsi()."""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / length, min_periods=length, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / length, min_periods=length, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


# ---------------------------------------------------------------------------
# BX computation
# ---------------------------------------------------------------------------

def compute_bx(bars: pd.DataFrame) -> pd.DataFrame:
    """Compute BX oscillator and classify into 4 states."""
    out = bars.copy()
    ema_fast = out["close"].ewm(span=BX_L1, adjust=False).mean()
    ema_slow = out["close"].ewm(span=BX_L2, adjust=False).mean()
    diff = ema_fast - ema_slow
    out["bx"] = rsi(diff, BX_L3) - 50

    # Slope: compare to previous bar
    out["bx_prev"] = out["bx"].shift(1)
    out["bx_rising"] = out["bx"] > out["bx_prev"]

    # Classify into 4 states
    out["bx_state"] = "NONE"
    out.loc[(out["bx"] > 0) & out["bx_rising"], "bx_state"] = "P_UP"
    out.loc[(out["bx"] > 0) & ~out["bx_rising"], "bx_state"] = "P_DOWN"
    out.loc[(out["bx"] <= 0) & out["bx_rising"], "bx_state"] = "N_UP"
    out.loc[(out["bx"] <= 0) & ~out["bx_rising"], "bx_state"] = "N_DOWN"

    # Warmup: first BX_L2 + BX_L3 bars are unreliable
    warmup = BX_L2 + BX_L3
    if len(out) > warmup:
        out.iloc[:warmup, out.columns.get_loc("bx_state")] = "NONE"

    return out


# ---------------------------------------------------------------------------
# Data loading & resampling
# ---------------------------------------------------------------------------

def load_1m(symbol: str) -> pd.DataFrame:
    path = DATA_DIR / f"{symbol}_1m.parquet"
    df = pd.read_parquet(path)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC")
    return df.sort_index()


def resample_to_15m(df_1m: pd.DataFrame) -> pd.DataFrame:
    agg = {
        "open": "first", "high": "max", "low": "min", "close": "last",
        "volume": "sum", "contract": "last",
    }
    return (
        df_1m.resample(TIMEFRAME, label="right", closed="right")
        .agg(agg).dropna(subset=["close"])
    )


def assign_session_date(idx: pd.DatetimeIndex) -> pd.Series:
    """Assign each timestamp a futures session date based on 5 PM CT cutoff.

    Bars at or after 5 PM CT belong to the NEXT calendar day's session.
    Bars before 5 PM CT belong to the current calendar day's session.
    Sunday 5 PM CT = Monday's session.
    """
    ct_index = idx.tz_convert(CT)
    dates = ct_index.normalize()
    shift = ct_index.hour >= 17
    session_dates = dates + pd.to_timedelta(shift.astype(int), unit="D")
    return pd.Series(session_dates.date, index=idx, name="session_date")


def assign_session_week(session_dates: pd.Series) -> pd.Series:
    """Week label = Monday of the ISO week containing the session date."""
    sd = pd.to_datetime(session_dates)
    monday = sd - pd.to_timedelta(sd.dt.dayofweek, unit="D")
    return monday.dt.date


def resample_daily_session(df_1m: pd.DataFrame) -> pd.DataFrame:
    """Resample 1m bars to daily bars using futures session (5 PM CT cutoff)."""
    df = df_1m.copy()
    df["session_date"] = assign_session_date(df.index)
    daily = df.groupby("session_date").agg({
        "open": "first", "high": "max", "low": "min", "close": "last",
        "volume": "sum",
    }).dropna(subset=["close"])
    daily.index = pd.to_datetime(daily.index)
    daily.index.name = "session_date"
    return daily


def resample_weekly_session(df_1m: pd.DataFrame) -> pd.DataFrame:
    """Resample 1m bars to weekly bars using futures sessions."""
    df = df_1m.copy()
    df["session_date"] = assign_session_date(df.index)
    df["session_week"] = assign_session_week(df["session_date"])
    weekly = df.groupby("session_week").agg({
        "open": "first", "high": "max", "low": "min", "close": "last",
        "volume": "sum",
    }).dropna(subset=["close"])
    weekly.index = pd.to_datetime(weekly.index)
    weekly.index.name = "session_week"
    return weekly


# ---------------------------------------------------------------------------
# Map HTF BX to 15m bars (no look-ahead)
# ---------------------------------------------------------------------------

def map_htf_bx_to_15m(bars_15m: pd.DataFrame, daily_bx: pd.DataFrame,
                       weekly_bx: pd.DataFrame) -> pd.DataFrame:
    """Map daily and weekly BX state to each 15m bar.

    No look-ahead: the BX from session date D is only available after D closes
    (4 PM CT), so we shift by 1 — available for session date D+1.
    Same for weekly: week W's BX is available starting week W+1.
    """
    bars = bars_15m.copy()

    # Assign session date/week to each 15m bar
    bars["session_date"] = assign_session_date(bars.index)
    bars["session_week"] = assign_session_week(bars["session_date"])

    # Daily BX: shift by 1 to avoid look-ahead
    d_shifted = daily_bx[["bx", "bx_state"]].copy()
    d_shifted.columns = ["daily_bx", "daily_bx_state"]
    d_shifted["daily_bx_shifted"] = d_shifted["daily_bx"].shift(1)
    d_shifted["daily_state_shifted"] = d_shifted["daily_bx_state"].shift(1)

    # Weekly BX: shift by 1 to avoid look-ahead
    w_shifted = weekly_bx[["bx", "bx_state"]].copy()
    w_shifted.columns = ["weekly_bx", "weekly_bx_state"]
    w_shifted["weekly_bx_shifted"] = w_shifted["weekly_bx"].shift(1)
    w_shifted["weekly_state_shifted"] = w_shifted["weekly_bx_state"].shift(1)

    # Map daily BX to 15m bars (preserves index — merge can scramble row order)
    session_date_dt = pd.to_datetime(bars["session_date"])
    bars["daily_bx"] = session_date_dt.map(d_shifted["daily_bx_shifted"])
    bars["daily_state"] = session_date_dt.map(d_shifted["daily_state_shifted"])

    # Map weekly BX to 15m bars
    session_week_dt = pd.to_datetime(bars["session_week"])
    bars["weekly_bx"] = session_week_dt.map(w_shifted["weekly_bx_shifted"])
    bars["weekly_state"] = session_week_dt.map(w_shifted["weekly_state_shifted"])

    # Fill missing
    bars["daily_bx"] = bars["daily_bx"].fillna(0.0)
    bars["weekly_bx"] = bars["weekly_bx"].fillna(0.0)
    bars["daily_state"] = bars["daily_state"].fillna("NONE")
    bars["weekly_state"] = bars["weekly_state"].fillna("NONE")

    # Combined regime label: e.g. "P_UP__P_UP" for W(P↑) D(P↑)
    bars["regime"] = bars["weekly_state"] + "__" + bars["daily_state"]

    # Clean up temp columns
    bars.drop(columns=["session_date", "session_week"], inplace=True)

    return bars


# ---------------------------------------------------------------------------
# 15m Signals & Trade generation
# ---------------------------------------------------------------------------

def compute_signals(bars: pd.DataFrame, fast: int, slow: int) -> pd.DataFrame:
    out = bars.copy()
    out["ema_fast"] = np.nan
    out["ema_slow"] = np.nan
    out["sig"] = 0
    for contract, idx in out.groupby("contract", sort=False).groups.items():
        closes = out.loc[idx, "close"]
        ef = closes.ewm(span=fast, adjust=False).mean()
        es = closes.ewm(span=slow, adjust=False).mean()
        out.loc[idx, "ema_fast"] = ef
        out.loc[idx, "ema_slow"] = es
        sig = np.where(ef.values > es.values, 1, -1)
        warmup = min(slow, len(sig))
        sig[:warmup] = 0
        out.loc[idx, "sig"] = sig
    return out


def generate_trades(bars: pd.DataFrame) -> pd.DataFrame:
    b = bars.copy()
    b["position"] = b["sig"].shift(1).fillna(0).astype(int)
    is_first_of_contract = b["contract"] != b["contract"].shift(1)
    b.loc[is_first_of_contract, "position"] = 0
    b["_run_id"] = (b["position"] != b["position"].shift(1)).cumsum()

    trades: list[dict] = []
    run_groups = list(b.groupby("_run_id", sort=True))

    for i, (_, run) in enumerate(run_groups):
        direction = int(run["position"].iloc[0])
        if direction == 0:
            continue
        entry_ts = run.index[0]
        entry_px = float(run["open"].iloc[0])
        entry_contract = run["contract"].iloc[0]

        # HTF state at entry
        entry_regime = run["regime"].iloc[0] if "regime" in run.columns else "NONE__NONE"
        entry_daily_state = run["daily_state"].iloc[0] if "daily_state" in run.columns else "NONE"
        entry_weekly_state = run["weekly_state"].iloc[0] if "weekly_state" in run.columns else "NONE"
        entry_daily_bx = float(run["daily_bx"].iloc[0]) if "daily_bx" in run.columns else 0.0
        entry_weekly_bx = float(run["weekly_bx"].iloc[0]) if "weekly_bx" in run.columns else 0.0

        next_run = run_groups[i + 1][1] if i + 1 < len(run_groups) else None
        if next_run is not None and next_run["contract"].iloc[0] == entry_contract:
            exit_ts = next_run.index[0]
            exit_px = float(next_run["open"].iloc[0])
            exit_reason = "signal_flip" if int(next_run["position"].iloc[0]) != 0 else "signal_flat"
        else:
            exit_ts = run.index[-1]
            exit_px = float(run["close"].iloc[-1])
            exit_reason = "roll" if next_run is not None else "eod"

        pnl_pts = (exit_px - entry_px) * direction
        trades.append({
            "entry_ts": entry_ts, "entry_px": entry_px,
            "exit_ts": exit_ts, "exit_px": exit_px,
            "direction": direction, "pnl_pts": pnl_pts,
            "bars_held": int(len(run)), "contract": entry_contract,
            "exit_reason": exit_reason,
            "regime": entry_regime,
            "daily_state": entry_daily_state,
            "weekly_state": entry_weekly_state,
            "daily_bx": entry_daily_bx,
            "weekly_bx": entry_weekly_bx,
        })
    return pd.DataFrame(trades)


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def _base_stats(pnl: pd.Series) -> dict:
    if pnl.empty:
        return {"trades": 0, "win_rate": 0, "profit_factor": None,
                "expectancy": 0, "net": 0, "max_dd": 0, "net_over_dd": None}
    wins = pnl[pnl > 0]
    losses = pnl[pnl < 0]
    gw = float(wins.sum())
    gl = float(losses.sum())
    pf = abs(gw / gl) if gl < 0 else None
    eq = pnl.cumsum()
    dd = float((eq - eq.cummax()).min()) if len(eq) else 0.0
    net = float(pnl.sum())
    return {
        "trades": int(len(pnl)),
        "n_wins": int(len(wins)),
        "n_losses": int(len(losses)),
        "win_rate": round(len(wins) / len(pnl) * 100, 2),
        "profit_factor": round(pf, 3) if pf and np.isfinite(pf) else None,
        "avg_win": round(float(wins.mean()), 5) if len(wins) else 0,
        "avg_loss": round(float(losses.mean()), 5) if len(losses) else 0,
        "expectancy": round(net / len(pnl), 5),
        "net": round(net, 4),
        "max_dd": round(dd, 4),
        "net_over_dd": round(abs(net / dd), 2) if dd != 0 else None,
    }


def compute_all_stats(trades: pd.DataFrame, symbol: str) -> dict:
    """Stats broken down by all regime combos and direction."""
    if trades.empty:
        return {}

    trades = trades.copy()
    trades["pnl_pct"] = (
        (trades["exit_px"] - trades["entry_px"])
        / trades["entry_px"] * trades["direction"] * 100
    )

    def _dir_stats(sub: pd.DataFrame) -> dict:
        return {
            "all": _base_stats(sub["pnl_pct"]),
            "long": _base_stats(sub.loc[sub["direction"] == 1, "pnl_pct"]),
            "short": _base_stats(sub.loc[sub["direction"] == -1, "pnl_pct"]),
        }

    result = {}

    # Overall
    result["ALL"] = _dir_stats(trades)

    # All 16 regime combos (weekly_state__daily_state)
    for ws in BX_STATES:
        for ds in BX_STATES:
            key = f"{ws}__{ds}"
            sub = trades[trades["regime"] == key]
            result[key] = _dir_stats(sub)

    # Grouped views -------------------------------------------------------

    # By weekly state only (4 groups)
    for ws in BX_STATES:
        sub = trades[trades["weekly_state"] == ws]
        result[f"W_{ws}"] = _dir_stats(sub)

    # By daily state only (4 groups)
    for ds in BX_STATES:
        sub = trades[trades["daily_state"] == ds]
        result[f"D_{ds}"] = _dir_stats(sub)

    # Aligned: longs when both positive & rising, shorts when both negative & falling
    aligned = trades[
        ((trades["direction"] == 1) & (trades["regime"] == "P_UP__P_UP")) |
        ((trades["direction"] == -1) & (trades["regime"] == "N_DOWN__N_DOWN"))
    ]
    result["ALIGNED_STRONG"] = _dir_stats(aligned)

    # Counter: shorts when both positive & rising, longs when both negative & falling
    counter = trades[
        ((trades["direction"] == -1) & (trades["regime"] == "P_UP__P_UP")) |
        ((trades["direction"] == 1) & (trades["regime"] == "N_DOWN__N_DOWN"))
    ]
    result["COUNTER_STRONG"] = _dir_stats(counter)

    # Both rising (any sign)
    both_rising = trades[
        trades["weekly_state"].isin(["P_UP", "N_UP"]) &
        trades["daily_state"].isin(["P_UP", "N_UP"])
    ]
    result["BOTH_RISING"] = _dir_stats(both_rising)

    # Both falling (any sign)
    both_falling = trades[
        trades["weekly_state"].isin(["P_DOWN", "N_DOWN"]) &
        trades["daily_state"].isin(["P_DOWN", "N_DOWN"])
    ]
    result["BOTH_FALLING"] = _dir_stats(both_falling)

    # Both positive (any slope)
    both_pos = trades[
        trades["weekly_state"].isin(["P_UP", "P_DOWN"]) &
        trades["daily_state"].isin(["P_UP", "P_DOWN"])
    ]
    result["BOTH_POSITIVE"] = _dir_stats(both_pos)

    # Both negative (any slope)
    both_neg = trades[
        trades["weekly_state"].isin(["N_UP", "N_DOWN"]) &
        trades["daily_state"].isin(["N_UP", "N_DOWN"])
    ]
    result["BOTH_NEGATIVE"] = _dir_stats(both_neg)

    # Exclude NONE regime trades
    valid = trades[~trades["regime"].str.contains("NONE")]
    result["ALL_VALID"] = _dir_stats(valid)

    return result


def compute_stats_pts(trades: pd.DataFrame, symbol: str) -> dict:
    if trades.empty:
        return {"symbol": symbol, "trades": 0}
    pt_usd = POINT_VALUES[symbol]["usd_per_point"]
    s = _base_stats(trades["pnl_pts"])
    s["symbol"] = symbol
    s["contract"] = POINT_VALUES[symbol]["contract"]
    s["usd_per_point"] = pt_usd
    s["total_pnl_usd"] = round(s["net"] * pt_usd, 2)
    s["max_dd_usd"] = round(s["max_dd"] * pt_usd, 2)
    s["avg_bars_held"] = round(float(trades["bars_held"].mean()), 2)
    s["n_longs"] = int((trades["direction"] == 1).sum())
    s["n_shorts"] = int((trades["direction"] == -1).sum())
    s["start"] = str(trades["entry_ts"].min())
    s["end"] = str(trades["exit_ts"].max())
    return s


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def _fmt_row(label: str, d: dict) -> str:
    if d["trades"] == 0:
        return ""
    pf = f"{d['profit_factor']:.3f}" if d["profit_factor"] else "-"
    nd = f"{d['net_over_dd']:.1f}x" if d.get("net_over_dd") else "-"
    exp = f"{d['expectancy']:+.5f}%"
    return (f"| {label:20s} | {d['trades']:>6,} | {d['win_rate']:5.1f}% | "
            f"{pf:>7s} | {exp:>12s} | {d['net']:+9.2f}% | "
            f"{d['max_dd']:+9.2f}% | {nd:>6s} |")


def format_regime_tables(stats: dict, symbol: str) -> str:
    lines = [f"# {symbol} — HTF BX Regime Breakdown\n",
             f"BX = RSI(EMA(c,{BX_L1})-EMA(c,{BX_L2}),{BX_L3})-50  |  "
             f"States: P+(pos+rising) P-(pos+falling) N+(neg+rising) N-(neg+falling)\n"]

    hdr = "| Regime               | Trades |  WR%  |      PF |    Exp(%/tr) |    Net(%) |  MaxDD(%) | Net/DD |"
    sep = "|----------------------|--------|-------|---------|--------------|-----------|-----------|--------|"

    # --- Overall ---
    lines += ["\n## Overall\n", hdr, sep]
    for d_label in ["all", "long", "short"]:
        row = _fmt_row(f"ALL {d_label.upper()}", stats["ALL"][d_label])
        if row:
            lines.append(row)

    # --- 16 combos ---
    lines += ["\n## All 16 Weekly×Daily combos (ALL directions)\n", hdr, sep]
    for ws in BX_STATES:
        for ds in BX_STATES:
            key = f"{ws}__{ds}"
            label = f"W({BX_LABELS[ws]}) D({BX_LABELS[ds]})"
            row = _fmt_row(label, stats[key]["all"])
            if row:
                lines.append(row)

    # --- 16 combos LONG only ---
    lines += ["\n## All 16 Weekly×Daily combos (LONG only)\n", hdr, sep]
    for ws in BX_STATES:
        for ds in BX_STATES:
            key = f"{ws}__{ds}"
            label = f"W({BX_LABELS[ws]}) D({BX_LABELS[ds]})"
            row = _fmt_row(label, stats[key]["long"])
            if row:
                lines.append(row)

    # --- 16 combos SHORT only ---
    lines += ["\n## All 16 Weekly×Daily combos (SHORT only)\n", hdr, sep]
    for ws in BX_STATES:
        for ds in BX_STATES:
            key = f"{ws}__{ds}"
            label = f"W({BX_LABELS[ws]}) D({BX_LABELS[ds]})"
            row = _fmt_row(label, stats[key]["short"])
            if row:
                lines.append(row)

    # --- Grouped views ---
    lines += ["\n## Grouped views\n", hdr, sep]
    grouped_keys = [
        ("ALIGNED_STRONG", "Aligned strong"),
        ("COUNTER_STRONG", "Counter strong"),
        ("BOTH_RISING", "Both rising"),
        ("BOTH_FALLING", "Both falling"),
        ("BOTH_POSITIVE", "Both positive"),
        ("BOTH_NEGATIVE", "Both negative"),
    ]
    for key, label in grouped_keys:
        for d_label in ["all", "long", "short"]:
            row = _fmt_row(f"{label} {d_label.upper()}", stats[key][d_label])
            if row:
                lines.append(row)
        lines.append(sep)

    # --- By weekly state ---
    lines += ["\n## By Weekly BX state\n", hdr, sep]
    for ws in BX_STATES:
        for d_label in ["all", "long", "short"]:
            row = _fmt_row(f"W({BX_LABELS[ws]}) {d_label.upper()}", stats[f"W_{ws}"][d_label])
            if row:
                lines.append(row)
        lines.append(sep)

    # --- By daily state ---
    lines += ["\n## By Daily BX state\n", hdr, sep]
    for ds in BX_STATES:
        for d_label in ["all", "long", "short"]:
            row = _fmt_row(f"D({BX_LABELS[ds]}) {d_label.upper()}", stats[f"D_{ds}"][d_label])
            if row:
                lines.append(row)
        lines.append(sep)

    return "\n".join(lines)


def write_results(symbol: str, ema_label: str, trades: pd.DataFrame,
                  stats_pts: dict, regime_stats: dict, out_dir: Path,
                  fast: int, slow: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Trades CSV
    trades_out = trades.copy()
    trades_out["pnl_pct"] = (
        (trades_out["exit_px"] - trades_out["entry_px"])
        / trades_out["entry_px"] * trades_out["direction"] * 100
    )
    trades_out.to_csv(out_dir / "trades.csv", index=False)

    # Stats JSON
    (out_dir / "stats.json").write_text(json.dumps(stats_pts, indent=2, default=str))
    (out_dir / "regime_stats.json").write_text(json.dumps(regime_stats, indent=2))

    # Regime table markdown
    table = format_regime_tables(regime_stats, symbol)
    (out_dir / "regime_table.md").write_text(table, encoding="utf-8")

    # Strategy description
    strategy = dedent(f"""
    # HTF BX Bias + {fast}/{slow} EMA Cross

    **Entry TF:** 15-minute bars (resampled from 1m Databento)
    **Entry signal:** {fast}/{slow} EMA cross (stop-and-reverse)
    **Execution:** next-bar open (strict no-look-ahead)

    **BX formula:** RSI(EMA(close,{BX_L1}) - EMA(close,{BX_L2}), {BX_L3}) - 50
    **BX applied to:** Daily bars (5 PM CT session) and Weekly bars

    **BX states per TF:**
    - P+: BX > 0 and rising (bullish, strengthening)
    - P-: BX > 0 and falling (bullish, weakening)
    - N+: BX < 0 and rising (bearish, recovering)
    - N-: BX < 0 and falling (bearish, strengthening)

    **No look-ahead:** BX from completed bar only (shifted by 1 period)
    """).strip()
    (out_dir / "strategy.md").write_text(strategy, encoding="utf-8")


def write_cross_symbol_readme(all_stats: dict, fast: int, slow: int, out_dir: Path) -> None:
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        f"# HTF BX Bias + {fast}/{slow} EMA Cross — Cross-Symbol Comparison\n",
        f"Run: {ts}",
        f"Entry TF: 15min | Entry EMAs: {fast}/{slow} | BX: RSI(EMA(c,{BX_L1})-EMA(c,{BX_L2}),{BX_L3})-50",
        f"Session: 5 PM CT -> 4 PM CT (CME futures day)",
        f"Execution: next-bar open | HTF BX uses last completed D/W bar\n",
    ]

    hdr = "| Sym | Dir | Trades |  WR%  |      PF |    Exp(%/tr) |    Net(%) |  MaxDD(%) | Net/DD |"
    sep = "|-----|-----|--------|-------|---------|--------------|-----------|-----------|--------|"

    # Show key groupings across all symbols
    sections = [
        ("ALL", "Overall (no filter)"),
        ("P_UP__P_UP", "W(P+) D(P+) -- strongest bull"),
        ("N_DOWN__N_DOWN", "W(N-) D(N-) -- strongest bear"),
        ("ALIGNED_STRONG", "ALIGNED -- longs in W(P+)D(P+), shorts in W(N-)D(N-)"),
        ("COUNTER_STRONG", "COUNTER -- shorts in W(P+)D(P+), longs in W(N-)D(N-)"),
        ("BOTH_RISING", "Both BX rising (any sign)"),
        ("BOTH_FALLING", "Both BX falling (any sign)"),
        ("BOTH_POSITIVE", "Both BX positive (any slope)"),
        ("BOTH_NEGATIVE", "Both BX negative (any slope)"),
    ]

    for regime_key, title in sections:
        lines += [f"\n## {title}\n", hdr, sep]
        for sym in ["ES", "NQ", "GC", "CL"]:
            rs = all_stats.get(sym, {})
            if regime_key not in rs:
                continue
            for d_label in ["all", "long", "short"]:
                d = rs[regime_key][d_label]
                if d["trades"] == 0:
                    continue
                pf = f"{d['profit_factor']:.3f}" if d["profit_factor"] else "-"
                nd = f"{d['net_over_dd']:.1f}x" if d.get("net_over_dd") else "-"
                exp = f"{d['expectancy']:+.5f}%"
                lines.append(
                    f"| {sym} | {d_label.upper():5s} | {d['trades']:>6,} | "
                    f"{d['win_rate']:5.1f}% | {pf:>7s} | {exp:>12s} | "
                    f"{d['net']:+9.2f}% | {d['max_dd']:+9.2f}% | {nd:>6s} |"
                )

    # Full 16-combo table
    lines += ["\n## All 16 regime combos (ALL directions, all symbols)\n"]
    for sym in ["ES", "NQ", "GC", "CL"]:
        rs = all_stats.get(sym, {})
        lines += [f"\n### {sym}\n", hdr, sep]
        for ws in BX_STATES:
            for ds in BX_STATES:
                key = f"{ws}__{ds}"
                if key not in rs:
                    continue
                d = rs[key]["all"]
                if d["trades"] == 0:
                    continue
                label = f"W({BX_LABELS[ws]})D({BX_LABELS[ds]})"
                pf = f"{d['profit_factor']:.3f}" if d["profit_factor"] else "-"
                nd = f"{d['net_over_dd']:.1f}x" if d.get("net_over_dd") else "-"
                exp = f"{d['expectancy']:+.5f}%"
                lines.append(
                    f"| {label:>3s} | ALL   | {d['trades']:>6,} | "
                    f"{d['win_rate']:5.1f}% | {pf:>7s} | {exp:>12s} | "
                    f"{d['net']:+9.2f}% | {d['max_dd']:+9.2f}% | {nd:>6s} |"
                )

    (out_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def run() -> None:
    for fast, slow in ENTRY_PAIRS:
        ema_label = f"ema_{fast}_{slow}"
        setup_name = f"htf_bias_{ema_label}"
        out_root = RESULTS_ROOT / setup_name
        out_root.mkdir(parents=True, exist_ok=True)

        all_regime_stats = {}

        print("=" * 72)
        print(f"HTF BX Bias + {fast}/{slow} EMA Cross  |  15m entry  |  D/W BX({BX_L1},{BX_L2},{BX_L3})")
        print("=" * 72)

        for symbol in POINT_VALUES:
            print(f"\n[{symbol}] loading & resampling ...")
            df_1m = load_1m(symbol)
            bars_15m = resample_to_15m(df_1m)
            print(f"[{symbol}] {len(bars_15m):,} 15m bars")

            # Compute HTF BX
            print(f"[{symbol}] computing daily BX (5 PM CT session) ...")
            daily = resample_daily_session(df_1m)
            daily_bx = compute_bx(daily)
            print(f"[{symbol}] {len(daily)} daily bars, "
                  f"BX range [{daily_bx['bx'].min():.1f}, {daily_bx['bx'].max():.1f}]")

            print(f"[{symbol}] computing weekly BX ...")
            weekly = resample_weekly_session(df_1m)
            weekly_bx = compute_bx(weekly)
            print(f"[{symbol}] {len(weekly)} weekly bars, "
                  f"BX range [{weekly_bx['bx'].min():.1f}, {weekly_bx['bx'].max():.1f}]")

            # Map HTF BX to 15m bars
            print(f"[{symbol}] mapping HTF BX to 15m bars ...")
            bars_15m = map_htf_bx_to_15m(bars_15m, daily_bx, weekly_bx)

            # Regime distribution
            for ws in BX_STATES:
                for ds in BX_STATES:
                    key = f"{ws}__{ds}"
                    cnt = (bars_15m["regime"] == key).sum()
                    if cnt > 0:
                        pct = cnt / len(bars_15m) * 100
                        print(f"[{symbol}]   W({BX_LABELS[ws]}) D({BX_LABELS[ds]}): {cnt:>8,} bars ({pct:4.1f}%)")

            # Compute entry signals
            bars_15m = compute_signals(bars_15m, fast, slow)
            trades = generate_trades(bars_15m)

            if trades.empty:
                print(f"[{symbol}] no trades!")
                continue

            stats_pts = compute_stats_pts(trades, symbol)
            regime_stats = compute_all_stats(trades, symbol)

            write_results(symbol, ema_label, trades, stats_pts, regime_stats,
                         out_root / symbol, fast, slow)

            all_regime_stats[symbol] = regime_stats

            # Compact summary
            print(f"\n[{symbol}] {stats_pts['trades']:,} trades total")
            for rk in ["ALL", "P_UP__P_UP", "N_DOWN__N_DOWN", "ALIGNED_STRONG",
                        "COUNTER_STRONG", "BOTH_RISING", "BOTH_FALLING"]:
                if rk not in regime_stats:
                    continue
                d = regime_stats[rk]["all"]
                if d["trades"] == 0:
                    continue
                pf = f"{d['profit_factor']:.3f}" if d["profit_factor"] else "-"
                print(f"[{symbol}]   {rk:18s}  {d['trades']:>6,} tr  "
                      f"WR {d['win_rate']:5.1f}%  PF {pf:>7s}  "
                      f"Net {d['net']:+8.2f}%  DD {d['max_dd']:+8.2f}%")

        write_cross_symbol_readme(all_regime_stats, fast, slow, out_root)
        print(f"\nResults -> results/{setup_name}/")


if __name__ == "__main__":
    run()
