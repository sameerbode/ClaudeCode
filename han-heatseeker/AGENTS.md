# Session Notes / User Preferences

## Communication
- If anything takes more than ~2 minutes, update the user with what is happening (progress, blockers, next steps).
- The user wants step-by-step instructions when a task requires manual setup on their side.

## Project context
- Heatseeker rules applied to Bullflow GEX heatmap backtest. See HANDOFF.md (full state), RULEBOOK.md, backtest_log.csv, splits.csv.
- Browser automation: Playwright MCP via CDP to the user's Chrome on port 9222 (they log in to Bullflow themselves; never capture the data feed or hook network/websockets — explicitly prohibited in HANDOFF §4).
- Built-in Claude browser tools are NOT available in this OpenCode session. Playwright MCP (`@playwright/mcp@latest --cdp-endpoint http://127.0.0.1:9222`) is the working browser path.
- Chrome must be started with: `& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\temp\chrome-playwright"` and the user logs in to bullflow.io there.
- The user's Chrome viewport in Playwright: 1440x900. Replay bar y≈792; slider y≈819, x: 9:30ET≈85 → 3:50ET≈1410 (~3.49 px/min).
