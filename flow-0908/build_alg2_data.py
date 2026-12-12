import csv, json, os
from collections import defaultdict
import datetime as dt

CSV = r"c:\Users\sambo\OneDrive\Documents\IBD\downloaded_alg2_trades.csv"
OUT = os.path.join(os.path.dirname(__file__), "alg2_data.js")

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
    'SPX','SPXW','XSP','NDX','RUT','EFA','EFV','EFG','VEA','VWO','VOO','VTI','IVV','SCHD','VUG','VYM',
    'AGG','BND','TIP','USFR','SGOV','SHV','IAU','SIVR','PDBC','DBC','VNQ','IYR','GDXU','GDXD',
    'FNGU','FNGD','CONL','CONV','MAGS','MAGX','QLD','QID','DIAX','SPXT','COPX','PICK','PPLT',
}

def num(v, default=None):
    try:
        if v is None or v == "" or v == "N/A": return default
        return float(v)
    except: return default

by_ticker = defaultdict(lambda: {
    "bull_prem": 0.0, "bear_prem": 0.0,
    "bull_cnt": 0, "bear_cnt": 0,
    "c_prem": 0.0, "p_prem": 0.0,
    "bought_prem": 0.0, "sold_prem": 0.0,
    "sweep": 0.0, "block": 0.0,
    "eod_sum": 0.0, "eod_cnt": 0,          # avg EOD across all trades (unweighted)
    "hit_cnt": 0, "sig_cnt": 0,             # hit-rate: tks sign == sign of eod
    "wtd_edge": 0.0, "wtd_prem": 0.0,       # premium-weighted signed EOD (edge)
    "bull_eod_sum": 0.0, "bull_eod_cnt": 0,
    "bear_eod_sum": 0.0, "bear_eod_cnt": 0,
    "spot": 0.0, "mcap": 0.0,
    "sector": "", "earnings": "",
    "top": [],
    "exps": defaultdict(lambda: {"net":0.0,"total":0.0}),
    "strikes_c": defaultdict(float),
    "strikes_p": defaultdict(float),
})

sector_agg = defaultdict(lambda: {"bull":0.0,"bear":0.0,"cnt":0,"tickers":set()})

n = 0
with open(CSV, "r", encoding="utf-8-sig") as f:
    r = csv.DictReader(f)
    for row in r:
        t = row["tickerSymbol"].strip().upper()
        if t in ETFS: continue
        prem = num(row.get("premium"))
        if prem is None: continue
        tks_raw = row.get("tks","")
        try: tks = int(tks_raw)
        except: tks = 0
        opt = row["optionType"].strip().upper()
        tt  = (row.get("tradeType") or "").strip().upper()
        if tt == "CORRECTION": continue   # skip re-reports
        spread = (row.get("spreadExecution") or "").strip()
        exp   = row.get("expirationDate","")
        strike= num(row.get("strikePrice"), 0)
        spot  = num(row.get("spotPrice"), 0)
        mcap  = num(row.get("marketCap"), 0)
        eod   = num(row.get("eod_performance"))
        sector= (row.get("sector") or "").strip()
        earn  = (row.get("earningsDateFormatted") or "").strip()
        n += 1

        d = by_ticker[t]
        d["spot"]     = spot or d["spot"]
        d["mcap"]     = mcap or d["mcap"]
        d["sector"]   = d["sector"] or sector
        d["earnings"] = d["earnings"] or earn

        if tt == "SWEEP": d["sweep"] += prem
        elif tt == "BLOCK": d["block"] += prem

        # Calls vs Puts by premium
        if opt == "C": d["c_prem"] += prem
        elif opt == "P": d["p_prem"] += prem

        # Buy vs Sell from spread execution
        sp_l = (spread or "").lower()
        if "ask" in sp_l and "bid" not in sp_l: d["bought_prem"] += prem
        elif "bid" in sp_l and "ask" not in sp_l: d["sold_prem"] += prem

        if tks == 1:
            d["bull_prem"] += prem; d["bull_cnt"] += 1
        elif tks == -1:
            d["bear_prem"] += prem; d["bear_cnt"] += 1

        if eod is not None:
            d["eod_sum"] += eod; d["eod_cnt"] += 1
            if tks != 0:
                d["sig_cnt"] += 1
                # signed edge: bullish signals want +eod, bearish signals want -eod
                signed = eod if tks == 1 else -eod
                d["wtd_edge"] += signed * prem
                d["wtd_prem"] += prem
                if signed > 0: d["hit_cnt"] += 1
            if tks == 1:
                d["bull_eod_sum"] += eod; d["bull_eod_cnt"] += 1
            elif tks == -1:
                d["bear_eod_sum"] += eod; d["bear_eod_cnt"] += 1

        # exp bucket signed by tks
        net = prem * tks
        d["exps"][exp]["net"] += net
        d["exps"][exp]["total"] += prem
        if opt == "C":
            d["strikes_c"][strike] += net
        elif opt == "P":
            d["strikes_p"][strike] += net

        d["top"].append({
            "ts": row.get("unixTimestamp",""),
            "opt": opt, "type": tt, "spread": spread,
            "strike": strike, "exp": exp,
            "prem": prem, "size": int(num(row.get("tradeSize"), 0)),
            "price": row.get("tradePrice",""),
            "iv": row.get("impliedVolatility",""),
            "otm": row.get("otmPercentage",""),
            "eod": eod, "tks": tks,
            "score": row.get("score",""),
        })

        if sector and tks != 0:
            s = sector_agg[sector]
            if tks == 1:   s["bull"] += prem
            elif tks == -1: s["bear"] += prem
            s["cnt"] += 1
            s["tickers"].add(t)

