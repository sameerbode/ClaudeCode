import numpy as np, pandas as pd
C='C:/Users/sambo/Projects/ClaudeCode/futures-data-cache/'
MULT={'ES':50,'GC':100}; TICK={'ES':.25,'GC':.1}; TZ='America/Chicago'; START=3080

def load(sym,tf):
    d=pd.read_parquet(C+f'{sym}_1m.parquet')
    d['roll']=(d.contract!=d.contract.shift()).astype(int); d.iloc[0,d.columns.get_loc('roll')]=0
    return d.resample(f'{tf}min').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum','roll':'max'}).dropna()

def trades_from_pos(pos,o,c,roll,start):
    n=len(c); g=np.zeros(n); g[1:]=(o[1:]-c[:-1])*roll[1:]; cg=np.cumsum(g)
    p=pos.copy(); p[:start]=0
    ci=np.where(np.diff(p,prepend=0)!=0)[0]; res=[]
    for j,i in enumerate(ci):
        if p[i]==0: continue
        e=i+1; x=(ci[j+1]+1) if j+1<len(ci) else None
        if x is None or x>=n: continue
        res.append(p[i]*(o[x]-o[e]-(cg[x]-cg[e])))
    return np.array(res)

def stats(t,sym):
    net=t-2*TICK[sym]; w=net[net>0].sum(); lo=-net[net<0].sum()
    return dict(trades=len(t),win=round((net>0).mean()*100,1),avg_pts=round(t.mean(),2),avg_net=round(net.mean(),2),
                PF=round(w/lo,2) if lo else np.nan,net_usd=round(net.sum()*MULT[sym]))

def build(r,tf,bias_mode):
    loc=r.index.tz_convert(TZ)
    key=pd.Series(((loc+pd.Timedelta(hours=7)).date),index=r.index)
    anchor=(key!=key.shift()).values
    o,h,l,c,v=[r[k].values for k in ['open','high','low','close','volume']]
    grp=np.cumsum(anchor)
    src=(o+h+l+c)/4
    pv=pd.Series(src*v).groupby(grp).cumsum().values; vv=pd.Series(v.astype(float)).groupby(grp).cumsum().values
    vwap=pv/np.where(vv==0,np.nan,vv)
    ema=lambda x,n:pd.Series(x).ewm(span=n,adjust=False).mean().values
    e9,e5,e12=ema(c,9),ema(c,5),ema(c,12)
    bs=c if bias_mode=='price' else e9
    raw=np.sign(bs-vwap); raw=np.where(np.isnan(raw),0,raw)
    bias=pd.Series(np.where(raw==0,np.nan,raw)).ffill().fillna(0).values
    tod=(loc.hour*60+loc.minute).values
    insess=loc.hour.values!=16
    green=insess&(bias==1)&(e5>e12); red=insess&(bias==-1)&(e5<e12)
    pos=(green.astype(int)-red.astype(int))
    flat=pos.copy(); flat[(tod>=16*60-2*tf)&(tod<16*60)]=0
    return pos,flat

rows=[]
for sym in ['ES','GC']:
    for tf in [2,3,5,10,15]:
        r=load(sym,tf); o,c,roll=r.open.values,r.close.values,r.roll.values
        for name,bm,fl in [('vwap_price','price',0),('vwap_price_flatEOD','price',1),('vwap_ema9','ema9',0),('vwap_ema9_flatEOD','ema9',1)]:
            pos,flat=build(r,tf,bm); t=trades_from_pos(flat if fl else pos,o,c,roll,START)
            rows.append(dict(sym=sym,tf=tf,mode=name,**stats(t,sym)))
        print(sym,tf,flush=True)
df=pd.DataFrame(rows); df.to_csv('vwap_results.csv',index=False)
print(df.to_string(index=False))
k=pd.read_csv('../knn-supertrend/knn_results.csv'); k=k[k['mode']=='knn_confirmed']
print('\nKNN:'); print(k.to_string(index=False))
