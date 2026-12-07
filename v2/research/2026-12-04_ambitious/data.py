"""Build series + map tables for the 2026-12-04 ambitious experiments. Read-only on v2 data."""
import sys, json, re
from pathlib import Path
import pandas as pd, numpy as np
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[3]
V=ROOT/'v2'; sys.path.insert(0,str(V))
from outcome_semantics import competitive_fixtures
OUT=Path(__file__).resolve().parent/'data'; OUT.mkdir(exist_ok=True,parents=True)

ser=competitive_fixtures(pd.read_csv(V/'data/curated/verified_series.csv'),'played_only')
ser=ser[['season','date','team_a_code','team_b_code','score_a','score_b','canonical_key','source_fixture_id']].copy()
assert len(ser)==778, len(ser)
ser['best_of']=2*ser[['score_a','score_b']].max(axis=1)-1
keys=set(ser.canonical_key)

# --- maps S7-S17 from legacy games, linked to verified series by date(+-1)/team names with exact score agreement
v=pd.read_csv(V/'data/curated/verified_series.csv')
g=pd.read_csv(ROOT/'csv_data/games.csv')
norm=lambda s:re.sub(r'[^a-z0-9]','',str(s).lower())
names={}
for r in v.itertuples():
    names.setdefault(norm(r.team_a_name),set()).add(r.team_a_code); names.setdefault(norm(r.team_b_name),set()).add(r.team_b_code)
g['date']=g.match_timestamp.str[:10]
bydate={}
for r in ser.itertuples(): bydate.setdefault(r.date,[]).append(r)
leg_dur={};maps=[];link=dict(ok=0,miss=0,ambiguous=0,score_mismatch=0)
for mid,gg in g[g.season>=7].groupby('match_id'):
    r0=gg.iloc[0]; B=names.get(norm(r0.blue_side_team),set()); Rr=names.get(norm(r0.red_side_team),set())
    cands=[]
    for d in [0,-1,1]:
        dd=(pd.Timestamp(r0.date)+pd.Timedelta(days=d)).strftime('%Y-%m-%d')
        cands=[r for r in bydate.get(dd,[]) if (B&{r.team_a_code,r.team_b_code}) and (Rr&{r.team_a_code,r.team_b_code})]
        if cands:break
    if len(cands)!=1: link['miss' if not cands else 'ambiguous']+=1; continue
    r=cands[0]; tm={}
    for nm in set(gg.blue_side_team)|set(gg.red_side_team):
        c=names.get(norm(nm),set())&{r.team_a_code,r.team_b_code}; tm[nm]=next(iter(c)) if len(c)==1 else None
    if None in tm.values(): link['ambiguous']+=1; continue
    wa=sum(tm[w]==r.team_a_code for w in gg.map_winner); wb=sum(tm[w]==r.team_b_code for w in gg.map_winner)
    if (wa,wb)!=(r.score_a,r.score_b): link['score_mismatch']+=1; continue
    if r.season>=17:
        for x in gg.itertuples(): leg_dur[(r.canonical_key,x.game_number,tm[x.map_winner])]=x.game_duration_seconds
        continue  # S17-18 come from curated map_results
    link['ok']+=1
    for x in gg.sort_values('game_number').itertuples():
        p=json.loads(x.picks); b=json.loads(x.bans)
        maps.append(dict(canonical_key=r.canonical_key,season=r.season,date=r.date,game=x.game_number,blue=tm[x.blue_side_team],red=tm[x.red_side_team],winner=tm[x.map_winner],
            blue_picks='|'.join(p.get('blue',[])),red_picks='|'.join(p.get('red',[])),blue_bans='|'.join(b.get('blue',[])),red_bans='|'.join(b.get('red',[])),source='legacy_games_csv_linked',dur=x.game_duration_seconds))
