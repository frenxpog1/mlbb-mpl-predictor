"""Decode source-observed scoreboards and reconcile fixtures without overwriting raw CSVs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import pandas as pd
from pipeline import ROOT, write_json

DATA=ROOT/'v2/data'
EVIDENCE=DATA/'evidence'
CURATED=DATA/'curated'
TEAM_NAMES={'tlph':'Team Liquid PH','rora':'Aurora','twis':'Twisted Minds PH','onic':'ONIC PH',
            'apbr':'AP.Bren','omg':'Omega Esports','flcn':'Team Falcons PH','tnc':'TNC Pro Team'}
SCOREBOARD_CODES={'Team Liquid PH':'tlph','Aurora Gaming':'rora','Twisted Minds PH':'twis',
                  'ONIC PH':'onic','AP BREN':'apbr','Smart Omega':'omg','Team Falcons':'flcn','TNC Pro Team':'tnc'}


def fnv(text):
    h=2166136261
    for c in text:h=((h^ord(c))*16777619)&0xffffffff
    return format(h,'x')


def source_code(name,season):
    # Season-specific source labels for reconciliation only; not an assertion of franchise continuity.
    mapping={'AP.Bren':'bren' if season<12 else 'apbr',
        'Aurora':'aura' if season<14 else 'rora',
        'Team Liquid PH':'aura' if season<=7 else 'tlph',
        'Omega Esports':'omg','Blacklist Intl.':'blck','BnK Blufire':'bnk','Cignal Ultra':'cig',
        'Nexplay EVOS':'nxp' if season<8 else 'nxpe','ONIC PH':'onic','Work-Auster Force':'work',
        'PlayBook Esports':'lpe','RSG PH':'rsg','TNC Pro Team':'tnc','Minana EVOS':'mnne',
        'BSB':'bsb','Execration':'exe','Team Falcons PH':'flcn','Twisted Minds PH':'twis'}
    return mapping[name]


def canonical(date,a,b,sa,sb):
    pairs=sorted([(a,int(sa)),(b,int(sb))])
    return pd.Timestamp(date).strftime('%Y%m%d')+'|'+'|'.join(f'{t}:{score}' for t,score in pairs)


def read_schedule(season):
    rows=[]
    for i,line in enumerate((EVIDENCE/f's{season}_schedule.txt').read_text().strip().splitlines()):
        slug,time,score=line.split('|');a,b,date=slug.split('-');sa,sb=map(int,score.split(':'))
        ts=pd.to_datetime(date+' '+time,format='%Y%m%d %I:%M %p').tz_localize('Asia/Manila')
        # Source displays fixture start time, not actual first-map start or end.
        rows.append(dict(season=season,fixture_index=i,source_fixture_id=slug,
            date=str(ts.date()),scheduled_start=ts.isoformat(),time_semantics='scheduled_fixture_start',
            team_a_code=a,team_b_code=b,team_a_name=TEAM_NAMES[a],team_b_name=TEAM_NAMES[b],
            score_a=sa,score_b=sb,source_url=('https://ph-mpl.com/s17' if season==17 else 'https://ph-mpl.com')+'/data/match/'+slug,
            checked_on='2026-11-29',verification='official_schedule_observation',
            canonical_key=canonical(ts,a,b,sa,sb)))
    return pd.DataFrame(rows)


def decode_observations():
    dictionary=json.loads((EVIDENCE/'s17_scoreboards_dictionary.json').read_text())
    append=json.loads((EVIDENCE/'s18_dictionary_append.json').read_text())
    for key in ['players','heroes','rosters']:dictionary[key]+=append['append_'+key]
    observations=[];map_rows=[]
    for season,expected in [(17,'d7ec8239'),(18,'3d63b977')]:
        text=(EVIDENCE/f's{season}_scoreboards.txt').read_text().strip()
        if fnv(text)!=expected:raise ValueError('Scoreboard transfer mismatch')
        schedule=read_schedule(season).set_index('fixture_index')
        for line in text.splitlines():
            cells=line.split('|')
            if len(cells)!=7:raise ValueError('Unexpected number of map fields')
            ix,game=int(cells[0]),int(cells[1]);source=schedule.loc[ix]
            summary=cells[2].lower().split(',');seen=[];hero_missing=0
            for j in [3,5]:
                team,ids=dictionary['rosters'][int(cells[j])]
                heroes=cells[j+1]
                if len(ids)!=5 or len(set(ids))!=5 or len(heroes)!=10:raise ValueError('Invalid roster/hero encoding')
                code=SCOREBOARD_CODES[team]
                if code not in {source.team_a_code,source.team_b_code}:raise ValueError('Scoreboard team vs fixture conflict')
                seen.append(code)
                for k,pid in enumerate(ids):
                    hero=dictionary['heroes'][int(heroes[2*k:2*k+2],36)]
                    hero_missing+=not bool(hero)
                    observations.append(dict(season=season,source_fixture_id=source.source_fixture_id,
                        date=source.date,game_number=game,source_team_label=team,team_code=code,
                        player=dictionary['players'][pid],hero=hero,source_url=source.source_url,
                        observed_on='2026-11-29',available_at='post_game_only_unless_announcement_verified',
                        status='source_observed_not_independently_certified'))
            if len(set(seen))!=2 or set(summary)!=set(seen):raise ValueError(f'Inconsistent team labels: {season=} {ix=} {game=} {summary=} {seen=}')
            map_rows.append(dict(season=season,source_fixture_id=source.source_fixture_id,date=source.date,
                game_number=game,summary_left_team=summary[0],summary_right_team=summary[1],
                winner='',winner_status='not_explicit_in_retrieved_scoreboard',
                side_status='summary_order_not_asserted_as_blue_red',missing_hero_names=hero_missing,
                source_url=source.source_url))
        for ix,g in pd.DataFrame(map_rows).query('season == @season').groupby('source_fixture_id'):
            fixture=schedule[schedule.source_fixture_id==ix].iloc[0]
            if len(g)!=fixture.score_a+fixture.score_b:raise ValueError('Map count vs source series score')
            if sorted(g.game_number)!=list(range(1,len(g)+1)):raise ValueError('Noncontiguous source map numbers')
    return pd.DataFrame(observations),pd.DataFrame(map_rows)


def main():
    CURATED.mkdir(exist_ok=True)
    refs=pd.read_csv(EVIDENCE/'official_fixture_fingerprints.csv',dtype={'completed_fnv':str})
    raw=pd.read_csv(ROOT/'csv_data/matches.csv')
    comparisons=[];verified=[]
    for row in refs.itertuples():
        season=row.season
        if season>=17:
            x=read_schedule(season)
            keys=sorted(x.canonical_key)
            verified.extend(x.to_dict('records'))
        else:
            x=raw[(raw.season==season)&(raw.series_score_a!=raw.series_score_b)].copy()
            keys=[canonical(r.match_timestamp,source_code(r.team_a_name,season),source_code(r.team_b_name,season),
                            r.series_score_a,r.series_score_b) for r in x.itertuples()]
        actual=fnv('\n'.join(sorted(keys)))
        passed=actual==row.completed_fnv and len(keys)==row.completed_rows
        comparisons.append(dict(season=season,source_completed=row.completed_rows,local_completed=len(keys),
            source_fingerprint=row.completed_fnv,local_fingerprint=actual,match=passed,source_url=row.source_url))
        if passed and season<17:
            for r in x.itertuples():
                verified.append(dict(season=season,date=str(pd.Timestamp(r.match_timestamp).date()),
                    team_a_code=source_code(r.team_a_name,season),team_b_code=source_code(r.team_b_name,season),
                    team_a_name=r.team_a_name,team_b_name=r.team_b_name,score_a=r.series_score_a,score_b=r.series_score_b,
                    source_fixture_id=r.match_id,source_url=row.source_url,checked_on='2026-11-29',
                    verification='normalized_completed_fixture_set_matches_official_observation',
                    canonical_key=canonical(r.match_timestamp,source_code(r.team_a_name,season),source_code(r.team_b_name,season),r.series_score_a,r.series_score_b)))
    pd.DataFrame(comparisons).to_csv(CURATED/'fixture_reconciliation.csv',index=False)
    fixtures=pd.DataFrame(verified).sort_values(['date','canonical_key'])
    fixtures.to_csv(CURATED/'verified_series.csv',index=False)
    observations,maps=decode_observations()
    observations.to_csv(CURATED/'player_hero_observations.csv',index=False)
    maps.to_csv(CURATED/'map_observations.csv',index=False)
    # Compare source hero sets with existing map drafts, without overwriting either observation.
    draft_checks=[]
    old=pd.read_csv(ROOT/'csv_data/games.csv').query('season==17').copy()
    old['date']=pd.to_datetime(old.match_timestamp).dt.strftime('%Y-%m-%d')
    for (slug,game,team),group in observations.query('season==17').groupby(['source_fixture_id','game_number','team_code']):
        a,b,date=slug.split('-');date=str(pd.to_datetime(date).date())
        candidates=old[(old.date==date)&(old.game_number==game)]
        candidates=candidates[candidates.apply(lambda r:{source_code(r.blue_side_team,17),source_code(r.red_side_team,17)}=={a,b},axis=1)]
        if candidates.empty:continue
        r=candidates.iloc[0];side='blue' if source_code(r.blue_side_team,17)==team else 'red'
        legacy=json.loads(r.picks).get(side,[]);observed=group.hero.tolist()
        norm=lambda names:sorted(str(n).strip().casefold() for n in names)
        alias=lambda names:sorted(str(n).strip().casefold().replace('wu/zetian','zetian') for n in names)
        issue=('exact_match' if norm(observed)==norm(legacy) else 'missing_source_hero' if '' in observed
               else 'name_alias_candidate' if alias(observed)==alias(legacy) else 'substantive_source_conflict')
        draft_checks.append(dict(source_fixture_id=slug,game_number=game,team_code=team,
            source_heroes=json.dumps(observed),legacy_heroes=json.dumps(legacy),
            match=norm(observed)==norm(legacy),issue=issue,source_url=group.source_url.iloc[0]))
    pd.DataFrame(draft_checks).to_csv(CURATED/'draft_reconciliation.csv',index=False)
    summary=dict(scope='official_observation_layer_before_secondary_supplementation',
        supplemental_results='map_results.csv',extended_series='verified_series_extended.csv',
        verified_series=len(fixtures),verified_seasons=sorted(map(int,fixtures.season.unique())),
        source_observed_maps=len(maps),source_observed_player_slots=len(observations),
        source_observed_unique_players=int(observations.player.nunique()),
        source_observed_map_counts={str(k):int(v) for k,v in maps.groupby('season').size().items()},
        missing_hero_slots=int(observations.hero.eq('').sum()),map_winners_not_recovered=int(maps.winner.eq('').sum()),
        source_fixture_cutoff=fixtures.date.max(),draft_comparisons=len(draft_checks),
        exact_hero_set_matches=sum(r['match'] for r in draft_checks),
        draft_issue_counts=dict(Counter(r['issue'] for r in draft_checks)),
        excluded_season_6='Reference does not reconcile; no automatic score overwrite',
        early_seasons='Seasons 1–5 not certified by this pass; Season 5 official schedule rendered empty; independent archive blocked by human verification',
        limits='FNV is a transfer/reconciliation checksum, not cryptographic proof of truth; source-observed scoreboards are not independent certification. No map winner inferred from kills, gold, towers or final series score.')
    summary['evidence_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in EVIDENCE.glob('*')}
    write_json(CURATED/'coverage.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='evidence_sha256'},indent=2))


if __name__=='__main__':main()
