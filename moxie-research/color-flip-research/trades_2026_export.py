"""Export all 2026 Moxie Color Flip + EOD trades to CSV."""
import os, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

client = StockHistoricalDataClient(os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY"))

def fetch(sym, tf, start, end=None):
    if end is None: end = dt.datetime.now()
    r = StockBarsRequest(symbol_or_symbols=sym, timeframe=tf, start=start, end=end)
    df = client.get_stock_bars(r).df
    if isinstance(df.index, pd.MultiIndex): df = df.droplevel(0)
    df.index = pd.to_datetime(df.index)
    return df

def ema(s, p): return s.ewm(span=p, adjust=False).mean()

def moxie_calc(df):
    c = df["close"]
    ml = ema(c, 12) - ema(c, 26)
    sl = ema(ml, 9)
    m = (ml - sl) * 3
    r = pd.DataFrame(index=df.index)
    r["moxie"] = m
    r["rising"] = m > m.shift(1)
    r["above"] = m > 0
    return r

print("Fetching data...")
d5 = fetch("SPY", TimeFrame(5, TimeFrameUnit.Minute), dt.datetime(2025, 10, 1))
d15 = fetch("SPY", TimeFrame(15, TimeFrameUnit.Minute), dt.datetime(2025, 6, 1))

mx = moxie_calc(d15).reindex(d5.index, method="ffill")
d5["moxie"] = mx["moxie"]
d5["rising"] = mx["rising"]
d5["above"] = mx["above"]
d5["cst"] = d5.index - pd.Timedelta(hours=6)
d5["cst_hr"] = d5["cst"].dt.hour + d5["cst"].dt.minute / 60
cash = (d5["cst_hr"] >= 8.5) & (d5["cst_hr"] < 15)
d5 = d5.dropna(subset=["moxie"])

entries = []
for i in range(2, len(d5)):
    if not cash.iloc[i]:
        continue
    row = d5.iloc[i]
    prev = d5.iloc[i - 1]
    cst = row["cst"]
    if cst.year != 2026:
        continue
    d = None
    if row["above"] and row["rising"] and not prev["rising"]:
        d = "LONG"
    elif not row["above"] and not row["rising"] and prev["rising"]:
        d = "SHORT"
    if d:
        entries.append({"idx": i, "dir": d, "ep": row["close"], "et": cst,
                        "moxie_val": row["moxie"]})

trades = []
for e in entries:
    idx = e["idx"]
    direction = e["dir"]
    ep = e["ep"]
    et = e["et"]

    for j in range(idx + 1, min(idx + 200, len(d5))):
        b = d5.iloc[j]
        pb = d5.iloc[j - 1]
        exit_price = None
        reason = None

        if direction == "LONG":
            if not b["rising"] and pb["rising"]:
                exit_price = b["close"]; reason = "Color flip"
        else:
            if b["rising"] and not pb["rising"]:
                exit_price = b["close"]; reason = "Color flip"
        if not exit_price and b["cst_hr"] >= 15:
            exit_price = b["close"]; reason = "EOD"

        if exit_price:
            exit_cst = b["cst"]
            if direction == "LONG":
                pnl_pct = ((exit_price - ep) / ep) * 100
                pnl_dol = exit_price - ep
            else:
                pnl_pct = ((ep - exit_price) / ep) * 100
                pnl_dol = ep - exit_price

            trades.append({
                "Trade #": len(trades) + 1,
                "Date": et.strftime("%Y-%m-%d"),
                "Day": et.strftime("%A"),
                "Direction": direction,
                "Entry Time (CST)": et.strftime("%I:%M %p"),
                "Exit Time (CST)": exit_cst.strftime("%I:%M %p"),
                "Entry Price": round(ep, 2),
                "Exit Price": round(exit_price, 2),
                "PnL %": round(pnl_pct, 4),
                "PnL $": round(pnl_dol, 2),
                "Hold (min)": (j - idx) * 5,
                "Exit Reason": reason,
                "W/L": "W" if pnl_pct > 0 else ("L" if pnl_pct < 0 else "BE"),
                "Moxie at Entry": round(e["moxie_val"], 4),
                "Moxie at Exit": round(b["moxie"], 4),
            })
            break

df_out = pd.DataFrame(trades)
out_path = Path(__file__).parent / "data" / "2026_color_flip_eod_trades.csv"
out_path.parent.mkdir(exist_ok=True)
df_out.to_csv(out_path, index=False)
print(f"Saved {len(trades)} trades to {out_path}")
