# Handoff: Vyu Charts (Vela) + tms-local shared data

## Overview

This repo contains **Vyu Charts**, a charting platform built on [Vela](https://velacharts.dev) (`@luxalgo/vela`), plus a local data server (`vela-tos/server.py`) that feeds OHLCV market data to the chart.

**Core rule: the data lives in ONE place.** Your Mac's `tms-local` project holds the source data (stocks + futures). This charting project reads from that same location over your Tailnet — **no copying, no syncing, no duplicate data, no moving files.** Both `tms-local` and Vyu Charts read the same files on the Mac.

## Architecture (single source of truth)

| Machine | Role | Data location |
|---------|------|---------------|
| **Mac** | Holds `tms-local` data; runs the data server reading from `tms-local` in place | `tms-local/` (local disk) |
| **Windows** | Runs the Vela chart app (Vite on :5190), pointing at the Mac's data server over Tailnet | Reads via network, nothing stored locally |

- Data server binds to `0.0.0.0:8787` so it's reachable over your Tailnet.
- The chart app (`tos.ts`) calls `http://<mac-tailscale-ip>:8787`.
- No `rsync`, no `scp`, no scheduled fetch. One data directory, two consumers.

## Prerequisites

- Git
- Python 3.11+ with `pandas`
- Node.js 20+ with `npm`
- Tailscale installed and logged in on **both** machines

## Step 1: Clone the project from GitHub

```bash
git clone https://github.com/sameerbode/watchlist-converter-tos-to-tv.git
cd watchlist-converter-tos-to-tv
```

## Step 2: Find the Mac's Tailnet IP

On the Mac:

```bash
tailscale ip
```

Note the IP (e.g. `100.x.y.z`). You'll use it in Step 4.

## Step 3: Configure the data server to read from tms-local

The server now reads data paths from environment variables, falling back to the repo-local defaults. On the Mac, point them at your `tms-local` data:

```bash
cd watchlist-converter-tos-to-tv

# Example paths — adjust to where your tms-local data actually lives:
export TMS_DATA_DIR="/Users/you/tms-local/data"
export FUTURES_DATA_DIR="/Users/you/tms-local/futures"

python vela-tos/server.py
```

The server prints `data server on :8787` and is now reachable from Windows at `http://<mac-tailscale-ip>:8787`.

> If you prefer to keep using the repo-local `futures-data-cache/` and `vela-tos/tms/` folders, just omit the env vars — the defaults still work.

## Step 4: Point the chart app at the Mac's data server

Edit `vela-tos/vela/playground/tos.ts`, line 8:

```ts
const API = "http://<mac-tailscale-ip>:8787";
```

Replace `<mac-tailscale-ip>` with the IP from Step 2 (e.g. `http://100.85.4.23:8787`).

## Step 5: Start everything

**On the Mac** (data server, reads `tms-local` in place):

```bash
cd watchlist-converter-tos-to-tv
export TMS_DATA_DIR="/Users/you/tms-local/data"
export FUTURES_DATA_DIR="/Users/you/tms-local/futures"
python vela-tos/server.py
```

**On Windows** (chart app):

```bash
cd watchlist-converter-tos-to-tv/vela-tos/vela
npm install
npm run playground          # Vite dev server on :5190
```

Then open:

```
http://localhost:5190/
```

It redirects to `/tos.html` → **Vyu Charts · built on Vela**, fed live by the Mac's `tms-local` data.

## Verify it's working

```bash
# On Windows, from any browser or curl:
curl http://<mac-tailscale-ip>:8787/symbols
curl "http://<mac-tailscale-ip>:8787/bars?ticker=ES&tf=15&limit=5"
```

## What NOT to do

- ❌ Do **not** copy parquet/CSV files from Mac to Windows.
- ❌ Do **not** run a sync/rsync/cron job to move data.
- ❌ Do **not** duplicate `tms-local` inside this repo.

If the data is on the Mac, it stays on the Mac. Both projects read it there.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Connection refused` from Windows to Mac | Confirm the Mac server is running and bound to `0.0.0.0` (not `127.0.0.1`). Check Tailscale is connected on both machines. |
| Empty symbols list | Confirm `TMS_DATA_DIR` points at the folder containing your `tms-local` CSVs. |
| Chart shows no bars | Confirm `tos.ts` `const API` matches the Mac's Tailnet IP and port 8787. |
