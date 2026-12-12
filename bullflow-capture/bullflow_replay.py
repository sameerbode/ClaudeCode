"""Replay-mode capture: scrub through Bullflow's historical timeline and
snapshot the heatmap at each stop.

Usage:
    python bullflow_replay.py --ticker SPX                       # today, every 10 min
    python bullflow_replay.py --ticker SPX --interval 15         # every 15 min
    python bullflow_replay.py --ticker SPX --no-headless         # watch it work
"""
import argparse
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright, Page

from bullflow_capture import (
    PROFILE_DIR,
    BULLFLOW_URL,
    OUTPUT_ROOT,
    ensure_profile,
    set_cyan_scheme,
    switch_ticker,
    capture,
    wait_for_data,
)

MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)


def minutes_since_open(t: time) -> int:
    delta = datetime.combine(date.today(), t) - datetime.combine(date.today(), MARKET_OPEN)
    return int(delta.total_seconds() / 60)


def total_session_minutes() -> int:
    return minutes_since_open(MARKET_CLOSE)


def generate_target_times(interval_min: int) -> list[time]:
    """9:30, 9:30+interval, ..., up to 16:00."""
    stamps = []
    current = datetime.combine(date.today(), MARKET_OPEN)
    end = datetime.combine(date.today(), MARKET_CLOSE)
    while current <= end:
        stamps.append(current.time())
        current += timedelta(minutes=interval_min)
    return stamps


def open_replay(page: Page) -> bool:
    """Click the Replay button to enter replay mode."""
    try:
        # Prefer a button role to avoid matching unrelated 'Replay' text
        for approach in [
            lambda: page.get_by_role("button", name="Replay").first.click(timeout=3000),
            lambda: page.get_by_text("Replay", exact=True).first.click(timeout=3000),
        ]:
            try:
                approach()
                page.wait_for_timeout(2000)
                return True
            except Exception:
                continue
        return False
    except Exception as e:
        print(f"[!] couldn't open Replay: {e}")
        return False


PROBE_SLIDER_JS = r"""
() => {
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    const candidates = [];
    document.querySelectorAll('*').forEach(el => {
        const rect = el.getBoundingClientRect();
        if (rect.width < 600) return;
        if (rect.height > 120) return;
        if (rect.top < vh * 0.60) return;
        candidates.push({
            tag: el.tagName.toLowerCase(),
            className: (el.className || '').toString().slice(0, 100),
            width: Math.round(rect.width),
            height: Math.round(rect.height),
            x: Math.round(rect.x),
            y: Math.round(rect.y),
            role: el.getAttribute('role') || '',
            text: (el.textContent || '').trim().slice(0, 60),
        });
    });
    candidates.sort((a, b) => b.width - a.width);
    return candidates.slice(0, 15);
}
"""


def find_slider_bbox(page: Page):
    """Find the replay timeline slider by looking at the bottom of the viewport."""
    # First try common slider patterns
    candidates = [
        '[role="slider"]',
        'input[type="range"]',
        '[class*="slider" i]',
        '[class*="timeline" i]',
    ]
    for sel in candidates:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible(timeout=500):
                box = loc.bounding_box()
                if box and box["width"] > 500:
                    return box, sel
        except Exception:
            continue

    # DOM probe fallback
    found = page.evaluate(PROBE_SLIDER_JS)
    if found:
        print(f"  slider probe candidates:")
        for c in found:
            print(f"    <{c['tag']} role={c['role']!r} {c['width']}x{c['height']} @ ({c['x']},{c['y']}) class={c['className']!r}")
        # Return the widest one
        top = found[0]
        return {"x": top["x"], "y": top["y"], "width": top["width"], "height": top["height"]}, "probe"
    return None, None


def scrub_to(page: Page, bbox: dict, target_t: time):
    """Click on the slider at the x-position corresponding to target_t."""
    pct = minutes_since_open(target_t) / total_session_minutes()
    x = bbox["x"] + bbox["width"] * pct
    y = bbox["y"] + bbox["height"] / 2
    page.mouse.click(x, y)


