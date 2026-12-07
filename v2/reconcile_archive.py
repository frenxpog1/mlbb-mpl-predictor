"""Supplement official observations with attributed archive evidence, without rewriting it."""
from pathlib import Path
import collections,hashlib,html,json,re
import pandas as pd
from pipeline import ROOT,write_json
from recover_data import canonical,fnv,source_code

V=ROOT/'v2';EXT=V/'data/external/dex';CUR=V/'data/curated'
ADVISOR='https://www.mlbbadvisor.com/tournaments/mpl-ph-s17'
NEWS='https://astra.juanclick.org/article/onic-falls-short-against-flcn-in-mpl-s17'
RESULTS='https://esportsresults.com/match/mlbb/1383236/onic-ph-vs-team-falcons-ph'
CODES={'aurora ph':'rora','aurora gaming ph':'rora','onic philippines':'onic','team liquid ph':'tlph',
       'team falcons ph':'flcn','ap.bren':'apbr','twisted minds ph':'twis','omega esports':'omg','tnc pro team':'tnc'}
CODES['onic ph']='onic'
BLOBS={'esports.json':'bc98645029d2c838f7c1bbafa083b59888032e32','esports-cache.json':'ccbd7a323df85263ee615000e49d7f5e0e727c6b',
       'patches.json':'7e186d6aef0f50cc9df6272352a6ba7a607403c8','LICENSE':'a33d24f9d85dec9523466124605c2cd78408d712'}


def verify_blobs():
    for name,expected in BLOBS.items():
        b=(EXT/name).read_bytes()
        if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=expected:
            raise ValueError(f'Archive transfer hash mismatch: {name}')


def hero_key(name):
    # Formatting only; semantic aliases remain visible candidates rather than silent replacements.
    return re.sub('[^a-z0-9]','',name.casefold())


ALIAS_CANDIDATES={'lapu':'lapulapu','wuzetian':'zetian','esme':'esmeralda','gatot':'gatotkaca',
    'guin':'guinevere','khu':'khufra','mino':'minotaur','paq':'paquito','yss':'yisunshin','yz':'yuzhong'}


def alias_keys(names):
    return {ALIAS_CANDIDATES.get(hero_key(h),hero_key(h)) for h in names}


