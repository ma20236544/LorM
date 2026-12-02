from stress import *
def main():
 C['end']='2026-10-23'
 # French snapshots may end earlier; their terminal values are unused (ETFs exist).
 f=prepare()
 rows=[]
 for kind in ['DV','vol']:
    for lev in [2,3]:
        x,_,_=sleeve(f,signal(f.price,kind=kind),asset='l'+str(lev))
        y=x.loc['2026':]
        rows.append(dict(kind=kind,L=lev,start=y.index[0],end=y.index[-1],total=(1+y).prod()-1,**stats(y)))
 save('holdout_2026',rows)
if __name__=='__main__':main()
