"""
Moxie Scanner — Trading scan catalog with smart caching.

Run:  python moxie_scanner.py
Open: http://localhost:5051
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
os.environ["PYTHONIOENCODING"] = "utf-8"

from flask import Flask, jsonify, request, Response
import yfinance as yf
import numpy as np
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
import threading
import json
import time

app = Flask(__name__)

# ─── Paths ───
DATA_DIR = Path(os.path.dirname(__file__)) / "data"
DATA_DIR.mkdir(exist_ok=True)
WATCHLIST_FILE = os.path.join(os.path.dirname(__file__), "trampoline_watchlist.json")
SCANNER_WL_FILE = os.path.join(os.path.dirname(__file__), "scanner_watchlist.json")

# ─── Watchlist (universe custom symbols) ───
def load_custom_watchlist():
    if os.path.exists(WATCHLIST_FILE):
        with open(WATCHLIST_FILE, "r") as f:
            return json.load(f)
    return []

def save_custom_watchlist(symbols):
    with open(WATCHLIST_FILE, "w") as f:
        json.dump(symbols, f, indent=2)

# ─── Scanner Watchlist (starred results from scans) ───
def load_scanner_watchlist():
    if os.path.exists(SCANNER_WL_FILE):
        with open(SCANNER_WL_FILE, "r") as f:
            return json.load(f)
    return []

def save_scanner_watchlist(items):
    with open(SCANNER_WL_FILE, "w") as f:
        json.dump(items, f, indent=2)

# ─── Stock Universes ───
MOXIE_RESEARCH = [
    "AAPL", "TSLA", "MSFT", "NVDA", "AMZN", "META",
    "JPM", "XOM", "JNJ", "KO", "AMD", "BA",
    "RKLB", "RCAT", "ASTS", "PLTR", "SMCI", "MSTR",
    "MRNA", "CAT", "WMT", "GS", "GLD", "USO",
]

NASDAQ_100 = [
    "AAPL", "ABNB", "ADBE", "ADI", "ADP", "ADSK", "AEP", "AMAT", "AMD", "AMGN",
    "AMZN", "ANSS", "APP", "ARM", "ASML", "AVGO", "AZN", "BIIB", "BKNG", "BKR",
    "CCEP", "CDNS", "CDW", "CEG", "CHTR", "CMCSA", "COIN", "COST", "CPRT", "CRWD",
    "CSGP", "CTAS", "CTSH", "DASH", "DDOG", "DLTR", "DXCM", "EA", "EXC", "FANG",
    "FAST", "FTNT", "GEHC", "GFS", "GILD", "GOOG", "GOOGL", "HON", "IDXX", "ILMN",
    "INTC", "INTU", "ISRG", "KDP", "KHC", "KLAC", "LIN", "LRCX", "LULU", "MAR",
    "MCHP", "MDB", "MDLZ", "MELI", "META", "MNST", "MRNA", "MRVL", "MSFT", "MU",
    "NFLX", "NVDA", "NXPI", "ODFL", "ON", "ORLY", "PANW", "PAYX", "PCAR", "PDD",
    "PEP", "PLTR", "PYPL", "QCOM", "REGN", "ROP", "ROST", "SBUX", "SMCI", "SNPS",
    "TEAM", "TMUS", "TSLA", "TTD", "TTWO", "TXN", "VRSK", "VRTX", "WBD", "WDAY",
    "XEL", "ZS",
]

SP500 = [
    "AAPL", "ABBV", "ABT", "ACN", "ADBE", "ADI", "ADM", "ADP", "ADSK", "AEE",
    "AEP", "AES", "AFL", "AIG", "AIZ", "AJG", "AKAM", "ALB", "ALGN", "ALK",
    "ALL", "ALLE", "AMAT", "AMCR", "AMD", "AME", "AMGN", "AMP", "AMT", "AMZN",
    "ANET", "ANSS", "AON", "AOS", "APA", "APD", "APH", "APTV", "ARE", "ATO",
    "ATVI", "AVB", "AVGO", "AVY", "AWK", "AXP", "AZO", "BA", "BAC", "BAX",
    "BBWI", "BBY", "BDX", "BEN", "BF.B", "BIO", "BIIB", "BK", "BKNG", "BKR",
    "BLK", "BMY", "BR", "BRK.B", "BRO", "BSX", "BWA", "BXP", "C", "CAG",
    "CAH", "CARR", "CAT", "CB", "CBOE", "CBRE", "CCI", "CCL", "CDAY", "CDNS",
    "CDW", "CE", "CEG", "CF", "CFG", "CHD", "CHRW", "CHTR", "CI", "CINF",
    "CL", "CLX", "CMA", "CMCSA", "CME", "CMG", "CMI", "CMS", "CNC", "CNP",
    "COF", "COO", "COP", "COST", "CPB", "CPRT", "CPT", "CRL", "CRM", "CSCO",
    "CSGP", "CSX", "CTAS", "CTLT", "CTRA", "CTSH", "CTVA", "CVS", "CVX", "CZR",
    "D", "DAL", "DD", "DE", "DFS", "DG", "DGX", "DHI", "DHR", "DIS",
    "DISH", "DLR", "DLTR", "DOV", "DOW", "DPZ", "DRI", "DTE", "DUK", "DVA",
    "DVN", "DXC", "DXCM", "EA", "EBAY", "ECL", "ED", "EFX", "EIX", "EL",
    "EMN", "EMR", "ENPH", "EOG", "EPAM", "EQIX", "EQR", "EQT", "ES", "ESS",
    "ETN", "ETR", "ETSY", "EVRG", "EW", "EXC", "EXPD", "EXPE", "EXR", "F",
    "FANG", "FAST", "FBHS", "FCX", "FDS", "FDX", "FE", "FFIV", "FIS", "FISV",
    "FITB", "FLT", "FMC", "FOX", "FOXA", "FRC", "FRT", "FTNT", "FTV", "GD",
    "GE", "GEHC", "GEN", "GILD", "GIS", "GL", "GLW", "GM", "GNRC", "GOOG",
    "GOOGL", "GPC", "GPN", "GRMN", "GS", "GWW", "HAL", "HAS", "HBAN", "HCA",
    "HD", "HOLX", "HON", "HPE", "HPQ", "HRL", "HSIC", "HST", "HSY", "HUM",
    "HWM", "IBM", "ICE", "IDXX", "IEX", "IFF", "ILMN", "INCY", "INTC", "INTU",
    "INVH", "IP", "IPG", "IQV", "IR", "IRM", "ISRG", "IT", "ITW", "IVZ",
    "J", "JBHT", "JCI", "JKHY", "JNJ", "JNPR", "JPM", "K", "KDP", "KEY",
    "KEYS", "KHC", "KIM", "KLAC", "KMB", "KMI", "KMX", "KO", "KR", "L",
    "LDOS", "LEN", "LH", "LHX", "LIN", "LKQ", "LLY", "LMT", "LNC", "LNT",
    "LOW", "LRCX", "LULU", "LUV", "LVS", "LW", "LYB", "LYV", "MA", "MAA",
    "MAR", "MAS", "MCD", "MCHP", "MCK", "MCO", "MDLZ", "MDT", "MET", "META",
    "MGM", "MHK", "MKC", "MKTX", "MLM", "MMC", "MMM", "MNST", "MO", "MOH",
    "MOS", "MPC", "MPWR", "MRK", "MRNA", "MRO", "MS", "MSCI", "MSFT", "MSI",
    "MTB", "MTCH", "MTD", "MU", "NCLH", "NDAQ", "NDSN", "NEE", "NEM", "NFLX",
    "NI", "NKE", "NOC", "NOW", "NRG", "NSC", "NTAP", "NTRS", "NUE", "NVDA",
    "NVR", "NWL", "NWS", "NWSA", "NXPI", "O", "ODFL", "OGN", "OKE", "OMC",
    "ON", "ORCL", "ORLY", "OTIS", "OXY", "PARA", "PAYC", "PAYX", "PCAR", "PCG",
    "PEAK", "PEG", "PEP", "PFE", "PFG", "PG", "PGR", "PH", "PHM", "PKG",
    "PKI", "PLD", "PM", "PNC", "PNR", "PNW", "POOL", "PPG", "PPL", "PRU",
    "PSA", "PSX", "PTC", "PVH", "PWR", "PXD", "PYPL", "QCOM", "QRVO", "RCL",
    "RE", "REG", "REGN", "RF", "RHI", "RJF", "RL", "RMD", "ROK", "ROL",
    "ROP", "ROST", "RSG", "RTX", "RVTY", "SBAC", "SBNY", "SBUX", "SCHW", "SEE",
    "SHW", "SIVB", "SJM", "SLB", "SNA", "SNPS", "SO", "SPG", "SPGI", "SRE",
    "STE", "STT", "STX", "STZ", "SWK", "SWKS", "SYF", "SYK", "SYY", "T",
    "TAP", "TDG", "TDY", "TECH", "TEL", "TER", "TFC", "TFX", "TGT", "TMO",
    "TMUS", "TPR", "TRGP", "TRMB", "TROW", "TRV", "TSCO", "TSLA", "TSN", "TT",
    "TTWO", "TXN", "TXT", "TYL", "UAL", "UDR", "UHS", "ULTA", "UNH", "UNP",
    "UPS", "URI", "USB", "V", "VFC", "VICI", "VLO", "VMC", "VRSK", "VRSN",
    "VRTX", "VTR", "VTRS", "VZ", "WAB", "WAT", "WBA", "WBD", "WDC", "WEC",
    "WELL", "WFC", "WHR", "WM", "WMB", "WMT", "WRB", "WRK", "WST", "WTW",
    "WY", "WYNN", "XEL", "XOM", "XRAY", "XYL", "YUM", "ZBH", "ZBRA", "ZION", "ZTS",
]

def _load_symbol_file(filename):
    """Load symbols from a text file in the Symbols directory."""
    path = Path(os.path.dirname(__file__)).parent / "Symbols" / filename
    if not path.exists():
        return []
    with open(path) as f:
        return [line.strip() for line in f if line.strip()]

UNIVERSES = {
    "moxie_research": {"name": "Moxie Research", "tickers": MOXIE_RESEARCH},
    "nasdaq100": {"name": "NASDAQ 100", "tickers": NASDAQ_100},
    "sp500": {"name": "S&P 500", "tickers": SP500},
}

# Auto-load all .txt files from the Symbols folder as universes
_symbols_dir = Path(os.path.dirname(__file__)).parent / "Symbols"
if _symbols_dir.exists():
    for _f in sorted(_symbols_dir.glob("*.txt")):
        _key = _f.stem.lower().replace(" ", "_")
        _tickers = _load_symbol_file(_f.name)
        if _tickers:
            UNIVERSES[_key] = {"name": _f.stem, "tickers": _tickers}

# "ALL" universe — deduplicated union of every other universe
_all_tickers = sorted(set(t for u in UNIVERSES.values() for t in u["tickers"]))
UNIVERSES = {"all": {"name": "ALL", "tickers": _all_tickers}, **UNIVERSES}

UNIVERSES["custom"] = {"name": "Custom", "tickers": load_custom_watchlist()}

# ─── MOXIE Calculation ───

def _ema(series, span):
    return series.ewm(span=span, adjust=False).mean()

def calc_moxie(df, fast=12, slow=26, sig=9, multiplier=3.0):
    close = df["Close"] if "Close" in df.columns else df["close"]
    macd_line = _ema(close, fast) - _ema(close, slow)
    signal_line = _ema(macd_line, sig)
    return (macd_line - signal_line) * multiplier

# ─── Data Fetching ───

def fetch_yahoo(ticker, interval="1d", period="2y"):
    cache_file = DATA_DIR / f"{ticker}_{interval}_{period}.parquet"
    if cache_file.exists():
        import datetime as dt
        cache_age = dt.datetime.now() - dt.datetime.fromtimestamp(cache_file.stat().st_mtime)
        max_age = dt.timedelta(hours=1) if "m" in interval or "h" in interval else dt.timedelta(days=1)
        if cache_age < max_age:
            return pd.read_parquet(cache_file)
    try:
        stock = yf.Ticker(ticker)
        data = stock.history(period=period, interval=interval)
    except Exception:
        return None
    if data is None or data.empty:
        return None
    data.index.name = "datetime"
    try:
        data.to_parquet(cache_file)
    except Exception:
        pass
    return data

def prefilter_universe(tickers, min_price=8.0, max_price=200.0, min_volume=250000):
    if not tickers:
        return [], {}
    try:
        data = yf.download(tickers, period="5d", interval="1d", progress=False, threads=True)
    except Exception:
        return tickers, {}
    if data.empty:
        return [], {}

    survivors, price_data = [], {}
    if isinstance(data.columns, pd.MultiIndex):
        for t in tickers:
            try:
                close_col = data["Close"][t] if t in data["Close"].columns else None
                vol_col = data["Volume"][t] if t in data["Volume"].columns else None
                if close_col is None or vol_col is None:
                    continue
                last_close = float(close_col.dropna().iloc[-1]) if not close_col.dropna().empty else 0
                last_vol = float(vol_col.dropna().iloc[-1]) if not vol_col.dropna().empty else 0
                if min_price <= last_close <= max_price and last_vol >= min_volume:
                    prev_close = float(close_col.dropna().iloc[-2]) if len(close_col.dropna()) > 1 else last_close
                    chg = ((last_close / prev_close) - 1) * 100 if prev_close else 0
                    survivors.append(t)
                    price_data[t] = {"price": round(last_close, 2), "volume": int(last_vol), "change_pct": round(chg, 2)}
            except Exception:
                continue
    else:
        t = tickers[0]
        try:
            last_close = float(data["Close"].dropna().iloc[-1])
            last_vol = float(data["Volume"].dropna().iloc[-1])
            if min_price <= last_close <= max_price and last_vol >= min_volume:
                prev = float(data["Close"].dropna().iloc[-2]) if len(data["Close"].dropna()) > 1 else last_close
                chg = ((last_close / prev) - 1) * 100 if prev else 0
                return [t], {t: {"price": round(last_close, 2), "volume": int(last_vol), "change_pct": round(chg, 2)}}
        except Exception:
            pass
        return [], {}
    return survivors, price_data


# ═══════════════════════════════════════════════════════════════════════════════
# SCAN REGISTRY — add new scans here
# ═══════════════════════════════════════════════════════════════════════════════

TIMEFRAME_CONFIGS = {
    "Daily": {"chart_tf": "1d", "htf": "1wk", "chart_period": "1y", "htf_period": "2y", "tv_interval": "D"},
    "1H":    {"chart_tf": "1h", "htf": "1d",  "chart_period": "730d", "htf_period": "2y", "tv_interval": "60"},
    "15min": {"chart_tf": "15m", "htf": "2h", "chart_period": "60d", "htf_period": "730d", "tv_interval": "15"},
    "5min":  {"chart_tf": "5m",  "htf": "1h", "chart_period": "5d",  "htf_period": "60d",  "tv_interval": "5"},
}

# Cache TTL in seconds per timeframe
CACHE_TTL = {"Daily": 86400, "1H": 3600, "15min": 900, "5min": 600}

# ─── Options Expiry Classification ───
_options_cache = {}  # ticker -> {"expiry_type": str, "ts": timestamp}
_OPTIONS_CACHE_TTL = 86400  # 24h

def classify_options_expiry(ticker):
    """Classify a ticker's options expiry frequency.

    Categories:
      0DTE    — expires every trading day (SPY, QQQ, IWM, etc.)
      MWF     — expires 2-3x per week, e.g. Mon/Wed/Fri (TSLA, NVDA, META, etc.)
      WEEKLY  — expires every Friday (MU, AMZN, etc.)
      MONTHLY — standard 3rd-Friday monthly expirations only
      NONE    — no options available
    """
    now = time.time()
    cached = _options_cache.get(ticker)
    if cached and (now - cached["ts"]) < _OPTIONS_CACHE_TTL:
        return cached["expiry_type"]

    try:
        t = yf.Ticker(ticker)
        expirations = t.options  # tuple of 'YYYY-MM-DD' strings
        if not expirations:
            _options_cache[ticker] = {"expiry_type": "NONE", "ts": now}
            return "NONE"

        from datetime import date
        today = date.today()

        # Collect expirations in the next 30 days for better sampling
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
            result = "MONTHLY"
        else:
            # Check unique weekdays across ALL near-term expirations
            weekdays = set(d.weekday() for d in near)  # 0=Mon 1=Tue 2=Wed 3=Thu 4=Fri

            # Also check the nearest week specifically (next 7 days)
            # MWF stocks only list multi-day expirations for the nearest week
            nearest_week = [d for d in near if (d - today).days <= 7]
            nearest_weekdays = set(d.weekday() for d in nearest_week)

            # Group by ISO week for weekly vs monthly check
            weeks = {}
            for d in near:
                wk = d.isocalendar()[1]
                weeks.setdefault(wk, []).append(d)

            # 0DTE: 4-5 different weekdays have expirations (every trading day)
            if len(weekdays) >= 4:
                result = "0DTE"
            # MWF: 2-3 different weekdays in near-term (Mon/Wed/Fri, Wed/Fri, etc.)
            elif len(nearest_weekdays) >= 2 or (len(weekdays) >= 3):
                result = "MWF"
            # WEEKLY: at least 3 expirations across 3+ weeks (every Friday)
            elif len(near) >= 3 and len(weeks) >= 3:
                result = "WEEKLY"
            # Fewer expirations = monthly
            else:
                result = "MONTHLY"

        _options_cache[ticker] = {"expiry_type": result, "ts": now}
        return result
    except Exception:
        _options_cache[ticker] = {"expiry_type": "NONE", "ts": now}
        return "NONE"


def enrich_with_options(results):
    """Add options expiry classification to scan results in parallel."""
    tickers = list(set(r["ticker"] for r in results))
    # Fetch options data in parallel
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(classify_options_expiry, t): t for t in tickers}
        expiry_map = {}
        for fut in as_completed(futures):
            t = futures[fut]
            try:
                expiry_map[t] = fut.result()
            except Exception:
                expiry_map[t] = "NONE"
    for r in results:
        r["options_expiry"] = expiry_map.get(r["ticker"], "NONE")
    return results


def _scan_trampoline_ticker(ticker, tf_cfg, params, price_info):
    """Check one ticker for trampoline conditions."""
    try:
        chart_df = fetch_yahoo(ticker, interval=tf_cfg["chart_tf"], period=tf_cfg["chart_period"])
        if chart_df is None or len(chart_df) < params.get("sma_period", 50):
            return None
        htf_df = fetch_yahoo(ticker, interval=tf_cfg["htf"], period=tf_cfg["htf_period"])
        if htf_df is None or len(htf_df) < 30:
            return None

        htf_moxie = calc_moxie(htf_df)
        if len(htf_moxie) < 3:
            return None

        moxie_val = float(htf_moxie.iloc[-2])
        moxie_prev = float(htf_moxie.iloc[-3])

        close = chart_df["Close"] if "Close" in chart_df.columns else chart_df["close"]
        sma_period = params.get("sma_period", 50)
        sma = close.rolling(window=sma_period).mean()
        last_close = float(close.iloc[-1])
        last_sma = float(sma.iloc[-1])
        if pd.isna(last_sma):
            return None

        if not (moxie_val > 0 and last_close < last_sma):
            return None

        dist_pct = ((last_close - last_sma) / last_sma) * 100
        return {
            "ticker": ticker,
            "moxie": round(moxie_val, 4),
            "moxie_prev": round(moxie_prev, 4),
            "moxie_rising": moxie_val > moxie_prev,
            "price": price_info.get("price", round(last_close, 2)),
            "change_pct": price_info.get("change_pct", 0),
            "sma": round(last_sma, 2),
            "dist_pct": round(dist_pct, 2),
            "volume": price_info.get("volume", 0),
            "tv_interval": tf_cfg["tv_interval"],
        }
    except Exception:
        return None


def scan_trampoline(tickers, tf_name, tf_cfg, params, progress_cb):
    """Run trampoline scan: HTF MOXIE > 0 + price < SMA50."""
    survivors, price_data = prefilter_universe(
        tickers, params.get("min_price", 8), params.get("max_price", 200), params.get("min_volume", 250000))

    if not survivors:
        return []

    results = []
    done = 0
    total = len(survivors)

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_scan_trampoline_ticker, t, tf_cfg, params, price_data.get(t, {})): t
            for t in survivors
        }
        for f in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: x["dist_pct"])
    return results


def _scan_regime_rider_ticker(ticker, tf_cfg, params, price_info):
    """Check one ticker for Regime Rider (S14c) signal."""
    try:
        chart_df = fetch_yahoo(ticker, interval=tf_cfg["chart_tf"], period=tf_cfg["chart_period"])
        if chart_df is None or len(chart_df) < 30:
            return None
        htf_df = fetch_yahoo(ticker, interval=tf_cfg["htf"], period=tf_cfg["htf_period"])
        if htf_df is None or len(htf_df) < 30:
            return None

        # MOXIE on HTF, shifted by 1 for no lookahead
        htf_moxie = calc_moxie(htf_df)
        moxie_shifted = htf_moxie.shift(1)
        moxie_std = float(htf_moxie.dropna().std())
        if moxie_std == 0:
            return None
        tol = moxie_std * params.get("tolerance_pct", 5.0) / 100.0

        # Forward-fill MOXIE to chart TF
        moxie_daily = pd.DataFrame({"moxie": moxie_shifted}, index=htf_df.index)
        moxie_daily.index = moxie_daily.index.normalize()

        close = chart_df["Close"] if "Close" in chart_df.columns else chart_df["close"]
        close_vals = close.values
        n = len(close_vals)

        # Map MOXIE to chart bars
        moxie_arr = np.full(n, np.nan)
        for i, idx in enumerate(chart_df.index):
            day = idx.normalize()
            if day in moxie_daily.index:
                val = moxie_daily.loc[day, "moxie"]
                if hasattr(val, "iloc"):
                    val = val.iloc[-1]
                moxie_arr[i] = val
        # Forward fill
        for i in range(1, n):
            if np.isnan(moxie_arr[i]) and not np.isnan(moxie_arr[i - 1]):
                moxie_arr[i] = moxie_arr[i - 1]

        # EMA 8/21
        fast_p = params.get("fast_ema", 8)
        slow_p = params.get("slow_ema", 21)
        if n <= slow_p:
            return None

        ema_f = np.full(n, np.nan)
        ema_s = np.full(n, np.nan)
        ema_f[fast_p - 1] = np.mean(close_vals[:fast_p])
        ema_s[slow_p - 1] = np.mean(close_vals[:slow_p])
        kf = 2.0 / (fast_p + 1)
        ks = 2.0 / (slow_p + 1)
        for i in range(fast_p, n):
            ema_f[i] = close_vals[i] * kf + ema_f[i - 1] * (1 - kf)
        for i in range(slow_p, n):
            ema_s[i] = close_vals[i] * ks + ema_s[i - 1] * (1 - ks)

        # Build flip periods
        flips = []
        current_dir = None
        start = slow_p
        for i in range(slow_p, n):
            if np.isnan(ema_f[i]) or np.isnan(ema_s[i]):
                continue
            d = "long" if ema_f[i] > ema_s[i] else "short"
            if d != current_dir:
                if current_dir is not None:
                    flips.append({"start": start, "end": i - 1, "dir": current_dir})
                current_dir = d
                start = i
        if current_dir:
            flips.append({"start": start, "end": n - 1, "dir": current_dir})

        if len(flips) < 2:
            return None

        # Check current flip (last one) — is it an active Regime Rider signal?
        curr = flips[-1]
        prev = flips[-2]

        # Check conviction on previous flip
        vals = moxie_arr[prev["start"]:prev["end"] + 1]
        valid = [m for m in vals if not np.isnan(m)]
        if not valid:
            return None

        signal_dir = None
        if curr["dir"] == "long":
            if all(m > -tol for m in valid):
                signal_dir = "LONG"
        elif curr["dir"] == "short":
            if all(m < tol for m in valid):
                signal_dir = "SHORT"

        if signal_dir is None:
            return None

        last_close = float(close_vals[-1])
        last_moxie = float(moxie_arr[-1]) if not np.isnan(moxie_arr[-1]) else 0
        entry_price = float(close_vals[curr["start"]])
        entry_date = str(chart_df.index[curr["start"]])[:10]
        current_pnl = ((last_close / entry_price) - 1) * 100 if signal_dir == "LONG" else ((entry_price / last_close) - 1) * 100
        bars_in_trade = n - curr["start"]

        return {
            "ticker": ticker,
            "signal": signal_dir,
            "entry_date": entry_date,
            "entry_price": round(entry_price, 2),
            "price": price_info.get("price", round(last_close, 2)),
            "change_pct": price_info.get("change_pct", 0),
            "pnl_pct": round(current_pnl, 2),
            "moxie": round(last_moxie, 4),
            "moxie_std": round(moxie_std, 2),
            "tolerance": round(tol, 2),
            "ema_fast": round(float(ema_f[-1]), 2) if not np.isnan(ema_f[-1]) else 0,
            "ema_slow": round(float(ema_s[-1]), 2) if not np.isnan(ema_s[-1]) else 0,
            "bars_in_trade": bars_in_trade,
            "volume": price_info.get("volume", 0),
            "tv_interval": tf_cfg["tv_interval"],
        }
    except Exception:
        return None


def scan_regime_rider(tickers, tf_name, tf_cfg, params, progress_cb):
    """Run Regime Rider scan across universe."""
    # No price filter — scan everything
    results = []
    done = 0
    total = len(tickers)

    # Get basic price info via batch download
    try:
        batch = yf.download(tickers, period="5d", interval="1d", progress=False, threads=True)
        price_data = {}
        if not batch.empty and isinstance(batch.columns, pd.MultiIndex):
            for t in tickers:
                try:
                    c = batch["Close"][t].dropna()
                    v = batch["Volume"][t].dropna()
                    if len(c) >= 2:
                        price_data[t] = {
                            "price": round(float(c.iloc[-1]), 2),
                            "volume": int(v.iloc[-1]),
                            "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                        }
                except Exception:
                    pass
        elif not batch.empty:
            t = tickers[0]
            c = batch["Close"].dropna()
            v = batch["Volume"].dropna()
            if len(c) >= 2:
                price_data[t] = {
                    "price": round(float(c.iloc[-1]), 2),
                    "volume": int(v.iloc[-1]),
                    "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                }
    except Exception:
        price_data = {}

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_scan_regime_rider_ticker, t, tf_cfg, params, price_data.get(t, {})): t
            for t in tickers
        }
        for f in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    # Sort by P&L (best performing active trades first)
    results.sort(key=lambda x: x["entry_date"], reverse=True)
    return results


# ═══════════════════════════════════════════════════════════════════════════════
# 2:30 SCAN — simulate today's close to predict Regime Rider entries
# ═══════════════════════════════════════════════════════════════════════════════

def _scan_preclose_ticker(ticker, params, price_info):
    """Check if ticker would trigger Regime Rider if it closes at current price."""
    try:
        # Fetch daily data (closed bars only)
        chart_df = fetch_yahoo(ticker, interval="1d", period="1y")
        if chart_df is None or len(chart_df) < 30:
            return None

        # Weekly MOXIE for conviction check
        htf_df = fetch_yahoo(ticker, interval="1wk", period="2y")
        if htf_df is None or len(htf_df) < 30:
            return None

        htf_moxie = calc_moxie(htf_df)
        moxie_shifted = htf_moxie.shift(1)
        moxie_std = float(htf_moxie.dropna().std())
        if moxie_std == 0:
            return None
        tol = moxie_std * params.get("tolerance_pct", 5.0) / 100.0

        close = chart_df["Close"] if "Close" in chart_df.columns else chart_df["close"]
        close_vals = close.values
        n = len(close_vals)

        fast_p = params.get("fast_ema", 8)
        slow_p = params.get("slow_ema", 21)
        if n <= slow_p + 1:
            return None

        # Today's bar might be included (incomplete). Use up to n-1 for "yesterday".
        # Compute EMAs on bars up to yesterday only (exclude last bar).
        yest_n = n - 1
        ema_f = np.full(yest_n, np.nan)
        ema_s = np.full(yest_n, np.nan)
        ema_f[fast_p - 1] = np.mean(close_vals[:fast_p])
        ema_s[slow_p - 1] = np.mean(close_vals[:slow_p])
        kf = 2.0 / (fast_p + 1)
        ks = 2.0 / (slow_p + 1)
        for i in range(fast_p, yest_n):
            ema_f[i] = close_vals[i] * kf + ema_f[i - 1] * (1 - kf)
        for i in range(slow_p, yest_n):
            ema_s[i] = close_vals[i] * ks + ema_s[i - 1] * (1 - ks)

        # Yesterday's EMAs (last fully closed bar)
        ema_f_yesterday = ema_f[-1]
        ema_s_yesterday = ema_s[-1]
        if np.isnan(ema_f_yesterday) or np.isnan(ema_s_yesterday):
            return None

        # Current state: which side is EMA8 on yesterday?
        yesterday_long = ema_f_yesterday > ema_s_yesterday

        # Get current live price (today's latest, which is the last bar in data)
        current_price = float(close_vals[-1])

        # Simulate today's EMAs if close = current_price
        sim_ema_f = current_price * kf + ema_f_yesterday * (1 - kf)
        sim_ema_s = current_price * ks + ema_s_yesterday * (1 - ks)
        sim_long = sim_ema_f > sim_ema_s

        # Would a crossover happen?
        if sim_long == yesterday_long:
            return None  # No crossover at current price

        # Compute threshold price: the exact price where EMA8 = EMA21
        # sim_ema_f = P * kf + ema_f_yesterday * (1-kf)
        # sim_ema_s = P * ks + ema_s_yesterday * (1-ks)
        # Set equal: P * kf + ema_f_yesterday*(1-kf) = P * ks + ema_s_yesterday*(1-ks)
        # P * (kf - ks) = ema_s_yesterday*(1-ks) - ema_f_yesterday*(1-kf)
        denom = kf - ks
        if abs(denom) < 1e-12:
            return None
        threshold_price = (ema_s_yesterday * (1 - ks) - ema_f_yesterday * (1 - kf)) / denom

        # What direction would the new signal be?
        if sim_long and not yesterday_long:
            signal_dir = "LONG"
        elif not sim_long and yesterday_long:
            signal_dir = "SHORT"
        else:
            return None

        # Check MOXIE conviction: map MOXIE to daily (up to yesterday), build flips
        moxie_daily = pd.DataFrame({"moxie": moxie_shifted}, index=htf_df.index)
        moxie_daily.index = moxie_daily.index.normalize()
        moxie_arr = np.full(yest_n, np.nan)
        for i in range(yest_n):
            idx = chart_df.index[i]
            day = idx.normalize()
            if day in moxie_daily.index:
                val = moxie_daily.loc[day, "moxie"]
                if hasattr(val, "iloc"):
                    val = val.iloc[-1]
                moxie_arr[i] = val
        for i in range(1, yest_n):
            if np.isnan(moxie_arr[i]) and not np.isnan(moxie_arr[i - 1]):
                moxie_arr[i] = moxie_arr[i - 1]

        # Build flip periods on yesterday's closed bars
        flips = []
        current_dir = None
        start = slow_p
        for i in range(slow_p, yest_n):
            if np.isnan(ema_f[i]) or np.isnan(ema_s[i]):
                continue
            d = "long" if ema_f[i] > ema_s[i] else "short"
            if d != current_dir:
                if current_dir is not None:
                    flips.append({"start": start, "end": i - 1, "dir": current_dir})
                current_dir = d
                start = i
        if current_dir:
            flips.append({"start": start, "end": yest_n - 1, "dir": current_dir})

        if len(flips) < 1:
            return None

        # The current (last) flip would become the "previous" flip after today's crossover
        prev = flips[-1]
        vals = moxie_arr[prev["start"]:prev["end"] + 1]
        valid = [m for m in vals if not np.isnan(m)]
        if not valid:
            return None

        conviction_pass = False
        if signal_dir == "LONG":
            # Previous flip was short — MOXIE should have stayed positive (bullish regime held)
            conviction_pass = all(m > -tol for m in valid)
        elif signal_dir == "SHORT":
            # Previous flip was long — MOXIE should have stayed negative (bearish regime held)
            conviction_pass = all(m < tol for m in valid)

        if not conviction_pass:
            return None

        last_moxie = float(moxie_arr[-1]) if len(moxie_arr) > 0 and not np.isnan(moxie_arr[-1]) else 0
        margin_pct = abs(current_price - threshold_price) / threshold_price * 100

        return {
            "ticker": ticker,
            "signal": signal_dir,
            "current_price": round(current_price, 2),
            "threshold_price": round(threshold_price, 2),
            "margin_pct": round(margin_pct, 2),
            "above_threshold": bool(current_price > threshold_price),
            "ema_fast_yesterday": round(ema_f_yesterday, 2),
            "ema_slow_yesterday": round(ema_s_yesterday, 2),
            "sim_ema_fast": round(sim_ema_f, 2),
            "sim_ema_slow": round(sim_ema_s, 2),
            "moxie": round(last_moxie, 4),
            "moxie_std": round(moxie_std, 2),
            "tolerance": round(tol, 2),
            "volume": price_info.get("volume", 0),
            "change_pct": price_info.get("change_pct", 0),
            "scan_date": datetime.now().strftime("%Y-%m-%d"),
            "tv_interval": "D",
        }
    except Exception:
        return None


def scan_preclose(tickers, tf_name, tf_cfg, params, progress_cb):
    """Pre-close preview: which tickers would trigger Regime Rider at today's close?"""
    results = []
    done = 0
    total = len(tickers)

    # Batch download for current prices
    try:
        batch = yf.download(tickers, period="5d", interval="1d", progress=False, threads=True)
        price_data = {}
        if not batch.empty and isinstance(batch.columns, pd.MultiIndex):
            for t in tickers:
                try:
                    c = batch["Close"][t].dropna()
                    v = batch["Volume"][t].dropna()
                    if len(c) >= 2:
                        price_data[t] = {
                            "price": round(float(c.iloc[-1]), 2),
                            "volume": int(v.iloc[-1]),
                            "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                        }
                except Exception:
                    pass
        elif not batch.empty:
            t = tickers[0]
            c = batch["Close"].dropna()
            v = batch["Volume"].dropna()
            if len(c) >= 2:
                price_data[t] = {
                    "price": round(float(c.iloc[-1]), 2),
                    "volume": int(v.iloc[-1]),
                    "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                }
    except Exception:
        price_data = {}

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_scan_preclose_ticker, t, params, price_data.get(t, {})): t
            for t in tickers
        }
        for f in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: x["margin_pct"])
    return results


