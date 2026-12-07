"""Frenx's duration ideas, tested directly: average win time, average loss time, fast-win share, late-game win rate,
and early-team x late-team interaction. Built only from maps on earlier days; added on top of the tuned Kalman model."""
import pandas as pd, numpy as np, json, warnings
from collections import defaultdict
warnings.filterwarnings('ignore')
from evaluate_lib import fit_predict, ll, boot, S, chosen_kalman
maps=pd.read_csv('data/maps.csv'); maps=maps[maps.dur.notna()].copy()
med=maps.groupby('season').dur.median().to_dict()
maps['rel']=maps.dur/maps.season.map(med)   # duration relative to that season's median (meta changes game length)
hist=defaultdict(list)  # team -> (date, won, rel)
feat={}
TAU=240
for date,day in S.groupby('date',sort=True):
    for x in day.itertuples():
        f={}
        for side,t in [('a',x.a),('b',x.b)]:
            H=[(w,r,np.exp(-(pd.Timestamp(date)-pd.Timestamp(d)).days/TAU)) for d,w,r in hist[t]]
            def wm(vals,prior,k):  # shrunk weighted mean
                num=sum(v*w for v,w in vals);den=sum(w for _,w in vals); return (num+prior*k)/(den+k)
            f[side]=dict(win_time=wm([(r,w) for won,r,w in H if won],1.0,3),
                         loss_time=wm([(r,w) for won,r,w in H if not won],1.0,3),
                         fast_win_share=wm([(1.0 if (won and r<0.85) else 0.0,w) for won,r,w in H],0.2,5),
                         late_winrate=wm([(float(won),w) for won,r,w in H if r>1.15],0.5,4),
                         early_winrate=wm([(float(won),w) for won,r,w in H if r<0.85],0.5,4))
        A,B=f['a'],f['b']
        feat[x.key]={'win_time_diff':A['win_time']-B['win_time'],'loss_time_diff':A['loss_time']-B['loss_time'],
            'fast_win_share_diff':A['fast_win_share']-B['fast_win_share'],'late_winrate_diff':A['late_winrate']-B['late_winrate'],
            # early-vs-late interaction: a's late-game edge matters more when b is an early-game (fast-win) team, and vice versa
            'early_vs_late':(A['late_winrate']-A['early_winrate'])*B['fast_win_share']-(B['late_winrate']-B['early_winrate'])*A['fast_win_share']}
    for m in maps[maps.date==date].itertuples():
        hist[m.blue].append((date,m.winner==m.blue,m.rel)); hist[m.red].append((date,m.winner==m.red,m.rel))
F=pd.DataFrame.from_dict(feat,orient='index'); D=S.join(F,on='key')
base=pd.Series(np.nan,index=D.index)
tests={'win_time':['win_time_diff'],'loss_time':['loss_time_diff'],'fast_win_share':['fast_win_share_diff'],
       'late_winrate':['late_winrate_diff'],'early_vs_late':['early_vs_late'],'all_duration':list(F.columns)}
def run(cols):
    p=pd.Series(np.nan,index=D.index)
    for s in range(12,19):
        c=chosen_kalman[s]; tr=D[(D.season>=9)&(D.season<s)]; te=D[D.season==s]
        p[te.index]=fit_predict(tr,te,[c]+cols)
    return p
pb=run([]); rows=[]
for name,cols in [('kalman_only',[])]+list(tests.items()):
    p=run(cols)
    for w,mk in [('S12-17',D.season.between(12,17)),('S18',D.season==18)]:
        y=D.y[mk].values; d=ll(y,p[mk].values)-ll(y,pb[mk].values); iid,blk=boot(d,D.season[mk].values,4000)
        rows.append(dict(window=w,added=name,accuracy=round(((p[mk]>.5)==D.y[mk]).mean(),4),log_loss=round(ll(y,p[mk].values).mean(),4),
            d_vs_kalman=round(d.mean(),4),ci95=[round(v,4) for v in np.quantile(iid,[.025,.975])],p_one_sided=round(float((iid>=0).mean()),3)))
R=pd.DataFrame(rows); print(R.to_string()); R.to_csv('out_duration_test.csv',index=False)
# descriptive: does duration style persist season to season? (team late_winrate-early_winrate per season)
T=[]
for t in set(maps.blue)|set(maps.red):
    m=maps[(maps.blue==t)|(maps.red==t)].assign(won=lambda d:(d.winner==t))
    for s,d in m.groupby('season'):
        if len(d)>=15: T.append(dict(team=t,season=s,fast_win=((d.rel<0.85)&d.won).mean(),avg_win_time=d[d.won].rel.mean(),avg_loss_time=d[~d.won].rel.mean()))
T=pd.DataFrame(T); out={}
for c in ['fast_win','avg_win_time','avg_loss_time']:
    x=[];y=[]
    for r in T.itertuples():
        n=T[(T.team==r.team)&(T.season==r.season+1)]
        if len(n): x.append(getattr(r,c)); y.append(n[c].iloc[0])
    out[c]=dict(n=len(x),next_season_corr=round(float(np.corrcoef(x,y)[0,1]),3))
# do dominant (fast-winning) teams win more? correlation of fast_win share with overall map win rate within season
T2=[]
for t in set(maps.blue)|set(maps.red):
    m=maps[(maps.blue==t)|(maps.red==t)].assign(won=lambda d:(d.winner==t))
    for s,d in m.groupby('season'):
        if len(d)>=15: T2.append(dict(winrate=d.won.mean(),avg_win_time=d[d.won].rel.mean()))
T2=pd.DataFrame(T2); out['avg_win_time_vs_winrate_corr']=round(float(T2.corr().iloc[0,1]),3)
print(json.dumps(out,indent=1)); json.dump(out,open('out_duration_persistence.json','w'),indent=1)
