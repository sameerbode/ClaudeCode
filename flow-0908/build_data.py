import csv, json, os
from collections import defaultdict

CSV = r"c:\Users\sambo\OneDrive\Documents\IBD\collections_2026-09-08T20_19_15.643Z.csv"
OUT = os.path.join(os.path.dirname(__file__), "flow_data.js")

ETFS = {
    'SPY','QQQ','IWM','DIA','XLE','XLF','XLK','XLV','XLI','XLU','XLY','XLP','XLB','XLC','XLRE',
    'XBI','XOP','XRT','XHB','XME','SMH','SOXX','SOXL','SOXS','TQQQ','SQQQ','TLT','TLH','IEF','SHY',
    'HYG','LQD','GLD','SLV','GDX','GDXJ','USO','UNG','UUP','FXI','EEM','EWZ','EWJ','KWEB',
    'ARKK','ARKG','ARKW','ARKQ','ARKF','VIX','UVXY','VXX','SVXY','KRE','KBE','ITB','JETS',
    'PSQ','SPXU','SPXL','UPRO','SDOW','UDOW','TZA','TNA','FAS','FAZ','LABU','LABD',
    'WEAT','CORN','DBA','MOO','TAN','ICLN','LIT','URA','NUGT','DUST','JNUG','JDST',
    'BOIL','KOLD','SCO','UCO','BITO','ETHW','GBTC','ETHE','IBIT','FBTC','MSTY',
    'YINN','YANG','CWEB','WEBL','WEBS','TMF','TMV','EDC','EDZ','ERX','ERY','GUSH','DRIP',
    'NAIL','DRV','URE','SRTY','SPXS','TSLL','TSLQ','NVDL','NVDS','AAPU','AAPD','MSFU','MSFD','GOOL',
    'SPX','SPXW','NDX','RUT','VIX','EFA','EFV','EFG','VEA','VWO','VOO','VTI','IVV','SCHD','VUG','VYM',
    'AGG','BND','TIP','USFR','SGOV','SHV','IAU','SIVR','PDBC','DBC','VNQ','IYR','GDXU','GDXD',
    'FNGU','FNGD','CONL','CONV','MAGS','MAGX','QLD','QID','DIAX','SPXT','COPX','MOO','PICK',
}

def norm_spread(s):
    s = (s or "").strip().lower()
    if "above ask" in s or "ask" in s and "bid" not in s: return "ask"
    if "below bid" in s or ("bid" in s and "ask" not in s): return "bid"
    return "mid"

by_ticker = defaultdict(lambda: {
    "C_prem": 0.0, "P_prem": 0.0,
    "C_cnt": 0, "P_cnt": 0,
    "C_ask": 0.0, "C_bid": 0.0,
    "P_ask": 0.0, "P_bid": 0.0,
    "sweep": 0.0, "block": 0.0,
    "spot": 0.0,
    "earnings": "",
    "exps": defaultdict(lambda: {"net":0.0, "total":0.0}),
    "strikes_c": defaultdict(float),  # strike -> net prem (ask - bid)
    "strikes_p": defaultdict(float),
    "top_trades": [],
})