# ═══════════════════════════════════════════════════════════════════════════════
# READY TO RIDE — stocks approaching a Regime Rider crossover
# ═══════════════════════════════════════════════════════════════════════════════

def _scan_radar_ticker(ticker, params, price_info):
    """Check if ticker is approaching a Regime Rider crossover (multi-day lookahead)."""
    try:
        chart_df = fetch_yahoo(ticker, interval="1d", period="1y")
        if chart_df is None or len(chart_df) < 50:
            return None
        htf_df = fetch_yahoo(ticker, interval="1wk", period="2y")
        if htf_df is None or len(htf_df) < 30:
            return None

        # MOXIE on HTF
        htf_moxie = calc_moxie(htf_df)
        moxie_shifted = htf_moxie.shift(1)
        moxie_std = float(htf_moxie.dropna().std())
        if moxie_std == 0:
            return None
        tol = moxie_std * params.get("tolerance_pct", 5.0) / 100.0

        close = chart_df["Close"] if "Close" in chart_df.columns else chart_df["close"]
        close_vals = close.values
        n = len(close_vals)

        fast_p = params.get("fast_ema", 8)
        slow_p = params.get("slow_ema", 21)
        if n <= slow_p + 5:
            return None

        # Compute EMAs through yesterday (exclude today's bar)
        yest_n = n - 1
        ema_f = np.full(yest_n, np.nan)
        ema_s = np.full(yest_n, np.nan)
        ema_f[fast_p - 1] = np.mean(close_vals[:fast_p])
        ema_s[slow_p - 1] = np.mean(close_vals[:slow_p])
        kf = 2.0 / (fast_p + 1)
        ks = 2.0 / (slow_p + 1)
        for i in range(fast_p, yest_n):
            ema_f[i] = close_vals[i] * kf + ema_f[i - 1] * (1 - kf)
        for i in range(slow_p, yest_n):
            ema_s[i] = close_vals[i] * ks + ema_s[i - 1] * (1 - ks)

        ema_f_now = ema_f[-1]
        ema_s_now = ema_s[-1]
        if np.isnan(ema_f_now) or np.isnan(ema_s_now):
            return None

        current_price = float(close_vals[-1])
        price_for_display = price_info.get("price", current_price)

        # Current gap as % of price
        gap = ema_f_now - ema_s_now
        gap_pct = abs(gap) / current_price * 100
        currently_long = gap > 0

        # Skip if already very close (pre-close preview handles that) or too far
        max_gap_pct = params.get("max_gap_pct", 3.0)
        if gap_pct > max_gap_pct:
            return None  # Too far from crossover
        if gap_pct < 0.05:
            return None  # Basically already crossing — pre-close handles this

        # Convergence rate: compare gap now vs 5 bars ago
        lookback = 5
        if yest_n > lookback + slow_p:
            gap_5ago = ema_f[-1 - lookback] - ema_s[-1 - lookback]
            if not np.isnan(gap_5ago):
                convergence_per_bar = (abs(gap_5ago) - abs(gap)) / lookback
            else:
                convergence_per_bar = 0
        else:
            convergence_per_bar = 0

        # Only show if EMAs are converging (gap shrinking)
        if convergence_per_bar <= 0:
            return None  # Diverging, not approaching

        # Estimate bars to crossover
        if convergence_per_bar > 0:
            est_bars = abs(gap) / convergence_per_bar
        else:
            est_bars = 999

        # Cap at reasonable lookahead
        if est_bars > 15:
            return None  # Too far out to be useful

        # Threshold price for crossover tomorrow
        denom = kf - ks
        if abs(denom) < 1e-12:
            return None
        threshold_price = (ema_s_now * (1 - ks) - ema_f_now * (1 - kf)) / denom
        threshold_dist_pct = (threshold_price - current_price) / current_price * 100

        # What direction would the signal be?
        if currently_long:
            pending_signal = "SHORT"  # EMAs converging from long side → short cross coming
        else:
            pending_signal = "LONG"   # EMAs converging from short side → long cross coming

        # MOXIE conviction pre-check: would conviction pass if crossover happened now?
        moxie_daily = pd.DataFrame({"moxie": moxie_shifted}, index=htf_df.index)
        moxie_daily.index = moxie_daily.index.normalize()
        moxie_arr = np.full(yest_n, np.nan)
        for i in range(yest_n):
            idx = chart_df.index[i]
            day = idx.normalize()
            if day in moxie_daily.index:
                val = moxie_daily.loc[day, "moxie"]
                if hasattr(val, "iloc"):
                    val = val.iloc[-1]
                moxie_arr[i] = val
        for i in range(1, yest_n):
            if np.isnan(moxie_arr[i]) and not np.isnan(moxie_arr[i - 1]):
                moxie_arr[i] = moxie_arr[i - 1]

        # Build flip periods on yesterday's bars
        flips = []
        current_dir = None
        start = slow_p
        for i in range(slow_p, yest_n):
            if np.isnan(ema_f[i]) or np.isnan(ema_s[i]):
                continue
            d = "long" if ema_f[i] > ema_s[i] else "short"
            if d != current_dir:
                if current_dir is not None:
                    flips.append({"start": start, "end": i - 1, "dir": current_dir})
                current_dir = d
                start = i
        if current_dir:
            flips.append({"start": start, "end": yest_n - 1, "dir": current_dir})

        if len(flips) < 1:
            return None

        # Check conviction on current flip (would become "previous" after crossover)
        prev = flips[-1]
        vals = moxie_arr[prev["start"]:prev["end"] + 1]
        valid = [m for m in vals if not np.isnan(m)]
        if not valid:
            return None

        conviction_pass = False
        if pending_signal == "LONG":
            conviction_pass = all(m > -tol for m in valid)
        elif pending_signal == "SHORT":
            conviction_pass = all(m < tol for m in valid)

        if not conviction_pass:
            return None  # MOXIE would reject this crossover

        last_moxie = float(moxie_arr[-1]) if len(moxie_arr) > 0 and not np.isnan(moxie_arr[-1]) else 0

        return {
            "ticker": ticker,
            "signal": pending_signal,
            "gap_pct": round(gap_pct, 3),
            "convergence_rate": round(convergence_per_bar, 4),
            "est_bars": round(est_bars, 1),
            "threshold_price": round(threshold_price, 2),
            "threshold_dist_pct": round(threshold_dist_pct, 2),
            "current_price": round(price_for_display, 2),
            "ema_fast": round(float(ema_f_now), 2),
            "ema_slow": round(float(ema_s_now), 2),
            "moxie": round(last_moxie, 4),
            "moxie_std": round(moxie_std, 2),
            "tolerance": round(tol, 2),
            "volume": price_info.get("volume", 0),
            "change_pct": price_info.get("change_pct", 0),
            "tv_interval": "D",
        }
    except Exception:
        return None


