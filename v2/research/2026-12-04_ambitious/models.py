"""Pre-match rating/matchup models. Each sees only maps from earlier days (strictly before the series date)."""
import numpy as np, pandas as pd
from math import comb
from scipy.optimize import minimize
def sig(x): return 1/(1+np.exp(-x))
def bo(p,n):
    k=(n+1)//2
    return sum(comb(k-1+j,j)*p**k*(1-p)**j for j in range(k))
def logit(p): p=min(max(p,1e-6),1-1e-6); return np.log(p/(1-p))

class SeriesElo:  # reproduces the v2 baseline: series-level Elo, K=24, no season regression
    name='elo_series'
    def __init__(s,K=24): s.K=K; s.r={}
    def season_start(s,season,teams,rosters): pass
    def map_p(s,a,b): return 1/(1+10**((s.r.get(b,1500)-s.r.get(a,1500))/400))
    def score(s,a,b,n): return logit(s.map_p(a,b))
    def update(s,day_series,day_maps):
        d={}
        for x in day_series:
            e=s.map_p(x['a'],x['b']); y=x['y']; d[x['a']]=d.get(x['a'],0)+s.K*(y-e); d[x['b']]=d.get(x['b'],0)-s.K*(y-e)
        for t,v in d.items(): s.r[t]=s.r.get(t,1500)+v

class MapElo:
    def __init__(s,K=24,regress=0.0,mov=0.0): s.K=K; s.reg=regress; s.mov=mov; s.r={}; s.name=f'elo_map_K{K}_r{regress}_m{mov}'
    def season_start(s,season,teams,rosters):
        if s.r:
            m=np.mean(list(s.r.values()))
            for t in s.r: s.r[t]=m+(1-s.reg)*(s.r[t]-m)
    def map_p(s,a,b): return 1/(1+10**((s.r.get(b,1500)-s.r.get(a,1500))/400))
    def score(s,a,b,n): return logit(bo(s.map_p(a,b),n))
    def update(s,day_series,day_maps):
        d={}
        for x in day_maps:
            a,b,y=x['a'],x['b'],x['y']; e=s.map_p(a,b)
            k=s.K*(1+s.mov*x.get('stomp',0))
            d[a]=d.get(a,0)+k*(y-e); d[b]=d.get(b,0)-k*(y-e)
        for t,v in d.items(): s.r[t]=s.r.get(t,1500)+v

class Kalman:
    """Glicko-like Gaussian state-space on map results (logit scale). Variance grows per day (q) and jumps at season start (bump).
    Optional roster carry-over: at season start, team mean is blended with the mean of its registered players' previous ratings."""
    def __init__(s,q=0.002,bump=0.2,v0=0.5,roster_w=0.0,newcomer=-0.3):
        s.q=q;s.b=bump;s.v0=v0;s.w=roster_w;s.nc=newcomer;s.mu={};s.v={};s.last=None;s.player={}
        s.name=f'kalman_q{q}_b{bump}_v{v0}'+(f'_roster{roster_w}' if roster_w else '')
    def _g(s,t): 
        if t not in s.mu: s.mu[t]=0.0; s.v[t]=s.v0
    def season_start(s,season,teams,rosters):
        # remember each player's latest team rating before resetting
        if s.w and rosters is not None:
            prev=rosters.get(season-1,{})
            for t,pl in prev.items():
                if t in s.mu:
                    for p in pl: s.player[p]=s.mu[t]
            for t in teams:
                pl=rosters.get(season,{}).get(t,[])
                if pl:
                    pm=np.mean([s.player.get(p,s.nc) for p in pl])
                    self_mu=s.mu.get(t,s.nc)
                    s.mu[t]=(1-s.w)*self_mu+s.w*pm
                    if t not in s.v: s.v[t]=s.v0
        if s.mu:
            m=np.mean([s.mu[t] for t in teams if t in s.mu]) if any(t in s.mu for t in teams) else 0
            for t in list(s.mu): s.mu[t]-=m
        for t in s.v: s.v[t]+=s.b
    def map_p(s,a,b):
        s._g(a);s._g(b); va=s.v[a]+s.v[b]
        return sig((s.mu[a]-s.mu[b])/np.sqrt(1+np.pi*va/8))
    def score(s,a,b,n): return logit(bo(s.map_p(a,b),n))
    def advance(s,date):
        if s.last is not None:
            dt=(pd.Timestamp(date)-pd.Timestamp(s.last)).days
            for t in s.v: s.v[t]=min(s.v[t]+s.q*dt,s.v0+s.b)
        s.last=date
    def update(s,day_series,day_maps):
        # moment-matched (EKF) update, sequential within day using pre-day means for prediction
        g={};h={}
        for x in day_maps:
            a,b,y=x['a'],x['b'],x['y']; s._g(a);s._g(b)
            p=sig(s.mu[a]-s.mu[b])
            for t,sgn in [(a,1),(b,-1)]:
                g[t]=g.get(t,0)+sgn*(y-p); h[t]=h.get(t,0)+p*(1-p)
        for t in g:
            prec=1/s.v[t]+h[t]; s.v[t]=1/prec; s.mu[t]+=s.v[t]*g[t]

