"""
Generic EMA cross backtest engine (SAR, 15m, strict no-look-ahead).

Usage:
  python scripts/backtest_ema_cross.py --fast 8 --slow 21 --name setup_a_ema_8_21
  python scripts/backtest_ema_cross.py --fast 9 --slow 44 --name setup_a2_ema_9_44

Saves per-symbol results under results/<name>/<SYMBOL>/ and produces all
artifacts: strategy.md, params.json, trades.csv, equity.csv, stats.json,
stats_normalized.json, shorts_by_regime.json, summary.txt, equity_10k.csv.
Also produces results/<name>/README.md with cross-symbol comparison.
"""

from __future__ import annotations

import argparse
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

POINT_VALUES: dict[str, dict] = {
    "ES": {"contract": "Micro E-mini S&P 500 (MES)", "usd_per_point": 5.0},
    "NQ": {"contract": "Micro E-mini Nasdaq-100 (MNQ)", "usd_per_point": 2.0},
    "GC": {"contract": "Micro Gold (MGC)", "usd_per_point": 10.0},
    "CL": {"contract": "Micro Crude Oil (MCL)", "usd_per_point": 100.0},
}


# ---------------------------------------------------------------------------
# Data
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


# ---------------------------------------------------------------------------
# Signals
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


# ---------------------------------------------------------------------------
# Trade generation
# ---------------------------------------------------------------------------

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

        next_run = run_groups[i + 1][1] if i + 1 < len(run_groups) else None
        if next_run is not None and next_run["contract"].iloc[0] == entry_contract:
            exit_ts = next_run.index[0]
            exit_px = float(next_run["open"].iloc[0])
            exit_reason = "signal_flip" if int(next_run["position"].iloc[0]) != 0 else "signal_flat"
        else:
            exit_ts = run.index[-1]
            exit_px = float(run["close"].iloc[-1])
            exit_reason = "roll" if next_run is not None else "eod"

        assert entry_ts <= exit_ts, f"Temporal violation: {entry_ts} > {exit_ts}"
        pnl_pts = (exit_px - entry_px) * direction
        trades.append({
            "entry_ts": entry_ts, "entry_px": entry_px,
            "exit_ts": exit_ts, "exit_px": exit_px,
            "direction": direction, "pnl_pts": pnl_pts,
            "bars_held": int(len(run)), "contract": entry_contract,
            "exit_reason": exit_reason,
        })
    return pd.DataFrame(trades)


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def _base_stats(pnl: pd.Series, label: str = "") -> dict:
    """Compute stats from a series of per-trade PnL values."""
    if pnl.empty:
        return {"n": 0}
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
        "payoff_ratio": round(abs(float(wins.mean()) / float(losses.mean())), 3) if len(losses) and len(wins) else None,
        "net": round(net, 4),
        "max_dd": round(dd, 4),
        "net_over_dd": round(abs(net / dd), 2) if dd != 0 else None,
    }


def compute_stats_pts(trades: pd.DataFrame, symbol: str) -> dict:
    if trades.empty:
        return {"symbol": symbol, "n_trades": 0}
    pt_usd = POINT_VALUES[symbol]["usd_per_point"]
    s = _base_stats(trades["pnl_pts"])
    s["symbol"] = symbol
    s["contract"] = POINT_VALUES[symbol]["contract"]
    s["usd_per_point"] = pt_usd
    s["total_pnl_usd"] = round(s["net"] * pt_usd, 2)
    s["max_dd_usd"] = round(s["max_dd"] * pt_usd, 2)
    s["avg_trade_usd"] = round(s["net"] / s["trades"] * pt_usd, 2) if s["trades"] else 0
    s["avg_bars_held"] = round(float(trades["bars_held"].mean()), 2)
    s["best_trade"] = round(float(trades["pnl_pts"].max()), 2)
    s["worst_trade"] = round(float(trades["pnl_pts"].min()), 2)
    s["n_longs"] = int((trades["direction"] == 1).sum())
    s["n_shorts"] = int((trades["direction"] == -1).sum())
    s["roll_exits"] = int((trades["exit_reason"] == "roll").sum())
    s["start"] = str(trades["entry_ts"].min())
    s["end"] = str(trades["exit_ts"].max())
    return s


def compute_normalized(trades: pd.DataFrame, symbol: str) -> dict:
    """All / long / short stats in % of notional."""
    trades = trades.copy()
    trades["pnl_pct"] = (
        (trades["exit_px"] - trades["entry_px"])
        / trades["entry_px"] * trades["direction"] * 100
    )
    result = {}
    for label, filt in [("all", slice(None)), ("long", trades["direction"] == 1), ("short", trades["direction"] == -1)]:
        sub = trades.loc[filt] if isinstance(filt, pd.Series) else trades
        result[label] = _base_stats(sub["pnl_pct"])
    return result


