import sys, numpy as np, pandas as pd
C='C:/Users/sambo/Projects/ClaudeCode/futures-data-cache/'
MULT={'ES':50,'GC':100}; TICK={'ES':.25,'GC':.1}
def rma(x,n):
    a=1/n; out=np.empty_like(x); out[0]=x[0]
    for i in range(1,len(x)): out[i]=a*x[i]+(1-a)*out[i-1]
    return out
def ema(x,n):
    return pd.Series(x).ewm(span=n,adjust=False).mean().values
def load(sym,tf):
    d=pd.read_parquet(C+f'{sym}_1m.parquet')
    d['roll']=(d.contract!=d.contract.shift()).astype(int); d.iloc[0,d.columns.get_loc('roll')]=0
    r=d.resample(f'{tf}min').agg({'open':'first','high':'max','low':'min','close':'last','roll':'max'}).dropna()
    return r
def signals(r,L=70,mult=1.2):
    c=r.close.values; h=r.high.values; l=r.low.values
    lag=(L-1)//2
    src2=c+(c-np.r_[np.full(lag,c[0]),c[:-lag]])
    z=ema(src2,L)
    pc=np.r_[c[0],c[:-1]]
    tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
    atr=rma(tr,L)
    vol=pd.Series(atr).rolling(L*3,min_periods=1).max().values*mult
    n=len(c); trend=np.zeros(n,int); t=0
    up=z+vol; dn=z-vol
    for i in range(1,n):
        if c[i]>up[i] and c[i-1]<=up[i-1]: t=1
        elif c[i]<dn[i] and c[i-1]>=dn[i-1]: t=-1
        trend[i]=t
    return z,trend
def run(r,z,trend,mode,sym,warm=700):
    o=r.open.values;c=r.close.values;roll=r.roll.values;n=len(c)
    trades=[];pos=0;ep=0;ei=0
    def close_trade(i,px):
        nonlocal pos
        gap=sum((o[k]-c[k-1]) for k in np.where(roll[ei+1:i+1]==1)[0]+ei+1)
        trades.append(pos*(px-ep-gap)); pos=0
    for i in range(warm,n-1):
        t=trend[i];t0=trend[i-1]
        if mode=='flip':
            if t!=0 and t!=pos and t!=t0 or (pos==0 and t!=0 and i==warm):
                if pos!=0: close_trade(i+1,o[i+1])
                pos=t;ep=o[i+1];ei=i+1
        else: # pullback: basis cross in trend direction; exit on cross back or trend flip
            xu=c[i]>z[i] and c[i-1]<=z[i-1]; xd=c[i]<z[i] and c[i-1]>=z[i-1]
            if pos!=0 and ((pos==1 and (xd or t!=1)) or (pos==-1 and (xu or t!=-1))):
                close_trade(i+1,o[i+1])
            if pos==0:
                if t==1 and xu: pos=1;ep=o[i+1];ei=i+1
                elif t==-1 and xd: pos=-1;ep=o[i+1];ei=i+1
    return np.array(trades)
rows=[]
for sym in ['ES','GC']:
    for tf in [2,3,5,10,15]:
        r=load(sym,tf); z,tr=signals(r)
        for mode in ['flip','pullback']:
            t=run(r,z,tr,mode,sym)
            if len(t)==0: continue
            cost=2*TICK[sym]  # 1 tick/side
            net=t-cost; w=net[net>0].sum(); lo=-net[net<0].sum()
            rows.append(dict(sym=sym,tf=tf,mode=mode,trades=len(t),win=round((net>0).mean()*100,1),
              avg_pts=round(t.mean(),2),avg_net=round(net.mean(),2),PF=round(w/lo,2) if lo else np.nan,
              net_usd=round(net.sum()*MULT[sym]),avg_usd=round(net.mean()*MULT[sym])))
        print(sym,tf,'done',flush=True)
df=pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv('zl_results.csv',index=False)