def scan_radar(tickers, tf_name, tf_cfg, params, progress_cb):
    """Radar: find stocks approaching a Regime Rider crossover."""
    results = []
    done = 0
    total = len(tickers)

    try:
        batch = yf.download(tickers, period="5d", interval="1d", progress=False, threads=True)
        price_data = {}
        if not batch.empty and isinstance(batch.columns, pd.MultiIndex):
            for t in tickers:
                try:
                    c = batch["Close"][t].dropna()
                    v = batch["Volume"][t].dropna()
                    if len(c) >= 2:
                        price_data[t] = {
                            "price": round(float(c.iloc[-1]), 2),
                            "volume": int(v.iloc[-1]),
                            "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                        }
                except Exception:
                    pass
        elif not batch.empty:
            t = tickers[0]
            c = batch["Close"].dropna()
            v = batch["Volume"].dropna()
            if len(c) >= 2:
                price_data[t] = {
                    "price": round(float(c.iloc[-1]), 2),
                    "volume": int(v.iloc[-1]),
                    "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                }
    except Exception:
        price_data = {}

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_scan_radar_ticker, t, params, price_data.get(t, {})): t
            for t in tickers
        }
        for f in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: x["est_bars"])
    return results


# ═══════════════════════════════════════════════════════════════════════════════
# DECISION ZONE — stocks with MOXIE inside the 5% std dev band (neutral zone)
# ═══════════════════════════════════════════════════════════════════════════════

def _scan_decision_zone_ticker(ticker, tf_cfg, params, price_info):
    """Check if ticker's MOXIE is inside the tolerance band (decision zone)."""
    try:
        chart_df = fetch_yahoo(ticker, interval=tf_cfg["chart_tf"], period=tf_cfg["chart_period"])
        if chart_df is None or len(chart_df) < 30:
            return None
        htf_df = fetch_yahoo(ticker, interval=tf_cfg["htf"], period=tf_cfg["htf_period"])
        if htf_df is None or len(htf_df) < 30:
            return None

        # MOXIE on HTF, shifted by 1 for no lookahead
        htf_moxie = calc_moxie(htf_df)
        moxie_shifted = htf_moxie.shift(1)
        moxie_std = float(htf_moxie.dropna().std())
        if moxie_std == 0:
            return None
        tol = moxie_std * params.get("tolerance_pct", 5.0) / 100.0

        # Forward-fill MOXIE to chart TF
        moxie_daily = pd.DataFrame({"moxie": moxie_shifted}, index=htf_df.index)
        moxie_daily.index = moxie_daily.index.normalize()

        close = chart_df["Close"] if "Close" in chart_df.columns else chart_df["close"]
        close_vals = close.values
        n = len(close_vals)

        # Map MOXIE to chart bars
        moxie_arr = np.full(n, np.nan)
        for i, idx in enumerate(chart_df.index):
            day = idx.normalize()
            if day in moxie_daily.index:
                val = moxie_daily.loc[day, "moxie"]
                if hasattr(val, "iloc"):
                    val = val.iloc[-1]
                moxie_arr[i] = val
        for i in range(1, n):
            if np.isnan(moxie_arr[i]) and not np.isnan(moxie_arr[i - 1]):
                moxie_arr[i] = moxie_arr[i - 1]

        last_moxie = float(moxie_arr[-1]) if not np.isnan(moxie_arr[-1]) else None
        if last_moxie is None:
            return None

        # Is MOXIE inside the tolerance band?
        if abs(last_moxie) > tol:
            return None

        # MOXIE direction (rising or falling)
        prev_moxie = None
        for i in range(n - 2, -1, -1):
            if not np.isnan(moxie_arr[i]) and moxie_arr[i] != last_moxie:
                prev_moxie = float(moxie_arr[i])
                break
        moxie_rising = last_moxie > prev_moxie if prev_moxie is not None else True

        # How deep into the band? 0% = at edge, 100% = dead center (zero)
        band_pct = (1 - abs(last_moxie) / tol) * 100 if tol > 0 else 0

        # Moxie as % of std dev
        moxie_pct_std = (last_moxie / moxie_std) * 100 if moxie_std > 0 else 0

        # EMA 8/21 for regime context
        fast_p = params.get("fast_ema", 8)
        slow_p = params.get("slow_ema", 21)
        if n <= slow_p:
            return None

        ema_f = np.full(n, np.nan)
        ema_s = np.full(n, np.nan)
        ema_f[fast_p - 1] = np.mean(close_vals[:fast_p])
        ema_s[slow_p - 1] = np.mean(close_vals[:slow_p])
        kf = 2.0 / (fast_p + 1)
        ks = 2.0 / (slow_p + 1)
        for i in range(fast_p, n):
            ema_f[i] = close_vals[i] * kf + ema_f[i - 1] * (1 - kf)
        for i in range(slow_p, n):
            ema_s[i] = close_vals[i] * ks + ema_s[i - 1] * (1 - ks)

        ema_regime = "LONG" if ema_f[-1] > ema_s[-1] else "SHORT"

        # Bars in zone: how long has MOXIE been inside the band?
        bars_in_zone = 0
        for i in range(n - 1, -1, -1):
            if not np.isnan(moxie_arr[i]) and abs(moxie_arr[i]) <= tol:
                bars_in_zone += 1
            else:
                break

        # Bias: combine MOXIE direction + EMA regime
        if moxie_rising and ema_regime == "LONG":
            bias = "BULLISH"
        elif not moxie_rising and ema_regime == "SHORT":
            bias = "BEARISH"
        elif moxie_rising and ema_regime == "SHORT":
            bias = "REVERSAL UP"
        elif not moxie_rising and ema_regime == "LONG":
            bias = "REVERSAL DN"
        else:
            bias = "NEUTRAL"

        last_close = float(close_vals[-1])

        return {
            "ticker": ticker,
            "bias": bias,
            "ema_regime": ema_regime,
            "moxie": round(last_moxie, 4),
            "moxie_rising": moxie_rising,
            "moxie_pct_std": round(moxie_pct_std, 2),
            "band_pct": round(band_pct, 1),
            "bars_in_zone": bars_in_zone,
            "tolerance": round(tol, 4),
            "moxie_std": round(moxie_std, 2),
            "ema_fast": round(float(ema_f[-1]), 2) if not np.isnan(ema_f[-1]) else 0,
            "ema_slow": round(float(ema_s[-1]), 2) if not np.isnan(ema_s[-1]) else 0,
            "price": price_info.get("price", round(last_close, 2)),
            "change_pct": price_info.get("change_pct", 0),
            "volume": price_info.get("volume", 0),
            "tv_interval": tf_cfg["tv_interval"],
        }
    except Exception:
        return None


