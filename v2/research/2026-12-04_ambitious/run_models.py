"""Single pass over S7-S18 matchdays. For every series, record each model's pre-match score and
pre-match style/meta/roster features computed only from earlier matchdays. Writes data/scores.parquet-like CSVs."""
import pandas as pd, numpy as np, itertools, json, sys, time
from collections import defaultdict
from models import *
ser=pd.read_csv('data/series.csv').sort_values(['date','canonical_key']); maps=pd.read_csv('data/maps.csv')
ro=pd.read_csv('data/rosters.csv'); ro=ro[~ro.role.astype(str).str.startswith('staff')].dropna(subset=['team_code'])
rosters={s:{t:sorted(set(g.player.dropna().astype(str))) for t,g in d.groupby('team_code')} for s,d in ro.groupby('season')}
season_med=maps.groupby('season').dur.median().to_dict()
maps['stomp']=[(1 if (d==d and d<0.8*season_med[s]) else 0) for d,s in zip(maps.dur,maps.season)]
maps['long']=[(np.nan if d!=d else int(d>season_med[s])) for d,s in zip(maps.dur,maps.season)]
maps['durz']=[(np.nan if d!=d else (d-season_med[s])/season_med[s]) for d,s in zip(maps.dur,maps.season)]

which=sys.argv[1] if len(sys.argv)>1 else 'all'
models=[SeriesElo()]
for K,r,m in itertools.product([16,24,32,48],[0,0.3,0.6],[0,0.5]): models.append(MapElo(K,r,m))
for q,b,v0 in itertools.product([0.0,0.001,0.003],[0.0,0.15,0.4],[0.3,0.8]): models.append(Kalman(q,b,v0))
for w,nc in itertools.product([0.5,1.0],[-0.3,0.0]): 
    for q,b in [(0.001,0.15),(0.001,0.4),(0.003,0.15)]: models.append(Kalman(q,b,0.3,w,nc)); models[-1].name+=f'_nc{nc}'
for tau,lam in itertools.product([45,90,180,365],[1.0,3.0]): models.append(DecayBT(tau,lam))
for tau,dim,lb in itertools.product([90,180],[1,2],[2.0,6.0]): models.append(DecayBT(tau,2.0,dim,lb))
print(len(models),'model configs')

# ---------- feature state (one fixed reference Kalman for residuals) ----------
ref=Kalman(0.001,0.15,0.3)
TAU_STYLE=120.
team_hero=defaultdict(lambda: defaultdict(float))   # decayed pick counts
last_decay={}
hero_vs=defaultdict(lambda:[0.,0.])   # (h1,h2)->[weighted wins of h1, weight]
hero_wr=defaultdict(lambda:[0.,0.])
league_pb=[]  # (date, heroes picked/banned)
team_maps=defaultdict(list)  # team -> list of dicts (date,y,resid,long,durz,game,opp_style)
team_series=defaultdict(list)  # team -> (date, lost_g1, won_series)
def decay_w(date,d0,tau): return np.exp(-(pd.Timestamp(date)-pd.Timestamp(d0)).days/tau)
def style_vec(t,date):
    v=team_hero[t]; 
    if not v: return {}
    tot=sum(v.values()); return {h:c/tot for h,c in v.items()}
def decay_all(date):
    for t in list(team_hero):
        d0=last_decay.get(t,date); f=decay_w(date,d0,TAU_STYLE)
        for h in team_hero[t]: team_hero[t][h]*=f
        last_decay[t]=date
def cos(u,v):
    if not u or not v: return 0.
    num=sum(u[h]*v.get(h,0) for h in u); return num/np.sqrt(sum(x*x for x in u.values())*sum(x*x for x in v.values()))