def reconcile():
    verify_blobs()
    fixtures=pd.read_csv(CUR/'verified_series.csv',keep_default_na=False)
    official_maps=pd.read_csv(CUR/'map_observations.csv',keep_default_na=False)
    players=pd.read_csv(CUR/'player_hero_observations.csv',keep_default_na=False)
    candidates=[];patches=[];problems=[];drafts=[];registered=[]
    lookup=fixtures.set_index('canonical_key')
    def fixture(date,a,b,sa,sb):
        key=canonical(date,a,b,sa,sb)
        if key not in lookup.index:raise ValueError(f'Archive result does not match official fixture: {key}')
        row=lookup.loc[key]
        if isinstance(row,pd.DataFrame):raise ValueError('Ambiguous official fixture')
        return row
    def admit(f,seq,url,grade):
        if len(seq)!=int(f.score_a)+int(f.score_b):raise ValueError('Incomplete result sequence')
        count=collections.Counter(seq)
        if count[f.team_a_code]!=int(f.score_a) or count[f.team_b_code]!=int(f.score_b):
            raise ValueError('Map winners do not reconcile with official series score')
        for game,winner in enumerate(seq,1):
            candidates.append(dict(season=int(f.season),source_fixture_id=f.source_fixture_id,date=f.date,
                game_number=game,winner=winner,winner_source_url=url,evidence_grade=grade,
                official_fixture_url=f.source_url,observed_on='2026-11-29'))
    for line in (V/'data/evidence/s17_advisor_sequences.txt').read_text().splitlines():
        date,a,b,score,patch,sequence=line.split('|');sa,sb=map(int,score.split('—'))
        f=fixture(date,a,b,sa,sb)
        patches.append(dict(source_fixture_id=f.source_fixture_id,patch_version=patch,
            verification='secondary_report_not_tournament_confirmed',source_url=ADVISOR,known_at='',
            observed_on='2026-11-29',notes='Archive states patch; historical public availability not established.'))
        if sequence:admit(f,[a if x=='A' else b if x=='B' else '' for x in sequence],ADVISOR,'secondary_explicit_sequence_score_reconciled')
        else:problems.append(dict(source_fixture_id=f.source_fixture_id,source=ADVISOR,issue='missing_game_sequence_or_duplicate_patch_claim',detail=patch))
    f=fixture('2026-03-22','onic','flcn',1,2)
    admit(f,['onic','flcn','flcn'],NEWS+' ; '+RESULTS,'two_secondary_reports_agree_score_reconciled')
    cache=json.loads((EXT/'esports-cache.json').read_text())
    for key in ['MPL/Philippines/Season 18/Regular Season','MPL/Philippines/Season 18/Playoffs']:
        page=cache['pages'][key];url='https://liquipedia.net/mobilelegends/'+key.replace(' ','_')
        for container in page['analysis']['containers']:
            for m in container['matches']:
                a,b=[CODES[t.casefold()] for t in m['teams']]
                if m.get('date'):
                    date=str(pd.Timestamp(m['date']).tz_convert('Asia/Manila').date())
                    f=fixture(date,a,b,*m['score'])
                    linkage='explicit_archive_date_team_score'
                else:
                    # A source omission is not a license to guess a date from row order.
                    possible=fixtures[(fixtures.season==18)&(
                        ((fixtures.team_a_code==a)&(fixtures.team_b_code==b)&(fixtures.score_a==m['score'][0])&(fixtures.score_b==m['score'][1]))|
                        ((fixtures.team_a_code==b)&(fixtures.team_b_code==a)&(fixtures.score_a==m['score'][1])&(fixtures.score_b==m['score'][0])))]
                    linked=[]
                    norm=alias_keys
                    for _,candidate in possible.iterrows():
                        exact=True
                        for number,game in enumerate(m['games'],1):
                            for j,team in enumerate([a,b]):
                                official=players[(players.source_fixture_id==candidate.source_fixture_id)&(players.game_number==number)&(players.team_code==team)].hero
                                exact=exact and norm(official)==norm(game['picks'][j])
                        if exact:linked.append(candidate)
                    if len(linked)!=1:raise ValueError(f'No unique full-draft linkage: {a} {b} {m["score"]}')
                    f=linked[0];date=f.date;linkage='official_date_linked_by_unique_full_series_draft_signature_with_explicit_alias_candidates'
                seq=[a if g['winner']==1 else b if g['winner']==2 else '' for g in m['games']]
                admit(f,seq,url,'liquipedia_via_dex_cache_score_reconciled')
                for n,g in enumerate(m['games'],1):
                    if g['number']!=n:raise ValueError('Archive game order gap')
                    for index,team in enumerate([a,b]):
                        source_picks=g['picks'][index]
                        observed=players[(players.source_fixture_id==f.source_fixture_id)&(players.game_number==n)&(players.team_code==team)]
                        left=set(map(hero_key,source_picks));right=set(map(hero_key,observed.hero))
                        status='exact_format_normalized' if left==right else 'explicit_alias_candidate' if alias_keys(left)==alias_keys(right) else 'substantive_conflict'
                        drafts.append(dict(season=18,source_fixture_id=f.source_fixture_id,game_number=n,team_code=team,
                            archive_picks=json.dumps(source_picks),official_picks=json.dumps(observed.hero.tolist()),
                            comparison=status,bans=json.dumps(g['bans'][index]),
                            side=(g['team1Side'] if index==0 else ('red' if g['team1Side']=='blue' else 'blue')),
                            duration=g['duration'],archive_source_url=url,archive_revision=page['timestamp'],
                            archive_revid=page['revid'],fixture_linkage=linkage,verification='secondary_observation_not_independent_of_liquipedia'))
    for team in cache['pages']['MPL/Philippines/Season 18']['analysis']['participants']:
        for player in team['players']:
            registered.append(dict(season=18,team=team['team'],player=player['name'],role=player['role'],
                status=player.get('status'),source_url='https://liquipedia.net/mobilelegends/MPL/Philippines/Season_18',
                semantics='registered_source_roster_not_fixture_starting_lineup',observed_on='2026-11-29'))
    winners=pd.DataFrame(candidates)
    k=['season','source_fixture_id','game_number']
    if winners.groupby(k).winner.nunique().max()!=1:raise ValueError('Conflicting winner candidates require quarantine')
    winners=winners.drop_duplicates(k)
    merged=official_maps.drop(columns=['winner','winner_status']).merge(winners[k+['winner','winner_source_url','evidence_grade']],on=k,how='left',validate='one_to_one')
    merged['winner_status']=merged.winner.notna().map({True:'supplemented_with_attributed_secondary_evidence',False:'unresolved'})
    if len(merged)!=341 or merged.winner.isna().any():raise ValueError('Winner recovery coverage incomplete')
    merged.to_csv(CUR/'map_results.csv',index=False)
    pd.DataFrame(drafts).to_csv(CUR/'s18_draft_crosscheck.csv',index=False)
    pd.DataFrame(registered).to_csv(CUR/'s18_registered_roster.csv',index=False)
    pd.DataFrame(patches).to_csv(V/'data/patches/secondary_fixture_claims.csv',index=False)
    pd.DataFrame(problems).to_csv(CUR/'archive_issues.csv',index=False)
    patch_claims=pd.DataFrame(patches).groupby('source_fixture_id').patch_version.nunique()
    summary=dict(map_winners_recovered=len(merged),s17_winners=int((merged.season==17).sum()),s18_winners=int((merged.season==18).sum()),
        winner_grade_counts=merged.evidence_grade.value_counts().to_dict(),s18_team_map_comparisons=len(drafts),
        s18_draft_comparisons=pd.DataFrame(drafts).comparison.value_counts().to_dict(),
        secondary_patch_fixture_claims=len(patches),distinct_fixtures_with_secondary_patch_claims=int(patch_claims.size),
        conflicting_patch_claim_fixtures=patch_claims[patch_claims>1].index.tolist(),
        exact_tournament_confirmed_assignments=0,registered_roster_slots=len(registered),
        limitations='Map labels are attributed secondary evidence reconciled to official fixture scores, not official map-win certification. Archive and derived site share Liquipedia lineage. Public release dates and secondary patch claims do not establish tournament deployment.')
    write_json(CUR/'supplemental_coverage.json',summary)
    return summary


