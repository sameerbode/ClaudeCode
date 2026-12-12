"""
Inside Candle Retest Scanner
Finds symbols where:
  1. An inside candle formed (closed inside previous candle's body)
  2. Price fired up or down out of the zone
  3. Price is NOW coming back to that zone = actionable

Run:  python scanner.py
Open: http://localhost:5050
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

from flask import Flask, jsonify, render_template_string, request
import yfinance as yf
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import threading
import json

app = Flask(__name__)

# ─── Watchlist persistence ───
WATCHLIST_FILE = os.path.join(os.path.dirname(__file__), "watchlist.json")

DEFAULT_WATCHLIST = [
    "AAPL", "TSLA", "MSFT", "GOOG", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "RKLB", "RCAT", "ASTS", "PLTR", "SMCI", "MSTR",
    "MRNA", "CAT", "WMT", "GS",
    "GLD", "USO", "SPY", "QQQ", "IWM",
]

def load_watchlist():
    if os.path.exists(WATCHLIST_FILE):
        with open(WATCHLIST_FILE, "r") as f:
            return json.load(f)
    return list(DEFAULT_WATCHLIST)

def save_watchlist(symbols):
    with open(WATCHLIST_FILE, "w") as f:
        json.dump(symbols, f, indent=2)

watchlist = load_watchlist()

TIMEFRAMES = {
    "5m":  {"interval": "5m",  "period": "5d"},
    "15m": {"interval": "15m", "period": "10d"},
    "1h":  {"interval": "1h",  "period": "30d"},
    "1d":  {"interval": "1d",  "period": "1y"},
    "1wk": {"interval": "1wk", "period": "2y"},
}

scan_cache = {"results": [], "last_update": None, "scanning": False}
cache_lock = threading.Lock()


def detect_inside_retest(df):
    """
    Scan OHLC data for inside candle zones and retests.

    Logic:
    1. Inside candle = close is within previous candle's body (open-to-close range)
    2. After inside candle(s), the next bar that breaks out = "fired" bar
       - Close > mother candle high → fired UP   → zone = inside low to mother high
       - Close < mother candle low  → fired DOWN → zone = mother low to inside high
    3. If current price is back inside that zone → RETEST (actionable)
    4. If inside candle just formed and hasn't fired yet → FORMING

    Returns the most recent active signal (last 20 bars).
    """
    if df is None or len(df) < 5:
        return None

    h = df["High"].values
    l = df["Low"].values
    o = df["Open"].values
    c = df["Close"].values
    n = len(df)

    # Previous candle body top/bottom
    body_top = np.maximum(o, c)
    body_bot = np.minimum(o, c)

    # Find inside candles (close within prior body)
    is_inside = np.zeros(n, dtype=bool)
    for i in range(1, n):
        is_inside[i] = c[i] <= body_top[i-1] and c[i] >= body_bot[i-1]

    # Walk backwards from most recent bars to find active zones
    # Look for pattern: mother candle → inside candle(s) → fired → [retest?]
    for start in range(n - 1, 3, -1):
        # Find a cluster of inside bars
        # First, find where inside bars end (the most recent non-inside bar from 'start' going back)
        if start >= n:
            continue

        # Check if current price is retesting any recent zone
        # Strategy: find inside candle clusters, determine fire direction, check retest

        # Search for inside bar at position 'start' or recent
        inside_end = -1
        inside_start = -1

        # Look for inside bars within last 20 bars from the end
        for j in range(min(n-1, n-1), max(0, n-21), -1):
            if is_inside[j]:
                if inside_end == -1:
                    inside_end = j
                inside_start = j
            elif inside_end != -1:
                break

        if inside_end == -1:
            return None  # No inside bars found recently

        # Mother candle = bar before the first inside bar
        mother = inside_start - 1
        if mother < 0:
            return None

        mother_high = h[mother]
        mother_low = l[mother]
        mother_body_top = body_top[mother]
        mother_body_bot = body_bot[mother]

        # Inside zone boundaries (across all inside bars)
        inside_high = np.max(h[inside_start:inside_end+1])
        inside_low = np.min(l[inside_start:inside_end+1])
        num_inside = inside_end - inside_start + 1

        # What happened after the inside bars?
        after = inside_end + 1
        last = n - 1
        current_close = c[last]
        current_high = h[last]
        current_low = l[last]

        # Check if it has fired yet
        fired = None
        fired_bar = -1
        for k in range(after, n):
            if c[k] > mother_high:
                fired = "up"
                fired_bar = k
                break
            elif c[k] < mother_low:
                fired = "down"
                fired_bar = k
                break

        if fired is None and after < n:
            # Hasn't fired yet — still forming
            return {
                "status": "FORMING",
                "detail": f"{num_inside} inside bar{'s' if num_inside > 1 else ''}",
                "zone_top": round(float(mother_body_top), 2),
                "zone_bot": round(float(mother_body_bot), 2),
                "inside_bars": num_inside,
                "bars_ago": last - inside_end,
                "price": round(float(current_close), 2),
            }
        elif fired is None:
            return None

        # It fired — define the retest zone
        if fired == "up":
            # Demand zone: from inside candle low up to mother body top
            zone_top = float(mother_body_top)
            zone_bot = float(inside_low)
        else:
            # Supply zone: from mother body bottom down to inside candle high
            zone_top = float(inside_high)
            zone_bot = float(mother_body_bot)

        # Is current price in the retest zone?
        in_zone = current_low <= zone_top and current_high >= zone_bot
        bars_since_fire = last - fired_bar

        if in_zone and bars_since_fire > 0:
            return {
                "status": "BUY" if fired == "up" else "SELL",
                "detail": f"Retest {bars_since_fire} bar{'s' if bars_since_fire > 1 else ''} after fire",
                "zone_top": round(zone_top, 2),
                "zone_bot": round(zone_bot, 2),
                "inside_bars": num_inside,
                "bars_ago": bars_since_fire,
                "fired": fired,
                "price": round(float(current_close), 2),
            }
        elif bars_since_fire == 0:
            return {
                "status": "FIRED UP" if fired == "up" else "FIRED DOWN",
                "detail": f"Just fired {fired}",
                "zone_top": round(zone_top, 2),
                "zone_bot": round(zone_bot, 2),
                "inside_bars": num_inside,
                "bars_ago": 0,
                "fired": fired,
                "price": round(float(current_close), 2),
            }
        else:
            return {
                "status": "ZONE",
                "detail": f"Fired {fired}, waiting for retest",
                "zone_top": round(zone_top, 2),
                "zone_bot": round(zone_bot, 2),
                "inside_bars": num_inside,
                "bars_ago": bars_since_fire,
                "fired": fired,
                "price": round(float(current_close), 2),
            }

        break  # Only need the most recent pattern

    return None


def scan_ticker(ticker):
    """Scan one ticker across all timeframes."""
    result = {"ticker": ticker, "timeframes": {}, "price": 0.0, "change_pct": 0.0, "actionable": False}

    try:
        stock = yf.Ticker(ticker)
        for tf_key, tf_cfg in TIMEFRAMES.items():
            try:
                df = stock.history(period=tf_cfg["period"], interval=tf_cfg["interval"])
                if df.empty:
                    result["timeframes"][tf_key] = None
                    continue
                sig = detect_inside_retest(df)
                result["timeframes"][tf_key] = sig
                if sig and sig["status"] in ("BUY", "SELL", "FORMING"):
                    result["actionable"] = True
                # Price from shortest available TF
                if tf_key == "5m" and not df.empty:
                    result["price"] = round(float(df["Close"].iloc[-1]), 2)
                    if len(df) > 1:
                        result["change_pct"] = round(
                            (df["Close"].iloc[-1] / df["Close"].iloc[-2] - 1) * 100, 2)
            except Exception as e:
                result["timeframes"][tf_key] = None

        if result["price"] == 0:
            try:
                df_d = stock.history(period="5d", interval="1d")
                if not df_d.empty:
                    result["price"] = round(float(df_d["Close"].iloc[-1]), 2)
                    if len(df_d) > 1:
                        result["change_pct"] = round(
                            (df_d["Close"].iloc[-1] / df_d["Close"].iloc[-2] - 1) * 100, 2)
            except:
                pass
    except Exception as e:
        pass

    return result


def run_scan():
    with cache_lock:
        scan_cache["scanning"] = True
    results = []
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(scan_ticker, t): t for t in watchlist}
        for future in as_completed(futures):
            try:
                r = future.result()
                results.append(r)
                print(f"  {r['ticker']}: " + ", ".join(
                    f"{tf}={r['timeframes'][tf]['status']}" for tf in TIMEFRAMES if r['timeframes'].get(tf)
                ))
            except Exception as e:
                print(f"  Error: {e}")

    # Actionable first, then alphabetical
    results.sort(key=lambda x: (not x["actionable"], x["ticker"]))
    with cache_lock:
        scan_cache["results"] = results
        scan_cache["last_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        scan_cache["scanning"] = False
    return results


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/scan")
def api_scan():
    with cache_lock:
        return jsonify(scan_cache)


@app.route("/api/refresh")
def api_refresh():
    with cache_lock:
        if scan_cache["scanning"]:
            return jsonify({"status": "already scanning"})
    threading.Thread(target=run_scan, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/watchlist")
def api_watchlist_get():
    return jsonify({"symbols": watchlist, "count": len(watchlist)})


@app.route("/api/watchlist", methods=["POST"])
def api_watchlist_update():
    """Add or remove symbols. Body: {"add": ["SYM1"], "remove": ["SYM2"]}"""
    global watchlist
    data = request.get_json(force=True)
    added = []
    removed = []

    for sym in data.get("add", []):
        sym = sym.strip().upper()
        if sym and sym not in watchlist:
            watchlist.append(sym)
            added.append(sym)

    for sym in data.get("remove", []):
        sym = sym.strip().upper()
        if sym in watchlist:
            watchlist.remove(sym)
            removed.append(sym)

    if data.get("set"):
        # Replace entire list
        watchlist = [s.strip().upper() for s in data["set"] if s.strip()]
        watchlist = list(dict.fromkeys(watchlist))  # dedupe preserving order

    save_watchlist(watchlist)
    return jsonify({"symbols": watchlist, "count": len(watchlist), "added": added, "removed": removed})


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Inside Candle Scanner</title>
<style>
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family:'Segoe UI',system-ui,sans-serif; background:#0d1117; color:#c9d1d9; }

header {
    display:flex; align-items:center; justify-content:space-between;
    padding:16px 24px; background:#161b22; border-bottom:1px solid #30363d;
}
header h1 { font-size:18px; color:#fff; }
header .right { display:flex; align-items:center; gap:12px; }
header .ts { color:#8b949e; font-size:12px; }
.btn {
    background:#238636; color:#fff; border:none; padding:8px 20px;
    border-radius:6px; cursor:pointer; font-size:13px; font-weight:600;
}
.btn:hover { background:#2ea043; }
.btn:disabled { background:#21262d; color:#484f58; cursor:default; }

.filters {
    display:flex; gap:8px; padding:12px 24px; background:#161b22;
    border-bottom:1px solid #30363d; flex-wrap:wrap;
}
.chip {
    padding:5px 14px; border-radius:20px; font-size:12px; font-weight:600;
    cursor:pointer; border:1px solid #30363d; background:none; color:#8b949e;
}
.chip:hover { border-color:#8b949e; color:#c9d1d9; }
.chip.on { background:#30363d; color:#fff; border-color:#58a6ff; }

.legend {
    display:flex; gap:16px; padding:8px 24px; font-size:11px; color:#8b949e;
}
.legend span { display:flex; align-items:center; gap:4px; }
.dot { width:8px; height:8px; border-radius:50%; display:inline-block; }

table { width:100%; border-collapse:collapse; }
thead th {
    position:sticky; top:0; background:#0d1117; padding:10px 8px;
    font-size:11px; font-weight:700; color:#8b949e; text-transform:uppercase;
    letter-spacing:0.5px; border-bottom:1px solid #30363d; text-align:center;
}
thead th:first-child { text-align:left; padding-left:24px; }
tbody td {
    padding:0; border-bottom:1px solid #21262d; text-align:center;
    height:56px; vertical-align:middle;
}
tbody tr:hover td { background:#161b22; }

.sym { text-align:left; padding-left:24px; }
.sym-name { font-weight:700; font-size:14px; color:#fff; }
.sym-price { font-size:11px; color:#8b949e; }
.up { color:#3fb950; } .dn { color:#f85149; }

/* Signal cells */
.sig {
    display:inline-flex; flex-direction:column; align-items:center;
    justify-content:center; padding:6px 10px; border-radius:6px;
    min-width:80px; gap:2px;
}
.sig-buy     { background:rgba(0,200,83,0.15); color:#00c853; font-weight:700; }
.sig-sell    { background:rgba(255,23,68,0.15); color:#ff1744; font-weight:700; }
.sig-forming { background:rgba(255,235,59,0.12); color:#ffeb3b; font-weight:600; }
.sig-fired   { background:rgba(100,181,246,0.12); color:#64b5f6; }
.sig-zone    { background:rgba(255,255,255,0.04); color:#8b949e; }
.sig-empty   { color:#30363d; }

.sig .label { font-size:13px; }
.sig .sub { font-size:9px; opacity:0.7; }
.sig .zone-price { font-size:9px; opacity:0.5; margin-top:1px; }

.empty { text-align:center; padding:60px; color:#484f58; }

/* Watchlist editor panel */
.wl-toggle {
    background:none; border:1px solid #30363d; color:#8b949e; padding:6px 14px;
    border-radius:6px; cursor:pointer; font-size:12px;
}
.wl-toggle:hover { border-color:#8b949e; color:#c9d1d9; }
.wl-panel {
    display:none; padding:16px 24px; background:#161b22;
    border-bottom:1px solid #30363d;
}
.wl-panel.open { display:block; }
.wl-panel h3 { font-size:13px; color:#fff; margin-bottom:8px; }
.wl-count { color:#8b949e; font-weight:400; }
.wl-add {
    display:flex; gap:8px; margin-bottom:12px;
}
.wl-add input {
    flex:1; background:#0d1117; border:1px solid #30363d; color:#c9d1d9;
    padding:8px 12px; border-radius:6px; font-size:13px;
}
.wl-add input::placeholder { color:#484f58; }
.wl-add input:focus { outline:none; border-color:#58a6ff; }
.wl-add button {
    background:#238636; color:#fff; border:none; padding:8px 16px;
    border-radius:6px; cursor:pointer; font-size:13px; font-weight:600;
}
.wl-add button:hover { background:#2ea043; }
.wl-tags {
    display:flex; flex-wrap:wrap; gap:6px; max-height:200px; overflow-y:auto;
}
.wl-tag {
    display:inline-flex; align-items:center; gap:4px; padding:4px 10px;
    background:#21262d; border-radius:4px; font-size:12px; color:#c9d1d9;
}
.wl-tag .x {
    cursor:pointer; color:#f85149; font-weight:700; margin-left:2px;
    font-size:14px; line-height:1;
}
.wl-tag .x:hover { color:#ff6b6b; }
</style>
</head>
<body>

<header>
    <h1>Inside Candle Scanner</h1>
    <div class="right">
        <span class="ts" id="ts">--</span>
        <button class="wl-toggle" onclick="toggleWL()">Watchlist</button>
        <button class="btn" id="btn" onclick="doScan()">Scan Now</button>
    </div>
</header>

<div class="wl-panel" id="wlPanel">
    <h3>Watchlist <span class="wl-count" id="wlCount"></span></h3>
    <div class="wl-add">
        <input type="text" id="wlInput" placeholder="Add symbols (comma separated: AAPL, GOOG, NFLX)" onkeydown="if(event.key==='Enter')addSymbols()">
        <button onclick="addSymbols()">Add</button>
    </div>
    <div class="wl-tags" id="wlTags"></div>
</div>

<div class="filters">
    <button class="chip on" data-f="all" onclick="setFilter('all',this)">All</button>
    <button class="chip" data-f="actionable" onclick="setFilter('actionable',this)">Actionable</button>
    <button class="chip" data-f="buy" onclick="setFilter('buy',this)">BUY (Retest)</button>
    <button class="chip" data-f="sell" onclick="setFilter('sell',this)">SELL (Retest)</button>
    <button class="chip" data-f="forming" onclick="setFilter('forming',this)">Forming</button>
</div>

<div class="legend">
    <span><span class="dot" style="background:#00c853"></span> BUY — price retesting demand zone</span>
    <span><span class="dot" style="background:#ff1744"></span> SELL — price retesting supply zone</span>
    <span><span class="dot" style="background:#ffeb3b"></span> FORMING — inside bar, hasn't fired</span>
    <span><span class="dot" style="background:#64b5f6"></span> FIRED — just broke out</span>
    <span><span class="dot" style="background:#555"></span> ZONE — fired, waiting for retest</span>
</div>

<table>
<thead>
    <tr>
        <th>Symbol</th>
        <th>5 Min</th>
        <th>15 Min</th>
        <th>1 Hour</th>
        <th>Daily</th>
        <th>Weekly</th>
    </tr>
</thead>
<tbody id="tbody"></tbody>
</table>
<div class="empty" id="empty">Press Scan Now to start</div>

<script>
const TFS = ['5m','15m','1h','1d','1wk'];
let data = [], filter = 'all';

function cell(sig) {
    if (!sig) return '<span class="sig sig-empty"><span class="label">—</span></span>';
    const s = sig.status;
    let cls, lbl;
    if (s === 'BUY')         { cls='sig-buy';     lbl='BUY'; }
    else if (s === 'SELL')   { cls='sig-sell';     lbl='SELL'; }
    else if (s === 'FORMING'){ cls='sig-forming';  lbl='FORMING'; }
    else if (s.startsWith('FIRED')) { cls='sig-fired'; lbl=s; }
    else if (s === 'ZONE')   { cls='sig-zone';     lbl='ZONE'; }
    else                     { cls='sig-empty';    lbl='—'; }
    const sub = sig.detail || '';
    const zp = sig.zone_top && sig.zone_bot ? `$${sig.zone_bot} – $${sig.zone_top}` : '';
    return `<span class="sig ${cls}"><span class="label">${lbl}</span><span class="sub">${sub}</span><span class="zone-price">${zp}</span></span>`;
}

function render() {
    let rows = data;
    if (filter === 'actionable') rows = data.filter(d => d.actionable);
    else if (filter === 'buy') rows = data.filter(d => TFS.some(t => d.timeframes[t]?.status === 'BUY'));
    else if (filter === 'sell') rows = data.filter(d => TFS.some(t => d.timeframes[t]?.status === 'SELL'));
    else if (filter === 'forming') rows = data.filter(d => TFS.some(t => d.timeframes[t]?.status === 'FORMING'));

    const tbody = document.getElementById('tbody');
    document.getElementById('empty').style.display = rows.length ? 'none' : 'block';

    tbody.innerHTML = rows.map(r => {
        const chg = r.change_pct >= 0 ? `<span class="up">+${r.change_pct.toFixed(2)}%</span>` : `<span class="dn">${r.change_pct.toFixed(2)}%</span>`;
        return `<tr>
            <td class="sym"><div class="sym-name">${r.ticker}</div><div class="sym-price">$${r.price.toFixed(2)} ${chg}</div></td>
            ${TFS.map(t => `<td>${cell(r.timeframes[t])}</td>`).join('')}
        </tr>`;
    }).join('');
}

function setFilter(f, el) {
    filter = f;
    document.querySelectorAll('.chip').forEach(c => c.classList.remove('on'));
    el.classList.add('on');
    render();
}

async function fetchData() {
    const res = await fetch('/api/scan');
    const d = await res.json();
    if (d.results?.length) { data = d.results; render(); }
    document.getElementById('ts').textContent = d.last_update || '--';
    document.getElementById('btn').disabled = d.scanning;
    document.getElementById('btn').textContent = d.scanning ? 'Scanning...' : 'Scan Now';
}

async function doScan() {
    document.getElementById('btn').disabled = true;
    document.getElementById('btn').textContent = 'Scanning...';
    await fetch('/api/refresh');
    const poll = setInterval(async () => {
        const res = await fetch('/api/scan');
        const d = await res.json();
        if (!d.scanning) { clearInterval(poll); await fetchData(); }
    }, 2000);
}

// ─── Watchlist management ───
let wlSymbols = [];

function toggleWL() {
    document.getElementById('wlPanel').classList.toggle('open');
    if (document.getElementById('wlPanel').classList.contains('open')) loadWL();
}

async function loadWL() {
    const res = await fetch('/api/watchlist');
    const d = await res.json();
    wlSymbols = d.symbols;
    renderWL();
}

function renderWL() {
    document.getElementById('wlCount').textContent = `(${wlSymbols.length} symbols)`;
    document.getElementById('wlTags').innerHTML = wlSymbols.map(s =>
        `<span class="wl-tag">${s}<span class="x" onclick="removeSym('${s}')">&times;</span></span>`
    ).join('');
}

async function addSymbols() {
    const input = document.getElementById('wlInput');
    const syms = input.value.split(/[,\s]+/).filter(s => s.trim());
    if (!syms.length) return;
    input.value = '';
    const res = await fetch('/api/watchlist', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({add: syms})
    });
    const d = await res.json();
    wlSymbols = d.symbols;
    renderWL();
}

async function removeSym(sym) {
    const res = await fetch('/api/watchlist', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({remove: [sym]})
    });
    const d = await res.json();
    wlSymbols = d.symbols;
    renderWL();
}

fetchData();
setTimeout(() => doScan(), 300);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    print("Inside Candle Scanner — http://localhost:5050")
    print(f"Watching {len(watchlist)} symbols x {len(TIMEFRAMES)} timeframes")
    app.run(host="0.0.0.0", port=5050, debug=False)