def features(a,b,date,season,week_in_season):
    sa,sb=style_vec(a,date),style_vec(b,date)
    f={}
    # 1. hero-vs-hero style matchup (league-wide), shrunk to 0.5
    num=0.;den=0.
    for h1,p1 in sa.items():
        for h2,p2 in sb.items():
            w_,n_=hero_vs[(h1,h2)]; num+=p1*p2*(w_+2)/(n_+4); den+=p1*p2
    f['hero_matchup']=(num/den-0.5) if den else 0.
    # 2. similar-opponent residual: how a did (vs rating) against opponents styled like b, minus same for b
    def sim_resid(t,opp_style):
        num=den=0.
        for x in team_maps[t]:
            w=decay_w(date,x['date'],365)*max(cos(x['opp_style'],opp_style),0)**2
            num+=w*x['resid'];den+=w
        return num/(den+3.)
    f['style_resid']=sim_resid(a,sb)-sim_resid(b,sa)
    # 2b same, but only from this season vs only previous seasons (pattern persistence check)
    # 3. how they win: late-game vs early-game strength (residual in long vs short games), tempo
    def late(t):
        L=[(x['resid'],decay_w(date,x['date'],240)) for x in team_maps[t] if x['long']==1]
        S=[(x['resid'],decay_w(date,x['date'],240)) for x in team_maps[t] if x['long']==0]
        m=lambda Z: sum(r*w for r,w in Z)/(sum(w for _,w in Z)+3)
        return m(L)-m(S)
    def tempo(t):
        Z=[(x['durz'],decay_w(date,x['date'],120)) for x in team_maps[t] if x['durz']==x['durz']]
        return sum(r*w for r,w in Z)/(sum(w for _,w in Z)+1)
    la,lb=late(a),late(b); ta,tb=tempo(a),tempo(b)
    f['late_diff']=la-lb; f['tempo_diff']=ta-tb; f['late_x_tempo']=(la-lb)*(ta+tb)
    # 4. resilience: series won after losing game 1 (vs expectation ~ shrink) and first-map residual
    def resil(t):
        Z=[(x[2],decay_w(date,x[0],365)) for x in team_series[t] if x[1]==1]
        return (sum(y*w for y,w in Z)+1)/(sum(w for _,w in Z)+3)
    def g1(t):
        Z=[(x['resid'],decay_w(date,x['date'],240)) for x in team_maps[t] if x['game']==1]
        return sum(r*w for r,w in Z)/(sum(w for _,w in Z)+3)
    f['resilience_diff']=resil(a)-resil(b); f['game1_diff']=g1(a)-g1(b)
    # 5. meta alignment: team picks vs league pick/ban priority over last 45 days, and vs hero win rates
    pri=defaultdict(float);tot=0
    for d0,hs in league_pb:
        if (pd.Timestamp(date)-pd.Timestamp(d0)).days<=45:
            for h in hs: pri[h]+=1; tot+=1
    if tot:
        for h in pri: pri[h]/=tot
    f['meta_align_diff']=sum(p*pri.get(h,0) for h,p in sa.items())-sum(p*pri.get(h,0) for h,p in sb.items())
    hs=lambda h: (hero_wr[h][0]+5)/(hero_wr[h][1]+10)-0.5
    f['hero_strength_diff']=sum(p*hs(h) for h,p in sa.items())-sum(p*hs(h) for h,p in sb.items())
    f['pool_depth_diff']=(np.exp(-sum(p*np.log(p) for p in sa.values())) if sa else 0)-(np.exp(-sum(p*np.log(p) for p in sb.values())) if sb else 0)
    # 6. roster continuity (registered rosters, announced pre-season) -- early-season weighted
    def cont(t):
        r1=set(rosters.get(season,{}).get(t,[])); r0=set(rosters.get(season-1,{}).get(t,[]))
        return len(r1&r0)/len(r1|r0) if (r1 and r0) else 0.
    early=np.exp(-week_in_season/3)
    f['roster_cont_diff']=cont(a)-cont(b); f['roster_cont_early']=(cont(a)-cont(b))*early
    f['week']=week_in_season
    return f