def scan_decision_zone(tickers, tf_name, tf_cfg, params, progress_cb):
    """Decision Zone: find stocks with MOXIE inside the 5% std dev band."""
    results = []
    done = 0
    total = len(tickers)

    try:
        batch = yf.download(tickers, period="5d", interval="1d", progress=False, threads=True)
        price_data = {}
        if not batch.empty and isinstance(batch.columns, pd.MultiIndex):
            for t in tickers:
                try:
                    c = batch["Close"][t].dropna()
                    v = batch["Volume"][t].dropna()
                    if len(c) >= 2:
                        price_data[t] = {
                            "price": round(float(c.iloc[-1]), 2),
                            "volume": int(v.iloc[-1]),
                            "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                        }
                except Exception:
                    pass
        elif not batch.empty:
            t = tickers[0]
            c = batch["Close"].dropna()
            v = batch["Volume"].dropna()
            if len(c) >= 2:
                price_data[t] = {
                    "price": round(float(c.iloc[-1]), 2),
                    "volume": int(v.iloc[-1]),
                    "change_pct": round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2),
                }
    except Exception:
        price_data = {}

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_scan_decision_zone_ticker, t, tf_cfg, params, price_data.get(t, {})): t
            for t in tickers
        }
        for f in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: abs(x["moxie_pct_std"]))
    return results


# ═══════════════════════════════════════════════════════════════════════════════
# INSIDE CANDLE — detect inside candles, breakouts, and retests
# ═══════════════════════════════════════════════════════════════════════════════

def _detect_inside_candle(df):
    """
    Detect inside candle patterns on OHLC data.

    Inside candle = current close is within previous candle's body (open-to-close range).
    Then tracks: forming → fired up/down → retest zone.
    """
    if df is None or len(df) < 5:
        return None

    h = df["High"].values if "High" in df.columns else df["high"].values
    l = df["Low"].values if "Low" in df.columns else df["low"].values
    o = df["Open"].values if "Open" in df.columns else df["open"].values
    c = df["Close"].values if "Close" in df.columns else df["close"].values
    n = len(df)

    body_top = np.maximum(o, c)
    body_bot = np.minimum(o, c)

    # Find inside candles (close within prior body)
    is_inside = np.zeros(n, dtype=bool)
    for i in range(1, n):
        is_inside[i] = c[i] <= body_top[i - 1] and c[i] >= body_bot[i - 1]

    # Find most recent inside candle cluster within last 20 bars
    inside_end = -1
    inside_start = -1
    for j in range(n - 1, max(0, n - 21), -1):
        if is_inside[j]:
            if inside_end == -1:
                inside_end = j
            inside_start = j
        elif inside_end != -1:
            break

    if inside_end == -1:
        return None

    # Mother candle = bar before the first inside bar
    mother = inside_start - 1
    if mother < 0:
        return None

    mother_high = float(h[mother])
    mother_low = float(l[mother])
    mother_body_top = float(body_top[mother])
    mother_body_bot = float(body_bot[mother])

    inside_high = float(np.max(h[inside_start:inside_end + 1]))
    inside_low = float(np.min(l[inside_start:inside_end + 1]))
    num_inside = inside_end - inside_start + 1

    after = inside_end + 1
    last = n - 1
    current_close = float(c[last])
    current_high = float(h[last])
    current_low = float(l[last])

    # Check if it has fired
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

    if fired is None:
        return {
            "status": "FORMING",
            "zone_top": round(mother_body_top, 2),
            "zone_bot": round(mother_body_bot, 2),
            "inside_bars": num_inside,
            "bars_ago": last - inside_end,
            "fired": None,
            "price": round(current_close, 2),
        }

    # Define retest zone
    if fired == "up":
        zone_top = mother_body_top
        zone_bot = inside_low
    else:
        zone_top = inside_high
        zone_bot = mother_body_bot

    in_zone = current_low <= zone_top and current_high >= zone_bot
    bars_since_fire = last - fired_bar

    if in_zone and bars_since_fire > 0:
        status = "BUY" if fired == "up" else "SELL"
    elif bars_since_fire == 0:
        status = "FIRED UP" if fired == "up" else "FIRED DOWN"
    else:
        status = "ZONE"

    return {
        "status": status,
        "zone_top": round(zone_top, 2),
        "zone_bot": round(zone_bot, 2),
        "inside_bars": num_inside,
        "bars_ago": bars_since_fire,
        "fired": fired,
        "price": round(current_close, 2),
    }


# Inside candle TF configs (no MOXIE needed)
IC_TIMEFRAMES = {
    "Daily": {"interval": "1d", "period": "6mo", "tv_interval": "D"},
    "1H":    {"interval": "1h", "period": "60d", "tv_interval": "60"},
    "15min": {"interval": "15m", "period": "30d", "tv_interval": "15"},
    "Weekly": {"interval": "1wk", "period": "2y", "tv_interval": "W"},
}


def _scan_inside_candle_ticker(ticker, tf_cfg, params, price_info):
    """Check one ticker for inside candle patterns."""
    try:
        df = fetch_yahoo(ticker, interval=tf_cfg["interval"], period=tf_cfg["period"])
        if df is None or len(df) < 10:
            return None

        sig = _detect_inside_candle(df)
        if sig is None:
            return None

        # Only return actionable results
        if sig["status"] not in ("BUY", "SELL", "FORMING", "FIRED UP", "FIRED DOWN"):
            if not params.get("show_zones", False):
                return None

        return {
            "ticker": ticker,
            "status": sig["status"],
            "zone_top": sig["zone_top"],
            "zone_bot": sig["zone_bot"],
            "inside_bars": sig["inside_bars"],
            "bars_ago": sig["bars_ago"],
            "fired": sig["fired"],
            "price": price_info.get("price", sig["price"]),
            "change_pct": price_info.get("change_pct", 0),
            "volume": price_info.get("volume", 0),
            "zone_width_pct": round((sig["zone_top"] - sig["zone_bot"]) / sig["price"] * 100, 2) if sig["price"] > 0 else 0,
            "tv_interval": tf_cfg["tv_interval"],
        }
    except Exception:
        return None


def scan_inside_candle(tickers, tf_name, tf_cfg, params, progress_cb):
    """Inside Candle: find stocks with inside candle patterns."""
    ic_cfg = IC_TIMEFRAMES.get(tf_name, IC_TIMEFRAMES["Daily"])
    interval = ic_cfg["interval"]
    period = ic_cfg["period"]
    tv_interval = ic_cfg["tv_interval"]

    results = []
    total = len(tickers)

    # Batch download all OHLCV data at once — MUCH faster than per-ticker
    print(f"    Batch downloading {len(tickers)} tickers ({interval}/{period})...")
    try:
        batch = yf.download(tickers, period=period, interval=interval, progress=False, threads=True)
    except Exception as e:
        print(f"    Batch download failed: {e}")
        progress_cb(total, total)
        return results

    if batch.empty:
        progress_cb(total, total)
        return results

    is_multi = isinstance(batch.columns, pd.MultiIndex) and len(tickers) > 1

    for i, t in enumerate(tickers):
        progress_cb(i + 1, total)
        try:
            if is_multi:
                df = pd.DataFrame({
                    "Open": batch["Open"][t],
                    "High": batch["High"][t],
                    "Low": batch["Low"][t],
                    "Close": batch["Close"][t],
                    "Volume": batch["Volume"][t],
                }).dropna()
            else:
                df = batch[["Open", "High", "Low", "Close", "Volume"]].dropna()

            if len(df) < 10:
                continue

            sig = _detect_inside_candle(df)
            if sig is None:
                continue

            if sig["status"] not in ("BUY", "SELL", "FORMING", "FIRED UP", "FIRED DOWN"):
                if not params.get("show_zones", False):
                    continue

            # Price info from last 2 bars
            c = df["Close"]
            price = round(float(c.iloc[-1]), 2)
            change_pct = round(((float(c.iloc[-1]) / float(c.iloc[-2])) - 1) * 100, 2) if len(c) >= 2 else 0
            volume = int(df["Volume"].iloc[-1]) if "Volume" in df.columns else 0

            results.append({
                "ticker": t,
                "status": sig["status"],
                "zone_top": sig["zone_top"],
                "zone_bot": sig["zone_bot"],
                "inside_bars": sig["inside_bars"],
                "bars_ago": sig["bars_ago"],
                "fired": sig["fired"],
                "price": price,
                "change_pct": change_pct,
                "volume": volume,
                "zone_width_pct": round((sig["zone_top"] - sig["zone_bot"]) / price * 100, 2) if price > 0 else 0,
                "tv_interval": tv_interval,
            })
        except Exception:
            continue

    # Sort: BUY/SELL first, then FORMING, then FIRED, then ZONE — within each group by bars_ago
    status_order = {"BUY": 0, "SELL": 0, "FORMING": 1, "FIRED UP": 2, "FIRED DOWN": 2, "ZONE": 3}
    results.sort(key=lambda x: (status_order.get(x["status"], 9), x["bars_ago"]))
    return results


# ─── Cloud Magnet Scan ───

def _ema(series, span):
    return series.ewm(span=span, adjust=False).mean()


def _check_cloud_one(ticker, near_pct):
    """Check if a ticker's price is near/inside the 1H cloud (34/50 EMA HL2) on 5min."""
    try:
        t = yf.Ticker(ticker)
        df1h = t.history(period="60d", interval="1h", prepost=True)
        if df1h.empty or len(df1h) < 50:
            return None
        df5 = t.history(period="5d", interval="5m", prepost=True)
        if df5.empty or len(df5) < 10:
            return None

        hl2 = (df1h["High"] + df1h["Low"]) / 2
        df1h["c1_fast"] = _ema(hl2, 34)
        df1h["c1_slow"] = _ema(hl2, 50)

        cloud1h = df1h[["c1_fast", "c1_slow"]].copy()
        if cloud1h.index.tz != df5.index.tz:
            cloud1h.index = cloud1h.index.tz_convert(df5.index.tz)
        df5 = df5.join(cloud1h, how="left")
        df5[["c1_fast", "c1_slow"]] = df5[["c1_fast", "c1_slow"]].ffill()

        last = df5.iloc[-1]
        if pd.isna(last["c1_fast"]):
            return None

        price = float(last["Close"])
        cloud_top = float(max(last["c1_fast"], last["c1_slow"]))
        cloud_bot = float(min(last["c1_fast"], last["c1_slow"]))
        cloud_mid = (cloud_top + cloud_bot) / 2

        if cloud_bot <= price <= cloud_top:
            position = "INSIDE"
            dist_pct = 0.0
        elif price > cloud_top:
            position = "ABOVE"
            dist_pct = ((price - cloud_top) / price) * 100
        else:
            position = "BELOW"
            dist_pct = ((cloud_bot - price) / price) * 100

        if not (position == "INSIDE" or dist_pct <= near_pct):
            return None

        return {
            "ticker": ticker,
            "price": round(price, 2),
            "cloud_top": round(cloud_top, 2),
            "cloud_bot": round(cloud_bot, 2),
            "position": position,
            "dist_pct": round(dist_pct, 2),
            "cloud_trend": "BULL" if last["c1_fast"] >= last["c1_slow"] else "BEAR",
            "cloud_width_pct": round((cloud_top - cloud_bot) / cloud_mid * 100, 2),
            "tv_interval": "5",
        }
    except Exception:
        return None


def scan_cloud_magnet(tickers, tf_name, tf_cfg, params, progress_cb):
    """Cloud Magnet: symbols where price is near/inside the 1H cloud on 5min TF."""
    near_pct = params.get("near_pct", 2.0)
    results = []
    total = len(tickers)
    done = 0

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(_check_cloud_one, t, near_pct): t for t in tickers}
        for fut in as_completed(futures):
            done += 1
            progress_cb(done, total)
            try:
                r = fut.result()
                if r:
                    results.append(r)
            except Exception:
                pass

    pos_order = {"INSIDE": 0, "ABOVE": 1, "BELOW": 2}
    results.sort(key=lambda r: (pos_order.get(r["position"], 9), r["dist_pct"]))
    return results


# ─── Recent Inside Day Scan ───

def scan_recent_inside_day(tickers, tf_name, tf_cfg, params, progress_cb):
    """Recent Inside Day: find symbols that formed an inside candle on a given trading day.

    If params['target_date'] is set (YYYY-MM-DD), use that date as the reference.
    Otherwise auto-pick based on current CST time:
      - Before 3:15 PM: reference day = last fully closed trading day (yesterday or Friday)
      - After 3:15 PM:  reference day = today (cash session just closed)

    Returns results grouped by options expiry type with just ticker symbols.
    """
    from datetime import date, time as dtime
    import pytz

    results = []
    total = len(tickers)
    target_date = params.get("target_date")  # YYYY-MM-DD or None

    # Batch download daily data (1y so date picker can reach back further)
    print(f"    Batch downloading {len(tickers)} tickers (1d/1y)...")
    try:
        batch = yf.download(tickers, period="1y", interval="1d", progress=False, threads=True)
    except Exception as e:
        print(f"    Batch download failed: {e}")
        progress_cb(total, total)
        return results

    if batch.empty:
        progress_cb(total, total)
        return results

    is_multi = isinstance(batch.columns, pd.MultiIndex) and len(tickers) > 1

    # Determine reference day based on current CST time
    # On a trading day before 3:15 PM: today's bar is incomplete, so ref = second-to-last bar
    # On a trading day after 3:15 PM: today just closed, ref = last bar
    # On weekends/holidays: no incomplete bar, ref = last bar (already the last closed day)
    cst = pytz.timezone("US/Central")
    now_cst = datetime.now(cst)
    weekday = now_cst.weekday()  # 0=Mon ... 4=Fri, 5=Sat, 6=Sun
    is_trading_day = weekday < 5
    # Market hours: roughly 8:30 AM - 3:15 PM CST
    # Only consider it a "live incomplete day" if we're in market hours on a weekday
    in_market_hours = (now_cst.hour > 8 or (now_cst.hour == 8 and now_cst.minute >= 30)) and \
                      (now_cst.hour < 15 or (now_cst.hour == 15 and now_cst.minute < 15))
    # Skip the last bar only if market is currently open (today's bar is incomplete)
    use_previous = is_trading_day and in_market_hours

    inside_tickers = []

    for i, t in enumerate(tickers):
        progress_cb(i + 1, total)
        try:
            if is_multi:
                df = pd.DataFrame({
                    "Open": batch["Open"][t],
                    "High": batch["High"][t],
                    "Low": batch["Low"][t],
                    "Close": batch["Close"][t],
                }).dropna()
            else:
                df = batch[["Open", "High", "Low", "Close"]].dropna()

            if len(df) < 3:
                continue

            # Reference day index
            if target_date:
                # Find exact bar matching the requested date
                date_strs = df.index.strftime("%Y-%m-%d")
                matches = [i for i, ds in enumerate(date_strs) if ds == target_date]
                if not matches:
                    continue
                ref_pos = matches[0]
                if ref_pos < 1:
                    continue
                ref_idx = ref_pos - len(df)        # negative index
                prev_idx = ref_pos - 1 - len(df)
            elif use_previous:
                ref_idx = -2
                prev_idx = -3
            else:
                ref_idx = -1
                prev_idx = -2

            if abs(prev_idx) > len(df):
                continue

            ref_close = float(df["Close"].iloc[ref_idx])
            prev_open = float(df["Open"].iloc[prev_idx])
            prev_close = float(df["Close"].iloc[prev_idx])
            body_top = max(prev_open, prev_close)
            body_bot = min(prev_open, prev_close)

            # Inside candle: reference day close inside previous day's body
            if body_bot <= ref_close <= body_top:
                ref_date = df.index[ref_idx]
                if hasattr(ref_date, 'strftime'):
                    ref_date_str = ref_date.strftime("%Y-%m-%d")
                else:
                    ref_date_str = str(ref_date)[:10]
                inside_tickers.append({
                    "ticker": t,
                    "ref_date": ref_date_str,
                })
        except Exception:
            continue

    if not inside_tickers:
        return results

    # Classify options expiry in parallel
    ticker_list = [x["ticker"] for x in inside_tickers]
    expiry_map = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(classify_options_expiry, t): t for t in ticker_list}
        for fut in as_completed(futures):
            t = futures[fut]
            try:
                expiry_map[t] = fut.result()
            except Exception:
                expiry_map[t] = "NONE"

    # Build results with expiry classification baked in
    ref_date_str = inside_tickers[0]["ref_date"] if inside_tickers else ""
    for item in inside_tickers:
        results.append({
            "ticker": item["ticker"],
            "options_expiry": expiry_map.get(item["ticker"], "NONE"),
            "ref_date": item["ref_date"],
        })

    # Sort by expiry group order then alphabetically
    expiry_order = {"0DTE": 0, "MWF": 1, "WEEKLY": 2, "MONTHLY": 3, "NONE": 4}
    results.sort(key=lambda r: (expiry_order.get(r["options_expiry"], 9), r["ticker"]))
    return results


