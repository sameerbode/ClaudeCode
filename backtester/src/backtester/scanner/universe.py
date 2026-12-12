from __future__ import annotations

import pandas as pd

# Curated list of liquid, well-known US tickers for fast scanning.
# Kept small so a full scan completes in ~1-2 minutes.
SP500_TOP_100 = [
    "AAPL", "ABBV", "ABT", "ACN", "ADBE", "ADI", "ADP", "ADSK", "AEP", "AFL",
    "AMAT", "AMD", "AMGN", "AMZN", "ANET", "AVGO", "AXP", "BA", "BAC", "BK",
    "BKNG", "BLK", "BMY", "BRK-B", "BSX", "C", "CAT", "CCI", "CDNS", "CI",
    "CL", "CMCSA", "CME", "COF", "COP", "COST", "CRM", "CSCO", "CVX", "DE",
    "DHR", "DIS", "DUK", "EMR", "EOG", "EXC", "F", "FDX", "GD", "GE",
    "GILD", "GM", "GOOG", "GOOGL", "GS", "HD", "HON", "IBM", "ICE", "INTC",
    "INTU", "ISRG", "JNJ", "JPM", "KO", "LIN", "LLY", "LMT", "LOW", "MA",
    "MCD", "MDLZ", "MDT", "MET", "META", "MMM", "MO", "MRK", "MS", "MSFT",
    "NEE", "NFLX", "NKE", "NOW", "NVDA", "ORCL", "PEP", "PFE", "PG", "PM",
    "PYPL", "QCOM", "RTX", "SBUX", "SCHW", "SLB", "SNPS", "SO", "SPG", "T",
    "TGT", "TMO", "TMUS", "TSLA", "TXN", "UNH", "UNP", "UPS", "USB", "V",
    "VZ", "WFC", "WMT", "XOM", "ZTS",
]

POPULAR_ETFS = [
    "SPY", "QQQ", "IWM", "DIA", "XLF", "XLE", "XLK", "XLV", "XLI", "ARKK",
]

POPULAR_CRYPTO = [
    "BTC/USD", "ETH/USD", "SOL/USD", "DOGE/USD", "AVAX/USD",
]


def get_full_sp500() -> list[str]:
    """Fetch current S&P 500 constituents from Wikipedia."""
    try:
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        df = pd.read_html(url)[0]
        symbols = [s.replace(".", "-") for s in df["Symbol"].tolist()]
        return sorted(symbols)
    except Exception:
        return SP500_TOP_100


UNIVERSE_OPTIONS = {
    "top100": ("Top 100 US Stocks", SP500_TOP_100),
    "sp500": ("Full S&P 500", None),  # fetched dynamically
    "etfs": ("Popular ETFs", POPULAR_ETFS),
    "crypto": ("Popular Crypto", POPULAR_CRYPTO),
}
