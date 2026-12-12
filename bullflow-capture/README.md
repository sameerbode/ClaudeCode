# Bullflow GEX Capture

Automated screenshotting of Bullflow GEX heatmaps for a watchlist of tickers.
Output goes to `C:\gex\{YYYY-MM-DD}\{TICKER}.png` so you can review a day's
captures as a batch.

## One-time setup

```powershell
cd C:\Users\sambo\Projects\ClaudeCode\bullflow-capture
pip install -r requirements.txt
python -m playwright install chromium
python bullflow_login.py
```

The last command opens a browser. Log in to Bullflow manually, make sure the
GEX view loads, then press Enter in the terminal to save `session.json`.

## Daily use

```powershell
python bullflow_capture.py
```

Options:
- `--headless` — run without a visible browser window
- `--debug` — pause between tickers so you can inspect
- `--ticker NVDA` — capture a single ticker, ignore the watchlist

## Editing the watchlist

One ticker per line in `watchlist.txt`. Comments (lines starting with `#`) OK.

## When session expires

Re-run `python bullflow_login.py`.