def compute_regime_shorts(trades: pd.DataFrame, symbol: str) -> dict:
    """Shorts broken down by market regime (drawdown from ATH on daily)."""
    df_1m = pd.read_parquet(DATA_DIR / f"{symbol}_1m.parquet")
    daily = df_1m.resample("1D").agg({"close": "last"}).dropna()
    daily["peak"] = daily["close"].cummax()
    daily["dd_pct"] = (daily["close"] - daily["peak"]) / daily["peak"] * 100
    daily["regime"] = pd.cut(
        daily["dd_pct"], bins=[-100, -20, -10, -5, 0.01],
        labels=["Bear (>20%)", "Correction (10-20%)", "Pullback (5-10%)", "Bull (<5%)"],
    )

    trades = trades.copy()
    trades["pnl_pct"] = (
        (trades["exit_px"] - trades["entry_px"])
        / trades["entry_px"] * trades["direction"] * 100
    )
    trades["entry_date"] = pd.to_datetime(trades["entry_ts"]).dt.normalize().dt.tz_localize(None)
    dr = daily[["regime", "dd_pct"]].copy()
    dr.index = dr.index.tz_localize(None)
    trades = trades.merge(dr, left_on="entry_date", right_index=True, how="left")

    shorts = trades[trades["direction"] == -1]
    result = {"all_shorts": _base_stats(shorts["pnl_pct"])}
    for regime in ["Bull (<5%)", "Pullback (5-10%)", "Correction (10-20%)", "Bear (>20%)"]:
        sub = shorts[shorts["regime"] == regime]
        result[regime] = _base_stats(sub["pnl_pct"]) if len(sub) else {"n": 0}
    down = shorts[shorts["regime"] != "Bull (<5%)"]
    result["All Down (>5% off)"] = _base_stats(down["pnl_pct"])
    return result


