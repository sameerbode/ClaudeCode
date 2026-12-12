"""Probe Bullflow's DOM for the heatmap grid by content density."""
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path(__file__).parent / "browser-profile"
BULLFLOW_URL = "https://www.bullflow.io/gex"

PROBE_JS = r"""
() => {
    const candidates = [];
    document.querySelectorAll('div, section, table, main').forEach(el => {
        const rect = el.getBoundingClientRect();
        if (rect.width < 500 || rect.height < 400) return;
        if (rect.width > window.innerWidth * 0.95) return;

        const cells = Array.from(el.querySelectorAll('*')).filter(c => {
            const t = (c.textContent || '').trim();
            return /^-?\$?[\d,]+(\.\d+)?[KMB]?$/.test(t) && t.length < 15;
        });

        if (cells.length < 40) return;

        // Find a stable css selector (prefer id > unique class combo > tag)
        let selector = el.tagName.toLowerCase();
        if (el.id) selector = `#${el.id}`;
        else if (el.className) {
            const classes = (el.className || '').toString().split(/\s+/).filter(Boolean).slice(0, 2);
            if (classes.length) selector = `${el.tagName.toLowerCase()}.${classes.join('.')}`;
        }

        candidates.push({
            selector,
            tag: el.tagName.toLowerCase(),
            id: el.id || '',
            className: (el.className || '').toString().slice(0, 150),
            width: Math.round(rect.width),
            height: Math.round(rect.height),
            cellCount: cells.length,
        });
    });
    candidates.sort((a, b) => b.cellCount - a.cellCount);
    return candidates.slice(0, 5);
}
"""


def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1920, "height": 1200},
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(BULLFLOW_URL, wait_until="domcontentloaded", timeout=30_000)
        page.wait_for_timeout(6000)

        candidates = page.evaluate(PROBE_JS)
        print("\nTop candidate grid containers (by cell count):\n")
        for i, c in enumerate(candidates):
            print(f"{i+1}. {c['selector']}  size={c['width']}x{c['height']}  cells={c['cellCount']}")
            print(f"   id={c['id']!r}")
            print(f"   class={c['className']!r}")
            print()
        context.close()


if __name__ == "__main__":
    main()