tickers = []
for t, d in by_ticker.items():
    total = d["bull_prem"] + d["bear_prem"]
    if total < 100_000: continue
    netdir = d["bull_prem"] - d["bear_prem"]
    conv   = abs(netdir) / total if total > 0 else 0
    avg_eod    = (d["eod_sum"]/d["eod_cnt"]) if d["eod_cnt"] else None
    hit_rate   = (d["hit_cnt"]/d["sig_cnt"]) if d["sig_cnt"] else None
    wtd_edge   = (d["wtd_edge"]/d["wtd_prem"]) if d["wtd_prem"] else None
    bull_eod   = (d["bull_eod_sum"]/d["bull_eod_cnt"]) if d["bull_eod_cnt"] else None
    bear_eod   = (d["bear_eod_sum"]/d["bear_eod_cnt"]) if d["bear_eod_cnt"] else None

    top   = sorted(d["top"], key=lambda x: -x["prem"])[:8]
    exps  = sorted(d["exps"].items(), key=lambda kv: -kv[1]["total"])[:5]
    exps_out = [{"exp":e,"net":round(v["net"]),"total":round(v["total"])} for e,v in exps]
    top_c = sorted(d["strikes_c"].items(), key=lambda kv: -kv[1])[:3]
    top_p = sorted(d["strikes_p"].items(), key=lambda kv: kv[1])[:3]

    tickers.append({
        "t": t,
        "sector": d["sector"] or "—",
        "mcap": round(d["mcap"]),
        "total": round(total),
        "c": round(d["c_prem"]), "p": round(d["p_prem"]),
        "bought": round(d["bought_prem"]), "sold": round(d["sold_prem"]),
        "bull": round(d["bull_prem"]), "bear": round(d["bear_prem"]),
        "netdir": round(netdir),
        "conv": round(conv*100,1),
        "cnt": d["bull_cnt"] + d["bear_cnt"],
        "bCnt": d["bull_cnt"], "sCnt": d["bear_cnt"],
        "sweep": round(d["sweep"]), "block": round(d["block"]),
        "spot": round(d["spot"],2),
        "earn": d["earnings"],
        "avgEod":  round(avg_eod,1)  if avg_eod  is not None else None,
        "hitRate": round(hit_rate*100,1) if hit_rate is not None else None,
        "edge":    round(wtd_edge,1) if wtd_edge is not None else None,
        "bullEod": round(bull_eod,1) if bull_eod is not None else None,
        "bearEod": round(bear_eod,1) if bear_eod is not None else None,
        "top": top,
        "exps": exps_out,
        "topC": [{"k":k,"v":round(v)} for k,v in top_c],
        "topP": [{"k":k,"v":round(v)} for k,v in top_p],
    })

tickers.sort(key=lambda x: -x["total"])

sectors = []
for s, v in sector_agg.items():
    total = v["bull"] + v["bear"]
    if total < 500_000: continue
    net = v["bull"] - v["bear"]
    sectors.append({
        "sector": s,
        "total": round(total),
        "bull": round(v["bull"]),
        "bear": round(v["bear"]),
        "net":  round(net),
        "cnt":  v["cnt"],
        "tickers": len(v["tickers"]),
    })
sectors.sort(key=lambda x: -x["total"])

meta = {
    "generated": "2026-09-01 → 2026-09-02",
    "totalRows": n,
    "totalPremium": sum(t["total"] for t in tickers),
    "tickerCount": len(tickers),
    "sectorCount": len(sectors),
}

with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.ALG2_META = "    + json.dumps(meta) + ";\n")
    f.write("window.ALG2_DATA = "    + json.dumps(tickers) + ";\n")
    f.write("window.ALG2_SECTORS = " + json.dumps(sectors) + ";\n")

print(f"Wrote {OUT}")
print(f"  Tickers: {len(tickers)}   Sectors: {len(sectors)}   Total prem: ${meta['totalPremium']:,}")
