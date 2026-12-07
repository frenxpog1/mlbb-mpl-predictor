"""Do 'patterns' persist? (1) Pair-specific matchup residuals season to season. (2) Momentum inside a series. (3) Team late-game identity season to season."""
import pandas as pd, numpy as np, json
M=pd.read_csv('data/map_scores.csv'); maps=pd.read_csv('data/maps.csv')
col='P:kalman_q0.001_b0.15_v0.3'
M['resid']=M.y-M[col]
out={}
# (1) pair residual persistence: mean residual (a vs b, beyond ratings) in season s vs s+1
pr=M.groupby(['season','a','b']).agg(r=('resid','mean'),n=('resid','size')).reset_index()
xs=[];ys=[];ws=[]
for r in pr.itertuples():
    nx=pr[(pr.season==r.season+1)&(pr.a==r.a)&(pr.b==r.b)]
    if len(nx): xs.append(r.r); ys.append(nx.r.iloc[0]); ws.append(min(r.n,nx.n.iloc[0]))
xs,ys=np.array(xs),np.array(ys)
# permutation p-value
rng=np.random.default_rng(0); c=np.corrcoef(xs,ys)[0,1]; perm=[np.corrcoef(xs,rng.permutation(ys))[0,1] for _ in range(5000)]
out['pair_residual_next_season_corr']=dict(pairs=len(xs),corr=round(c,3),p_two_sided=float(np.mean(np.abs(perm)>=abs(c))))
# same within season: first half vs second half of the season
M2=M.merge(maps[['canonical_key','game','date','dur']].rename(columns={'canonical_key':'key'}),on=['key','game'])
M2['date']=pd.to_datetime(M2.date); M2['half']=M2.groupby('season').date.transform(lambda d: (d>d.quantile(.5)).astype(int))
h=M2.groupby(['season','a','b','half']).resid.mean().unstack('half').dropna()
c2=np.corrcoef(h[0],h[1])[0,1]; perm=[np.corrcoef(h[0],rng.permutation(h[1].values))[0,1] for _ in range(5000)]
out['pair_residual_within_season_halves_corr']=dict(pairs=len(h),corr=round(c2,3),p_two_sided=float(np.mean(np.abs(perm)>=abs(c2))))
# (2) momentum: residual on map k given result of map k-1 in the same series (team a perspective)
M2=M2.sort_values(['key','game']); M2['prev']=M2.groupby('key').y.shift(1)
mo=M2.dropna(subset=['prev']).groupby('prev').agg(maps=('y','size'),actual_win=('y','mean'),expected_win=(col,'mean'))
mo['gap']=mo.actual_win-mo.expected_win; out['momentum']=mo.round(4).reset_index().to_dict('records')
# decider games (game 3 of Bo3) after splitting
# (3) late-game identity persistence: team residual in long minus short games, season s vs s+1
season_med=maps.groupby('season').dur.median()
M2['long']=M2.apply(lambda r: np.nan if r.dur!=r.dur else int(r.dur>season_med[r.season]),axis=1)
tl=[]
for t in set(M2.a)|set(M2.b):
    A=M2[M2.a==t].assign(r=lambda d:d.resid); B=M2[M2.b==t].assign(r=lambda d:-d.resid); T=pd.concat([A,B])
    for s,d in T.groupby('season'):
        L=d[d.long==1].r.mean(); S_=d[d.long==0].r.mean()
        if d.long.notna().sum()>=8: tl.append(dict(team=t,season=s,late=L-S_))
tl=pd.DataFrame(tl); x=[];y=[]
for r in tl.itertuples():
    n=tl[(tl.team==r.team)&(tl.season==r.season+1)]
    if len(n): x.append(r.late); y.append(n.late.iloc[0])
c3=np.corrcoef(x,y)[0,1]; perm=[np.corrcoef(x,rng.permutation(y))[0,1] for _ in range(5000)]
out['late_game_identity_next_season_corr']=dict(team_seasons=len(x),corr=round(c3,3),p_two_sided=float(np.mean(np.abs(np.array(perm))>=abs(c3))))
print(json.dumps(out,indent=1,default=float)); json.dump(out,open('out_patterns.json','w'),indent=1,default=float)