def strip_html(text):
    return html.unescape(re.sub('<[^>]+>',' ',text)).strip()


def patch_archive():
    data=json.loads((EXT/'patches.json').read_text());index=[];sections=[];changes=[]
    old=pd.read_csv(ROOT/'csv_data/patches.csv').patch_version.str.lower().tolist()
    for row in data['list']:
        version=row['version'];index.append(dict(patch_version=version,source_claimed_date=row.get('date',''),
            source_url=row.get('link',''),has_detail=version in data['details'],
            legacy_version=version.lower() in old,date_status='secondary_unverified_not_tournament_deployment'))
    for version,d in data['details'].items():
        url=d.get('link','')
        for s in d['sections']:
            sections.append(dict(patch_version=version,title=s.get('title') or '',text=strip_html(s.get('html','')),
                source_url=url,verification='secondary_archive_text_not_developer_verified',mode='unclassified'))
        for a in d.get('adjustments',[]):
            for s in a.get('sections',[]):
                for change in s.get('changes',[]):
                    changes.append(dict(patch_version=version,entity=a.get('name',''),overall_label=a.get('type',''),
                        skill=s.get('name',''),category=s.get('category',''),label=change.get('label',''),
                        before=json.dumps(change.get('before',''),ensure_ascii=False),after=json.dumps(change.get('after',''),ensure_ascii=False),
                        raw_change=json.dumps(change,ensure_ascii=False),source_url=url,
                        verification='secondary_unverified_not_model_admitted',mode='unclassified'))
    pd.DataFrame(index).to_csv(V/'data/patches/expanded_archive_index.csv',index=False)
    legacy=pd.read_csv(ROOT/'csv_data/patches.csv');date_conflicts=[]
    for row in data['list']:
        previous=legacy[legacy.patch_version.str.lower()==row['version'].lower()]
        if not previous.empty and row.get('date') and previous.release_timestamp.iloc[0][:10]!=row['date']:
            date_conflicts.append(dict(patch_version=row['version'],legacy_date=previous.release_timestamp.iloc[0][:10],
                archive_date=row['date'],archive_source=row['link'],status='disagreement_not_auto_corrected_not_tournament_deployment'))
    pd.DataFrame(date_conflicts).to_csv(V/'data/patches/secondary_date_disagreements.csv',index=False)
    pd.DataFrame(sections).to_csv(V/'data/patches/secondary_note_sections.csv',index=False)
    pd.DataFrame(changes).to_csv(V/'data/patches/secondary_hero_changes.csv',index=False)
    missing=sorted(set(old)-set(data['details']))
    write_json(V/'data/patches/archive_coverage.json',dict(indexed_versions=len(index),detailed_versions=len(data['details']),
        detailed_version_names=list(data['details']),note_sections=len(sections),hero_change_rows=len(changes),
        legacy_versions_without_archive_detail=missing,limitations='Index is not full text. Wiki publication metadata contains apparent date inconsistencies; no public date is used to assign a tournament patch. Raw formulas retained; no automatic numeric simplification.'))
    return dict(indexed_versions=len(index),detailed_versions=len(data['details']),note_sections=len(sections),hero_change_rows=len(changes))


