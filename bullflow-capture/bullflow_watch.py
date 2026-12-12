"""Periodic heatmap capture. Keeps one browser open, loops the watchlist every N minutes.

Saves to C:\\gex\\{date}\\{HHMM}\\{ticker}.png so each tick is a sibling folder
you can diff/scroll through later.

Usage:
    python bullflow_watch.py                    # 5-min interval, headless
    python bullflow_watch.py --interval 2       # 2-min interval
    python bullflow_watch.py --no-headless      # watch what it does

Stop with Ctrl+C.
"""
import argparse
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from bullflow_capture import (
    PROFILE_DIR,
    BULLFLOW_URL,
    OUTPUT_ROOT,
    load_watchlist,
    ensure_profile,
    set_cyan_scheme,
    switch_ticker,
    capture,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=5, help="minutes between captures (default 5)")
    parser.add_argument("--no-headless", action="store_true", help="show the browser window")
    parser.add_argument("--ticker", type=str, help="single ticker instead of the watchlist")
    args = parser.parse_args()

    ensure_profile()
    tickers = [args.ticker.upper()] if args.ticker else load_watchlist()
    interval_seconds = args.interval * 60

    print(f"Watching {len(tickers)} ticker(s) every {args.interval} min. Ctrl+C to stop.")
    print(f"Output root: {OUTPUT_ROOT}")

    stop_requested = False

    def _handle_sigint(signum, frame):
        nonlocal stop_requested
        stop_requested = True
        print("\n[stop requested — finishing current tick then exiting]")

    signal.signal(signal.SIGINT, _handle_sigint)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=not args.no_headless,
            viewport={"width": 1920, "height": 1200},
        )
        page = context.pages[0] if context.pages else context.new_page()

        print(f"Opening {BULLFLOW_URL}")
        page.goto(BULLFLOW_URL, wait_until="domcontentloaded", timeout=30_000)
        page.wait_for_timeout(4000)
        set_cyan_scheme(page)

        tick_count = 0
        while not stop_requested:
            tick_count += 1
            now = datetime.now()
            stamp = now.strftime("%H%M")
            out_dir = OUTPUT_ROOT / now.date().isoformat() / stamp
            out_dir.mkdir(parents=True, exist_ok=True)

            print(f"\n=== tick {tick_count} @ {now.strftime('%H:%M:%S')} -> {out_dir} ===")
            for ticker in tickers:
                if stop_requested:
                    break
                print(f"-> {ticker}", end=" ", flush=True)
                if switch_ticker(page, ticker):
                    capture(ticker, page, out_dir)
                else:
                    print("[switch failed]")

            if stop_requested:
                break
            # Sleep in small chunks so Ctrl+C is responsive
            waited = 0
            while waited < interval_seconds and not stop_requested:
                time.sleep(min(2, interval_seconds - waited))
                waited += 2

        context.close()
        print(f"\nStopped. Captured {tick_count} tick(s).")


if __name__ == "__main__":
    main()
