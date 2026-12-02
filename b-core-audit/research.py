from pathlib import Path
import io, json, zipfile, re
import numpy as np
import pandas as pd
D=Path('data')
O=Path('out')
C=json.loads(Path('config.json').read_text())
def read(name):
    f=pd.read_csv(D/(name+'.csv'),index_col=0)
    assert f.index.is_unique and f.index.is_monotonic_increasing,name
    return f.loc[:C['end']]
def tr(f):
    assert (f.close>0).all() and f[['close','dividend']].notna().all().all()
    return (f.close+f.dividend)/f.close.shift()-1
def french(file,cols):
    z=zipfile.ZipFile(D/file)
    lines=z.read(z.namelist()[0]).decode('latin1').splitlines()
    start=next(i for i,l in enumerate(lines) if re.match(r'^\d{8}\s*,',l))
    end=next((i for i in range(start,len(lines)) if not re.match(r'^\d{8}\s*,',lines[i])),len(lines))
    f=pd.read_csv(io.StringIO('\n'.join(lines[start-1:end])),index_col=0)
    f.index=pd.to_datetime(f.index.astype(str)).strftime('%Y-%m-%d')
    assert (f[cols]>-90).all().all()
    return (1+f[cols].sum(axis=1)/100).cumprod()
def align_index(level,dates):
    # Carry market holidays across calendars before computing US-session returns.
    return level.reindex(level.index.union(dates)).sort_index().ffill().reindex(dates).pct_change(fill_method=None)
def prepare():
    q=read('qqq')
    ix=q.index
    f=pd.DataFrame(index=ix)
    f['price']=q.close.pct_change()
    f['q']=tr(q)
    f['spy']=tr(read('spy')).reindex(ix)
    def on_calendar(level):
        missing=ix[(ix>=level.index[0]) & ~ix.isin(level.index)]
        assert len(missing)==0,missing
        return level.pct_change(fill_method=None).reindex(ix)
    f['vt']=on_calendar(read('vt').value).combine_first(align_index(french('developed.zip',['Mkt-RF','RF']),ix))
    style=align_index(french('usstyle.zip',['BIG HiBM']),ix)
    f['schd']=tr(read('schd')).reindex(ix).combine_first(style)
    rates=zipfile.ZipFile(D/'rates.csv')
    days=pd.Series(pd.to_datetime(ix),index=ix).diff().dt.days
    for member,col in [('daily.csv','bill'),('daily,_7-day.csv','funding')]:
        r=pd.read_csv(rates.open(member),index_col=0).iloc[:,0].ffill()
        f[col]=r.reindex(ix,method='ffill').shift(2)/100*days/360
    s=read('sgov').query("name=='SGOV'").adj_close
    f['safe']=on_calendar(s).combine_first(f.bill)
    for L,name in [(2,'etf-qld'),(3,'etf-tqqq')]:
        syn=L*(f.q+C['qqq_expense_credit']/252)-(L-1)*(f.funding+C['borrow_spread']/252)-C['fund_expense']/252
        assert (syn.dropna()>-1).all()
        act=on_calendar(read(name).adj_close)
        f['l'+str(L)]=act.combine_first(syn)
        f['syn'+str(L)]=syn
    ti=read('index-nq').query("name=='QQQ'").adj_close.pct_change()
    for name,a,b in [('qqq',f.q,ti),('tqqq',tr(read('tqqq')),read('etf-tqqq').adj_close.pct_change()),('3x model',f.syn3,read('etf-tqqq').adj_close.pct_change())]:
        diff=(a-b).dropna()
        print(name,len(diff),'daily abs diff median/max bp',diff.abs().quantile([.5,1]).values*10000,'annual mean diff pp',diff.mean()*25200)
    assert f.iloc[65:].notna().all().all()
    return f
def signal(r,n=C['window'],h=C['threshold'],kind='DV'):
    nav=(1+r.fillna(0)).cumprod()
    dv=(r.clip(upper=0).pow(2).rolling(n).mean()*504)**.5
    trend=nav>nav.rolling(200,min_periods=200).mean()
    if kind=='trend': return trend
    if kind=='joint': return (dv<=h)&trend
    if kind=='RSI':
        up=r.clip(lower=0).rolling(14).sum()
        return up>=(-r.clip(upper=0).rolling(14).sum())
    if kind=='vol': return r.rolling(n).std(ddof=0)*np.sqrt(252)<=h
    return dv<=h