def scroll_to_spot(page: Page):
    """Scroll the heatmap down until the spot strike row appears.
    Heatmap is virtualized so get_by_text fails until the row renders.
    Repeatedly wheel-scroll and check for the spot strike text to appear.
    """
    try:
        spot = page.evaluate("""
            () => {
                const m = document.body.innerText.match(/\\$(\\d{3,5})\\.\\d{2}/);
                return m ? parseInt(m[1]) : null;
            }
        """)
        if not spot:
            return
        strike = round(spot / 5) * 5
        candidates = [str(strike + offset) for offset in [0, 5, -5, 10, -10]]

        # Position mouse over the heatmap area
        page.mouse.move(900, 500)

        for _ in range(30):  # max 30 wheel ticks
            # Check if any candidate strike is now visible
            for target in candidates:
                try:
                    loc = page.get_by_text(target, exact=True).first
                    if loc.count() > 0 and loc.is_visible(timeout=200):
                        loc.scroll_into_view_if_needed(timeout=800)
                        page.wait_for_timeout(300)
                        return
                except Exception:
                    continue
            # Scroll heatmap down
            page.mouse.wheel(0, 600)
            page.wait_for_timeout(200)
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", type=str, default="SPX")
    parser.add_argument("--interval", type=int, default=10, help="minutes between captures")
    parser.add_argument("--no-headless", action="store_true")
    args = parser.parse_args()

    ensure_profile()
    ticker = args.ticker.upper()
    stamps = generate_target_times(args.interval)
    date_dir = OUTPUT_ROOT / date.today().isoformat() / "replay"
    date_dir.mkdir(parents=True, exist_ok=True)

    print(f"Replay capture: {ticker}, {len(stamps)} stops every {args.interval} min")
    print(f"Output: {date_dir}")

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

        print(f"-> loading ticker {ticker}")
        if not switch_ticker(page, ticker):
            print("[!] couldn't switch to ticker, aborting")
            context.close()
            sys.exit(1)

        print("-> opening Replay")
        if not open_replay(page):
            context.close()
            sys.exit(1)

        # Diagnostic: snapshot state after clicking Replay
        diag_path = OUTPUT_ROOT / "replay_diagnostic.png"
        diag_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(diag_path), full_page=True)
        print(f"   diagnostic screenshot: {diag_path}")

        bbox, sel = find_slider_bbox(page)
        if not bbox:
            print("[!] couldn't find slider — see diagnostic screenshot")
            context.close()
            sys.exit(1)
        print(f"-> slider found via {sel}: {int(bbox['width'])}x{int(bbox['height'])}")

        for t in stamps:
            # Slider lives in ET; filenames/display in CST (ET - 1h)
            t_cst = (datetime.combine(date.today(), t) - timedelta(hours=1)).time()
            stamp = t_cst.strftime("%H%M")
            out_path = date_dir / f"{ticker}_{stamp}.png"
            print(f"-> {t_cst.strftime('%H:%M')} CST", end=" ", flush=True)
            scrub_to(page, bbox, t)
            page.wait_for_timeout(500)
            wait_for_data(page, ticker)
            scroll_to_spot(page)
            page.mouse.move(0, 0)  # avoid tooltip hover artifacts
            page.wait_for_timeout(300)
            # Try element-crop screenshot
            try:
                grid = page.locator('div.flex.flex-1.min-h-0.flex-col').first
                if grid.count() > 0 and grid.is_visible(timeout=800):
                    grid.screenshot(path=str(out_path))
                else:
                    page.screenshot(path=str(out_path), full_page=True)
            except Exception:
                page.screenshot(path=str(out_path), full_page=True)
            print(f"[+] {out_path.name}")

        print(f"\nDone. {len(stamps)} snapshots in {date_dir}")
        context.close()


if __name__ == "__main__":
    main()