with open(CSV, "r", encoding="utf-8-sig") as f:
    r = csv.DictReader(f)
    for row in r:
        t = row["tickerSymbol"].strip().upper()
        if t in ETFS: continue
        try: prem = float(row["premium"] or 0)
        except: continue
        opt = row["optionType"].strip().upper()
        sp  = norm_spread(row.get("spreadExecution"))
        tt  = (row.get("tradeType") or "").strip().upper()
        exp = row.get("expirationDate","")
        try: spot = float(row["spotPrice"] or 0)
        except: spot = 0
        try: strike = float(row["strikePrice"] or 0)
        except: strike = 0

        d = by_ticker[t]
        d["spot"] = spot or d["spot"]
        d["earnings"] = d["earnings"] or (row.get("earningsDateFormatted") or "").strip()
        if tt == "SWEEP": d["sweep"] += prem
        elif tt == "BLOCK": d["block"] += prem

        dir_ = 0
        if opt == "C":
            d["C_prem"] += prem; d["C_cnt"] += 1
            if sp == "ask": d["C_ask"] += prem; dir_ = prem
            elif sp == "bid": d["C_bid"] += prem; dir_ = -prem
            d["strikes_c"][strike] += dir_
        elif opt == "P":
            d["P_prem"] += prem; d["P_cnt"] += 1
            if sp == "ask": d["P_ask"] += prem; dir_ = -prem
            elif sp == "bid": d["P_bid"] += prem; dir_ = prem
            d["strikes_p"][strike] += dir_

        e = d["exps"][exp]
        e["net"]   += dir_
        e["total"] += prem

        # keep the biggest 5 trades per ticker
        d["top_trades"].append({
            "time": row.get("time_of_trade",""),
            "opt": opt, "type": tt, "spread": row.get("spreadExecution",""),
            "strike": strike, "exp": exp,
            "prem": prem, "size": int(row.get("tradeSize") or 0),
            "price": row.get("tradePrice",""), "score": row.get("score",""),
            "iv": row.get("impliedVolatility",""),
        })

tickers = []
for t, d in by_ticker.items():
    total = d["C_prem"] + d["P_prem"]
    if total < 100_000:  # drop tiny noise
        continue
    netdir = (d["C_ask"] - d["C_bid"]) - (d["P_ask"] - d["P_bid"])
    cp     = d["C_prem"] / d["P_prem"] if d["P_prem"] > 0 else None
    conv   = abs(netdir) / total if total > 0 else 0

    # top 5 trades by premium
    top = sorted(d["top_trades"], key=lambda x: -x["prem"])[:5]

    # top exps by total premium
    exps = sorted(d["exps"].items(), key=lambda kv: -kv[1]["total"])[:5]
    exps_out = [{"exp": e, "net": v["net"], "total": v["total"]} for e, v in exps]

    # top 3 call strikes (bullish) & put strikes (bearish)
    top_c = sorted(d["strikes_c"].items(), key=lambda kv: -kv[1])[:3]
    top_p = sorted(d["strikes_p"].items(), key=lambda kv: kv[1])[:3]

    tickers.append({
        "t": t,
        "total": round(total),
        "c": round(d["C_prem"]),
        "p": round(d["P_prem"]),
        "bought": round(d["C_ask"] + d["P_ask"]),
        "sold":   round(d["C_bid"] + d["P_bid"]),
        "c_ask": round(d["C_ask"]), "c_bid": round(d["C_bid"]),
        "p_ask": round(d["P_ask"]), "p_bid": round(d["P_bid"]),
        "netdir": round(netdir),
        "cp": round(cp,2) if cp is not None else None,
        "conv": round(conv*100,1),
        "cnt": d["C_cnt"] + d["P_cnt"],
        "cCnt": d["C_cnt"], "pCnt": d["P_cnt"],
        "sweep": round(d["sweep"]), "block": round(d["block"]),
        "spot": round(d["spot"],2),
        "earn": d["earnings"],
        "top": top,
        "exps": exps_out,
        "topC": [{"k":k,"v":round(v)} for k,v in top_c],
        "topP": [{"k":k,"v":round(v)} for k,v in top_p],
    })

tickers.sort(key=lambda x: -x["total"])

meta = {
    "generated": "2026-09-08",
    "totalRows": sum(t["cnt"] for t in tickers),
    "totalPremium": sum(t["total"] for t in tickers),
    "tickerCount": len(tickers),
}

with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.FLOW_META = " + json.dumps(meta) + ";\n")
    f.write("window.FLOW_DATA = " + json.dumps(tickers) + ";\n")

print(f"Wrote {OUT}")
print(f"  Tickers: {len(tickers)}   Premium: ${meta['totalPremium']:,}")
