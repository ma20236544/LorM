from research import *
def nasdaq(symbol):
    rows=json.load(open(D/('nasdaq-'+symbol+'.json')))['data']['tradesTable']['rows']
    f=pd.DataFrame(rows)
    f.index=pd.to_datetime(f.date).dt.strftime('%Y-%m-%d')
    return f[['open','close']].astype(float).sort_index()
def additional(f):
    decision=signal(f.price)
    b,a,sw=sleeve(f,decision)
    q=nasdaq('QQQ').close.pct_change()
    print('Nasdaq QQQ max return diff bp',((q-f.price).abs()*10000).max())
    common=nasdaq('SGOV').index[1:]
    rows=[]
    for fraction in [0,.5,1]:
        parts=[]
        for symbol,col in [('TQQQ','l3'),('SGOV','safe')]:
            bar=nasdaq(symbol).loc[common]
            fill=bar.open*(bar.close/bar.open)**fraction
            post=bar.close/fill
            pre=(1+f.loc[common,col])/post
            parts.append((pre,post))
        before=a.shift(1).loc[common]; after=a.loc[common]
        x=np.where(before,parts[0][0],parts[1][0])*np.where(after,parts[0][1],parts[1][1])*(1-.001*(before!=after))-1
        rows.append(dict(fraction=fraction,**stats(x)))
    save('execution',rows)
    rows=[]
    for start,end in [('2010','2014'),('2015','2019'),('2020','2025')]:
        grid=pd.read_csv(O/'B_grid.csv')
        # expanding training sample; train-only median-rank DV setting, no test tuning
        candidates=[]
        for n in [10,15,20,30,40,60]:
            for h in np.arange(20,51,5)/100:
                r,_,_=sleeve(f,signal(f.price,n,h))
                train=r.loc['2000':str(int(start)-1)+'~']
                candidates.append((stats(train)['cagr'],n,h))
        for rule,(_,n,h) in [('train_winner',max(candidates)),('fixed',(0,20,.3))]:
            x=sleeve(f,signal(f.price,n,h))[0].loc[start:end+'~']
            rows.append(dict(start=start,end=end,rule=rule,n=n,h=h,**stats(x)))
    save('forward',rows)
    out=[]
    for symbol in ['ewh','ewj']:
        r=read(symbol).value.pct_change().dropna()
        risky=3*r-.05/252
        panel=pd.DataFrame(dict(l3=risky,safe=0),index=r.index)
        rr,aa,_=sleeve(panel,signal(r))
        out.append(dict(symbol=symbol,**stats(rr.iloc[22:])))
    save('foreign',out)
    arr=arrays(f,b,a); rows=[]
    months=np.flatnonzero(arr[4])
    for u in [.6,.7,.8]:
        for horizon in [3,6,12,24,36,60]:
            obs=[]
            for j,i in enumerate(months):
                if f.index[i]<C['start'] or j+horizon>len(months):continue
                e=months[j+horizon] if j+horizon<len(months) else len(f)
                # Buy and hold diversified legs in this isolated weight experiment
                gb,gv,gd=[np.cumprod(1+x[i:e]) for x in arr[:3]]
                w=(u-.1)*gb/((u-.1)*gb+(1.1-u)*(.75*gv+.25*gd))
                obs.append(np.any(w>=u))
            rows.append(dict(u=u,months=horizon,n=len(obs),hit=np.mean(obs)))
    save('target_starts',rows)
def scenarios(f):
    rng=np.random.default_rng(C['seed'])
    n=5040
    idx=pd.RangeIndex(n)
    rows=[]
    blocks=f[['q','price','vt','schd','funding','safe']].dropna().to_numpy()
    for path in range(48):
        shocks=rng.standard_normal((3,n))
        for name in ['bootstrap21','bootstrap63','slow','flat','bull_bear','bear_bull','global_bear','low_US','high_rates','no_tech_premium']:
            funding=np.full(n,.035/252)
            if name.startswith('bootstrap'):
                size=int(name[9:])
                starts=rng.integers(0,len(blocks)-size+1,(n+size-1)//size)
                q,price,v,d,funding,safe=blocks[(starts[:,None]+np.arange(size)).ravel()[:n]].T
            else:
                mu=np.full(n,.08); sigma=np.full(n,.19)
                if name=='slow':mu[:]=-.09;sigma[:]=.045
                if name=='flat':mu[:]=.5*.24**2;sigma[:]=.24
                if name in ('bull_bear','bear_bull'):
                    mu[:n//2],mu[n//2:]=(.16,-.09) if name=='bull_bear' else (-.09,.16)
                    sigma[mu<0]=.055
                if name=='global_bear':mu[:]=-.08;sigma[:]=.18
                if name=='low_US':mu[:]=.015
                if name=='high_rates':funding[:]=.09/252
                q=mu/252+sigma/np.sqrt(252)*shocks[0]
                price=q-.008/252; safe=funding-.002/252
                gm=-.045 if name=='global_bear' else .055
                v=gm/252+.15/np.sqrt(252)*(.8*shocks[0]+.6*shocks[1])
                d=gm/252+.17/np.sqrt(252)*(.8*shocks[0]+.6*shocks[2])
                if name=='no_tech_premium': q=v.copy();price=q-.008/252
            leveraged=3*(q+.002/252)-2*(funding+.005/252)-.0095/252
            panel=pd.DataFrame(dict(l3=leveraged,safe=safe))
            r,a,_=sleeve(panel,signal(pd.Series(price)))
            for u in [.6,.7,.8]:
                z,_,_,_=core(r.to_numpy(),v,d,a.to_numpy(),idx%21==0,idx%252==0,idx,u,u-.1)
                rows.append(dict(name=name,path=path,u=u,**z))
    save('scenarios',rows)
if __name__=='__main__':
    f=prepare();additional(f);scenarios(f)