class DecayBT:
    """Bradley-Terry refit every matchday on all past maps, weighted by exp(-age/tau), ridge lam. Blade-chest matchup terms if dim>0."""
    def __init__(s,tau=90,lam=2.0,dim=0,lam_bc=4.0):
        s.tau=tau;s.lam=lam;s.dim=dim;s.lbc=lam_bc;s.hist=[];s.theta={};s.B={};s.C={}
        s.name=f'bt_tau{tau}_lam{lam}'+(f'_bladechest{dim}_l{lam_bc}' if dim else '')
    def season_start(s,season,teams,rosters): pass
    def _fit(s,date):
        if not s.hist: return
        H=pd.DataFrame(s.hist); teams=sorted(set(H.a)|set(H.b)); ix={t:i for i,t in enumerate(teams)}; T=len(teams)
        A=H.a.map(ix).values;Bv=H.b.map(ix).values;y=H.y.values
        age=(pd.Timestamp(date)-pd.to_datetime(H.date)).dt.days.values; w=np.exp(-age/s.tau)
        D=s.dim
        def f(par):
            th=par[:T]; Bm=par[T:T+T*D].reshape(T,D) if D else None; Cm=par[T+T*D:].reshape(T,D) if D else None
            z=th[A]-th[Bv]
            if D: z=z+(Bm[A]*Cm[Bv]).sum(1)-(Bm[Bv]*Cm[A]).sum(1)
            p=sig(z); ll=-(w*(y*np.log(p+1e-12)+(1-y)*np.log(1-p+1e-12))).sum()
            r=y-p; gz=-(w*r)
            gth=np.bincount(A,gz,T)-np.bincount(Bv,gz,T)
            obj=ll+s.lam*(th**2).sum()/2; grad=[gth+s.lam*th]
            if D:
                gB=np.zeros((T,D));gC=np.zeros((T,D))
                for d in range(D):
                    gB[:,d]=np.bincount(A,gz*Cm[Bv,d],T)-np.bincount(Bv,gz*Cm[A,d],T)
                    gC[:,d]=np.bincount(Bv,gz*Bm[A,d],T)-np.bincount(A,gz*Bm[Bv,d],T)
                obj+=s.lbc*((Bm**2).sum()+(Cm**2).sum())/2
                grad+=[(gB+s.lbc*Bm).ravel(),(gC+s.lbc*Cm).ravel()]
            return obj,np.concatenate(grad)
        rng=np.random.default_rng(0)
        x0=np.concatenate([np.zeros(T),rng.normal(0,.1,2*T*D)])
        r=minimize(f,x0,jac=True,method='L-BFGS-B')
        s.theta={t:r.x[ix[t]] for t in teams}
        if D:
            Bm=r.x[T:T+T*D].reshape(T,D);Cm=r.x[T+T*D:].reshape(T,D)
            s.B={t:Bm[ix[t]] for t in teams};s.C={t:Cm[ix[t]] for t in teams}
    def map_logit(s,a,b):
        z=s.theta.get(a,0)-s.theta.get(b,0)
        if s.dim and a in s.B and b in s.B: z+=s.B[a]@s.C[b]-s.B[b]@s.C[a]
        return z
    def map_p(s,a,b): return sig(s.map_logit(a,b))
    def score(s,a,b,n): return logit(bo(s.map_p(a,b),n))
    def advance(s,date): s._fit(date)
    def update(s,day_series,day_maps):
        for x in day_maps: s.hist.append(dict(a=x['a'],b=x['b'],y=x['y'],date=x['date']))