# ─── Scan Definitions ───

SCANS = {
    "moxie_trampoline": {
        "name": "Moxie Trampoline",
        "description": "HTF MOXIE above zero while price sits below SMA — a bounce setup",
        "category": "Moxie",
        "icon": "T",
        "conditions": [
            "Weekly MOXIE > 0 (bullish momentum on higher TF)",
            "Price below 50 SMA (still depressed on chart TF)",
            "Price $8–$200, Volume > 250K",
        ],
        "timeframes": ["Daily", "1H", "15min"],
        "default_tf": "Daily",
        "params": {"min_price": 8, "max_price": 200, "min_volume": 250000, "sma_period": 50},
        "scan_fn": scan_trampoline,
    },
    "regime_rider": {
        "name": "Regime Rider",
        "description": "EMA 8/21 cross backed by strong MOXIE regime conviction — trend continuation",
        "category": "Moxie",
        "icon": "R",
        "conditions": [
            "EMA 8 crossed EMA 21 (entry trigger)",
            "MOXIE stayed in regime during prior opposite EMA flip (5% std tolerance)",
            "Long: MOXIE was positive, Short: MOXIE was negative",
        ],
        "timeframes": ["Daily"],
        "default_tf": "Daily",
        "params": {"fast_ema": 8, "slow_ema": 21, "tolerance_pct": 5.0},
        "scan_fn": scan_regime_rider,
    },
    "preclose_preview": {
        "name": "2:30 Scan",
        "description": "Stocks that would trigger a Regime Rider entry if they close at current price",
        "category": "Moxie",
        "icon": "!",
        "conditions": [
            "EMA 8/21 crossover would happen if today closes at current price",
            "MOXIE conviction passes on the flip being completed",
            "Shows threshold price — exact level needed for crossover",
        ],
        "timeframes": ["Daily"],
        "default_tf": "Daily",
        "params": {"fast_ema": 8, "slow_ema": 21, "tolerance_pct": 5.0},
        "scan_fn": scan_preclose,
    },
    "radar": {
        "name": "Ready to Ride",
        "description": "Stocks approaching a Regime Rider crossover — EMAs converging with MOXIE conviction ready",
        "category": "Moxie",
        "icon": "~",
        "conditions": [
            "EMA 8 and 21 are converging (gap shrinking over last 5 bars)",
            "Estimated crossover within 15 days at current pace",
            "MOXIE conviction would PASS if crossover happened now",
            "Gap between 0.05% and 3% of price",
        ],
        "timeframes": ["Daily"],
        "default_tf": "Daily",
        "params": {"fast_ema": 8, "slow_ema": 21, "tolerance_pct": 5.0, "max_gap_pct": 3.0},
        "scan_fn": scan_radar,
    },
    "decision_zone": {
        "name": "Decision Zone",
        "description": "MOXIE inside 5% std dev band — momentum is neutral, next move decides direction",
        "category": "Moxie",
        "icon": "?",
        "conditions": [
            "Weekly MOXIE is within ±5% of its standard deviation (near zero)",
            "Momentum is undecided — could continue trend or reverse",
            "Shows bias: EMA regime + MOXIE direction combined",
        ],
        "timeframes": ["Daily"],
        "default_tf": "Daily",
        "params": {"fast_ema": 8, "slow_ema": 21, "tolerance_pct": 5.0},
        "scan_fn": scan_decision_zone,
    },
    "inside_candle": {
        "name": "Inside Candle",
        "description": "Detects inside candles (close within prior body), breakouts, and retests of the zone",
        "category": "Price Action",
        "icon": "IC",
        "conditions": [
            "Inside candle: close within previous candle's body (open-close range)",
            "Fired: price broke above mother high (UP) or below mother low (DOWN)",
            "Retest: price returned to the inside candle zone after firing",
        ],
        "timeframes": ["Daily", "Weekly", "1H", "15min"],
        "default_tf": "Daily",
        "params": {"show_zones": True},
        "scan_fn": scan_inside_candle,
    },
    "cloud_magnet": {
        "name": "Cloud Magnet",
        "description": "Symbols where 5min price is inside or near the 1H cloud (34/50 EMA of HL2)",
        "category": "Ripster",
        "icon": "CM",
        "conditions": [
            "1H cloud = 34/50 EMA of HL2",
            "Price INSIDE the cloud, or within near_pct of the edge",
            "Cloud-to-cloud move setup on 5min TF",
        ],
        "timeframes": ["5min"],
        "default_tf": "5min",
        "params": {"near_pct": 2.0},
        "scan_fn": scan_cloud_magnet,
    },
    "recent_inside_day": {
        "name": "Recent Inside Day",
        "description": "Symbols that formed an inside candle on the last closed trading day, grouped by options expiry",
        "category": "Price Action",
        "icon": "ID",
        "conditions": [
            "Inside candle: close within previous day's body (open-close range)",
            "Before 3:15 PM CST: shows last closed trading day",
            "After 3:15 PM CST: shows today's inside candles",
        ],
        "timeframes": ["Daily"],
        "default_tf": "Daily",
        "params": {},
        "scan_fn": scan_recent_inside_day,
    },
}


# ═══════════════════════════════════════════════════════════════════════════════
# SCAN CACHE — TTL-based, keyed by (scan_id, tf, universe)
# ═══════════════════════════════════════════════════════════════════════════════

scan_cache = {}  # key: "scan_id|tf|universe" -> {results, timestamp, scanning, progress, total}
cache_lock = threading.Lock()


def _cache_key(scan_id, tf, universe, extra=""):
    if extra:
        return f"{scan_id}|{tf}|{universe}|{extra}"
    return f"{scan_id}|{tf}|{universe}"


def get_cached(scan_id, tf, universe, extra=""):
    key = _cache_key(scan_id, tf, universe, extra)
    with cache_lock:
        entry = scan_cache.get(key)
    if not entry:
        return None
    ttl = CACHE_TTL.get(tf, 86400)
    age = time.time() - entry["timestamp"]
    return {
        "results": entry["results"],
        "timestamp": entry["timestamp"],
        "age": round(age),
        "ttl": ttl,
        "fresh": age < ttl,
        "scanning": entry.get("scanning", False),
        "progress": entry.get("progress", 0),
        "total": entry.get("total", 0),
        "scanned_at": datetime.fromtimestamp(entry["timestamp"]).strftime("%Y-%m-%d %H:%M:%S"),
    }


def run_scan_async(scan_id, tf, universe, extra_params=None):
    """Run a scan in the background thread."""
    extra_params = extra_params or {}
    extra_key = extra_params.get("target_date", "")
    key = _cache_key(scan_id, tf, universe, extra_key)
    scan_def = SCANS[scan_id]
    tf_cfg = TIMEFRAME_CONFIGS[tf]

    tickers = UNIVERSES.get(universe, UNIVERSES["all"])["tickers"]
    if universe == "custom":
        tickers = load_custom_watchlist()

    with cache_lock:
        scan_cache[key] = {
            "results": scan_cache.get(key, {}).get("results", []),
            "timestamp": scan_cache.get(key, {}).get("timestamp", 0),
            "scanning": True, "progress": 0, "total": 0,
        }

    def progress_cb(done, total):
        with cache_lock:
            scan_cache[key]["progress"] = done
            scan_cache[key]["total"] = total

    print(f"  [{scan_def['name']}] Scanning {len(tickers)} tickers on {tf} ({universe}) extra={extra_params}...")
    merged_params = {**scan_def["params"], **extra_params}
    results = scan_def["scan_fn"](tickers, tf, tf_cfg, merged_params, progress_cb)
    print(f"  [{scan_def['name']}] Done — {len(results)} matches")

    with cache_lock:
        scan_cache[key] = {
            "results": results,
            "timestamp": time.time(),
            "scanning": False, "progress": 0, "total": 0,
        }


# ═══════════════════════════════════════════════════════════════════════════════
# FLASK ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return Response(HTML, mimetype="text/html")

@app.route("/api/scans")
def api_scans():
    out = {}
    for sid, s in SCANS.items():
        out[sid] = {
            "name": s["name"], "description": s["description"],
            "category": s["category"], "icon": s["icon"],
            "conditions": s["conditions"],
            "timeframes": s["timeframes"], "default_tf": s["default_tf"],
        }
    return jsonify(out)

@app.route("/api/scan/<scan_id>")
def api_scan(scan_id):
    if scan_id not in SCANS:
        return jsonify({"error": "unknown scan"}), 404
    tf = request.args.get("tf", SCANS[scan_id]["default_tf"])
    universe = request.args.get("universe", "all")
    target_date = request.args.get("date", "") or ""

    cached = get_cached(scan_id, tf, universe, target_date)
    if cached:
        return jsonify(cached)

    # Check if a scan is already running
    key = _cache_key(scan_id, tf, universe, target_date)
    with cache_lock:
        entry = scan_cache.get(key, {})
        if entry.get("scanning"):
            return jsonify({
                "results": [], "timestamp": 0, "age": 0, "ttl": CACHE_TTL.get(tf, 86400),
                "fresh": False, "scanning": True,
                "progress": entry.get("progress", 0), "total": entry.get("total", 0),
                "scanned_at": None,
            })

    # No cache, no scan running — return empty (user must click Scan)
    return jsonify({
        "results": [], "timestamp": 0, "age": 0, "ttl": CACHE_TTL.get(tf, 86400),
        "fresh": False, "scanning": False, "progress": 0, "total": 0, "scanned_at": None,
    })

@app.route("/api/scan/<scan_id>/refresh", methods=["POST"])
def api_scan_refresh(scan_id):
    if scan_id not in SCANS:
        return jsonify({"error": "unknown scan"}), 404
    tf = request.args.get("tf", SCANS[scan_id]["default_tf"])
    universe = request.args.get("universe", "all")
    target_date = request.args.get("date", "") or ""

    key = _cache_key(scan_id, tf, universe, target_date)
    with cache_lock:
        already = scan_cache.get(key, {}).get("scanning", False)
    if already:
        return jsonify({"status": "already_scanning"})

    extra_params = {"target_date": target_date} if target_date else {}
    threading.Thread(target=run_scan_async,
                     args=(scan_id, tf, universe, extra_params), daemon=True).start()
    return jsonify({"status": "started"})

@app.route("/api/options-expiry", methods=["POST"])
def api_options_expiry():
    """Classify options expiry for a list of tickers (called async after results load)."""
    data = request.get_json(force=True)
    tickers = data.get("tickers", [])
    if not tickers:
        return jsonify({})
    result = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(classify_options_expiry, t): t for t in tickers}
        for fut in as_completed(futures):
            t = futures[fut]
            try:
                result[t] = fut.result()
            except Exception:
                result[t] = "NONE"
    return jsonify(result)

@app.route("/api/universes")
def api_universes():
    return jsonify({k: {"name": v["name"], "count": len(v["tickers"])} for k, v in UNIVERSES.items()})

@app.route("/api/watchlist")
def api_watchlist_get():
    return jsonify({"symbols": load_custom_watchlist()})

@app.route("/api/watchlist", methods=["POST"])
def api_watchlist_update():
    data = request.get_json(force=True)
    wl = load_custom_watchlist()
    for sym in data.get("add", []):
        sym = sym.strip().upper()
        if sym and sym not in wl:
            wl.append(sym)
    for sym in data.get("remove", []):
        sym = sym.strip().upper()
        if sym in wl:
            wl.remove(sym)
    if data.get("set"):
        wl = list(dict.fromkeys(s.strip().upper() for s in data["set"] if s.strip()))
    save_custom_watchlist(wl)
    UNIVERSES["custom"]["tickers"] = wl
    return jsonify({"symbols": wl})


# ─── Scanner Watchlist API ───

@app.route("/api/scanner-watchlist")
def api_scanner_watchlist_get():
    return jsonify({"items": load_scanner_watchlist()})

@app.route("/api/scanner-watchlist", methods=["POST"])
def api_scanner_watchlist_update():
    data = request.get_json(force=True)
    wl = load_scanner_watchlist()
    action = data.get("action", "add")

    if action == "add":
        item = {
            "ticker": data["ticker"].upper(),
            "signal": data.get("signal", ""),
            "source": data.get("source", ""),
            "price_when_added": data.get("price", 0),
            "entry_price": data.get("entry_price", 0),
            "added_date": datetime.now().strftime("%Y-%m-%d"),
            "notes": data.get("notes", ""),
        }
        # Don't add duplicates
        if not any(w["ticker"] == item["ticker"] and w["source"] == item["source"] for w in wl):
            wl.append(item)

    elif action == "remove":
        ticker = data["ticker"].upper()
        source = data.get("source", "")
        wl = [w for w in wl if not (w["ticker"] == ticker and w["source"] == source)]

    elif action == "update_notes":
        ticker = data["ticker"].upper()
        source = data.get("source", "")
        for w in wl:
            if w["ticker"] == ticker and w["source"] == source:
                w["notes"] = data.get("notes", "")
                break

    save_scanner_watchlist(wl)
    return jsonify({"items": wl})


# ═══════════════════════════════════════════════════════════════════════════════
# HTML — Vue 3 + Tailwind CDN
# ═══════════════════════════════════════════════════════════════════════════════

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Moxie Scanner</title>
<script src="https://unpkg.com/vue@3/dist/vue.global.prod.js"></script>
<script src="https://cdn.tailwindcss.com"></script>
<script>
tailwind.config = {
    theme: {
        extend: {
            colors: {
                bg: { 1: '#0d1117', 2: '#161b22', 3: '#21262d' },
                border: '#30363d',
                txt: { 1: '#c9d1d9', 2: '#8b949e', 3: '#484f58' },
                accent: '#58a6ff',
                green: '#3fb950',
                red: '#f85149',
                yellow: '#d29922',
            }
        }
    }
}
</script>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
body { font-family: 'Inter', system-ui, sans-serif; }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0d1117; }
::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #484f58; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.15s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
</head>
<body class="bg-bg-1 text-txt-1 h-screen overflow-hidden">

