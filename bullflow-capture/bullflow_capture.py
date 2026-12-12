"""Capture Bullflow GEX heatmaps for each ticker in watchlist.txt.

Usage:
    python bullflow_capture.py                  # headful (visible browser) + run watchlist
    python bullflow_capture.py --headless       # headless (no window)
    python bullflow_capture.py --debug          # pause between tickers for inspection
    python bullflow_capture.py --ticker NVDA    # one-off single ticker
"""
import argparse
import sys
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright, Page, TimeoutError as PWTimeout

SCRIPT_DIR = Path(__file__).parent
PROFILE_DIR = SCRIPT_DIR / "browser-profile"
WATCHLIST_FILE = SCRIPT_DIR / "watchlist.txt"
OUTPUT_ROOT = Path(r"C:\gex")
BULLFLOW_URL = "https://www.bullflow.io/gex"

RENDER_WAIT_MS = 3500  # time for the heatmap to repaint after switching tickers


def load_watchlist() -> list[str]:
    if not WATCHLIST_FILE.exists():
        sys.exit(f"watchlist.txt not found at {WATCHLIST_FILE}")
    tickers = []
    for line in WATCHLIST_FILE.read_text().splitlines():
        line = line.strip().upper()
        if line and not line.startswith("#"):
            tickers.append(line)
    if not tickers:
        sys.exit("watchlist.txt has no tickers")
    return tickers


def ensure_profile():
    if not PROFILE_DIR.exists():
        sys.exit(
            f"browser-profile not found at {PROFILE_DIR}\n"
            "Run `python bullflow_login.py` first."
        )


def set_cyan_scheme(page: Page) -> bool:
    """Click Color Scheme dropdown, select Cyan/Violet.
    Bullflow resets this per session so we do it on every run.
    """
    try:
        page.get_by_text("Color Scheme", exact=False).first.click(timeout=5000)
        page.wait_for_timeout(400)
        page.get_by_text("Cyan/Violet", exact=True).first.click(timeout=5000)
        page.wait_for_timeout(800)  # let the heatmap repaint
        return True
    except Exception as e:
        print(f"  [!] couldn't set color scheme: {e}")
        return False


def open_search(page: Page) -> bool:
    """Bullflow wraps the search input in a <form role="button"> that
    intercepts clicks. Click the wrapper to focus/open the combobox.
    """
    wrapper_selectors = [
        'form[role="button"][aria-label*="search" i]',
        '[role="button"][aria-label*="search" i]',
        'form[aria-label*="search" i]',
    ]
    for sel in wrapper_selectors:
        wrapper = page.locator(sel).first
        try:
            if wrapper.count() > 0 and wrapper.is_visible(timeout=500):
                wrapper.click()
                page.wait_for_timeout(300)
                return True
        except PWTimeout:
            continue
    return False


def wait_for_data(page: Page, ticker: str):
    """Wait for the 'Loading X Net GEX...' indicator to disappear.
    If it never appeared, fall through quickly.
    """
    page.wait_for_timeout(500)  # let the search request fire
    try:
        loading = page.get_by_text("Loading", exact=False).first
        if loading.is_visible(timeout=800):
            loading.wait_for(state="hidden", timeout=15_000)
    except Exception:
        pass  # no loading indicator seen; proceed
    page.wait_for_timeout(1200)  # final paint settle


def switch_ticker(page: Page, ticker: str) -> bool:
    if not open_search(page):
        print(f"  [!] couldn't find or open the search wrapper")
        return False
    try:
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.type(ticker, delay=40)
        page.wait_for_timeout(400)  # let typeahead settle
        page.keyboard.press("Enter")
        page.wait_for_load_state("domcontentloaded", timeout=15_000)
        wait_for_data(page, ticker)
        return True
    except Exception as e:
        print(f"  [!] switch failed: {e}")
        return False


def capture(ticker: str, page: Page, out_dir: Path):
    """Try to screenshot just the heatmap grid; fall back to full page."""
    out_path = out_dir / f"{ticker}.png"
    grid_selectors = [
        'div.flex.flex-1.min-h-0.flex-col',
        '[role="grid"]',
        'table',
        '[class*="heatmap" i]',
        'main',
    ]
    for sel in grid_selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible(timeout=800):
                loc.screenshot(path=str(out_path))
                print(f"  [+] saved {out_path} (element: {sel})")
                return
        except Exception:
            continue
    page.screenshot(path=str(out_path), full_page=True)
    print(f"  [+] saved {out_path} (full page fallback)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--headless", action="store_true", help="run without a visible browser window")
    parser.add_argument("--debug", action="store_true", help="pause between tickers for inspection")
    parser.add_argument("--ticker", type=str, help="capture a single ticker instead of the watchlist")
    args = parser.parse_args()

    ensure_profile()
    tickers = [args.ticker.upper()] if args.ticker else load_watchlist()
    out_dir = OUTPUT_ROOT / date.today().isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Capturing {len(tickers)} ticker(s) -> {out_dir}")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=args.headless,
            viewport={"width": 1920, "height": 1200},
        )
        page = context.pages[0] if context.pages else context.new_page()

        print(f"Opening {BULLFLOW_URL}")
        page.goto(BULLFLOW_URL, wait_until="domcontentloaded", timeout=30_000)
        page.wait_for_timeout(4000)

        print("Setting color scheme to Cyan/Violet")
        set_cyan_scheme(page)

        for ticker in tickers:
            print(f"\n-> {ticker}")
            if switch_ticker(page, ticker):
                capture(ticker, page, out_dir)
            if args.debug:
                input("    (debug) press Enter to continue... ")

        print(f"\nDone. Open the folder:\n  {out_dir}")
        context.close()


if __name__ == "__main__":
    main()