def sleeve(f,decision,cost=C['switch_cost'],lag=1,asset='l3'):
    after=decision.shift(lag,fill_value=False)
    before=after.shift(fill_value=False)
    change=before!=after
    gross=np.where(before,f[asset],f.safe)
    return pd.Series((1+gross)*(1-cost*change)-1,index=f.index),after,change
def stats(r):
    v=np.r_[1,np.cumprod(1+np.asarray(r))]
    dd=v/np.maximum.accumulate(v)-1
    highs=np.flatnonzero(dd>=-1e-12)
    trough=dd.argmin()
    peak=np.argmax(v[:trough+1])
    recovered=np.flatnonzero(v[trough:]>=v[peak])
    return dict(cagr=v[-1]**(252/len(r))-1,mdd=dd.min(),underwater_sessions=max(np.diff(np.r_[highs,len(r)])),recovery_from_peak=(trough+recovered[0]-peak if len(recovered) else None))
def save(name,rows):
    pd.DataFrame(rows).to_csv(O/(name+'.csv'),index=False)
def b_study(f):
    rows=[]
    for kind in ['DV','vol','RSI','trend','joint']:
        for n in ([10,15,20,30,40,60] if kind in ('DV','vol') else [20]):
            for h in (np.arange(20,51,5)/100 if kind in ('DV','vol') else [.3]):
                for L,cost,lag in ([(L,c,lag) for L in (2,3) for c in (.0005,.001,.0025,.005) for lag in (1,2)] if kind=='DV' and n==20 and h==.3 else [(3,.001,1)]):
                    r,a,s=sleeve(f,signal(f.price,n,h,kind),cost,lag,'l'+str(L))
                    # identical dates; 200-session trend warmup
                    for start,end in [('2000','2025'),('2000','2009'),('2010','2019'),('2020','2025'),('2020-06','2025')]:
                        x=r.loc[start:end+'-12-31']
                        rows.append(dict(kind=kind,n=n,h=h,L=L,cost=cost,lag=lag,start=start,end=end,switches=s.loc[x.index].sum(),excess_sharpe=(x-f.bill[x.index]).mean()/(x-f.bill[x.index]).std()*np.sqrt(252),**stats(x)))
    save('B_grid',rows)
def core(b,v,d,attack,month,year,dates,upper=.7,target=.6,p=.4,mode='trim',stop=None,deposit=1000,initial=0,log=False,cost=.001):
    # Start in the independently running sleeve state. Flows at close.
    stop=upper if stop is None else stop
    B,V,Dv=initial*p,initial*(1-p)*.75,initial*(1-p)*.25
    oldw=p
    total=initial
    flows=initial
    unit=[]; events=[]; trims=[]; weights=[]; transferred=0.; worst=0
    for i,(rb,rv,rd) in enumerate(zip(b,v,d)):
        previous=B+V+Dv
        B*=1+rb; V*=1+rv; Dv*=1+rd
        if i==0: tagv=tagd=0.
        tagv*=1+rv; tagd*=1+rd
        before=B+V+Dv
        add=deposit if month[i] or i==0 else 0
        flows+=add
        alloc=0 if mode=='trim' and oldw>=stop else p
        B+=add*alloc; V+=add*(1-alloc)*.75; Dv+=add*(1-alloc)*.25
        gross=B+V+Dv
        trim=(mode=='trim' and oldw>=upper and attack[i])
        reb=(mode=='annual' and year[i] and i>0)
        delta=0.
        if trim or reb:
            goal=target if trim else p
            diff=B-goal*gross
            if diff>0 or reb:
                delta=diff/(1-goal*cost if diff>0 else 1+goal*cost)
                B-=delta
                if delta>=0:
                    net=delta*(1-cost)
                    V+=net*.75; Dv+=net*.25
                    tagv+=net*.75; tagd+=net*.25
                    transferred+=net
                    if trim: trims.append(i)
                else:
                    factor=1+delta*(1+cost)/(V+Dv)
                    V*=factor; Dv*=factor; tagv*=factor; tagd*=factor
        if year[i] and i>0 and V+Dv>0:
            tagged=tagv+tagd
            V,Dv=(V+Dv)*.75,(V+Dv)*.25
            tagv,tagd=tagged*.75,tagged*.25
        total=B+V+Dv
        neww=B/total
        if log and (add or delta or (i and attack[i]!=attack[i-1])):
            events.append([dates[i],int(attack[i]),oldw,neww,add,delta,B,V,Dv])
        unit.append((total-add)/previous-1 if previous else 0)
        worst=min(worst,total/flows-1)
        if trims and (i==len(b)-1 or month[i+1]): weights.append(neww)
        oldw=neww
    out=dict(ending=total,stress=.0036*B+.55*(V+Dv),trims=len(trims),first=(trims[0]+1)/252 if trims else np.nan,transferred=transferred,tagged=tagv+tagd,w=neww,worst_principal=worst,**stats(unit))
    return out,events,trims,weights
