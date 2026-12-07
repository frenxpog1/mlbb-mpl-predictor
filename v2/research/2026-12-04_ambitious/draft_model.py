"""Post-draft (in-game-lobby) map predictor: once both teams' 5 picks are locked, who wins this map?
Separate target from pre-match. Hero/team stats use only earlier matchdays."""
import pandas as pd, numpy as np, warnings
from collections import defaultdict
from models import Kalman
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings('ignore')
maps=pd.read_csv('data/maps.csv').sort_values(['date','canonical_key','game']); ser=pd.read_csv('data/series.csv')
norm=lambda s:[h.strip().lower() for h in str(s).split('|') if h.strip()] if isinstance(s,str) else []
TAU=120
hero=defaultdict(lambda:[0.,0.,None]); pair=defaultdict(lambda:[0.,0.,None]); syn=defaultdict(lambda:[0.,0.,None])
teamhero=defaultdict(lambda:[0.,0.,None])
def dec(rec,date):
    if rec[2] is not None:
        f=np.exp(-(pd.Timestamp(date)-pd.Timestamp(rec[2])).days/TAU); rec[0]*=f; rec[1]*=f
    rec[2]=date; return rec
def rate(rec,date,prior=6): dec(rec,date); return (rec[0]+prior/2)/(rec[1]+prior)-0.5
ref=Kalman(0.001,0.15,0.3); cur=None; rows=[]
for date,day in maps.groupby('date',sort=True):
    season=int(day.season.iloc[0])
    if season!=cur:
        teams=sorted(set(ser[ser.season==season].team_a_code)|set(ser[ser.season==season].team_b_code)); ref.season_start(season,teams,None); cur=season
    ref.advance(date)
    for m in day.itertuples():
        a,b=m.blue,m.red; pa,pb=norm(m.blue_picks),norm(m.red_picks)
        if len(pa)!=5 or len(pb)!=5: continue
        z=np.log(ref.map_p(a,b)/(1-ref.map_p(a,b)))
        hs=sum(rate(hero[h],date) for h in pa)-sum(rate(hero[h],date) for h in pb)
        ctr=sum(rate(pair[(h1,h2)],date,10) for h1 in pa for h2 in pb)
        sy=lambda P: sum(rate(syn[tuple(sorted((P[i],P[j])))],date,10) for i in range(5) for j in range(i+1,5))
        com=lambda t,P: sum(rate(teamhero[(t,h)],date,4) for h in P)
        exp_=lambda t,P: sum(np.log1p(dec(teamhero[(t,h)],date)[1]) for h in P)
        rows.append(dict(key=m.canonical_key,season=season,game=m.game,y=int(m.winner==a),side_known=m.side_known,rating=z,
            hero_strength=hs,counter=ctr,synergy=sy(pa)-sy(pb),comfort=com(a,pa)-com(b,pb),experience=exp_(a,pa)-exp_(b,pb)))
    dm=[]
    for m in day.itertuples():
        a,b=m.blue,m.red; pa,pb=norm(m.blue_picks),norm(m.red_picks); y=int(m.winner==a); dm.append(dict(a=a,b=b,y=y))
        for P,t,yy in [(pa,a,y),(pb,b,1-y)]:
            for h in P:
                r=dec(hero[h],date); r[0]+=yy; r[1]+=1
                r=dec(teamhero[(t,h)],date); r[0]+=yy; r[1]+=1
            for i in range(len(P)):
                for j in range(i+1,len(P)):
                    r=dec(syn[tuple(sorted((P[i],P[j])))],date); r[0]+=yy; r[1]+=1
        for h1 in pa:
            for h2 in pb:
                r=dec(pair[(h1,h2)],date); r[0]+=y; r[1]+=1
                r=dec(pair[(h2,h1)],date); r[0]+=1-y; r[1]+=1
    ref.update([],dm)
D=pd.DataFrame(rows)
print('maps with full drafts',len(D), D.groupby('season').size().to_dict())
print('blue-side win rate (side known):',D[D.side_known==1].y.mean().round(4),'n',int((D.side_known==1).sum()))
def ll(y,p): p=np.clip(p,1e-6,1-1e-6); return -(y*np.log(p)+(1-y)*np.log(1-p))
sets={'rating_only':['rating'],'rating+side':['rating','blue'],'draft_only':['hero_strength','counter','synergy','comfort','experience'],
      'rating+draft':['rating','blue','hero_strength','counter','synergy','comfort','experience']}
D['blue']=D.side_known.astype(float)  # blue-side indicator only where side is actually known
res=[]
for name,cols in sets.items():
    out=[]
    for s in range(12,19):
        tr=D[(D.season>=8)&(D.season<s)]; te=D[D.season==s]
        sc=StandardScaler().fit(tr[cols]); m=LogisticRegression(C=0.2,max_iter=2000).fit(sc.transform(tr[cols]),tr.y)
        out.append(pd.DataFrame(dict(season=s,y=te.y,p=m.predict_proba(sc.transform(te[cols]))[:,1])))
    O=pd.concat(out)
    for w,mk in [('S12-17',O.season.between(12,17)),('S18',O.season==18)]:
        o=O[mk]; res.append(dict(model=name,window=w,maps=len(o),accuracy=((o.p>.5)==o.y).mean(),log_loss=ll(o.y,o.p).mean()))
    if name=='rating+draft': last=m; lastcols=cols
R=pd.DataFrame(res); print(R.round(4).to_string()); R.to_csv('out_draft_model.csv',index=False)
print('coefficients (trained through S17):',dict(zip(lastcols,np.round(last.coef_[0],3))))
