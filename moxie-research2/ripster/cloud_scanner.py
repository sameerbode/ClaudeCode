"""
Cloud Magnet Scanner

Scans for symbols where price is near/inside the 1H cloud (34/50 EMA of HL2).
Filters by options expiry: 0DTE, MWF, or WEEKLY only.

Usage:
  python cloud_scanner.py [--near_pct 2.0] [--universe all]
"""
import sys
import os
import argparse
import time
from datetime import date, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8")
os.environ["PYTHONIOENCODING"] = "utf-8"

import yfinance as yf
import pandas as pd
import numpy as np


# ─── Symbol Universe ───
SYMBOLS_DIR = Path(os.path.dirname(__file__)).parent.parent / "Symbols"


def load_all_symbols():
    """Load all unique symbols from Symbols directory."""
    symbols = set()
    if not SYMBOLS_DIR.exists():
        return []
    for f in SYMBOLS_DIR.glob("*.txt"):
        for line in f.read_text().splitlines():
            sym = line.strip().upper()
            if sym and not sym.startswith("#"):
                symbols.add(sym)
    return sorted(symbols)


# ─── Options Expiry Classification ───
def classify_options_expiry(ticker):
    """Classify options expiry: 0DTE, MWF, WEEKLY, MONTHLY, or NONE."""
    try:
        t = yf.Ticker(ticker)
        expirations = t.options
        if not expirations:
            return "NONE"

        today = date.today()
        near = []
        for exp_str in expirations:
            try:
                exp_date = date.fromisoformat(exp_str)
                days_out = (exp_date - today).days
                if 0 <= days_out <= 30:
                    near.append(exp_date)
            except ValueError:
                continue

        if len(near) == 0:
            return "MONTHLY"

        weekdays = set(d.weekday() for d in near)
        nearest_week = [d for d in near if (d - today).days <= 7]
        nearest_wd = set(d.weekday() for d in nearest_week)

        weeks = {}
        for d in near:
            wk = d.isocalendar()[1]
            weeks.setdefault(wk, []).append(d)

        if len(weekdays) >= 4:
            return "0DTE"
        elif len(nearest_wd) >= 2 or len(weekdays) >= 3:
            return "MWF"
        elif len(near) >= 3 and len(weeks) >= 3:
            return "WEEKLY"
        else:
            return "MONTHLY"
    except Exception:
        return "NONE"


# ─── Cloud Calculation ───
def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()


def check_cloud_proximity(ticker, near_pct=2.0):
    """Check if price is near/inside the 1H cloud (34/50 EMA of HL2).

    Returns dict with cloud info or None if not near cloud.
    """
    try:
        t = yf.Ticker(ticker)

        # Get 1H data for cloud calculation
        df1h = t.history(period="60d", interval="1h", prepost=True)
        if df1h.empty or len(df1h) < 50:
            return None

        # Get 5min data to map cloud onto
        df5 = t.history(period="5d", interval="5m", prepost=True)
        if df5.empty or len(df5) < 10:
            return None

        # 1H cloud: 34/50 EMA of HL2
        hl2 = (df1h["High"] + df1h["Low"]) / 2
        df1h["c1_fast"] = ema(hl2, 34)
        df1h["c1_slow"] = ema(hl2, 50)

        # Map 1H cloud onto 5min via forward-fill
        cloud1h = df1h[["c1_fast", "c1_slow"]].copy()
        if cloud1h.index.tz != df5.index.tz:
            cloud1h.index = cloud1h.index.tz_convert(df5.index.tz)
        df5 = df5.join(cloud1h, how="left")
        df5[["c1_fast", "c1_slow"]] = df5[["c1_fast", "c1_slow"]].ffill()

        # Latest 5min bar values
        last = df5.iloc[-1]
        if pd.isna(last["c1_fast"]):
            return None

        price = float(last["Close"])
        cloud_top = float(max(last["c1_fast"], last["c1_slow"]))
        cloud_bot = float(min(last["c1_fast"], last["c1_slow"]))
        cloud_mid = (cloud_top + cloud_bot) / 2

        # Determine position relative to cloud
        if cloud_bot <= price <= cloud_top:
            position = "INSIDE"
            dist_pct = 0.0
        elif price > cloud_top:
            position = "ABOVE"
            dist_pct = ((price - cloud_top) / price) * 100
        else:
            position = "BELOW"
            dist_pct = ((cloud_bot - price) / price) * 100

        # Cloud trend: is fast EMA above slow? (green cloud)
        cloud_trend = "BULL" if last["c1_fast"] >= last["c1_slow"] else "BEAR"

        # Filter: must be near cloud (inside or within near_pct)
        if position == "INSIDE" or dist_pct <= near_pct:
            return {
                "ticker": ticker,
                "price": price,
                "cloud_top": cloud_top,
                "cloud_bot": cloud_bot,
                "position": position,
                "dist_pct": round(dist_pct, 2),
                "cloud_trend": cloud_trend,
                "cloud_width_pct": round((cloud_top - cloud_bot) / cloud_mid * 100, 2),
            }
        return None
    except Exception as e:
        return None


