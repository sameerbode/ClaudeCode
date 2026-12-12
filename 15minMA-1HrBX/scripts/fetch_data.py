"""
Pull 1m OHLCV historical data from Databento for ES/NQ/GC/CL.

For each symbol:
  - Resolve all continuous-contract roll windows over the full date range
  - Pull OHLCV-1m bars (full 24h session) in one request
  - Save bars to data/{ROOT}_1m.parquet
  - Save the roll schedule to data/{ROOT}_rolls.csv
  - Tag each bar with the underlying contract symbol (e.g. ESM6) so we
    always know which contract produced each bar

The script updates credit_ledger.json with the actual cost from
metadata.get_cost (called pre-pull, free) and prints the remaining credit
after each pull. Re-running is safe: existing files are skipped unless
--force is passed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
LEDGER_PATH = PROJECT_ROOT / "credit_ledger.json"

DATASET = "GLBX.MDP3"
SCHEMA = "ohlcv-1m"
STYPE_IN = "continuous"

# Volume-roll continuous contracts; see estimate_cost.py for the rationale.
SYMBOLS = {
    "ES": "ES.v.0",
    "NQ": "NQ.v.0",
    "GC": "GC.v.0",
    "CL": "CL.v.0",
}

START = "2016-04-11"
END = "2026-04-11"


def load_ledger() -> dict:
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text())
    return {"initial_credit": 125.0, "spent": 0.0, "pulls": []}


def save_ledger(ledger: dict) -> None:
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2))


def remaining(ledger: dict) -> float:
    return ledger["initial_credit"] - ledger["spent"]


def resolve_rolls(
    client: db.Historical, continuous_symbol: str, start: str, end: str
) -> pd.DataFrame:
    """
    Return a DataFrame of roll windows for a continuous symbol:
        columns: d0 (start date), d1 (end date), instrument_id, raw_symbol
    Each row is one underlying contract's tenure as the active front month.
    """
    res = client.symbology.resolve(
        dataset=DATASET,
        symbols=[continuous_symbol],
        stype_in="continuous",
        stype_out="instrument_id",
        start_date=start,
        end_date=end,
    )
    mappings = res.get("result", {}).get(continuous_symbol, [])

    rows = []
    for m in mappings:
        iid = str(m["s"])
        # Per-window reverse lookup to avoid instrument_id reuse across contracts.
        rev = client.symbology.resolve(
            dataset=DATASET,
            symbols=[iid],
            stype_in="instrument_id",
            stype_out="raw_symbol",
            start_date=m["d0"],
            end_date=m["d1"],
        )
        recs = rev.get("result", {}).get(iid, [])
        raw = recs[0]["s"] if recs else "?"
        rows.append(
            {"d0": m["d0"], "d1": m["d1"], "instrument_id": int(iid), "raw_symbol": raw}
        )
    return pd.DataFrame(rows)


def tag_bars_with_contract(bars: pd.DataFrame, rolls: pd.DataFrame) -> pd.DataFrame:
    """Attach the underlying contract symbol (ESM6, etc.) to each OHLCV bar.

    Uses searchsorted on the roll-window start dates so we don't care what
    datetime precision the bar index uses (Databento uses us; roll timestamps
    are ns). For each bar ts, the active contract is the one whose window has
    the rightmost d0 <= ts.
    """
    if bars.empty:
        bars = bars.copy()
        bars["contract"] = pd.Series(dtype="string")
        return bars

    rolls = rolls.sort_values("d0").reset_index(drop=True)
    d0_ns = (
        pd.to_datetime(rolls["d0"].to_numpy(), utc=True)
        .astype("datetime64[ns, UTC]")
        .astype("int64")
    )

    ts_index = bars.index.get_level_values(0) if bars.index.nlevels > 1 else bars.index
    if ts_index.tz is None:
        ts_index = ts_index.tz_localize("UTC")
    ts_ns = pd.DatetimeIndex(ts_index).astype("datetime64[ns, UTC]").astype("int64")

    idx = np.searchsorted(d0_ns, ts_ns, side="right") - 1
    idx = np.clip(idx, 0, len(rolls) - 1)

    bars = bars.copy()
    bars["contract"] = rolls["raw_symbol"].to_numpy()[idx]
    return bars


def estimate_and_fetch(
    client: db.Historical, root: str, continuous: str, force: bool
) -> tuple[float, int, int]:
    """Fetch data for one symbol. Returns (cost, bar_count, roll_count)."""
    out_bars = DATA_DIR / f"{root}_1m.parquet"
    out_rolls = DATA_DIR / f"{root}_rolls.csv"

    if out_bars.exists() and not force:
        print(f"  [{root}] {out_bars.name} exists — skipping (use --force to re-pull)")
        df = pd.read_parquet(out_bars)
        return 0.0, len(df), 0

    print(f"  [{root}] resolving roll schedule ...")
    rolls = resolve_rolls(client, continuous, START, END)
    rolls.to_csv(out_rolls, index=False)
    print(f"  [{root}] {len(rolls)} roll windows saved -> {out_rolls.name}")

    cost = float(
        client.metadata.get_cost(
            dataset=DATASET,
            symbols=[continuous],
            stype_in=STYPE_IN,
            schema=SCHEMA,
            start=START,
            end=END,
        )
    )
    print(f"  [{root}] estimated cost: ${cost:.4f} — pulling bars ...")

    store = client.timeseries.get_range(
        dataset=DATASET,
        symbols=[continuous],
        stype_in=STYPE_IN,
        schema=SCHEMA,
        start=START,
        end=END,
    )
    df = store.to_df()
    df = tag_bars_with_contract(df, rolls)

    # Keep only useful columns and cast nicely.
    keep = ["open", "high", "low", "close", "volume", "contract"]
    df = df[keep]
    df.index.name = "ts_event"

    df.to_parquet(out_bars, compression="zstd")
    print(
        f"  [{root}] saved {len(df):,} bars -> {out_bars.name} "
        f"({out_bars.stat().st_size/1e6:.1f} MB)"
    )
    return cost, len(df), len(rolls)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force", action="store_true", help="Re-pull even if parquet exists"
    )
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.environ["DATABENTO_API_KEY"]
    client = db.Historical(api_key)

    DATA_DIR.mkdir(exist_ok=True)
    ledger = load_ledger()

    print("=" * 72)
    print(f"Databento fetch  |  {DATASET}  |  {SCHEMA}  |  {START} -> {END}")
    print(f"Credit remaining (local ledger): ${remaining(ledger):.4f}")
    print("=" * 72)

    run_total = 0.0
    for root, continuous in SYMBOLS.items():
        try:
            cost, bars, rolls_ct = estimate_and_fetch(
                client, root, continuous, args.force
            )
        except Exception as exc:
            print(f"  [{root}] FAILED: {exc}")
            continue
        run_total += cost
        if cost > 0:
            ledger["spent"] += cost
            ledger["pulls"].append(
                {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "symbol": continuous,
                    "schema": SCHEMA,
                    "start": START,
                    "end": END,
                    "cost": cost,
                    "bars": bars,
                    "rolls": rolls_ct,
                }
            )
            save_ledger(ledger)

    print("-" * 72)
    print(f"Run total cost: ${run_total:.4f}")
    print(
        f"Credit remaining (local ledger): ${remaining(ledger):.4f} "
        f"of ${ledger['initial_credit']:.2f}"
    )
    print(
        "NOTE: Databento has no balance API. Verify against dashboard at "
        "https://databento.com/portal/usage if exact accounting matters."
    )


if __name__ == "__main__":
    main()
