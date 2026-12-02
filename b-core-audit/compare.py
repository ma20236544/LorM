from stress import *
def run():
 f=prepare()
 b,a,_=sleeve(f,signal(f.price))
 arr=arrays(f,b,a); ms=np.flatnonzero(arr[4]); rows=[]
 for j,start in enumerate(ms):
    if f.index[start]<C['start'] or j+240>len(ms): continue
    e=ms[j+240] if j+240<len(ms) else len(f)
    A=[x[start:e] for x in arr]
    for name in ['B','q','spy','vt','VT_only_diversifier','bill_diversifier','SPY_proxies','no_stop','early_stop','fixed5','all_synthetic','defensive_trim','trim25bp','trim50bp','trim5bp']:
        args=list(A); p=.4; k='trim'; stop=.7; cost=.001
        if name in ['B','q','spy','vt']:
            p=1.;k='none'
            if name!='B':args[0]=f[name].iloc[start:e].values
        if name in ['VT_only_diversifier','bill_diversifier']:
            args[1]=args[2]=f['vt' if name.startswith('VT') else 'bill'].iloc[start:e].values
        if name=='SPY_proxies':
            for ix,cut in [(1,'2008-06-27'),(2,'2011-10-21')]:
                args[ix]=np.where(args[-1]<cut,f.spy.iloc[start:e],args[ix])
        if name=='no_stop':stop=2
        if name=='early_stop':stop=.6
        if name=='defensive_trim':args[3]=np.ones(len(args[0]),bool)
        if name.startswith('trim'):cost=float(name[4:-2])/10000
        if name in ['fixed5','all_synthetic']:
            g=f.copy()
            if name=='fixed5':g.l3=np.where(g.index<='2010-02-11',3*g.q-.05/252,g.l3)
            else:g.l3=g.syn3
            args[0]=sleeve(g,signal(g.price))[0].iloc[start:e].values
        res,*_=core(*args,p=p,mode=k,stop=stop,cost=cost)
        rows.append(dict(start=f.index[start],name=name,**res))
 save('alternatives',rows)
if __name__=='__main__':run()