def arrays(f,r,a):
    dt=pd.to_datetime(f.index)
    m=np.asarray(dt.to_period('M')); y=dt.year.to_numpy()
    return [np.asarray(x) for x in (r,f.vt,f.schd,a,np.r_[True,m[1:]!=m[:-1]],np.r_[True,y[1:]!=y[:-1]],f.index)]
def run():
    f=prepare()
    b_study(f)
    sig=signal(f.price)
    b,a,sw=sleeve(f,sig)
    pd.DataFrame(dict(qqq_return=f.price,dv20=(f.price.clip(upper=0).pow(2).rolling(20).mean()*504)**.5,attack_decision=sig,attack_after_close=a,switch=sw,b_return=b)).to_csv(O/'daily.csv')
    arr=arrays(f,b,a)
    ms=np.flatnonzero(arr[4]); rows=[]; mature=[]; cycles=[]
    for years in [10,20]:
        for j,start in enumerate(ms):
            if f.index[start]<C['start'] or j+12*years>len(ms): continue
            end=ms[j+12*years] if j+12*years<len(ms) else len(f)
            A=[x[start:end] for x in arr]
            policies=[(.4,u,u-.1,'trim') for u in (.6,.7,.8)]
            if years==20:
                policies += [(p,.7,.6,'trim') for p in (.3,.5,.6)]+[(.4,2,1,k) for k in ('none','annual')]+[(.4,.7,.55,'trim'),(.4,.7,.65,'trim'),(.4,.65,.55,'trim'),(.4,.75,.65,'trim')]
            for p,u,t,k in policies:
                out,ev,tr,w=core(*A,u,t,p,k,log=(j==1 and years==20 and u==.7 and p==.4 and t==.6),deposit=C['deposit'])
                row=dict(start=A[-1][0],years=years,p=p,u=u,t=t,mode=k)
                rows.append({**row,**out})
                if ev: pd.DataFrame(ev,columns='date attack previous_weight end_weight deposit gross_transfer B VT SCHD'.split()).to_csv(O/'events.csv',index=False)
                if years==20 and p==.4 and u in (.6,.7,.8) and np.isclose(t,u-.1):
                    mature.extend(dict(**row,w=z) for z in w)
                    for idx,nxt in zip(tr,tr[1:]+[len(A[0])-1]):
                        cycles.append(dict(**row,duration=nxt-idx,censored=idx==tr[-1]))
    save('windows',rows); save('mature',mature); save('cycles',cycles)
    benchmarks=[]
    for period,end in [('2000','2025'),('2000','2002'),('2007-10','2009-03'),('2020-02','2020-04'),('2022','2022'),('2020-06','2025')]:
        for name,r in [('B',b)]+[(c,f[c]) for c in ['q','l2','l3','vt','spy','schd']]:
            x=r.loc[period:end+'~']
            benchmarks.append(dict(start=period,end=end,asset=name,**stats(x)))
    save('benchmarks',benchmarks)
    print('signal field disagreements',sum(sig!=signal(f.q)))
if __name__=='__main__': run()
