import csv
from collections import defaultdict

CSV = r"c:\Users\sambo\OneDrive\Documents\IBD\collections_2026-09-08T20_19_15.643Z.csv"

ETFS = {
    'SPY','QQQ','IWM','DIA','XLE','XLF','XLK','XLV','XLI','XLU','XLY','XLP','XLB','XLC','XLRE',
    'XBI','XOP','XRT','XHB','XME','SMH','SOXX','SOXL','SOXS','TQQQ','SQQQ','TLT','TLH','IEF','SHY',
    'HYG','LQD','GLD','SLV','GDX','GDXJ','USO','UNG','UUP','FXI','EEM','EWZ','EWJ','KWEB',
    'ARKK','ARKG','ARKW','ARKQ','ARKF','VIX','UVXY','VXX','SVXY','KRE','KBE','ITB','JETS',
    'PSQ','SPXU','SPXL','UPRO','SDOW','UDOW','TZA','TNA','FAS','FAZ','LABU','LABD',
    'WEAT','CORN','DBA','MOO','TAN','ICLN','LIT','URA','NUGT','DUST','JNUG','JDST',
    'BOIL','KOLD','SCO','UCO','BITO','ETHW','GBTC','ETHE','IBIT','FBTC','MSTY',
    'YINN','YANG','CWEB','WEBL','WEBS','TMF','TMV','EDC','EDZ','ERX','ERY','GUSH','DRIP',
    'NAIL','DRV','URE','SRTY','SPXS','TSLL','TSLQ','NVDL','NVDS','AAPU','AAPD','MSFU','MSFD','GOOL'
}

# Aggregate per ticker
by_ticker = defaultdict(lambda: {
    "C_prem": 0.0, "P_prem": 0.0,
    "C_cnt": 0, "P_cnt": 0,
    "C_ask": 0.0, "C_bid": 0.0,
    "P_ask": 0.0, "P_bid": 0.0,
    "sweep_c": 0.0, "sweep_p": 0.0,
    "block_c": 0.0, "block_p": 0.0,
    "spot": 0.0,
    "earnings": "",
    "expirations": defaultdict(float),   # exp -> net dir prem
    "trades": [],
})

def norm_spread(s):
    s = (s or "").strip().lower()
    if "above ask" in s or "ask" == s or "at ask" in s or s == "ask":
        return "ask"
    if "ask" in s and "bid" not in s: return "ask"
    if "below bid" in s or s == "bid" or "at bid" in s:
        return "bid"
    if "bid" in s and "ask" not in s: return "bid"
    return "mid"

n = 0
total_prem = 0.0
with open(CSV, "r", encoding="utf-8-sig") as f:
    r = csv.DictReader(f)
    for row in r:
        t = row["tickerSymbol"].strip().upper()
        if t in ETFS:
            continue
        try:
            prem = float(row["premium"] or 0)
        except:
            continue
        opt   = row["optionType"].strip().upper()
        spread = norm_spread(row.get("spreadExecution"))
        tt    = (row.get("tradeType") or "").strip().upper()
        exp   = row.get("expirationDate","")
        try: spot = float(row["spotPrice"] or 0)
        except: spot = 0
        try: score = float(row.get("score") or 0)
        except: score = 0

        d = by_ticker[t]
        d["spot"] = spot or d["spot"]
        d["earnings"] = d["earnings"] or (row.get("earningsDateFormatted") or "").strip()
        d["trades"].append(row)
        n += 1
        total_prem += prem

        if opt == "C":
            d["C_prem"] += prem; d["C_cnt"] += 1
            if spread == "ask": d["C_ask"] += prem
            elif spread == "bid": d["C_bid"] += prem
            if tt == "SWEEP": d["sweep_c"] += prem
            elif tt == "BLOCK": d["block_c"] += prem
            # exp-level directional
            dir_ = prem if spread == "ask" else (-prem if spread == "bid" else 0)
            d["expirations"][exp] += dir_
        elif opt == "P":
            d["P_prem"] += prem; d["P_cnt"] += 1
            if spread == "ask": d["P_ask"] += prem
            elif spread == "bid": d["P_bid"] += prem
            if tt == "SWEEP": d["sweep_p"] += prem
            elif tt == "BLOCK": d["block_p"] += prem
            dir_ = -prem if spread == "ask" else (prem if spread == "bid" else 0)
            d["expirations"][exp] += dir_

BAR = "=" * 100
print(f"Stocks-only rows: {n:,}   Total premium: ${total_prem:,.0f}\n")

rows = []
for t, d in by_ticker.items():
    total  = d["C_prem"] + d["P_prem"]
    netdir = (d["C_ask"] - d["C_bid"]) - (d["P_ask"] - d["P_bid"])
    cp     = d["C_prem"] / d["P_prem"] if d["P_prem"] > 0 else float("inf")
    conv   = abs(netdir) / total if total > 0 else 0  # conviction %
    rows.append({
        "t": t, "total": total, "c": d["C_prem"], "p": d["P_prem"],
        "netdir": netdir, "cp": cp, "conv": conv,
        "cnt": d["C_cnt"] + d["P_cnt"], "spot": d["spot"],
        "earn": d["earnings"], "d": d,
    })

def fmt(row, netdir=True):
    return (f"{row['t']:<7}{row['total']:>12,.0f}"
            f"{row['c']:>12,.0f}{row['p']:>12,.0f}"
            f"{row['netdir']:>13,.0f}"
            f"{(row['cp'] if row['cp']!=float('inf') else 99.99):>7.2f}"
            f"{row['conv']*100:>6.0f}%"
            f"{row['cnt']:>5}"
            f"{row['spot']:>9.2f}  {row['earn']}")

hdr = f"{'TKR':<7}{'Total$':>12}{'Calls$':>12}{'Puts$':>12}{'NetDir$':>13}{'C/P':>7}{'Conv':>7}{'#Tr':>5}{'Spot':>9}  Earnings"

# TOP by total premium
print("=" * 100)
print("TOP 25 STOCKS BY TOTAL OPTION PREMIUM")
print("=" * 100)
print(hdr)
rows.sort(key=lambda r: -r["total"])
for r in rows[:25]:
    print(fmt(r))

MIN = 500_000
# BULLISH
print("\n" + "=" * 100)
print(f"BULLISH LEADERS  (Total >= ${MIN:,},  Conv >= 40%,  by NetDir$)")
print("=" * 100)
print(hdr)
bull = [r for r in rows if r["total"] >= MIN and r["netdir"] > 0 and r["conv"] >= 0.40]
bull.sort(key=lambda r: -r["netdir"])
for r in bull[:20]:
    print(fmt(r))

# BEARISH
print("\n" + "=" * 100)
print(f"BEARISH LEADERS  (Total >= ${MIN:,},  Conv >= 40%,  by NetDir$)")
print("=" * 100)
print(hdr)
bear = [r for r in rows if r["total"] >= MIN and r["netdir"] < 0 and r["conv"] >= 0.40]
bear.sort(key=lambda r: r["netdir"])
for r in bear[:20]:
    print(fmt(r))

# Top conviction (regardless of direction, min total)
print("\n" + "=" * 100)
print(f"HIGH-CONVICTION NAMES  (Total >= $1M, Conv >= 60%)")
print("=" * 100)
print(hdr)
conv = [r for r in rows if r["total"] >= 1_000_000 and r["conv"] >= 0.60]
conv.sort(key=lambda r: -r["total"])
for r in conv[:30]:
    print(fmt(r))