def simulate_10k(trades: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Simulate a $10K account trading 1 micro contract."""
    pt_usd = POINT_VALUES[symbol]["usd_per_point"]
    eq = pd.DataFrame({
        "exit_ts": trades["exit_ts"],
        "pnl_pts": trades["pnl_pts"],
        "pnl_usd": trades["pnl_pts"] * pt_usd,
    })
    eq["cum_usd"] = eq["pnl_usd"].cumsum()
    eq["equity"] = 10000.0 + eq["cum_usd"]
    eq["peak"] = eq["equity"].cummax()
    eq["dd_usd"] = eq["equity"] - eq["peak"]
    eq["dd_pct"] = eq["dd_usd"] / eq["peak"] * 100
    return eq


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------

def make_strategy_md(fast: int, slow: int, setup_name: str) -> str:
    return dedent(f"""
    # {setup_name} — {fast}/{slow} EMA Cross (SAR)

    **Timeframe:** 15-minute bars resampled from 1-minute Databento OHLCV
    (full 24h ETH session).

    **Indicator:**
    - Fast EMA length: {fast}
    - Slow EMA length: {slow}
    - Both computed on the 15m close price

    **Rules:**
    - **Long entry:** fast EMA crosses above slow EMA
    - **Short entry:** fast EMA crosses below slow EMA
    - **Exit:** opposite cross (stop-and-reverse, always in the market)
    - **Execution:** at the OPEN of the bar AFTER the one where the cross
      was detected — strict no-look-ahead (decision uses only bars <= T,
      execution happens strictly at ts > T).

    **Warmup:** first {slow} bars of each contract are treated as flat.

    **Roll handling:**
    - EMAs computed per-contract — never across a roll boundary.
    - On the last bar of an expiring contract, any open position is
      force-closed at that bar's CLOSE.
    - The new contract starts fresh warmup.

    **Not yet modeled:**
    - No stop loss
    - No commissions
    - No slippage
    - Fixed size: 1 micro contract per trade
    """).strip()


def write_symbol_results(
    symbol: str, trades: pd.DataFrame, stats_pts: dict,
    stats_norm: dict, regime: dict, eq_10k: pd.DataFrame,
    fast: int, slow: int, setup_name: str, out_dir: Path,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "strategy.md").write_text(
        make_strategy_md(fast, slow, setup_name), encoding="utf-8"
    )

    params = {
        "setup": setup_name, "timeframe": TIMEFRAME,
        "fast_ema": fast, "slow_ema": slow,
        "session": "ETH (full 24h)",
        "execution": "next-bar open (strict no-look-ahead)",
        "warmup_bars_per_contract": slow,
        "roll_handling": "force exit at last bar close of expiring contract",
        "stop_loss": None, "commissions_usd": 0, "slippage_pts": 0,
        "contract": POINT_VALUES[symbol]["contract"],
        "usd_per_point": POINT_VALUES[symbol]["usd_per_point"],
        "data_source": "Databento GLBX.MDP3 ohlcv-1m (.v.0 volume-roll continuous)",
    }
    (out_dir / "params.json").write_text(json.dumps(params, indent=2))

    trades_out = trades.copy()
    trades_out["pnl_pct"] = (
        (trades_out["exit_px"] - trades_out["entry_px"])
        / trades_out["entry_px"] * trades_out["direction"] * 100
    )
    trades_out.to_csv(out_dir / "trades.csv", index=False)

    (out_dir / "stats.json").write_text(json.dumps(stats_pts, indent=2, default=str))
    (out_dir / "stats_normalized.json").write_text(json.dumps(stats_norm, indent=2))
    (out_dir / "shorts_by_regime.json").write_text(json.dumps(regime, indent=2))

    if not eq_10k.empty:
        eq_10k.to_csv(out_dir / "equity_10k.csv", index=False)

    # equity curve (trade-by-trade)
    if not trades.empty:
        eq_pts = pd.DataFrame({
            "exit_ts": trades["exit_ts"],
            "pnl_pts": trades["pnl_pts"],
            "pnl_usd": trades["pnl_pts"] * POINT_VALUES[symbol]["usd_per_point"],
        })
        eq_pts["cum_pts"] = eq_pts["pnl_pts"].cumsum()
        eq_pts["cum_usd"] = eq_pts["pnl_usd"].cumsum()
        eq_pts.to_csv(out_dir / "equity.csv", index=False)

    summary = format_summary(stats_pts, stats_norm, eq_10k)
    (out_dir / "summary.txt").write_text(summary, encoding="utf-8")


def format_summary(stats_pts: dict, stats_norm: dict, eq_10k: pd.DataFrame) -> str:
    if stats_pts.get("trades", 0) == 0:
        return f"{stats_pts.get('symbol', '?')}: no trades"
    s = stats_pts
    n = stats_norm
    lines = [
        f"{s['symbol']}  ({s['contract']})",
        f"  Period            {s['start']} -> {s['end']}",
        f"  Trades            {s['trades']:,}  (L {s['n_longs']:,}  S {s['n_shorts']:,})",
        f"  Win rate          {s['win_rate']:.2f}%  ({s['n_wins']}W / {s['n_losses']}L)",
        f"  Profit factor     {s['profit_factor']}",
        f"  Avg trade         {s['net']/s['trades']:+.4f} pts  (${s['avg_trade_usd']:+.2f})",
        f"  Total PnL         {s['net']:+,.2f} pts  (${s['total_pnl_usd']:+,.2f})",
        f"  Max drawdown      {s['max_dd']:,.2f} pts  (${s['max_dd_usd']:,.2f})",
        f"  Best / worst      {s['best_trade']:+,.2f} / {s['worst_trade']:+,.2f} pts",
        f"  Avg bars held     {s['avg_bars_held']}",
        f"  Roll-forced exits {s['roll_exits']:,}",
        "",
        f"  Normalized (% notional):",
        f"    ALL:   WR {n['all']['win_rate']:.1f}%  PF {n['all']['profit_factor']}  Net {n['all']['net']:+.2f}%  MaxDD {n['all']['max_dd']:+.2f}%",
        f"    LONG:  WR {n['long']['win_rate']:.1f}%  PF {n['long']['profit_factor']}  Net {n['long']['net']:+.2f}%",
        f"    SHORT: WR {n['short']['win_rate']:.1f}%  PF {n['short']['profit_factor']}  Net {n['short']['net']:+.2f}%",
    ]
    if not eq_10k.empty:
        final = eq_10k["equity"].iloc[-1]
        dd = eq_10k["dd_usd"].min()
        lines += [
            "",
            f"  $10K sim (1 micro): final ${final:,.0f}  maxDD ${dd:,.0f}",
        ]
    return "\n".join(lines)


def write_readme(
    all_stats: list[dict], all_norm: dict, all_10k: dict,
    fast: int, slow: int, setup_name: str, out_dir: Path,
) -> None:
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    body = dedent(f"""
    # {setup_name} — cross-symbol comparison

    Run: {ts}  |  TF: {TIMEFRAME}  |  EMAs: {fast}/{slow}  |  Session: ETH 24h
    Execution: next-bar open (strict no-look-ahead)
    Rolls: per-contract, force-exit at last bar close
    All $ values use micro contracts (MES/MNQ/MGC/MCL)

    ## Raw stats (1 micro contract)

    | Sym | $/pt | Trades | WR% | PF | Net(pts) | Net($) | MaxDD($) | AvgBars |
    |-----|------|--------|-----|-----|----------|--------|----------|---------|
    """).lstrip()
    for s in all_stats:
        body += f"| {s['symbol']} | ${s['usd_per_point']:.0f} | {s['trades']:,} | {s['win_rate']:.1f}% | {s['profit_factor']} | {s['net']:+,.0f} | ${s['total_pnl_usd']:+,.0f} | ${s['max_dd_usd']:,.0f} | {s['avg_bars_held']} |\n"

    body += f"\n## Normalized (% return on notional)\n\n"
    body += "| Sym | Dir | Trades | WR% | PF | Net(%) | MaxDD(%) | Net/DD |\n"
    body += "|-----|-----|--------|-----|-----|--------|----------|--------|\n"
    for sym in ["ES", "NQ", "GC", "CL"]:
        n = all_norm[sym]
        for label in ["all", "long", "short"]:
            d = n[label]
            if d.get("trades", 0) == 0:
                continue
            nd = d["net_over_dd"] if d.get("net_over_dd") else "-"
            body += f"| {sym} | {label.upper()} | {d['trades']:,} | {d['win_rate']:.1f}% | {d['profit_factor']} | {d['net']:+.2f}% | {d['max_dd']:+.2f}% | {nd} |\n"

    body += f"\n## $10K equity sim (1 micro)\n\n"
    body += "| Sym | Start | Final | PnL | MaxDD | MaxDD% | Lowest |\n"
    body += "|-----|-------|-------|-----|-------|--------|--------|\n"
    for sym in ["ES", "NQ", "GC", "CL"]:
        eq = all_10k[sym]
        if eq.empty:
            continue
        final = eq["equity"].iloc[-1]
        pnl = final - 10000
        dd = eq["dd_usd"].min()
        ddp = eq["dd_pct"].min()
        low = eq["equity"].min()
        body += f"| {sym} | $10,000 | ${final:,.0f} | ${pnl:+,.0f} | ${dd:,.0f} | {ddp:.1f}% | ${low:,.0f} |\n"

    (out_dir / "README.md").write_text(body, encoding="utf-8")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def run(fast: int, slow: int, setup_name: str) -> None:
    out_root = RESULTS_ROOT / setup_name
    out_root.mkdir(parents=True, exist_ok=True)

    all_stats = []
    all_norm = {}
    all_10k = {}

    print("=" * 72)
    print(f"{setup_name}  |  15m {fast}/{slow} EMA cross SAR")
    print("=" * 72)

    for symbol in POINT_VALUES:
        print(f"\n[{symbol}] loading & resampling ...")
        df_1m = load_1m(symbol)
        bars = resample_to_15m(df_1m)
        print(f"[{symbol}] {len(bars):,} 15m bars")

        bars = compute_signals(bars, fast, slow)
        trades = generate_trades(bars)

        stats_pts = compute_stats_pts(trades, symbol)
        stats_norm = compute_normalized(trades, symbol)
        regime = compute_regime_shorts(trades, symbol)
        eq_10k = simulate_10k(trades, symbol)

        write_symbol_results(
            symbol, trades, stats_pts, stats_norm, regime, eq_10k,
            fast, slow, setup_name, out_root / symbol,
        )

        all_stats.append(stats_pts)
        all_norm[symbol] = stats_norm
        all_10k[symbol] = eq_10k

        # Print compact summary
        n = stats_norm
        print(f"[{symbol}] {stats_pts['trades']:,} trades  "
              f"WR {stats_pts['win_rate']:.1f}%  PF {stats_pts['profit_factor']}  "
              f"Net(%) {n['all']['net']:+.2f}%  "
              f"L {n['long']['net']:+.2f}%  S {n['short']['net']:+.2f}%  "
              f"$10K->{eq_10k['equity'].iloc[-1]:,.0f}")

    write_readme(all_stats, all_norm, all_10k, fast, slow, setup_name, out_root)
    print(f"\nResults -> {out_root.relative_to(PROJECT_ROOT)}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fast", type=int, required=True, help="Fast EMA length")
    parser.add_argument("--slow", type=int, required=True, help="Slow EMA length")
    parser.add_argument("--name", type=str, required=True, help="Setup name for results folder")
    args = parser.parse_args()
    run(args.fast, args.slow, args.name)
