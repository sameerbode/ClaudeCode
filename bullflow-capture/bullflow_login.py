"""One-time login script. Run once, log in manually, press Enter, done.

Uses a persistent browser profile at ./browser-profile/ so sessionStorage,
IndexedDB, and all cookie types are preserved (not just the subset that
storage_state captures).

Re-run this whenever your Bullflow login expires.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path(__file__).parent / "browser-profile"
BULLFLOW_URL = "https://www.bullflow.io/gex"


def main():
    PROFILE_DIR.mkdir(exist_ok=True)
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1600, "height": 1000},
        )
        page = context.new_page()

        print(f"Opening {BULLFLOW_URL}")
        page.goto(BULLFLOW_URL)

        print("\n" + "=" * 60)
        print("Log in manually in the browser window.")
        print("CRITICAL: Confirm you see LIVE data (NO '15-minute delayed")
        print("data' badge at the top) before pressing Enter.")
        print("If the badge is still showing, you are NOT logged in yet.")
        print("=" * 60)
        input("\n>> Press Enter when logged in AND no delayed-data badge: ")

        print(f"\nProfile saved at {PROFILE_DIR}")
        print("You can now run: python bullflow_capture.py")

        context.close()


if __name__ == "__main__":
    main()