rows=[];maprows=[];cur_season=None;season_start_date=None
t0=time.time()
for date,day in ser.groupby('date',sort=True):
    season=int(day.season.iloc[0])
    teams=sorted(set(day.team_a_code)|set(day.team_b_code)|set(ser[ser.season==season].team_a_code)|set(ser[ser.season==season].team_b_code))
    if season!=cur_season:
        for m in models+[ref]: m.season_start(season,teams,rosters)
        cur_season=season;season_start_date=date
    for m in models+[ref]:
        if hasattr(m,'advance'): m.advance(date)
    decay_all(date)
    week=(pd.Timestamp(date)-pd.Timestamp(season_start_date)).days/7
    dm=maps[maps.canonical_key.isin(day.canonical_key)].sort_values(['canonical_key','game'])
    for x in day.itertuples():
        a,b=sorted([x.team_a_code,x.team_b_code]); y=int((x.score_a>x.score_b) if a==x.team_a_code else (x.score_b>x.score_a))
        r=dict(key=x.canonical_key,date=date,season=season,a=a,b=b,y=y,best_of=x.best_of)
        for m in models: r['S:'+m.name]=m.score(a,b,x.best_of)
        r.update({'F:'+k:v for k,v in features(a,b,date,season,week).items()})
        rows.append(r)
        for mm in dm[dm.canonical_key==x.canonical_key].itertuples():
            ya=int(mm.winner==a); mr=dict(key=x.canonical_key,season=season,game=mm.game,a=a,b=b,y=ya)
            for m in models: mr['P:'+m.name]=m.map_p(a,b)
            maprows.append(mr)
    # ---- update feature state with today's maps (after all predictions for the day)
    day_maps=[]
    for mm in dm.itertuples():
        a,b=mm.blue,mm.red; y=int(mm.winner==a)
        day_maps.append(dict(a=a,b=b,y=y,date=date,stomp=mm.stomp))
        pa=ref.map_p(a,b)
        bp=str(mm.blue_picks).split('|') if isinstance(mm.blue_picks,str) else []; rp=str(mm.red_picks).split('|') if isinstance(mm.red_picks,str) else []
        bb=str(mm.blue_bans).split('|') if isinstance(mm.blue_bans,str) else []; rb=str(mm.red_bans).split('|') if isinstance(mm.red_bans,str) else []
        norm=lambda L:[h.strip().lower() for h in L if h.strip()]
        bp,rp,bb,rb=norm(bp),norm(rp),norm(bb),norm(rb)
        sa,sb=style_vec(a,date),style_vec(b,date)
        team_maps[a].append(dict(date=date,y=y,resid=y-pa,long=mm.long,durz=mm.durz,game=mm.game,opp_style=sb))
        team_maps[b].append(dict(date=date,y=1-y,resid=(1-y)-(1-pa),long=mm.long,durz=mm.durz,game=mm.game,opp_style=sa))
        for h1 in bp:
            hero_wr[h1][0]+=y;hero_wr[h1][1]+=1
            for h2 in rp: hero_vs[(h1,h2)][0]+=y;hero_vs[(h1,h2)][1]+=1;hero_vs[(h2,h1)][0]+=1-y;hero_vs[(h2,h1)][1]+=1
        for h2 in rp: hero_wr[h2][0]+=1-y;hero_wr[h2][1]+=1
        league_pb.append((date,bp+rp+bb+rb))
    for mm in dm.itertuples():
        for t,P in [(mm.blue,mm.blue_picks),(mm.red,mm.red_picks)]:
            if isinstance(P,str):
                for h in P.split('|'):
                    if h.strip(): team_hero[t][h.strip().lower()]+=1
    for k,g in dm.groupby('canonical_key'):
        s_=day[day.canonical_key==k].iloc[0]; win=s_.team_a_code if s_.score_a>s_.score_b else s_.team_b_code
        g1=g[g.game==1]
        for t in [s_.team_a_code,s_.team_b_code]:
            lost1=int(len(g1)>0 and g1.winner.iloc[0]!=t); team_series[t].append((date,lost1,int(win==t)))
    day_series=[]
    for x in day.itertuples():
        a,b=x.team_a_code,x.team_b_code; day_series.append(dict(a=a,b=b,y=int(x.score_a>x.score_b)))
    for m in models+[ref]: m.update(day_series,day_maps)
print('done',time.time()-t0)
pd.DataFrame(rows).to_csv('data/series_scores.csv',index=False); pd.DataFrame(maprows).to_csv('data/map_scores.csv',index=False)
