import sys, numpy as np, pandas as pd
C='C:/Users/sambo/Projects/ClaudeCode/futures-data-cache/'
MULT={'ES':50,'GC':100}; TICK={'ES':.25,'GC':.1}
ST_N,ST_F=10,2.0; K=10; SW=1000; STRIDE=10; THR=0.9
RSI_N=20; MA_N=20; SIG_N=10; CHOP_N=14; NW=1000; P=2.0; WP=2.0

def load(sym,tf):
    d=pd.read_parquet(C+f'{sym}_1m.parquet')
    d['roll']=(d.contract!=d.contract.shift()).astype(int); d.iloc[0,d.columns.get_loc('roll')]=0
    return d.resample(f'{tf}min').agg({'open':'first','high':'max','low':'min','close':'last','roll':'max'}).dropna()

def rma(x,n):
    return pd.Series(x).ewm(alpha=1/n,adjust=False).mean().values
def rsi(c,n):
    d=np.diff(c,prepend=c[0]); up=rma(np.maximum(d,0),n); dn=rma(np.maximum(-d,0),n)
    return 100-100/(1+up/np.where(dn==0,1e-12,dn))
def sh(x,k): return pd.Series(x).shift(k).values
def norm(x,n):
    s=pd.Series(x); s1=s.shift(1)
    m=s1.rolling(n).mean(); sd=s1.rolling(n).std(ddof=0)
    return ((s-m)/np.maximum(sd,1e-5)).values

def supertrend(o,h,l,c):
    n=len(c); pc=np.r_[c[0],c[:-1]]
    tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc))); tr[0]=h[0]-l[0]
    atr=rma(tr,ST_N); hl2=(h+l)/2
    ub=hl2+ST_F*atr; lb=hl2-ST_F*atr
    up=np.full(n,np.nan); lo=np.full(n,np.nan); st=np.full(n,np.nan); dr=np.ones(n,int)
    for i in range(1,n):
        pl=lo[i-1] if i>1 else lb[i-1]; pu=up[i-1] if i>1 else ub[i-1]
        if np.isnan(pl): pl=lb[i-1]
        if np.isnan(pu): pu=ub[i-1]
        lo[i]=lb[i] if (lb[i]>pl or c[i-1]<pl) else pl
        up[i]=ub[i] if (ub[i]<pu or c[i-1]>pu) else pu
        pst=st[i-1]
        if i==1 or np.isnan(pst): dr[i]=1
        elif pst==pu: dr[i]=-1 if c[i]>up[i] else 1
        else: dr[i]=1 if c[i]<lo[i] else -1
        st[i]=lo[i] if dr[i]==-1 else up[i]
    return dr

def features(o,h,l,c):
    n=len(c); s=pd.Series(c)
    def chop():
        pc=np.r_[c[0],c[:-1]]
        tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc))); tr[0]=h[0]-l[0]
        sm=pd.Series(tr).rolling(CHOP_N).sum()
        hi=np.maximum(pd.Series(h).rolling(CHOP_N).max(),sh(c,1)); lw=np.minimum(pd.Series(l).rolling(CHOP_N).min(),sh(c,1))
        return (100*np.log10(sm/(hi-lw))/np.log10(CHOP_N)).values
    M=STRIDE
    rs=rsi(c,RSI_N); rm=sh(rs,0)  # placeholders
    rsi_s=rs
    rsi_m=rsi(sh(c,M),RSI_N) if False else pd.Series(rsi(np.nan_to_num(sh(c,M),nan=c[0]),RSI_N)).values
    rsi_m=sh(rs,M); rsi_l=sh(rs,2*M)   # rsi(close[k]) == rsi[k] (same recursion)
    sma1=s.shift(1).rolling(MA_N).mean().values
    dev=(c-sma1)/sma1
    dev_m=sh(dev,M); dev_l=sh(dev,2*M)
    def sd(r): 
        m=pd.Series(sh(r,1)).rolling(SIG_N).mean().values
        return (r-m)/m
    sd_s,sd_m,sd_l=sd(rsi_s),sd(rsi_m),sd(rsi_l)
    ch=chop(); ch_s=ch; ch_m=sh(ch,M); ch_l=sh(ch,2*M)
    z=lambda x:norm(x,NW)
    pc1=norm(z(rsi_s)+z(dev)+z(sd_s)*.5,NW)
    pc2=norm(z(rsi_m)+z(dev_m)+z(sd_m)*.5,NW)*.9
    pc3=norm(z(rsi_l)+z(dev_l)+z(sd_l)*.5,NW)*.8
    pc4=norm(z(ch_s)+z(ch_m)*.9+z(ch_l)*.8,NW)*.8
    return np.column_stack([pc1,pc2,pc3,pc4])