# --- S17-S18 curated map winners + picks (player_hero_observations) + S18 bans/sides (crosscheck)
mr=pd.read_csv(V/'data/curated/map_results.csv'); ph=pd.read_csv(V/'data/curated/player_hero_observations.csv')
xc=pd.read_csv(V/'data/curated/s18_draft_crosscheck.csv')
fid2key={(r.season,r.source_fixture_id):r.canonical_key for r in ser.itertuples()}
legacy17={}
for x in g[g.season==17].itertuples(): pass
for r in mr.itertuples():
    k=fid2key.get((r.season,r.source_fixture_id))
    if k is None: continue
    teams=[r.summary_left_team,r.summary_right_team]
    pk={t:'|'.join(ph[(ph.source_fixture_id==r.source_fixture_id)&(ph.game_number==r.game_number)&(ph.team_code==t)].hero.fillna('').tolist()) for t in teams}
    bl,rd,bb,rb=teams[0],teams[1],'',''
    side='unknown'; dur=leg_dur.get((k,r.game_number,r.winner))
    if r.season==18:
        xx=xc[(xc.source_fixture_id==r.source_fixture_id)&(xc.game_number==r.game_number)]
        if len(xx)==2 and set(xx.side)=={'blue','red'}:
            bl=xx[xx.side=='blue'].team_code.iloc[0]; rd=xx[xx.side=='red'].team_code.iloc[0]; side='known'
            dd=str(xx.duration.iloc[0]); dur=int(dd.split(':')[0])*60+int(dd.split(':')[1]) if ':' in dd else None
            bb='|'.join(json.loads(xx[xx.side=='blue'].bans.iloc[0])); rb='|'.join(json.loads(xx[xx.side=='red'].bans.iloc[0]))
    maps.append(dict(canonical_key=k,season=r.season,date=r.date,game=r.game_number,blue=bl,red=rd,winner=r.winner,blue_picks=pk[bl],red_picks=pk[rd],blue_bans=bb,red_bans=rb,source='curated_map_results'+('' if side=='known' else '_side_unknown'),dur=dur))
maps=pd.DataFrame(maps); maps=maps[maps.canonical_key.isin(keys)]
# side info for S17 from legacy if linked? keep simple: S17 sides unknown
maps.loc[maps.source.str.contains('side_unknown'),'side_known']=0; maps['side_known']=maps.side_known.fillna(1).astype(int)
# consistency check: map wins == series score
chk=maps.groupby('canonical_key').apply(lambda d: d.winner.value_counts().to_dict(),include_groups=False)
bad=0
for r in ser.itertuples():
    if r.canonical_key in chk.index:
        c=chk[r.canonical_key]
        if (c.get(r.team_a_code,0),c.get(r.team_b_code,0))!=(r.score_a,r.score_b): bad+=1
print('link',link,'maps',len(maps),'series with maps',maps.canonical_key.nunique(),'score mismatches',bad)
ser['has_maps']=ser.canonical_key.isin(set(maps.canonical_key)).astype(int)
print(ser.groupby('season').has_maps.agg(['size','sum']).T)
ser.to_csv(OUT/'series.csv',index=False); maps.to_csv(OUT/'maps.csv',index=False)
# rosters (legacy registered rosters S1-S17 + curated S18), exploratory
sr=pd.read_csv(ROOT/'csv_data/season_rosters.csv'); rows=[]
for r in sr.itertuples():
    for p in json.loads(r.players): rows.append(dict(season=r.season,team_name=r.team_name,player=norm(p['ign']),role=p.get('role','')))
    for p in (json.loads(r.staff) if isinstance(r.staff,str) else []): rows.append(dict(season=r.season,team_name=r.team_name,player=norm(p.get('ign',p.get('name',''))),role='staff:'+str(p.get('role',''))))
s18=pd.read_csv(V/'data/curated/s18_registered_roster.csv')
for r in s18.itertuples(): rows.append(dict(season=18,team_name=r.team,player=norm(r.player),role=r.role))
ro=pd.DataFrame(rows)
ALIAS={'aurorgamingph':'rora','aurogamingph':'rora','auroragamingph':'rora','blacklistinternational':'blck','fnaticonicph':'onic','onicphilippines':'onic','falconsapbren':'apbr','liquidecho':'tlph','rsgphilippines':'rsg'}
for k,c in ALIAS.items(): names.setdefault(k,set()).add(c)
ro['team_code']=[(lambda c: next(iter(c)) if len(c)==1 else None)(names.get(norm(n),set())) for n in ro.team_name]
# resolve ambiguous names using codes that actually play in that season
inseason={s:set(ser[ser.season==s].team_a_code)|set(ser[ser.season==s].team_b_code) for s in ser.season.unique()}
for i,r in ro[ro.team_code.isna()].iterrows():
    c=names.get(norm(r.team_name),set())&inseason.get(r.season,set())
    if len(c)==1: ro.loc[i,'team_code']=next(iter(c))
cov=ro[ro.season>=7].groupby('season').apply(lambda d: f"{d.dropna(subset=['team_code']).team_code.nunique()}/{len(inseason.get(d.name,[]))}",include_groups=False)
print('roster team coverage',cov.to_dict()); print('unmapped',sorted(set(ro[(ro.season>=7)&ro.team_code.isna()].team_name)))
ro.to_csv(OUT/'rosters.csv',index=False)
