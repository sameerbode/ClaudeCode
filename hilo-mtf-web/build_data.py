"""Port of ST_HiLoElite -> per-timeframe state runs for the web viewer.
Reads ../futures-data-cache/<SYM>_1m.parquet, writes data.js (window.HILO = {...})."""
import json, sys, numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT.parent / "futures-data-cache"
SYMS = ["ES", "NQ", "GC", "CL"]
DISPLAY_FROM = pd.Timestamp("2025-04-10", tz="UTC")   # 12M window; page offers YTD
INTRA_FROM = pd.Timestamp("2025-01-01", tz="UTC")     # warm-up for intraday

LV = {  # (OB1..15, OS1..15)
 0: ([31.4,33.8,36.41,40,43.4,47.19,52.5,55.5,60,62.2,65.1,68.5,70,72.5,74.5],
     [76.25,75.36,72.55,70.9,69.3,65.4,63.2,62.6,60.1,56.5,51.2,45.3,40.71,39.3,37]),
 1: ([30,33.6,35,38,40.9,44.3,47.5,50.4,54,59,62.15,64.44,67.5,71.4,73.6],
     [75,74.02,73,71.6,70.1,66.5,65.9,62.5,60.76,57.26,55,53.2,46.3,45.11,42]),
 2: ([29,34,39,42,44.9,47,50,54,57.9,59.9,64,67.5,69.6,73,74.9],
     [76,75.1,73,71.5,70.2,68.6,67.5,65.5,63,61,59.9,55.4,50.4,45.4,42]),
}

def stoch_full_d(h, l, c, k, d, slow=3):
    ll = l.rolling(k, min_periods=k).min(); hh = h.rolling(k, min_periods=k).max()
    raw = np.where(hh == ll, 50.0, (c - ll) / (hh - ll) * 100.0)
    fk = pd.Series(raw, index=c.index).ewm(span=slow, adjust=False).mean()
    return fk.ewm(span=d, adjust=False).mean()

def hilo(df, cat):
    kF = 99 if cat == 1 else 50
    kS = {0: 35, 1: 100, 2: 55}[cat]; dS = {0: 50, 1: 100, 2: 55}[cat]
    sd = stoch_full_d(df.high, df.low, df.close, kF, 3)
    sx = stoch_full_d(df.high, df.low, df.close, kS, dS)
    s = sd.values; p = np.roll(s, 1); p[0] = np.nan; chg = s - p
    ob, os_ = LV[cat]
    up = np.zeros(len(s), int); dn = np.zeros(len(s), int)
    for lo, hi in zip(os_, ob):
        up += ((s > lo) & (p <= lo)); dn += ((s < hi) & (p >= hi))
    B = lambda x: x.astype(int)
    oBuy = (B((s>=90.68)&(s<=93.16)&(chg>=2.15)) + B((s>=87)&(s<=96)&(chg>=2.5)) + B((s>=93.65)&(s<=94.48)&(chg>=1.405))
            + B((s>=81)&(s<=100)&(chg>=3.14)) + B((s<=100)&(s>=38)&(chg>=4.45)) + B((s<=100)&(s>=22.5)&(chg>=4.95))
            + B((s>=p*1.42)&(s>=10)) + B((s>=p*1.57)&(s>=7.5)&(s<10)))
    oSell = (B((s>=84.4)&(s<=91.08)&(chg<=-1.95)) + B((s>=92.38)&(s<=94.329)&(chg<=-2.11)) + B((s>=78.6)&(s<=100)&(chg<=-2.57))
             + B((s<=24.6)&(s>=12.75)&(chg<=-3.3)) + B((s<=76)&(s>=1)&(chg<=-4.1)) + B((s<=100)&(s>=1)&(chg<=-5))
             + B((s<=p*0.89)&(s>=10)))
    nb = up + oBuy; ns = dn + oSell
    anyBuy = nb > 0; anySell = ns > 0
    n = len(s); thrust = 0; strong = 0; lastB = lastS = 0; bSS = sSS = 0
    out = np.zeros(n, int)
    cyc = np.where(s > sx.values, 1, np.where(s < sx.values, -1, 0))
    for i in range(n):
        prev = thrust
        if anyBuy[i]: thrust = 1
        elif anySell[i]: thrust = -1
        bc = nb[i] if prev != 1 else 0
        sc = ns[i] if prev != -1 else 0
        if bc >= 2: strong = 1
        elif sc >= 2: strong = -1
        elif strong == 1 and sc >= 1: strong = 0
        elif strong == -1 and bc >= 1: strong = 0
        bn = i + 1
        if anyBuy[i]: lastB = bn
        if anySell[i]: lastS = bn
        vz = (s[i] <= 44) or (s[i] >= 59)
        bEv = anyBuy[i] and (bn - lastS <= 2) and vz
        sEv = anySell[i] and (bn - lastB <= 2) and vz
        bSS = 1 if bEv else (0 if anySell[i] else bSS)
        sSS = 1 if sEv else (0 if anyBuy[i] else sSS)
        if thrust == 0 or np.isnan(s[i]) or np.isnan(sx.values[i]):
            out[i] = 0; continue
        conf = (thrust == 1 and cyc[i] == 1) or (thrust == -1 and cyc[i] == -1)
        base = (1 if conf else 2) if thrust == 1 else (3 if conf else 4)
        ext = 1 if sx.values[i] > 80 else (2 if sx.values[i] < 20 else 0)
        out[i] = base | ((strong != 0) << 3) | ((bSS == 1 or sSS == 1) << 4) | (ext << 5)
    return out

def bars(m1, rule):
    et = m1.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)  # 18:00 ET = session start
    key = et.floor(rule)
    g = m1.groupby(key)
    b = g.agg(open=("open","first"), high=("high","max"), low=("low","min"), close=("close","last"))
    b["t"] = g.apply(lambda x: x.index[0]).values
    return b.dropna().reset_index(drop=True)

def runs(b, codes, lo_ts):
    t = pd.to_datetime(b["t"], utc=True).astype("int64") // 10**6
    keep = pd.to_datetime(b["t"], utc=True) >= lo_ts
    t = t[keep].values; c = codes[keep.values]
    out = []; last = None
    for ti, ci in zip(t, c):
        if ci != last: out.append([int(ti), int(ci)]); last = ci
    return out, (int(t[-1]) if len(t) else None)

def main():
    res = {}
    for sym in SYMS:
        m1 = pd.read_parquet(CACHE / f"{sym}_1m.parquet")[["open","high","low","close"]]
        d = bars(m1, "D"); rd, _ = runs(d, hilo(d, 1), DISPLAY_FROM)
        m1i = m1[m1.index >= INTRA_FROM]
        sym_out = {"D": rd}; end = int(m1.index[-1].value // 10**6)
        for name, rule in [("4H","4h"),("2H","2h"),("30m","30min"),("5m","5min")]:
            b = bars(m1i, rule); r, _ = runs(b, hilo(b, 2), DISPLAY_FROM); sym_out[name] = r
            if name == "30m":
                k = pd.to_datetime(b["t"], utc=True) >= DISPLAY_FROM
                sym_out["px"] = [[int(t//10**6), round(float(c),2)] for t, c in zip(pd.to_datetime(b["t"][k], utc=True).astype("int64"), b["close"][k])]
        sym_out["end"] = end
        res[sym] = sym_out
        print(sym, {k: len(v) for k, v in sym_out.items() if isinstance(v, list)}, file=sys.stderr)
    (ROOT / "data.js").write_text("window.HILO=" + json.dumps(res, separators=(",", ":")) + ";", encoding="utf-8")

main()