<div id="app" class="h-full flex flex-col">

    <!-- Top bar -->
    <header class="flex items-center justify-between px-5 py-3 bg-bg-2 border-b border-border shrink-0">
        <div class="flex items-center gap-3">
            <h1 class="text-white font-bold text-base tracking-tight">MOXIE SCANNER</h1>
        </div>
        <div class="flex items-center gap-3">
            <select v-model="universe" @change="onUniverseChange"
                class="bg-bg-3 border border-border text-txt-1 text-xs font-medium px-3 py-1.5 rounded-md
                       focus:outline-none focus:border-accent cursor-pointer">
                <option v-for="(u, key) in universes" :key="key" :value="key">
                    {{ u.name }} ({{ u.count }})
                </option>
            </select>
        </div>
    </header>

    <div class="flex flex-1 overflow-hidden">

        <!-- Sidebar -->
        <aside class="w-56 shrink-0 bg-bg-2 border-r border-border flex flex-col overflow-y-auto">
            <div class="px-3 pt-4 pb-2">
                <span class="text-[10px] font-bold text-txt-3 uppercase tracking-widest">Scans</span>
            </div>
            <div v-for="(scan, sid) in scans" :key="sid"
                @click="selectScan(sid)"
                class="group flex items-start gap-2.5 px-3 py-2.5 mx-1.5 rounded-md cursor-pointer transition-colors"
                :class="activeScan === sid
                    ? 'bg-bg-3 border border-border'
                    : 'border border-transparent hover:bg-bg-1'">
                <!-- icon -->
                <div class="w-8 h-8 rounded-md flex items-center justify-center shrink-0 text-xs font-bold mt-0.5"
                     :class="activeScan === sid ? 'bg-accent/20 text-accent' : 'bg-bg-3 text-txt-3 group-hover:text-txt-2'">
                    {{ scan.icon }}
                </div>
                <div class="min-w-0">
                    <div class="text-xs font-semibold truncate"
                         :class="activeScan === sid ? 'text-white' : 'text-txt-1'">
                        {{ scan.name }}
                    </div>
                    <div class="text-[10px] text-txt-3 leading-tight mt-0.5">{{ scan.category }}</div>
                    <!-- cache status dot -->
                    <div v-if="getCacheStatus(sid)" class="flex items-center gap-1 mt-1">
                        <div class="w-1.5 h-1.5 rounded-full"
                             :class="getCacheStatus(sid).fresh ? 'bg-green' : 'bg-txt-3'"></div>
                        <span class="text-[9px] text-txt-3">
                            {{ getCacheStatus(sid).fresh ? getCacheStatus(sid).count + ' results' : 'stale' }}
                        </span>
                    </div>
                </div>
            </div>

            <!-- Watchlist section -->
            <div class="px-3 pt-4 pb-2 mt-2 border-t border-border">
                <span class="text-[10px] font-bold text-txt-3 uppercase tracking-widest">Watchlist</span>
            </div>
            <div @click="showWatchlist"
                class="group flex items-start gap-2.5 px-3 py-2.5 mx-1.5 rounded-md cursor-pointer transition-colors"
                :class="activeScan === '_watchlist'
                    ? 'bg-bg-3 border border-border'
                    : 'border border-transparent hover:bg-bg-1'">
                <div class="w-8 h-8 rounded-md flex items-center justify-center shrink-0 text-xs font-bold mt-0.5"
                     :class="activeScan === '_watchlist' ? 'bg-yellow/20 text-yellow' : 'bg-bg-3 text-txt-3 group-hover:text-txt-2'"
                     style="font-size:16px">&#9733;</div>
                <div class="min-w-0">
                    <div class="text-xs font-semibold truncate"
                         :class="activeScan === '_watchlist' ? 'text-white' : 'text-txt-1'">
                        Starred
                    </div>
                    <div class="text-[10px] text-txt-3 leading-tight mt-0.5">
                        {{ watchlist.length }} symbol{{ watchlist.length !== 1 ? 's' : '' }}
                    </div>
                </div>
            </div>
        </aside>

        <!-- Main content -->
        <main class="flex-1 flex flex-col overflow-hidden">

            <!-- Watchlist header -->
            <div v-if="activeScan === '_watchlist'" class="px-5 pt-4 pb-3 border-b border-border bg-bg-2/50 shrink-0">
                <h2 class="text-white text-lg font-bold">Starred Symbols</h2>
                <p class="text-txt-2 text-xs mt-0.5">Symbols you've starred from scan results — tracked across all scans</p>
            </div>

            <!-- Scan header (hidden on watchlist) -->
            <div v-if="currentScan && activeScan !== '_watchlist'" class="px-5 pt-4 pb-3 border-b border-border bg-bg-2/50 shrink-0">
                <div class="flex items-start justify-between">
                    <div>
                        <h2 class="text-white text-lg font-bold">{{ currentScan.name }}</h2>
                        <p class="text-txt-2 text-xs mt-0.5">{{ currentScan.description }}</p>
                    </div>
                    <button @click="runScan"
                        :disabled="scanState.scanning"
                        class="text-sm font-bold px-5 py-2 rounded-lg transition-all
                               disabled:opacity-40 disabled:cursor-default"
                        :class="scanState.scanning
                            ? 'bg-accent/20 text-accent border border-accent/30'
                            : 'bg-accent text-white hover:bg-accent/90 shadow-lg shadow-accent/20'">
                        {{ scanState.scanning ? 'Scanning ' + scanState.progress + '/' + scanState.total + '...' : 'Scan' }}
                    </button>
                </div>

                <!-- Conditions -->
                <div class="flex flex-wrap gap-1.5 mt-2.5">
                    <span v-for="c in currentScan.conditions" :key="c"
                        class="text-[10px] bg-bg-3 text-txt-2 px-2 py-0.5 rounded">
                        {{ c }}
                    </span>
                </div>

                <!-- Timeframe tabs + status -->
                <div class="flex items-center justify-between mt-3">
                    <div class="flex gap-1">
                        <button v-for="tf in currentScan.timeframes" :key="tf"
                            @click="selectTF(tf)"
                            class="text-xs font-semibold px-3 py-1 rounded-md transition-colors"
                            :class="activeTF === tf
                                ? 'bg-accent/15 text-accent'
                                : 'text-txt-3 hover:text-txt-2 hover:bg-bg-3'">
                            {{ tf }}
                        </button>
                    </div>
                    <div class="text-[10px] text-txt-3">
                        <template v-if="scanState.scanning">
                            Scanning {{ scanState.progress }}/{{ scanState.total }}...
                        </template>
                        <template v-else-if="scanState.scanned_at">
                            Scanned {{ timeAgo(scanState.timestamp) }}
                            <span v-if="scanState.fresh" class="text-green"> &middot; cached</span>
                            <span v-else class="text-yellow"> &middot; stale</span>
                        </template>
                        <template v-else>
                            No data yet
                        </template>
                    </div>
                </div>
            </div>

            <!-- Progress bar -->
            <div v-if="scanState.scanning" class="h-0.5 bg-bg-3 shrink-0">
                <div class="h-full bg-accent transition-all duration-300"
                     :style="{width: scanState.total ? (scanState.progress/scanState.total*100)+'%' : '0%'}"></div>
            </div>

            <!-- Results -->
            <div class="flex-1 overflow-y-auto">

                <!-- WATCHLIST VIEW -->
                <template v-if="activeScan === '_watchlist'">
                    <div v-if="watchlist.length === 0"
                        class="flex flex-col items-center justify-center h-full text-txt-3">
                        <div class="text-3xl mb-2 opacity-30">&#9734;</div>
                        <div class="text-sm">No starred symbols yet</div>
                        <div class="text-xs mt-1">Star symbols from scan results to track them here</div>
                    </div>
                    <div v-else class="p-4 space-y-1.5">
                        <div class="flex items-center gap-2 px-2 mb-3">
                            <span class="text-xs font-bold text-white">{{ watchlist.length }}</span>
                            <span class="text-[10px] text-txt-3 uppercase tracking-wide">starred</span>
                        </div>

                        <div v-for="w in watchlist" :key="w.ticker + w.source"
                            class="bg-bg-2 border border-border rounded-lg px-4 py-3 flex items-center gap-4
                                   hover:border-border/80 transition-colors">

                            <!-- Signal pill (if regime rider) -->
                            <span v-if="w.signal" class="text-[10px] font-black tracking-wider px-2 py-0.5 rounded-md shrink-0"
                                  :style="w.signal === 'LONG'
                                    ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                    : 'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'">
                                {{ w.signal }}
                            </span>

                            <!-- Ticker -->
                            <a :href="'https://www.tradingview.com/chart/?symbol=' + w.ticker"
                               target="_blank"
                               class="text-white font-bold text-base hover:text-accent transition-colors shrink-0">
                                {{ w.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                            </a>

                            <!-- Source badge -->
                            <span class="text-[9px] font-medium px-1.5 py-0.5 rounded bg-bg-3 text-txt-3 shrink-0">
                                {{ w.source === 'regime_rider' ? 'Regime Rider' : 'Trampoline' }}
                            </span>

                            <!-- Added date -->
                            <span class="text-[11px] text-amber-400 bg-amber-500/15 px-2 py-0.5 rounded-full font-medium shrink-0">
                                {{ daysAgo(w.added_date) }}
                            </span>

                            <div class="flex-1"></div>

                            <!-- Price when added -->
                            <div class="text-right shrink-0">
                                <div class="text-xs text-txt-2">${{ w.price_when_added.toFixed ? w.price_when_added.toFixed(2) : w.price_when_added }}</div>
                                <div class="text-[9px] text-txt-3">when added</div>
                            </div>

                            <!-- Entry price (regime rider) -->
                            <div v-if="w.entry_price" class="text-right shrink-0">
                                <div class="text-xs text-txt-2">${{ w.entry_price.toFixed ? w.entry_price.toFixed(2) : w.entry_price }}</div>
                                <div class="text-[9px] text-txt-3">entry</div>
                            </div>

                            <!-- Remove button -->
                            <button @click="toggleWatchlist(w.ticker, w.source, null)"
                                class="text-lg transition-all shrink-0"
                                style="color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)"
                                title="Remove from watchlist">
                                &#9733;
                            </button>
                        </div>
                    </div>
                </template>

                <!-- SCAN RESULTS VIEW -->
                <template v-else>

                <!-- Scanning empty state -->
                <div v-if="scanState.scanning && results.length === 0"
                    class="flex flex-col items-center justify-center h-full text-txt-3">
                    <div class="w-5 h-5 border-2 border-accent border-t-transparent rounded-full animate-spin mb-3"></div>
                    <div class="text-sm">Scanning {{ universe }} universe on {{ activeTF }}...</div>
                </div>

                <!-- No results -->
                <div v-else-if="!scanState.scanning && scanState.scanned_at && results.length === 0"
                    class="flex flex-col items-center justify-center h-full text-txt-3">
                    <div class="text-3xl mb-2 opacity-30">0</div>
                    <div class="text-sm">No matches found</div>
                    <div class="text-xs mt-1">Try a larger universe or different timeframe</div>
                </div>

                <!-- Initial state -->
                <div v-else-if="!scanState.scanned_at && !scanState.scanning"
                    class="flex flex-col items-center justify-center h-full text-txt-3">
                    <div class="text-sm">Click <span class="text-accent font-bold">Scan</span> to start</div>
                </div>

                <!-- Result cards -->
                <div v-else class="p-4 space-y-1.5">
                    <div class="flex items-center gap-2 px-2 mb-2">
                        <span class="text-xs font-bold text-white">{{ filteredResults.length }}</span>
                        <span class="text-[10px] text-txt-3 uppercase tracking-wide">matches</span>
                        <span v-if="searchQuery && filteredResults.length !== results.length" class="text-[10px] text-amber-400">
                            ({{ results.length }} total)
                        </span>
                        <!-- Search box -->
                        <div class="ml-auto flex items-center gap-1.5">
                            <input v-model="searchQuery" type="text" placeholder="Search ticker..."
                                class="bg-bg-1 border border-border text-txt-1 text-xs px-2.5 py-1 rounded-md w-32
                                       focus:outline-none focus:border-accent placeholder-txt-3"
                                @keyup.esc="searchQuery = ''">
                            <button v-if="searchQuery" @click="searchQuery = ''"
                                class="text-txt-3 hover:text-txt-1 text-xs transition-colors">&times;</button>
                        </div>
                    </div>
                    <!-- Options Expiry Filter buttons -->
                    <div v-if="results.length > 0" class="flex items-center gap-1.5 px-2 mb-3 flex-wrap">
                        <span class="text-[10px] text-txt-3 uppercase tracking-wide mr-1">Options:</span>
                        <button @click="toggleFilter('0DTE')"
                            class="text-[10px] font-bold px-2.5 py-1 rounded-md border transition-all cursor-pointer"
                            :class="isFilterActive('0DTE')
                                ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40'
                                : 'bg-bg-1 text-txt-3 border-border hover:border-txt-3/50'">
                            0DTE
                        </button>
                        <button @click="toggleFilter('MWF')"
                            class="text-[10px] font-bold px-2.5 py-1 rounded-md border transition-all cursor-pointer"
                            :class="isFilterActive('MWF')
                                ? 'bg-orange-500/20 text-orange-400 border-orange-500/40'
                                : 'bg-bg-1 text-txt-3 border-border hover:border-txt-3/50'">
                            MWF
                        </button>
                        <button @click="toggleFilter('WEEKLY')"
                            class="text-[10px] font-bold px-2.5 py-1 rounded-md border transition-all cursor-pointer"
                            :class="isFilterActive('WEEKLY')
                                ? 'bg-blue-500/20 text-blue-400 border-blue-500/40'
                                : 'bg-bg-1 text-txt-3 border-border hover:border-txt-3/50'">
                            Weekly
                        </button>
                        <button @click="toggleFilter('MONTHLY')"
                            class="text-[10px] font-bold px-2.5 py-1 rounded-md border transition-all cursor-pointer"
                            :class="isFilterActive('MONTHLY')
                                ? 'bg-purple-500/20 text-purple-400 border-purple-500/40'
                                : 'bg-bg-1 text-txt-3 border-border hover:border-txt-3/50'">
                            Monthly
                        </button>
                        <button v-if="activeFilters.length > 0" @click="activeFilters = []"
                            class="text-[10px] text-txt-3 hover:text-txt-1 ml-1 transition-colors cursor-pointer">
                            clear
                        </button>
                    </div>

                    <!-- REGIME RIDER results -->
                    <template v-if="isRegimeRider">
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden
                                   hover:border-border/80 transition-colors group">
                            <!-- Top row: signal pill + ticker + days + P&L -->
                            <div class="flex items-center gap-3 px-4 py-3">
                                <!-- Signal pill -->
                                <span class="text-[11px] font-black tracking-wider px-2.5 py-1 rounded-md"
                                      :style="r.signal === 'LONG'
                                        ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                        : 'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'">
                                    {{ r.signal }}
                                </span>

                                <!-- Ticker + TV link -->
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>

                                <!-- Days ago badge -->
                                <span class="text-[11px] text-amber-400 bg-amber-500/15 px-2 py-0.5 rounded-full font-medium">
                                    {{ daysAgo(r.entry_date) }}
                                </span>

                                <!-- Spacer -->
                                <div class="flex-1"></div>

                                <!-- Price now -->
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.price.toFixed(2) }}</span>
                                    <span class="text-[11px] ml-1.5"
                                          :class="r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                    </span>
                                </div>

                                <!-- P&L big -->
                                <div class="text-right ml-4 min-w-[70px]">
                                    <div class="text-lg font-black"
                                         :class="r.pnl_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.pnl_pct >= 0 ? '+' : '' }}{{ r.pnl_pct.toFixed(1) }}%
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">open p&l</div>
                                </div>

                                <!-- Star / watchlist -->
                                <button @click.stop="toggleWatchlist(r.ticker, 'regime_rider', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'regime_rider')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'"
                                    :title="isInWatchlist(r.ticker, 'regime_rider') ? 'Remove from watchlist' : 'Add to watchlist'">
                                    {{ isInWatchlist(r.ticker, 'regime_rider') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>

                            <!-- Bottom row: details strip -->
                            <div class="flex items-center gap-4 px-4 py-1.5 bg-bg-1/50 border-t border-border/50 text-[10px] text-txt-3">
                                <span>Entry <span class="text-txt-2">${{ r.entry_price.toFixed(2) }}</span> on <span class="text-txt-2">{{ r.entry_date }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>MOXIE <span class="font-semibold" :class="r.moxie > 0 ? 'text-emerald-400' : 'text-red-400'">{{ r.moxie.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>EMA <span class="text-txt-2">{{ r.ema_fast.toFixed(0) }}</span> / <span class="text-txt-2">{{ r.ema_slow.toFixed(0) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>Vol <span class="text-txt-2">{{ fmtVol(r.volume) }}</span></span>
                            </div>
                        </div>
                    </template>

                    <!-- 2:30 SCAN results -->
                    <template v-else-if="isPreclose">
                        <!-- Date banner -->
                        <div class="mb-3 px-3 py-2 rounded-lg border border-amber-500/30 bg-amber-500/10 flex items-center gap-2">
                            <span class="text-amber-400 text-sm font-bold">&#9201;</span>
                            <span class="text-amber-400 text-sm font-semibold">Preview for {{ results.length > 0 ? results[0].scan_date : 'today' }}</span>
                            <span class="text-[10px] text-amber-400/60 ml-2">If these stocks close at current price, a Regime Rider signal would trigger</span>
                        </div>

                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden
                                   hover:border-border/80 transition-colors group">

                            <!-- Top row -->
                            <div class="flex items-center gap-3 px-4 py-3">
                                <!-- Signal pill -->
                                <span class="text-[11px] font-black tracking-wider px-2.5 py-1 rounded-md animate-pulse"
                                      :style="r.signal === 'LONG'
                                        ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                        : 'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'">
                                    {{ r.signal }}
                                </span>

                                <!-- Ticker + TV link -->
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>

                                <!-- "PENDING" badge -->
                                <span class="text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400">
                                    PENDING
                                </span>

                                <div class="flex-1"></div>

                                <!-- Current price -->
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.current_price.toFixed(2) }}</span>
                                    <span class="text-[11px] ml-1.5"
                                          :class="r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                    </span>
                                </div>

                                <!-- Threshold -->
                                <div class="text-right ml-4 min-w-[90px]">
                                    <div class="text-xs text-txt-3">needs to close</div>
                                    <div class="text-sm font-bold"
                                         :style="r.signal === 'LONG' ? 'color:#34d399' : 'color:#ff4444'">
                                        {{ r.signal === 'LONG' ? 'above' : 'below' }} ${{ r.threshold_price.toFixed(2) }}
                                    </div>
                                </div>

                                <!-- Margin -->
                                <div class="text-right ml-3 min-w-[60px]">
                                    <div class="text-lg font-black text-amber-400">
                                        {{ r.margin_pct.toFixed(1) }}%
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">margin</div>
                                </div>

                                <!-- Star -->
                                <button @click.stop="toggleWatchlist(r.ticker, 'preclose_preview', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'preclose_preview')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'"
                                    :title="isInWatchlist(r.ticker, 'preclose_preview') ? 'Remove from watchlist' : 'Add to watchlist'">
                                    {{ isInWatchlist(r.ticker, 'preclose_preview') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>

                            <!-- Bottom details strip -->
                            <div class="flex items-center gap-4 px-4 py-1.5 bg-bg-1/50 border-t border-border/50 text-[10px] text-txt-3">
                                <span>Simulated EMA <span class="text-txt-2">{{ r.sim_ema_fast.toFixed(1) }}</span> / <span class="text-txt-2">{{ r.sim_ema_slow.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>Yesterday EMA <span class="text-txt-2">{{ r.ema_fast_yesterday.toFixed(1) }}</span> / <span class="text-txt-2">{{ r.ema_slow_yesterday.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>MOXIE <span class="font-semibold" :class="r.moxie > 0 ? 'text-emerald-400' : 'text-red-400'">{{ r.moxie.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>Vol <span class="text-txt-2">{{ fmtVol(r.volume) }}</span></span>
                            </div>
                        </div>
                    </template>

                    <!-- READY TO RIDE results -->
                    <template v-else-if="isRadar">
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden
                                   hover:border-border/80 transition-colors group">

                            <!-- Top row -->
                            <div class="flex items-center gap-3 px-4 py-3">
                                <!-- Pending signal pill -->
                                <span class="text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-md border border-dashed"
                                      :style="r.signal === 'LONG'
                                        ? 'border-color:rgba(16,185,129,0.5);color:#34d399'
                                        : 'border-color:rgba(239,68,68,0.5);color:#ff4444'">
                                    {{ r.signal }}
                                </span>

                                <!-- Ticker + TV link -->
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>

                                <div class="flex-1"></div>

                                <!-- Price -->
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.current_price.toFixed(2) }}</span>
                                    <span class="text-[11px] ml-1.5"
                                          :class="r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                    </span>
                                </div>

                                <!-- Est. days to crossover -->
                                <div class="text-center ml-4 min-w-[70px]">
                                    <div class="text-lg font-black"
                                         :style="r.est_bars <= 3 ? 'color:#facc15' : r.est_bars <= 7 ? 'color:#fb923c' : 'color:#8b949e'">
                                        ~{{ Math.round(r.est_bars) }}d
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">to cross</div>
                                </div>

                                <!-- EMA gap -->
                                <div class="text-center ml-2 min-w-[60px]">
                                    <div class="text-sm font-bold text-txt-1">{{ r.gap_pct.toFixed(2) }}%</div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">ema gap</div>
                                </div>

                                <!-- Threshold for tomorrow -->
                                <div class="text-right ml-2 min-w-[90px]">
                                    <div class="text-xs text-txt-3">cross tomorrow at</div>
                                    <div class="text-sm font-bold"
                                         :style="r.signal === 'LONG' ? 'color:#34d399' : 'color:#ff4444'">
                                        ${{ r.threshold_price.toFixed(2) }}
                                        <span class="text-[10px] text-txt-3">({{ r.threshold_dist_pct >= 0 ? '+' : '' }}{{ r.threshold_dist_pct.toFixed(1) }}%)</span>
                                    </div>
                                </div>

                                <!-- Star -->
                                <button @click.stop="toggleWatchlist(r.ticker, 'radar', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'radar')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'"
                                    :title="isInWatchlist(r.ticker, 'radar') ? 'Remove from watchlist' : 'Add to watchlist'">
                                    {{ isInWatchlist(r.ticker, 'radar') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>

                            <!-- Bottom details strip -->
                            <div class="flex items-center gap-4 px-4 py-1.5 bg-bg-1/50 border-t border-border/50 text-[10px] text-txt-3">
                                <span>EMA <span class="text-txt-2">{{ r.ema_fast.toFixed(1) }}</span> / <span class="text-txt-2">{{ r.ema_slow.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>Converging <span class="text-emerald-400">{{ r.convergence_rate.toFixed(3) }}/bar</span></span>
                                <span class="opacity-30">|</span>
                                <span>MOXIE <span class="font-semibold" :class="r.moxie > 0 ? 'text-emerald-400' : 'text-red-400'">{{ r.moxie.toFixed(1) }}</span> <span class="text-txt-3">conviction ready</span></span>
                                <span class="opacity-30">|</span>
                                <span>Vol <span class="text-txt-2">{{ fmtVol(r.volume) }}</span></span>
                            </div>
                        </div>
                    </template>

                    <!-- DECISION ZONE results -->
                    <template v-else-if="isDecisionZone">
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden
                                   hover:border-border/80 transition-colors group">

                            <!-- Top row -->
                            <div class="flex items-center gap-3 px-4 py-3">
                                <!-- Bias pill -->
                                <span class="text-[10px] font-black tracking-wider px-2.5 py-1 rounded-md"
                                      :style="r.bias === 'BULLISH' ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                            : r.bias === 'BEARISH' ? 'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'
                                            : r.bias === 'REVERSAL UP' ? 'background:rgba(250,204,21,0.2);color:#facc15;box-shadow:inset 0 0 0 1px rgba(250,204,21,0.4)'
                                            : r.bias === 'REVERSAL DN' ? 'background:rgba(251,146,60,0.2);color:#fb923c;box-shadow:inset 0 0 0 1px rgba(251,146,60,0.4)'
                                            : 'background:rgba(139,148,158,0.2);color:#8b949e;box-shadow:inset 0 0 0 1px rgba(139,148,158,0.3)'">
                                    {{ r.bias }}
                                </span>

                                <!-- Ticker + TV link -->
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>

                                <!-- EMA regime badge -->
                                <span class="text-[9px] font-medium px-1.5 py-0.5 rounded"
                                      :class="r.ema_regime === 'LONG' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-red-500/15 text-red-400'">
                                    EMA {{ r.ema_regime }}
                                </span>

                                <div class="flex-1"></div>

                                <!-- Price -->
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.price.toFixed(2) }}</span>
                                    <span class="text-[11px] ml-1.5"
                                          :class="r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                    </span>
                                </div>

                                <!-- MOXIE value + direction -->
                                <div class="text-center ml-4 min-w-[80px]">
                                    <div class="text-lg font-black"
                                         :class="r.moxie_rising ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.moxie.toFixed(2) }}
                                        <span class="text-sm">{{ r.moxie_rising ? '&#9650;' : '&#9660;' }}</span>
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">moxie</div>
                                </div>

                                <!-- Band position visual -->
                                <div class="ml-2 min-w-[90px]">
                                    <div class="text-[10px] text-txt-3 mb-1 text-center">{{ r.moxie_pct_std.toFixed(1) }}% of std</div>
                                    <div class="h-2 bg-bg-3 rounded-full overflow-hidden relative">
                                        <div class="absolute inset-0 flex items-center justify-center">
                                            <div class="w-px h-full bg-txt-3/30"></div>
                                        </div>
                                        <div class="h-full rounded-full transition-all absolute"
                                             :class="r.moxie >= 0 ? 'bg-emerald-400' : 'bg-red-400'"
                                             :style="r.moxie >= 0
                                                 ? 'left:50%;width:' + Math.min(Math.abs(r.moxie_pct_std), 5) * 10 + '%'
                                                 : 'right:50%;width:' + Math.min(Math.abs(r.moxie_pct_std), 5) * 10 + '%'">
                                        </div>
                                    </div>
                                </div>

                                <!-- Star -->
                                <button @click.stop="toggleWatchlist(r.ticker, 'decision_zone', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'decision_zone')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'"
                                    :title="isInWatchlist(r.ticker, 'decision_zone') ? 'Remove from watchlist' : 'Add to watchlist'">
                                    {{ isInWatchlist(r.ticker, 'decision_zone') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>

                            <!-- Bottom details strip -->
                            <div class="flex items-center gap-4 px-4 py-1.5 bg-bg-1/50 border-t border-border/50 text-[10px] text-txt-3">
                                <span>EMA <span class="text-txt-2">{{ r.ema_fast.toFixed(1) }}</span> / <span class="text-txt-2">{{ r.ema_slow.toFixed(1) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>Band <span class="text-txt-2">±{{ r.tolerance.toFixed(2) }}</span></span>
                                <span class="opacity-30">|</span>
                                <span>In zone <span class="text-amber-400">{{ r.bars_in_zone }} bars</span></span>
                                <span class="opacity-30">|</span>
                                <span>Vol <span class="text-txt-2">{{ fmtVol(r.volume) }}</span></span>
                            </div>
                        </div>
                    </template>

                    <!-- INSIDE CANDLE results -->
                    <!-- CLOUD MAGNET results -->
                    <template v-if="isCloudMagnet">
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden hover:border-border/80 transition-colors group">
                            <div class="flex items-center gap-3 px-4 py-3">
                                <span class="text-[10px] font-black tracking-wider px-2.5 py-1 rounded-md"
                                      :style="r.position === 'INSIDE' ? 'background:rgba(250,204,21,0.2);color:#facc15;box-shadow:inset 0 0 0 1px rgba(250,204,21,0.4)'
                                            : r.position === 'ABOVE'  ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                            :                            'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'">
                                    {{ r.position }}
                                </span>
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=5'"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>
                                <span class="text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-full"
                                      :class="r.cloud_trend === 'BULL' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-red-500/15 text-red-400'">
                                    {{ r.cloud_trend }}
                                </span>
                                <div class="flex-1"></div>
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.price.toFixed(2) }}</span>
                                </div>
                                <div class="text-center ml-4 min-w-[120px]">
                                    <div class="text-xs">
                                        <span class="text-txt-2">${{ r.cloud_bot.toFixed(2) }}</span>
                                        <span class="text-txt-3 mx-1">—</span>
                                        <span class="text-txt-2">${{ r.cloud_top.toFixed(2) }}</span>
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">1H cloud</div>
                                </div>
                                <div class="text-center ml-2 min-w-[55px]">
                                    <div class="text-sm font-bold"
                                         :class="r.dist_pct < 0.5 ? 'text-emerald-400' : r.dist_pct < 1.5 ? 'text-amber-400' : 'text-red-400'">
                                        {{ r.dist_pct.toFixed(2) }}%
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">dist</div>
                                </div>
                                <div class="text-center ml-2 min-w-[55px]">
                                    <div class="text-sm font-bold text-txt-2">{{ r.cloud_width_pct.toFixed(2) }}%</div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">width</div>
                                </div>
                                <button @click.stop="toggleWatchlist(r.ticker, 'cloud_magnet', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'cloud_magnet')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'">
                                    {{ isInWatchlist(r.ticker, 'cloud_magnet') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>
                        </div>
                    </template>

                    <!-- RECENT INSIDE DAY results -->
                    <template v-else-if="isRecentInside">
                        <!-- Date picker -->
                        <div class="mb-3 px-3 py-2 rounded-lg border border-border bg-bg-2 flex items-center gap-3 flex-wrap">
                            <span class="text-[11px] text-txt-3 uppercase tracking-wider">Reference date</span>
                            <input type="date" v-model="recentInsideDate"
                                   class="bg-bg-1 border border-border rounded px-2 py-1 text-sm text-white focus:outline-none focus:border-accent" />
                            <button @click="recentInsideDate = ''; runScan()"
                                    class="text-[11px] text-txt-3 hover:text-accent px-2 py-1 rounded border border-border">
                                Clear (auto)
                            </button>
                            <button @click="runScan()"
                                    class="text-[11px] font-bold text-accent hover:text-white px-3 py-1 rounded border border-accent/40 hover:bg-accent/20">
                                Apply
                            </button>
                            <span class="text-[10px] text-txt-3 ml-auto">Pick any past trading day (up to 1y back)</span>
                        </div>

                        <!-- Reference date banner -->
                        <div v-if="results.length > 0" class="mb-3 px-3 py-2 rounded-lg border border-accent/30 bg-accent/10 flex items-center gap-2">
                            <span class="text-accent text-sm font-bold">&#128197;</span>
                            <span class="text-accent text-sm font-semibold">Inside Day: {{ results[0].ref_date }}</span>
                            <span class="text-[10px] text-accent/60 ml-2">{{ results.length }} symbols with close inside previous day's body</span>
                        </div>

                        <!-- Group by expiry -->
                        <template v-for="group in recentInsideGroups" :key="group.label">
                            <div class="mb-4 px-2">
                                <div class="flex items-center gap-2 mb-1.5">
                                    <span class="text-[11px] font-black tracking-wider px-2.5 py-1 rounded-md"
                                          :class="group.label === '0DTE' ? 'bg-emerald-500/20 text-emerald-400'
                                                : group.label === 'MWF' ? 'bg-orange-500/20 text-orange-400'
                                                : group.label === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400'
                                                : group.label === 'MONTHLY' ? 'bg-purple-500/20 text-purple-400'
                                                : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ group.label }}
                                    </span>
                                    <span class="text-[10px] text-txt-3">{{ group.tickers.length }} symbol{{ group.tickers.length !== 1 ? 's' : '' }}</span>
                                </div>
                                <div class="bg-bg-2 border border-border rounded-lg px-4 py-3">
                                    <span v-for="(t, idx) in group.tickers" :key="t">
                                        <a :href="'https://www.tradingview.com/chart/?symbol=' + t + '&interval=D'"
                                           target="_blank"
                                           class="text-white font-semibold text-sm hover:text-accent transition-colors">{{ t }}</a><span v-if="idx < group.tickers.length - 1" class="text-txt-3">, </span>
                                    </span>
                                </div>
                            </div>
                        </template>
                    </template>

                    <template v-else-if="isInsideCandle">
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg overflow-hidden
                                   hover:border-border/80 transition-colors group">

                            <!-- Top row -->
                            <div class="flex items-center gap-3 px-4 py-3">
                                <!-- Status pill -->
                                <span class="text-[10px] font-black tracking-wider px-2.5 py-1 rounded-md"
                                      :style="r.status === 'BUY' ? 'background:rgba(16,185,129,0.2);color:#34d399;box-shadow:inset 0 0 0 1px rgba(16,185,129,0.3)'
                                            : r.status === 'SELL' ? 'background:rgba(239,68,68,0.25);color:#ff4444;box-shadow:inset 0 0 0 1px rgba(239,68,68,0.5)'
                                            : r.status === 'FORMING' ? 'background:rgba(250,204,21,0.2);color:#facc15;box-shadow:inset 0 0 0 1px rgba(250,204,21,0.4)'
                                            : r.status.includes('FIRED') ? 'background:rgba(96,165,250,0.2);color:#60a5fa;box-shadow:inset 0 0 0 1px rgba(96,165,250,0.4)'
                                            : 'background:rgba(139,148,158,0.2);color:#8b949e;box-shadow:inset 0 0 0 1px rgba(139,148,158,0.3)'">
                                    {{ r.status }}
                                </span>

                                <!-- Ticker + TV link -->
                                <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                                   target="_blank"
                                   class="text-white font-bold text-lg hover:text-accent transition-colors">
                                    {{ r.ticker }} <span class="text-xs opacity-40">&#8599;</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="ml-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </a>

                                <!-- Bars ago badge -->
                                <span v-if="r.bars_ago > 0" class="text-[11px] text-amber-400 bg-amber-500/15 px-2 py-0.5 rounded-full font-medium">
                                    {{ r.bars_ago }} bar{{ r.bars_ago !== 1 ? 's' : '' }} ago
                                </span>

                                <div class="flex-1"></div>

                                <!-- Price -->
                                <div class="text-right">
                                    <span class="text-white font-semibold text-base">${{ r.price.toFixed(2) }}</span>
                                    <span class="text-[11px] ml-1.5"
                                          :class="r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'">
                                        {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                    </span>
                                </div>

                                <!-- Zone visual -->
                                <div class="text-center ml-4 min-w-[100px]">
                                    <div class="text-xs">
                                        <span class="text-txt-2">${{ r.zone_top.toFixed(2) }}</span>
                                        <span class="text-txt-3 mx-1">—</span>
                                        <span class="text-txt-2">${{ r.zone_bot.toFixed(2) }}</span>
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">zone</div>
                                </div>

                                <!-- Zone width -->
                                <div class="text-center ml-2 min-w-[50px]">
                                    <div class="text-sm font-bold"
                                         :class="r.zone_width_pct < 2 ? 'text-emerald-400' : r.zone_width_pct < 5 ? 'text-amber-400' : 'text-red-400'">
                                        {{ r.zone_width_pct.toFixed(1) }}%
                                    </div>
                                    <div class="text-[9px] text-txt-3 uppercase tracking-wider">width</div>
                                </div>

                                <!-- Star -->
                                <button @click.stop="toggleWatchlist(r.ticker, 'inside_candle', r)"
                                    class="ml-2 text-lg transition-all"
                                    :style="isInWatchlist(r.ticker, 'inside_candle')
                                        ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                        : 'color:#484f58'"
                                    :title="isInWatchlist(r.ticker, 'inside_candle') ? 'Remove from watchlist' : 'Add to watchlist'">
                                    {{ isInWatchlist(r.ticker, 'inside_candle') ? '&#9733;' : '&#9734;' }}
                                </button>
                            </div>

                            <!-- Bottom details strip -->
                            <div class="flex items-center gap-4 px-4 py-1.5 bg-bg-1/50 border-t border-border/50 text-[10px] text-txt-3">
                                <span>{{ r.inside_bars }} inside bar{{ r.inside_bars !== 1 ? 's' : '' }}</span>
                                <span class="opacity-30">|</span>
                                <span v-if="r.fired">Fired <span class="font-semibold" :class="r.fired === 'up' ? 'text-emerald-400' : 'text-red-400'">{{ r.fired.toUpperCase() }}</span></span>
                                <span v-else class="text-amber-400">Not fired yet</span>
                                <span class="opacity-30">|</span>
                                <span>Vol <span class="text-txt-2">{{ fmtVol(r.volume) }}</span></span>
                            </div>
                        </div>
                    </template>

                    <!-- TRAMPOLINE results (original) -->
                    <template v-else>
                        <div v-for="r in filteredResults" :key="r.ticker"
                            class="bg-bg-2 border border-border rounded-lg px-4 py-3 flex items-center gap-4
                                   hover:border-border/80 transition-colors group">

                            <!-- Ticker -->
                            <div class="w-24 shrink-0">
                                <div class="flex items-center gap-1">
                                    <span class="text-white font-bold text-sm">{{ r.ticker }}</span>
                                    <span v-if="r.options_expiry && r.options_expiry !== 'NONE'"
                                        class="text-[8px] font-bold px-1 py-0.5 rounded"
                                        :class="r.options_expiry === '0DTE' ? 'bg-emerald-500/20 text-emerald-400' : r.options_expiry === 'MWF' ? 'bg-orange-500/20 text-orange-400' : r.options_expiry === 'WEEKLY' ? 'bg-blue-500/20 text-blue-400' : 'bg-zinc-500/20 text-zinc-400'">
                                        {{ r.options_expiry }}
                                    </span>
                                </div>
                                <div class="text-[10px]"
                                     :class="r.change_pct >= 0 ? 'text-green' : 'text-red'">
                                    {{ r.change_pct >= 0 ? '+' : '' }}{{ r.change_pct.toFixed(2) }}%
                                </div>
                            </div>

                            <!-- Price -->
                            <div class="w-20 shrink-0">
                                <div class="text-xs text-txt-2">${{ r.price.toFixed(2) }}</div>
                                <div class="text-[10px] text-txt-3">price</div>
                            </div>

                            <!-- MOXIE -->
                            <div class="w-28 shrink-0">
                                <div class="flex items-center gap-1">
                                    <span class="text-xs font-semibold"
                                          :class="r.moxie_rising ? 'text-green' : 'text-red'">
                                        {{ r.moxie.toFixed(2) }}
                                    </span>
                                    <span class="text-[10px]"
                                          :class="r.moxie_rising ? 'text-green' : 'text-red'">
                                        {{ r.moxie_rising ? '&#9650;' : '&#9660;' }}
                                    </span>
                                </div>
                                <div class="text-[10px] text-txt-3">moxie</div>
                            </div>

                            <!-- SMA + dist bar -->
                            <div class="flex-1 min-w-0">
                                <div class="flex items-center gap-2">
                                    <span class="text-xs text-txt-2">${{ r.sma.toFixed(2) }}</span>
                                    <span class="text-xs font-semibold"
                                          :class="r.dist_pct < -5 ? 'text-red' : 'text-yellow'">
                                        {{ r.dist_pct.toFixed(1) }}%
                                    </span>
                                </div>
                                <div class="mt-1 h-1.5 bg-bg-3 rounded-full overflow-hidden w-full max-w-48">
                                    <div class="h-full rounded-full transition-all"
                                         :class="r.dist_pct < -5 ? 'bg-red' : r.dist_pct < -2 ? 'bg-yellow' : 'bg-green'"
                                         :style="{width: Math.min(Math.abs(r.dist_pct) * 5, 100) + '%'}"></div>
                                </div>
                                <div class="text-[10px] text-txt-3 mt-0.5">sma50 &middot; dist</div>
                            </div>

                            <!-- Volume -->
                            <div class="w-16 shrink-0 text-right">
                                <div class="text-xs text-txt-2">{{ fmtVol(r.volume) }}</div>
                                <div class="text-[10px] text-txt-3">vol</div>
                            </div>

                            <!-- TV link -->
                            <a :href="'https://www.tradingview.com/chart/?symbol=' + r.ticker + '&interval=' + r.tv_interval"
                               target="_blank"
                               class="text-accent/50 hover:text-accent text-xs transition-colors shrink-0 ml-1"
                               title="Open in TradingView">
                                &#8599;
                            </a>

                            <!-- Star / watchlist -->
                            <button @click.stop="toggleWatchlist(r.ticker, 'moxie_trampoline', r)"
                                class="text-lg transition-all shrink-0"
                                :style="isInWatchlist(r.ticker, 'moxie_trampoline')
                                    ? 'color:#facc15;text-shadow:0 0 6px rgba(250,204,21,0.4)'
                                    : 'color:#484f58'"
                                :title="isInWatchlist(r.ticker, 'moxie_trampoline') ? 'Remove from watchlist' : 'Add to watchlist'">
                                {{ isInWatchlist(r.ticker, 'moxie_trampoline') ? '&#9733;' : '&#9734;' }}
                            </button>
                        </div>
                    </template>
                </div>

                </template><!-- end SCAN RESULTS VIEW -->
            </div>
        </main>

    </div>
</div>

<script>
const { createApp, ref, computed, watch, onMounted } = Vue

createApp({
    setup() {
        const scans = ref({})
        const universes = ref({})
        const universe = ref('all')
        const activeScan = ref(null)
        const activeTF = ref('Daily')
        const recentInsideDate = ref('')  // YYYY-MM-DD or '' for auto
        const scanState = ref({ scanning: false, results: [], progress: 0, total: 0, fresh: false, scanned_at: null, timestamp: 0 })
        const results = ref([])
        const cacheStatuses = ref({})
        const watchlist = ref([])
        let pollTimer = null

        const currentScan = computed(() => activeScan.value ? scans.value[activeScan.value] : null)
        const isRegimeRider = computed(() => activeScan.value === 'regime_rider')
        const isPreclose = computed(() => activeScan.value === 'preclose_preview')
        const isRadar = computed(() => activeScan.value === 'radar')
        const isDecisionZone = computed(() => activeScan.value === 'decision_zone')
        const isInsideCandle = computed(() => activeScan.value === 'inside_candle')
        const isRecentInside = computed(() => activeScan.value === 'recent_inside_day')
        const isCloudMagnet  = computed(() => activeScan.value === 'cloud_magnet')
        const recentInsideGroups = computed(() => {
            if (!isRecentInside.value) return []
            const groups = {}
            const order = ['0DTE', 'MWF', 'WEEKLY', 'MONTHLY', 'NONE']
            for (const r of filteredResults.value) {
                const exp = r.options_expiry || 'NONE'
                if (!groups[exp]) groups[exp] = []
                groups[exp].push(r.ticker)
            }
            return order.filter(k => groups[k] && groups[k].length > 0).map(k => ({label: k, tickers: groups[k]}))
        })
        const searchQuery = ref('')
        const activeFilters = ref([])  // e.g. ['0DTE', 'WEEKLY'] — empty = show all
        const filteredResults = computed(() => {
            let r = results.value
            if (searchQuery.value) {
                const q = searchQuery.value.toUpperCase()
                r = r.filter(x => x.ticker.includes(q))
            }
            if (activeFilters.value.length > 0) {
                r = r.filter(x => activeFilters.value.includes(x.options_expiry))
            }
            return r
        })
        function toggleFilter(f) {
            const idx = activeFilters.value.indexOf(f)
            if (idx >= 0) activeFilters.value.splice(idx, 1)
            else activeFilters.value.push(f)
        }
        function isFilterActive(f) {
            return activeFilters.value.includes(f)
        }

        async function loadScans() {
            const [s, u, wl] = await Promise.all([
                fetch('/api/scans').then(r => r.json()),
                fetch('/api/universes').then(r => r.json()),
                fetch('/api/scanner-watchlist').then(r => r.json()),
            ])
            scans.value = s
            universes.value = u
            watchlist.value = wl.items || []
            // Auto-select first scan but don't trigger it
            const first = Object.keys(s)[0]
            if (first) selectScan(first)
        }

        function dateParam() {
            return (activeScan.value === 'recent_inside_day' && recentInsideDate.value)
                ? `&date=${recentInsideDate.value}` : ''
        }

        async function fetchResults() {
            if (!activeScan.value || activeScan.value === '_watchlist') return
            const res = await fetch(`/api/scan/${activeScan.value}?tf=${activeTF.value}&universe=${universe.value}${dateParam()}`)
            const data = await res.json()
            scanState.value = data
            results.value = data.results || []

            // Update sidebar cache status
            cacheStatuses.value[activeScan.value] = {
                fresh: data.fresh,
                count: (data.results || []).length,
            }

            // Keep polling while scanning
            if (data.scanning) {
                if (!pollTimer) pollTimer = setInterval(fetchResults, 1500)
            } else {
                if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
                // Enrich with options expiry data in background
                if (results.value.length > 0) {
                    const tickers = [...new Set(results.value.map(r => r.ticker))]
                    fetch('/api/options-expiry', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({tickers})
                    }).then(r => r.json()).then(map => {
                        results.value = results.value.map(r => ({...r, options_expiry: map[r.ticker] || 'NONE'}))
                    }).catch(() => {})
                }
            }
        }

        function selectScan(sid) {
            activeScan.value = sid
            activeTF.value = scans.value[sid].default_tf
            searchQuery.value = ''
            activeFilters.value = []
            // Don't auto-scan — just show cached results if any
            const res = fetch(`/api/scan/${sid}?tf=${scans.value[sid].default_tf}&universe=${universe.value}${dateParam()}`)
                .then(r => r.json()).then(data => {
                    if (data.results && data.results.length > 0 && !data.scanning) {
                        scanState.value = data
                        results.value = data.results || []
                        cacheStatuses.value[sid] = { fresh: data.fresh, count: (data.results || []).length }
                    } else if (data.scanning) {
                        scanState.value = data
                        results.value = data.results || []
                        if (!pollTimer) pollTimer = setInterval(fetchResults, 1500)
                    } else {
                        scanState.value = { scanned_at: null, scanning: false }
                        results.value = []
                    }
                }).catch(() => {})
        }

        function selectTF(tf) {
            activeTF.value = tf
            // Don't auto-scan on TF change
        }

        function onUniverseChange() {
            // Don't auto-scan on universe change
        }

        async function runScan() {
            if (!activeScan.value) return
            await fetch(`/api/scan/${activeScan.value}/refresh?tf=${activeTF.value}&universe=${universe.value}${dateParam()}`, {method:'POST'})
            scanState.value.scanning = true
            results.value = []
            if (!pollTimer) pollTimer = setInterval(fetchResults, 1500)
        }

        async function forceRefresh() {
            return runScan()
        }

        function getCacheStatus(sid) {
            return cacheStatuses.value[sid]
        }

        function fmtVol(v) {
            if (v >= 1e9) return (v/1e9).toFixed(1) + 'B'
            if (v >= 1e6) return (v/1e6).toFixed(1) + 'M'
            if (v >= 1e3) return (v/1e3).toFixed(0) + 'K'
            return v.toString()
        }

        function timeAgo(ts) {
            if (!ts) return ''
            const sec = Math.floor(Date.now()/1000 - ts)
            if (sec < 60) return 'just now'
            if (sec < 3600) return Math.floor(sec/60) + 'm ago'
            if (sec < 86400) return Math.floor(sec/3600) + 'h ago'
            return Math.floor(sec/86400) + 'd ago'
        }

        function daysAgo(dateStr) {
            if (!dateStr) return ''
            const d = new Date(dateStr + 'T00:00:00')
            const now = new Date()
            now.setHours(0,0,0,0)
            const diff = Math.round((now - d) / 86400000)
            if (diff === 0) return 'today'
            if (diff === 1) return '1 day ago'
            return diff + ' days ago'
        }

        // ─── Watchlist functions ───

        function isInWatchlist(ticker, source) {
            return watchlist.value.some(w => w.ticker === ticker.toUpperCase() && w.source === source)
        }

        async function toggleWatchlist(ticker, source, resultData) {
            const inWl = isInWatchlist(ticker, source)
            const body = { ticker, source, action: inWl ? 'remove' : 'add' }
            if (!inWl && resultData) {
                body.price = resultData.price || 0
                body.entry_price = resultData.entry_price || 0
                body.signal = resultData.signal || ''
            }
            const res = await fetch('/api/scanner-watchlist', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(body),
            })
            const data = await res.json()
            watchlist.value = data.items || []
        }

        function showWatchlist() {
            activeScan.value = '_watchlist'
            if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
        }

        onMounted(loadScans)

        return {
            scans, universes, universe, activeScan, activeTF, recentInsideDate,
            scanState, results, filteredResults, currentScan, isRegimeRider, isPreclose, isRadar, isDecisionZone, isInsideCandle, isRecentInside, recentInsideGroups, isCloudMagnet, cacheStatuses, watchlist, searchQuery, activeFilters, toggleFilter, isFilterActive,
            selectScan, selectTF, onUniverseChange, forceRefresh, runScan,
            getCacheStatus, fmtVol, timeAgo, daysAgo,
            isInWatchlist, toggleWatchlist, showWatchlist,
        }
    }
}).mount('#app')
</script>
</body>
</html>
"""


if __name__ == "__main__":
    print("Moxie Scanner — http://localhost:5051")
    app.run(host="0.0.0.0", port=5051, debug=False)