def recover_s6():
    text=(V/'data/evidence/s6_schedule_scores.txt').read_text().strip()
    if fnv(text)!='6954b9d5':raise ValueError('Season 6 transfer checksum mismatch')
    fixes=pd.read_csv(V/'data/evidence/s6_score_resolutions.csv').set_index('source_fixture_id')
    raw=pd.read_csv(ROOT/'csv_data/matches.csv');raw=raw[raw.season==6]
    keys={canonical(r.match_timestamp,source_code(r.team_a_name,6),source_code(r.team_b_name,6),r.series_score_a,r.series_score_b):r for r in raw.itertuples()}
    rows=[];conflicts=[]
    for line in text.splitlines():
        slug,score=line.split('|');a,b,date=slug.split('-');sa,sb=map(int,score.split(':'))
        grade='official_schedule_and_legacy_agree';source='https://ph-mpl.com/s6/schedule'
        if slug in fixes.index:
            fix=fixes.loc[slug];conflicts.append(dict(source_fixture_id=slug,official_score=score,corroborated_score=f'{fix.score_a}:{fix.score_b}',corroborating_source_url=fix.corroborating_source_url,reason=fix.reason,decision='use_contemporary_report_in_separate_curated_layer_preserve_original_sources'))
            sa,sb=int(fix.score_a),int(fix.score_b);grade='contemporary_report_and_legacy_agree_archive_conflicts';source=fix.corroborating_source_url
        key=canonical(date,a,b,sa,sb)
        if key not in keys:raise ValueError(f'Season 6 resolution does not reconcile: {slug}')
        old=keys[key]
        rows.append(dict(season=6,date=str(pd.Timestamp(date).date()),team_a_code=a,team_b_code=b,
            team_a_name=old.team_a_name if source_code(old.team_a_name,6)==a else old.team_b_name,
            team_b_name=old.team_b_name if source_code(old.team_b_name,6)==b else old.team_a_name,
            score_a=sa,score_b=sb,source_fixture_id=slug,source_url=source,checked_on='2026-11-29',verification=grade,canonical_key=key,
            fixture_index='',scheduled_start='',time_semantics='date_only'))
    if len(rows)!=73 or len({r['canonical_key'] for r in rows})!=73:raise ValueError('Season 6 coverage or duplicates')
    frame=pd.DataFrame(rows);frame.to_csv(CUR/'s6_resolved_series.csv',index=False)
    pd.DataFrame(conflicts).to_csv(CUR/'s6_source_conflicts.csv',index=False)
    existing=pd.read_csv(CUR/'verified_series.csv')
    pd.concat([frame,existing],ignore_index=True).to_csv(CUR/'verified_series_extended.csv',index=False)
    return dict(series=73,official_and_legacy_agree=67,contemporary_reports_resolve_archive_disagreement=6,
        extended_series_total=73+len(existing),training_status='available_for_sensitivity_analysis_frozen_main_experiment_remains_s7_s18')


if __name__=='__main__':print(json.dumps(dict(results=reconcile(),patches=patch_archive(),season6=recover_s6()),indent=2))
