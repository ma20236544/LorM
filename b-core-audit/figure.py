import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
b=pd.read_csv('out/B_grid.csv')
b=b.query("kind=='DV' and L==3 and cost==.001 and lag==1 and start=='2000' and end==2025")
g=b.pivot(index='n',columns='h',values='cagr')*100
fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.4),layout='constrained')
ax.imshow(g,cmap='Blues',aspect='auto')
for i,row in enumerate(g.to_numpy()):
    for j,z in enumerate(row):
        ax.text(j,i,f'{z:.0f}',ha='center',va='center',color='white' if z>21 else '#102437')
ax.set(xticks=range(len(g.columns)),xticklabels=[f'{x:.0%}' for x in g.columns],yticks=range(len(g)),yticklabels=g.index,xlabel='DV threshold',ylabel='Lookback (sessions)',title='B annualized return (%) | 2000–2025')
w=pd.read_csv('out/windows.csv')
for u in [.6,.7,.8]:
    d=w[(w.years==20)&(w.p==.4)&(w.u==u)&np.isclose(w.t,u-.1)]
    bx.plot(pd.to_datetime(d.start),d.ending/1e6,label=f'{u:.0%} trigger')
bx.set(title='20-year DCA terminal wealth by start date',ylabel='Nominal USD, millions',xlabel='Window start (overlapping samples)')
bx.legend(frameon=False);bx.grid(axis='y',alpha=.2)
fig.savefig('out/audit_figure.png',dpi=160)
