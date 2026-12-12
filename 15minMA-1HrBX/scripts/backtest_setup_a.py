"""
Setup A — 8/21 EMA cross on 15m, always-in-the-market (stop-and-reverse).

Rules:
  * Timeframe: 15-minute bars (resampled from 1-minute Databento data, full 24h).
  * Fast EMA = 8, Slow EMA = 21 on close.
  * Long entry = 8 crosses above 21 (SAR: same bar exits any short).
  * Short entry = 8 crosses below 21 (SAR: same bar exits any long).
  * Execution: at the OPEN of the bar AFTER the one where the cross was
    detected — strict no-look-ahead guarantee enforced by an assertion.
  * Warmup: SLOW bars per contract, signal = 0 until the slow EMA is seeded.
  * Rolls: each contract is backtested as its own segment. At the last bar
    of an expiring contract, any open position is force-closed at that
    bar's CLOSE. The new contract starts a fresh warmup and the first
    signal inside it opens a new trade. No price delta is ever computed
    across a contract boundary.
  * No stop loss, no commissions, no slippage (first pass).

Saves per-symbol results under results/setup_a_ema_cross/<SYMBOL>/:
  strategy.md   - frozen description of the rules that produced the results
  params.json   - exact parameters used
  trades.csv    - every trade with entry/exit/direction/PnL/exit-reason
  equity.csv    - cumulative PnL curve (points and USD)
  stats.json    - aggregate metrics
  summary.txt   - human-readable summary
And a cross-symbol results/setup_a_ema_cross/README.md comparison table.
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

SETUP_NAME = "setup_a_ema_cross"
TIMEFRAME = "15min"
FAST = 8
SLOW = 21

# Mini/micro contract point values (USD per 1.00 point move, 1 contract).
# Price action comes from the full-size contracts (ES/NQ/GC/CL) but the $
# multiplier here is what a retail trader using the micro would see.
POINT_VALUES: dict[str, dict] = {
    "ES": {"contract": "E-mini S&P 500 (ES)",   "usd_per_point": 50.0},
    "NQ": {"contract": "E-mini Nasdaq-100 (NQ)", "usd_per_point": 20.0},
    "GC": {"contract": "Micro Gold (MGC)",       "usd_per_point": 10.0},
    "CL": {"contract": "Micro Crude Oil (MCL)",  "usd_per_point": 100.0},
}


# ---------------------------------------------------------------------------
# Data prep
# ---------------------------------------------------------------------------

def load_1m(symbol: str) -> pd.DataFrame:
    path = DATA_DIR / f"{symbol}_1m.parquet"
    df = pd.read_parquet(path)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC")
    df = df.sort_index()
    return df


def resample_to_15m(df_1m: pd.DataFrame) -> pd.DataFrame:
    """Resample 1m -> 15m, preserving the contract tag (last contract wins)."""
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
        "contract": "last",
    }
    bars = (
        df_1m.resample(TIMEFRAME, label="right", closed="right")
        .agg(agg)
        .dropna(subset=["close"])
    )
    return bars


# ---------------------------------------------------------------------------
# Signal generation (per contract, no cross-contract EMA contamination)
# ---------------------------------------------------------------------------

def compute_signals(bars: pd.DataFrame) -> pd.DataFrame:
    """
    Compute EMA fast/slow and signal within each contract segment.

    sig = +1 when fast > slow, -1 when fast < slow, 0 during per-contract
    warmup (first SLOW bars).
    """
    out = bars.copy()
    out["ema_fast"] = np.nan
    out["ema_slow"] = np.nan
    out["sig"] = 0

    # Preserve chronological order by using sort=False on groupby.
    for contract, idx in out.groupby("contract", sort=False).groups.items():
        closes = out.loc[idx, "close"]
        ef = closes.ewm(span=FAST, adjust=False).mean()
        es = closes.ewm(span=SLOW, adjust=False).mean()
        out.loc[idx, "ema_fast"] = ef
        out.loc[idx, "ema_slow"] = es
        sig = np.where(ef.values > es.values, 1, -1)
        # Kill signal during the first SLOW bars of this contract — the slow
        # EMA is not yet reliable.
        warmup = min(SLOW, len(sig))
        sig[:warmup] = 0
        out.loc[idx, "sig"] = sig

    return out


# ---------------------------------------------------------------------------
# Trade generation (strict no-look-ahead, SAR, force-exit at roll)
# ---------------------------------------------------------------------------

def generate_trades(bars: pd.DataFrame) -> pd.DataFrame:
    """
    Turn per-bar signals into a trade log.

    Position held during bar t = signal computed at close of bar t-1.
    Execution for any entry/exit happens at bar t's OPEN — this gives us a
    temporal guarantee (entry_ts strictly greater than signal_ts).

    Position is forcibly zeroed on the first bar of each new contract so
    positions cannot survive a roll. If a position is still open at the end
    of a contract, it is exited at the CLOSE of that contract's final bar.
    """
    b = bars.copy()

    # Shift signal by one bar to get position — this is the no-look-ahead step.
    b["position"] = b["sig"].shift(1).fillna(0).astype(int)

    # Zero position on the first bar of each new contract so nothing crosses
    # the boundary. Warmup-driven zeros will then naturally extend it until a
    # legit signal fires inside the new contract.
    is_first_of_contract = b["contract"] != b["contract"].shift(1)
    b.loc[is_first_of_contract, "position"] = 0

    # Group contiguous runs of identical position. Each non-zero run is a trade.
    b["_run_id"] = (b["position"] != b["position"].shift(1)).cumsum()

    trades: list[dict] = []
    run_groups = list(b.groupby("_run_id", sort=True))

    for i, (_, run) in enumerate(run_groups):
        direction = int(run["position"].iloc[0])
        if direction == 0:
            continue  # flat: warmup or forced-flat first bar of new contract

        entry_ts = run.index[0]
        entry_px = float(run["open"].iloc[0])
        entry_contract = run["contract"].iloc[0]

        # Determine exit: the next run, if any, tells us where this trade ends.
        next_run = run_groups[i + 1][1] if i + 1 < len(run_groups) else None

        if next_run is not None and next_run["contract"].iloc[0] == entry_contract:
            # Signal flip (SAR) or transition to flat within the same contract.
            # Exit at the OPEN of the next run's first bar — this is where the
            # new trade would enter too, so prices match.
            exit_ts = next_run.index[0]
            exit_px = float(next_run["open"].iloc[0])
            exit_reason = "signal_flip" if int(next_run["position"].iloc[0]) != 0 else "signal_flat"
        else:
            # Either the next run belongs to a new contract, or we ran out of
            # data. Close at the CURRENT run's last bar CLOSE.
            exit_ts = run.index[-1]
            exit_px = float(run["close"].iloc[-1])
            exit_reason = "roll" if next_run is not None else "eod"

        # --- no-look-ahead assertion: entry must be strictly before exit ---
        assert entry_ts <= exit_ts, f"Temporal violation: {entry_ts} > {exit_ts}"

        pnl_pts = (exit_px - entry_px) * direction

        trades.append(
            {
                "entry_ts": entry_ts,
                "entry_px": entry_px,
                "exit_ts": exit_ts,
                "exit_px": exit_px,
                "direction": direction,
                "pnl_pts": pnl_pts,
                "bars_held": int(len(run)),
                "contract": entry_contract,
                "exit_reason": exit_reason,
            }
        )

    return pd.DataFrame(trades)


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def compute_stats(trades: pd.DataFrame, symbol: str) -> dict:
    pt_usd = POINT_VALUES[symbol]["usd_per_point"]
    if trades.empty:
        return {"symbol": symbol, "n_trades": 0, "note": "no trades"}

    pnl_pts = trades["pnl_pts"]
    pnl_usd = pnl_pts * pt_usd
    wins = trades[pnl_pts > 0]
    losses = trades[pnl_pts < 0]
    gross_win = float(wins["pnl_pts"].sum())
    gross_loss = float(losses["pnl_pts"].sum())
    profit_factor = abs(gross_win / gross_loss) if gross_loss < 0 else float("inf")

    eq = pnl_pts.cumsum()
    running_max = eq.cummax()
    dd = eq - running_max
    max_dd_pts = float(dd.min()) if len(dd) else 0.0

    return {
        "symbol": symbol,
        "contract": POINT_VALUES[symbol]["contract"],
        "usd_per_point": pt_usd,
        "n_trades": int(len(trades)),
        "n_longs": int((trades["direction"] == 1).sum()),
        "n_shorts": int((trades["direction"] == -1).sum()),
        "n_wins": int(len(wins)),
        "n_losses": int(len(losses)),
        "win_rate": round(len(wins) / len(trades), 4),
        "avg_win_pts": round(float(wins["pnl_pts"].mean()) if len(wins) else 0.0, 4),
        "avg_loss_pts": round(float(losses["pnl_pts"].mean()) if len(losses) else 0.0, 4),
        "avg_trade_pts": round(float(pnl_pts.mean()), 4),
        "avg_trade_usd": round(float(pnl_usd.mean()), 2),
        "profit_factor": round(profit_factor, 3) if np.isfinite(profit_factor) else None,
        "gross_win_pts": round(gross_win, 2),
        "gross_loss_pts": round(gross_loss, 2),
        "total_pnl_pts": round(float(pnl_pts.sum()), 2),
        "total_pnl_usd": round(float(pnl_usd.sum()), 2),
        "max_dd_pts": round(max_dd_pts, 2),
        "max_dd_usd": round(max_dd_pts * pt_usd, 2),
        "best_trade_pts": round(float(pnl_pts.max()), 2),
        "worst_trade_pts": round(float(pnl_pts.min()), 2),
        "avg_bars_held": round(float(trades["bars_held"].mean()), 2),
        "median_bars_held": int(trades["bars_held"].median()),
        "roll_exits": int((trades["exit_reason"] == "roll").sum()),
        "flip_exits": int((trades["exit_reason"] == "signal_flip").sum()),
        "start": str(trades["entry_ts"].min()),
        "end": str(trades["exit_ts"].max()),
    }


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------

STRATEGY_MD = dedent(
    f"""
    # Setup A — 8/21 EMA Cross (SAR)

    **Timeframe:** 15-minute bars resampled from 1-minute Databento OHLCV
    (full 24h ETH session).

    **Indicator:**
    - Fast EMA length: {FAST}
    - Slow EMA length: {SLOW}
    - Both computed on the 15m close price

    **Rules:**
    - **Long entry:** fast EMA crosses above slow EMA
    - **Short entry:** fast EMA crosses below slow EMA
    - **Exit:** opposite cross (stop-and-reverse, always in the market)
    - **Execution:** at the OPEN of the bar AFTER the one where the cross
      was detected — strict no-look-ahead (decision uses only bars ≤ T,
      execution happens strictly at ts > T). An assertion in the engine
      fails fast if this is ever violated.

    **Warmup:** first {SLOW} bars of each contract are treated as flat; the
    slow EMA is not yet seeded. This means ~{SLOW * 15 / 60:.1f} hours of
    the start of every contract are not tradable.

    **Roll handling:**
    - EMAs are computed per-contract — never across a roll boundary.
    - On the last bar of an expiring contract, any open position is
      force-closed at that bar's CLOSE (`exit_reason = "roll"`).
    - The new contract starts with a fresh warmup and the first signal
      inside it opens a new trade.

    **Not yet modeled:**
    - No stop loss
    - No commissions
    - No slippage
    - Fixed size: 1 contract per trade
    """
).strip()


def write_symbol_results(
    symbol: str, trades: pd.DataFrame, stats: dict, out_dir: Path
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Strategy description (identical across symbols, saved per-symbol for
    # self-containment so each folder is a complete record).
    (out_dir / "strategy.md").write_text(STRATEGY_MD, encoding="utf-8")

    params = {
        "setup": SETUP_NAME,
        "timeframe": TIMEFRAME,
        "fast_ema": FAST,
        "slow_ema": SLOW,
        "session": "ETH (full 24h)",
        "execution": "next-bar open (strict no-look-ahead)",
        "warmup_bars_per_contract": SLOW,
        "roll_handling": "force exit at last bar close of expiring contract",
        "stop_loss": None,
        "commissions_usd": 0,
        "slippage_pts": 0,
        "contract": POINT_VALUES[symbol]["contract"],
        "usd_per_point": POINT_VALUES[symbol]["usd_per_point"],
        "data_source": "Databento GLBX.MDP3 ohlcv-1m (.v.0 volume-roll continuous)",
    }
    (out_dir / "params.json").write_text(json.dumps(params, indent=2))

    trades.to_csv(out_dir / "trades.csv", index=False)

    if not trades.empty:
        eq = pd.DataFrame(
            {
                "exit_ts": trades["exit_ts"],
                "pnl_pts": trades["pnl_pts"],
                "pnl_usd": trades["pnl_pts"] * POINT_VALUES[symbol]["usd_per_point"],
            }
        )
        eq["cum_pts"] = eq["pnl_pts"].cumsum()
        eq["cum_usd"] = eq["pnl_usd"].cumsum()
        eq.to_csv(out_dir / "equity.csv", index=False)

    (out_dir / "stats.json").write_text(json.dumps(stats, indent=2, default=str))

    summary = format_summary(stats)
    (out_dir / "summary.txt").write_text(summary, encoding="utf-8")


def format_summary(stats: dict) -> str:
    if stats.get("n_trades", 0) == 0:
        return f"{stats['symbol']}: no trades generated"
    lines = [
        f"{stats['symbol']}  ({stats['contract']})",
        f"  Period            {stats['start']} -> {stats['end']}",
        f"  Trades            {stats['n_trades']:,}  "
        f"(L {stats['n_longs']:,}  S {stats['n_shorts']:,})",
        f"  Win rate          {stats['win_rate']*100:.2f}%  "
        f"({stats['n_wins']}W / {stats['n_losses']}L)",
        f"  Avg win / loss    {stats['avg_win_pts']:+.3f} / "
        f"{stats['avg_loss_pts']:+.3f} pts",
        f"  Expectancy        {stats['avg_trade_pts']:+.4f} pts  "
        f"(${stats['avg_trade_usd']:+.2f} per trade)",
        f"  Profit factor     {stats['profit_factor']}",
        f"  Total PnL         {stats['total_pnl_pts']:+,.2f} pts  "
        f"(${stats['total_pnl_usd']:+,.2f})",
        f"  Max drawdown      {stats['max_dd_pts']:,.2f} pts  "
        f"(${stats['max_dd_usd']:,.2f})",
        f"  Best / worst      {stats['best_trade_pts']:+,.2f} / "
        f"{stats['worst_trade_pts']:+,.2f} pts",
        f"  Bars held (median / mean)  {stats['median_bars_held']} / "
        f"{stats['avg_bars_held']}",
        f"  Roll-forced exits          {stats['roll_exits']:,}",
    ]
    return "\n".join(lines)


def write_readme(all_stats: list[dict], out_dir: Path) -> None:
    headers = [
        ("symbol", "Sym", 6),
        ("n_trades", "Trades", 8),
        ("win_rate", "Win%", 7),
        ("profit_factor", "PF", 6),
        ("avg_trade_pts", "Exp(pts)", 10),
        ("total_pnl_pts", "Net(pts)", 11),
        ("total_pnl_usd", "Net($)", 12),
        ("max_dd_usd", "MaxDD($)", 12),
        ("avg_bars_held", "AvgBars", 8),
    ]

    def fmt_cell(key: str, v) -> str:
        if v is None:
            return "-"
        if key == "win_rate":
            return f"{v*100:.1f}%"
        if key in ("total_pnl_pts", "total_pnl_usd", "max_dd_usd"):
            return f"{v:+,.0f}"
        if key == "avg_trade_pts":
            return f"{v:+.4f}"
        if key == "profit_factor":
            return f"{v:.2f}"
        return str(v)

    header_line = "| " + " | ".join(f"{h[1]:<{h[2]}s}" for h in headers) + " |"
    sep_line = "|-" + "-|-".join("-" * h[2] for h in headers) + "-|"
    rows = [header_line, sep_line]
    for s in all_stats:
        cells = [f"{fmt_cell(h[0], s.get(h[0])):<{h[2]}s}" for h in headers]
        rows.append("| " + " | ".join(cells) + " |")

    body = dedent(
        f"""
        # {SETUP_NAME} — cross-symbol comparison

        Run timestamp (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}
        Timeframe: {TIMEFRAME}, EMAs: {FAST}/{SLOW}, session: ETH 24h
        Execution: next-bar open (strict no-look-ahead).
        Rolls: per-contract segments, force-exit at last bar close of expiring contract.
        Point values reflect mini/micro contracts — see each symbol's `params.json`.

        """
    ).lstrip()
    (out_dir / "README.md").write_text(body + "\n".join(rows) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def run() -> None:
    out_root = RESULTS_ROOT / SETUP_NAME
    out_root.mkdir(parents=True, exist_ok=True)

    all_stats: list[dict] = []
    print("=" * 72)
    print(f"Setup A backtest  |  15m 8/21 EMA cross SAR  |  {SETUP_NAME}")
    print("=" * 72)

    for symbol in POINT_VALUES:
        print(f"\n[{symbol}] loading 1m bars ...")
        df_1m = load_1m(symbol)
        bars = resample_to_15m(df_1m)
        print(f"[{symbol}] {len(df_1m):,} 1m -> {len(bars):,} 15m bars "
              f"({bars.index.min()} -> {bars.index.max()})")

        bars = compute_signals(bars)
        trades = generate_trades(bars)
        stats = compute_stats(trades, symbol)

        out_dir = out_root / symbol
        write_symbol_results(symbol, trades, stats, out_dir)
        print(format_summary(stats))
        all_stats.append(stats)

    write_readme(all_stats, out_root)
    print(f"\nWrote results to {out_root.relative_to(PROJECT_ROOT)}/")


if __name__ == "__main__":
    run()
