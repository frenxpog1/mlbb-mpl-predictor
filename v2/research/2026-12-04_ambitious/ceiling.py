"""How much of MPL PH is predictable? Luck-vs-skill decomposition with the real schedule."""
import pandas as pd, numpy as np, json
ser=pd.read_csv('data/series.csv'); maps=pd.read_csv('data/maps.csv')
rng=np.random.default_rng(7)
def bo(p,n):
    from math import comb
    k=(n+1)//2
    return sum(comb(k-1+j,j)*p**k*(1-p)**j for j in range(k))
def season_stats(s):
    d=ser[ser.season==s]; teams=sorted(set(d.team_a_code)|set(d.team_b_code)); ix={t:i for i,t in enumerate(teams)}
    A=d.team_a_code.map(ix).values; B=d.team_b_code.map(ix).values; n=d.best_of.values
    # observed map win% spread
    w=np.zeros(len(teams)); m=np.zeros(len(teams))
    for a,b,sa,sb in zip(A,B,d.score_a,d.score_b): w[a]+=sa; w[b]+=sb; m[a]+=sa+sb; m[b]+=sa+sb
    obs_sd=np.std(w/m,ddof=1)
    return A,B,n,len(teams),obs_sd
def simulate(A,B,n,T,sigma,reps=400):
    sds=[];acc_map=[];acc_ser=[];ll_ser=[]
    for _ in range(reps):
        th=rng.normal(0,sigma,T); th-=th.mean()
        p=1/(1+np.exp(-(th[A]-th[B])))
        w=np.zeros(T); m=np.zeros(T)
        for i,(a,b,bn) in enumerate(zip(A,B,n)):
            k=(bn+1)//2; sa=sb=0
            while sa<k and sb<k:
                if rng.random()<p[i]: sa+=1
                else: sb+=1
            w[a]+=sa;w[b]+=sb;m[a]+=sa+sb;m[b]+=sa+sb
        sds.append(np.std(w/m,ddof=1))
        ps=np.array([bo(pp,bn) for pp,bn in zip(p,n)])
        acc_map.append(np.mean(np.maximum(p,1-p))); acc_ser.append(np.mean(np.maximum(ps,1-ps)))
        ll_ser.append(np.mean(-(ps*np.log(ps)+(1-ps)*np.log(1-ps))))
    return np.mean(sds),np.mean(acc_map),np.mean(acc_ser),np.mean(ll_ser)
out=[]
grid=np.arange(0.0,2.01,0.1)
for s in range(7,19):
    A,B,n,T,obs=season_stats(s)
    sims=[(sg,)+simulate(A,B,n,T,sg,200) for sg in grid]
    sd=np.array([x[1] for x in sims])
    sg=float(np.interp(obs,sd,grid)) if obs>sd[0] else 0.0
    _,am,as_,ll=simulate(A,B,n,T,sg,600)
    out.append(dict(season=s,teams=T,series=len(A),observed_map_winpct_sd=round(obs,4),noise_only_sd=round(sd[0],4),
        implied_logit_sd=round(sg,3),ceiling_map_acc=round(am,4),ceiling_series_acc=round(as_,4),ceiling_series_logloss=round(ll,4)))
    print(out[-1])
o=pd.DataFrame(out); o.to_csv('out_ceiling.csv',index=False)
dev=o[o.season.between(12,17)]
w=dev.series/dev.series.sum()
print('S12-17 weighted ceiling series acc',(dev.ceiling_series_acc*w).sum(),'map acc',(dev.ceiling_map_acc*w).sum(),'logloss',(dev.ceiling_series_logloss*w).sum())
