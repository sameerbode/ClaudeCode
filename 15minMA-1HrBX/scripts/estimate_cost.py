"""
Estimate Databento cost for pulling 1m OHLCV data across ES/NQ/GC/CL.

Prints per-symbol cost, total cost, billable bytes, record count, and the
current locally-tracked credit balance (credit_ledger.json). Read-only:
this script makes only metadata.* calls which are free.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import databento as db
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LEDGER_PATH = PROJECT_ROOT / "credit_ledger.json"

DATASET = "GLBX.MDP3"
SCHEMA = "ohlcv-1m"
STYPE_IN = "continuous"
# Use .v.0 (volume roll) — `.c.0` returns 0 bars for GC on GLBX because that
# variant relies on open-interest data that isn't available for gold. Volume
# roll is also the standard choice for backtesting since it mirrors how active
# traders rotate into the new front month.
SYMBOLS = ["ES.v.0", "NQ.v.0", "GC.v.0", "CL.v.0"]

# 10 years back from today (UTC-safe rough window; Databento handles exact)
START = "2016-04-11"
END = "2026-04-11"

INITIAL_CREDIT = 125.0


def load_ledger() -> dict:
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text())
    return {"initial_credit": INITIAL_CREDIT, "spent": 0.0, "pulls": []}


def remaining(ledger: dict) -> float:
    return ledger["initial_credit"] - ledger["spent"]


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.environ["DATABENTO_API_KEY"]
    client = db.Historical(api_key)

    ledger = load_ledger()

    print("=" * 70)
    print(f"Databento cost estimate  |  {DATASET}  |  {SCHEMA}")
    print(f"Range: {START} -> {END}")
    print("=" * 70)

    results = []
    total_cost = 0.0
    total_bytes = 0
    total_records = 0

    for sym in SYMBOLS:
        cost = client.metadata.get_cost(
            dataset=DATASET,
            symbols=[sym],
            stype_in=STYPE_IN,
            schema=SCHEMA,
            start=START,
            end=END,
        )
        billable = client.metadata.get_billable_size(
            dataset=DATASET,
            symbols=[sym],
            stype_in=STYPE_IN,
            schema=SCHEMA,
            start=START,
            end=END,
        )
        records = client.metadata.get_record_count(
            dataset=DATASET,
            symbols=[sym],
            stype_in=STYPE_IN,
            schema=SCHEMA,
            start=START,
            end=END,
        )

        results.append((sym, cost, billable, records))
        total_cost += float(cost)
        total_bytes += int(billable)
        total_records += int(records)

        print(
            f"  {sym:<10s}  ${float(cost):>7.4f}   "
            f"{int(billable)/1e6:>7.1f} MB   "
            f"{int(records):>10,d} bars"
        )

    print("-" * 70)
    print(
        f"  {'TOTAL':<10s}  ${total_cost:>7.4f}   "
        f"{total_bytes/1e6:>7.1f} MB   {total_records:>10,d} bars"
    )
    print()
    print(f"Locally tracked credit remaining: ${remaining(ledger):.4f} "
          f"(of ${ledger['initial_credit']:.2f} initial)")
    print(f"After pull, remaining would be:   ${remaining(ledger) - total_cost:.4f}")
    print()
    print("NOTE: Databento does not expose a balance API. "
          "Actual balance must be verified in the dashboard.")
    print("      scripts/fetch_data.py will decrement this ledger on each pull.")


if __name__ == "__main__":
    main()