def scan_one(ticker, near_pct):
    """Scan one ticker: check options expiry + cloud proximity."""
    expiry = classify_options_expiry(ticker)
    if expiry not in ("0DTE", "MWF", "WEEKLY"):
        return None

    cloud = check_cloud_proximity(ticker, near_pct)
    if cloud is None:
        return None

    cloud["expiry"] = expiry
    return cloud


def main():
    parser = argparse.ArgumentParser(description="Cloud Magnet Scanner")
    parser.add_argument("--near_pct", type=float, default=2.0,
                        help="Max distance from cloud %% (default: 2.0)")
    parser.add_argument("--universe", type=str, default="all",
                        help="Symbol universe: all, or filename from Symbols/")
    parser.add_argument("--workers", type=int, default=8,
                        help="Parallel workers (default: 8)")
    args = parser.parse_args()

    # Load symbols
    if args.universe == "all":
        symbols = load_all_symbols()
    else:
        f = SYMBOLS_DIR / args.universe
        if f.exists():
            symbols = [l.strip().upper() for l in f.read_text().splitlines() if l.strip()]
        else:
            print(f"File not found: {f}")
            return

    print(f"Cloud Magnet Scanner")
    print(f"  Universe: {len(symbols)} symbols")
    print(f"  Near cloud threshold: {args.near_pct}%")
    print(f"  Filtering: 0DTE + MWF + WEEKLY expiry only")
    print(f"  Scanning...\n")

    results = []
    done = 0
    start = time.time()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(scan_one, sym, args.near_pct): sym for sym in symbols}
        for fut in as_completed(futures):
            done += 1
            sym = futures[fut]
            if done % 50 == 0 or done == len(symbols):
                elapsed = time.time() - start
                print(f"  Progress: {done}/{len(symbols)} ({elapsed:.0f}s)", end="\r")
            try:
                result = fut.result()
                if result:
                    results.append(result)
            except Exception:
                pass

    elapsed = time.time() - start
    print(f"\n\nDone in {elapsed:.0f}s — {len(results)} matches\n")

    if not results:
        print("No symbols found near cloud.")
        return

    # Sort: INSIDE first, then by distance
    pos_order = {"INSIDE": 0, "ABOVE": 1, "BELOW": 2}
    results.sort(key=lambda r: (pos_order.get(r["position"], 9), r["dist_pct"]))

    # Print results
    print(f"{'Ticker':>8s}  {'Price':>8s}  {'Cloud':>18s}  {'Position':>8s}  {'Dist%':>6s}  {'Trend':>5s}  {'Width%':>7s}  {'Expiry':>6s}")
    print("-" * 85)

    for r in results:
        print(
            f"{r['ticker']:>8s}  "
            f"${r['price']:>7.2f}  "
            f"{r['cloud_bot']:.2f}-{r['cloud_top']:.2f}  "
            f"{r['position']:>8s}  "
            f"{r['dist_pct']:>5.1f}%  "
            f"{r['cloud_trend']:>5s}  "
            f"{r['cloud_width_pct']:>6.1f}%  "
            f"{r['expiry']:>6s}"
        )

    # Summary
    inside = [r for r in results if r["position"] == "INSIDE"]
    above = [r for r in results if r["position"] == "ABOVE"]
    below = [r for r in results if r["position"] == "BELOW"]
    print(f"\nSummary: {len(inside)} INSIDE, {len(above)} ABOVE, {len(below)} BELOW")

    by_expiry = {}
    for r in results:
        by_expiry.setdefault(r["expiry"], []).append(r)
    for exp, items in sorted(by_expiry.items()):
        print(f"  {exp}: {len(items)} symbols")


if __name__ == "__main__":
    main()
