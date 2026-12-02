from stress import *
def main():
 f=prepare(); s=signal(f.price); b,a,sw=sleeve(f,s)
 print('QQQ vs SPY sessions',len(set(read('spy').loc[f.index[0]:].index)^set(f.index)))
 ti=read('index-nq').query("name=='QQQ'").adj_close.pct_change()
 print('Largest QQQ total return discrepancy', (ti-f.q).abs().idxmax())
 print('Nasdaq signal differences',sum((signal(nasdaq('QQQ').close.pct_change()).iloc[21:]!=s.reindex(nasdaq('QQQ').index).iloc[21:])))
 dv=(f.price.clip(upper=0).pow(2).rolling(20).mean()*504)**.5
 reversals=np.diff(np.flatnonzero(sw.loc['2000':]))
 print('intervals <= 5 sessions',sum(reversals<=5),'of',len(reversals))
 rows=[]
 for spread in [0,.005,.02]:
    syn=3*(f.q+.002/252)-2*(f.funding+spread/252)-.0095/252
    for h in [.3,.275,.25]:
        # exit above .30, re-enter below or at h
        decision=pd.Series(np.where(dv>.3,0,np.where(dv<=h,1,np.nan)),index=f.index).ffill().fillna(0).astype(bool)
        g=f.copy()
        g.l3=np.where(f.index<='2010-02-11',syn,f.l3)
        r,_,w=sleeve(g,decision)
        rows.append(dict(spread=spread,entry=h,switches=w.loc['2000':].sum(),**stats(r.loc['2000':])))
 save('hysteresis',rows)
 rows=[]; A=arrays(f,b,a); months=np.flatnonzero(A[4])
 for j,i in enumerate(months):
    if f.index[i]<C['start'] or j+240>len(months): continue
    e=months[j+240] if j+240<len(months) else len(f)
    for u in [.6,.7,.8]:
        z,ev,tr,_=core(*[x[i:e] for x in A],u,u-.1,log=True)
        oldattack=np.r_[False,A[3][i:e-1]]
        high_reentry=sum(oldw>=u and attack and not oldattack[np.searchsorted(f.index,date)-i] for date,attack,oldw,*_ in ev)
        boundary=i+(tr[0] if tr else e-i-1)+1
        stressperiod=stats(b.iloc[i:boundary])['mdd']
        rows.append(dict(start=f.index[i],u=u,pretrim_B_mdd=stressperiod,concentrated_reentry=high_reentry))
 save('pretrim',rows)
 cycles=pd.read_csv(O/'cycles.csv')
 for u,g in cycles.groupby('u'):
    prob=1.
    for dur,gp in g.groupby('duration'):
        prob*=1-(~gp.censored).sum()/(g.duration>=dur).sum()
        if prob<=.5:break
    print('target, completed and KM median sessions',u,g[~g.censored].duration.median(),dur)
if __name__=='__main__':main()