def knn(pc,target,start):
    n=len(pc); pu=np.zeros(n); pd_=np.zeros(n)
    ks=np.arange(1,SW//STRIDE+2)*STRIDE   # 10..1010
    CH=20000
    for a in range(start,n,CH):
        t=np.arange(a,min(a+CH,n)); idx=t[:,None]-ks[None,:]
        valid=(idx>=0)&(target[np.clip(idx,0,None)]!=0)
        X=pc[np.clip(idx,0,None)]                    # (m,101,4)
        dist=np.sqrt(((np.abs(X-pc[t][:,None,:]))**P).sum(2))   # P=2
        dist=np.where(valid&np.isfinite(dist),dist,np.inf)
        o=np.argsort(dist,axis=1)[:,:K]
        d=np.take_along_axis(dist,o,1); lb=target[np.clip(idx,0,None)]; lb=np.take_along_axis(lb,o,1)
        ds=np.sort(dist,axis=1); sig=np.maximum(ds[:,K//2],1e-4)
        ok=np.isfinite(d).all(1)
        w=np.exp(-(np.where(np.isfinite(d),d,0)**WP)/(2*sig[:,None]**2))
        tw=w.sum(1); wu=(w*(lb==1)).sum(1); wd=(w*(lb==-1)).sum(1)
        pu[t]=np.where(ok&(tw>0),wu/np.where(tw>0,tw,1),0); pd_[t]=np.where(ok&(tw>0),wd/np.where(tw>0,tw,1),0)
    return pu,pd_

def signal_state(dr,pu,pd_,start):
    n=len(dr); ls=np.zeros(n); last_dir=0; lsd=0.
    for i in range(1,n):
        rl=pu[i]>THR and pu[i-1]<=THR; rs_=pd_[i]>THR and pd_[i-1]<=THR
        if i>=start:
            if rl and last_dir<=0: last_dir=1
            if rs_ and last_dir>=0: last_dir=-1
            if dr[i]!=dr[i-1] or rl or rs_:
                if dr[i]<0 and last_dir==1 and pu[i]>THR: lsd=1.
                if dr[i]>0 and last_dir==-1 and pd_[i]>THR: lsd=-1.
        ls[i]=lsd
    return ls

def trades_from_pos(pos,o,c,roll,start):
    n=len(c); g=np.zeros(n); g[1:]=(o[1:]-c[:-1])*roll[1:]; cg=np.cumsum(g)
    p=pos.copy(); p[:start]=0
    ci=np.where(np.diff(p,prepend=0)!=0)[0]
    res=[]
    for j,i in enumerate(ci):
        if p[i]==0: continue
        e=i+1; x=(ci[j+1]+1) if j+1<len(ci) else None
        if x is None or x>=n: continue
        res.append(p[i]*(o[x]-o[e]-(cg[x]-cg[e])))
    return np.array(res)

def stats(t,sym):
    cost=2*TICK[sym]; net=t-cost; w=net[net>0].sum(); lo=-net[net<0].sum()
    return dict(trades=len(t),win=round((net>0).mean()*100,1),avg_pts=round(t.mean(),2),avg_net=round(net.mean(),2),
                PF=round(w/lo,2) if lo else np.nan,net_usd=round(net.sum()*MULT[sym]))

rows=[]
for sym in ['ES','GC']:
    for tf in [2,3,5,10,15]:
        r=load(sym,tf); o,h,l,c=[r[k].values for k in ['open','high','low','close']]; roll=r.roll.values
        dr=supertrend(o,h,l,c)
        tgt=-dr.astype(float)
        for i in range(1,6):
            ch=np.zeros(len(dr),bool); ch[i:]=dr[i:]!=dr[:-i]   # direction[i]!=direction
            tgt[ch]=0
        pc=features(o,h,l,c)
        start=NW*2+SW+3*STRIDE+50
        pu,pdn=knn(pc,tgt,start)
        ls=signal_state(dr,pu,pdn,start)
        for name,pos in [('supertrend_base',-dr),('knn_confirmed',ls.astype(int))]:
            t=trades_from_pos(pos,o,c,roll,start)
            if len(t)<5: rows.append(dict(sym=sym,tf=tf,mode=name,trades=len(t))); continue
            rows.append(dict(sym=sym,tf=tf,mode=name,**stats(t,sym)))
        print(sym,tf,rows[-2],rows[-1],flush=True)
df=pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv('knn_results.csv',index=False)
