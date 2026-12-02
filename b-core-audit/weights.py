from stress import *
def main():
 f=prepare();b,a,_=sleeve(f,signal(f.price));A=arrays(f,b,a);ms=np.flatnonzero(A[4])
 rows=[]
 for j,i in enumerate(ms):
    if f.index[i]<C['start'] or j+12>len(ms):continue
    e=ms[j+12] if j+12<len(ms) else len(f)
    g,v,d=[np.cumprod(1+x[i:e]) for x in A[:3]]
    for p in [.4,.5,.6,.7]:
        w=p*g/(p*g+(1-p)*(.75*v+.25*d))
        rows.append(dict(start=f.index[i],p=p,lo=min(p,w.min()),hi=max(p,w.max())))
 save('one_year_weights',rows)
 rows=[]
 for lev in [2,3]:
    rr,_,_=sleeve(f,signal(f.price),asset='l'+str(lev))
    for j,i in enumerate(ms):
        if f.index[i]<C['start'] or j+240>len(ms):continue
        e=ms[j+240] if j+240<len(ms) else len(f)
        args=[x[i:e] for x in A];args[0]=rr.values[i:e]
        for u in [.6,.7,.8]:
            z,*_=core(*args,u,u-.1)
            for lb,ld in [(1,0),(.9964,.45),(.8,.2),(.95,.6)]:
                rem=z['ending']*(1-z['w']*lb-(1-z['w'])*ld)
                rows.append(dict(start=f.index[i],L=lev,u=u,loss_B=lb,loss_div=ld,remaining=rem,**z))
 save('stress_matrix',rows)
if __name__=='__main__':main()
