"""Dataset/source audit only. Does not fit models or change evidence/training tables."""
import csv,datetime,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
import pandas as pd
from input_validation import https_source
from data_admission import LAYERS

V=Path(__file__).resolve().parent;ROOT=V.parent;OUT=V/'outputs/dataset_audit_2026-12-04'
FRESH=V/'data/evidence/fresh_primary_fixture_audit_2026-12-04.json'
LABELS={'RORA':'rora','ONIC':'onic','TLPH':'tlph','FLCN':'flcn','APBR':'apbr','TWIS':'twis',
        'OMG':'omg','TNC':'tnc','EXE':'exe','WORK':'work','AURA':'aura','NXP':'nxp',
        'LPE':'lpe','BLCK':'blck','CIG':'cig','RSG':'rsg','MNNE':'mnne','NXPE':'nxpe'}


def read(p):return pd.read_csv(p,keep_default_na=False)


def write(p,rows,fields):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def compare_primary(fixtures,claims):
    """Link on season/month/day/team pair BEFORE inspecting scores."""
    index=defaultdict(list)
    for r in fixtures.itertuples():
        index[int(r.season),r.date[5:],tuple(sorted([r.team_a_code,r.team_b_code]))].append(r)
    source_keys=[];rows=[]
    for c in claims:
        s=int(c['season'])
        def code(label):return ('bren' if s<12 else 'apbr') if label=='BREN' else LABELS[label]
        a,b=code(c['team_a_label']),code(c['team_b_label'])
        day=datetime.datetime.strptime('2000 '+c['month_day'],'%Y %d %b').strftime('%m-%d')
        key=(s,day,tuple(sorted([a,b])));source_keys.append(key);found=index[key]
        row=dict(season=s,month_day=day,team_a_code=a,team_b_code=b,source_score_a=c['score_a'],source_score_b=c['score_b'],
                 source_url=c['source_url'],source_header_line=c['source_header_line'],canonical_key='',
                 local_score_a='',local_score_b='',status='no_unique_fixture')
        if len(found)==1:
            r=found[0];sa,sb=(r.score_a,r.score_b) if r.team_a_code==a else (r.score_b,r.score_a)
            row.update(canonical_key=r.canonical_key,local_score_a=int(sa),local_score_b=int(sb),
                       status='primary_display_agrees' if (int(sa),int(sb))==(c['score_a'],c['score_b']) else 'score_conflict')
        rows.append(row)
    if len(source_keys)!=len(set(source_keys)):raise ValueError('Duplicate fresh source fixture identity')
    return rows


def main():
    inputs=[p for folder in [ROOT/'csv_data',V/'data'] for p in folder.rglob('*') if p.is_file()]
    digest=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    before=digest();OUT.mkdir(exist_ok=True,parents=True)
    f=read(V/'data/curated/verified_series.csv');m=read(ROOT/'csv_data/matches.csv');g=read(ROOT/'csv_data/games.csv')
    obs=read(V/'data/curated/player_hero_observations.csv');fresh=json.loads(FRESH.read_text())
    comparisons=compare_primary(f,fresh['fixtures'])
    write(OUT/'fresh_primary_comparisons.csv',comparisons,list(comparisons[0]))
    checks=[]
    def check(name,count,meaning):checks.append(dict(check=name,count=int(count),interpretation=meaning))
    check('frozen_duplicate_canonical_keys',f.duplicated('canonical_key').sum(),'must be zero')
    check('frozen_duplicate_source_ids',f.duplicated(['season','source_fixture_id']).sum(),'must be zero')
    for label,frame,cols in [('frozen',f,['score_a','score_b']),('raw',m,['series_score_a','series_score_b'])]:
        numeric=frame[cols].apply(pd.to_numeric,errors='coerce')
        valid=numeric.ge(0)&numeric.mod(1).eq(0)&numeric.lt(float('inf'))
        check(label+'_invalid_score_rows',(~valid.all(axis=1)).sum(),'nonnegative finite integer scores required')
    check('raw_duplicate_series_ids',m.duplicated('match_id').sum(),'must be zero')
    check('raw_duplicate_map_keys',g.duplicated(['match_id','game_number']).sum(),'must be zero')
    check('raw_map_winner_outside_teams',sum(r.map_winner not in {r.blue_side_team,r.red_side_team} for r in g.itertuples()),'invalid label if nonzero')
    check('orphan_raw_maps',(~g.match_id.isin(m.match_id)).sum(),'invalid linkage if nonzero')
    check('raw_tied_series',sum(m.series_score_a==m.series_score_b),'not valid binary-series winner targets; early BO2 draws are not necessarily errors')
    check('frozen_tied_series',sum(f.score_a==f.score_b),'must be zero for the frozen binary target')
    check('raw_midnight_timestamps',sum(pd.to_datetime(m.match_timestamp).dt.time==datetime.time()),'date-only placeholders; not actual start/end times')
    check('frozen_missing_scheduled_start',f.scheduled_start.eq('').sum(),'lack of exact source schedule time, not missing outcome')
    check('participant_blank_heroes',obs.hero.eq('').sum(),'do not automatically fill from a candidate')
    check('participant_duplicate_slots',obs.duplicated(['season','source_fixture_id','game_number','team_code','player']).sum(),'must be zero')
    check('frozen_missing_source_urls',sum(not https_source(u) for u in f.source_url),'URL syntax only, not source truth')
    linked={(str(r.source_fixture_id),r.date,t) for r in f.itertuples() for t in [r.team_a_code,r.team_b_code]}
    check('unlinked_participant_rows',sum((str(r.source_fixture_id),r.date,r.team_code) not in linked for r in obs.itertuples()),'fixture/date/team linkage only')
    map_groups={k:v for k,v in g.groupby('match_id')};shortfalls=[];complete_score_conflicts=[];partial_bad=[]
    for r in m.itertuples():
        a,b=int(r.series_score_a),int(r.series_score_b);maps=map_groups.get(r.match_id,g.iloc[:0]);n=a+b
        missing=max(n-len(maps),0)
        if missing:shortfalls.append(dict(season=int(r.season),match_id=r.match_id,declared_maps=n,raw_maps=len(maps),missing_maps=missing))
        wins=Counter(maps.map_winner)
        if len(maps)==n and (wins[r.team_a_name],wins[r.team_b_name])!=(a,b):complete_score_conflicts.append(r.match_id)
        if wins[r.team_a_name]>a or wins[r.team_b_name]>b:partial_bad.append(r.match_id)
    check('complete_raw_map_series_score_conflicts',len(complete_score_conflicts),'complete map winners should reproduce parent score')
    check('raw_map_wins_exceed_parent_score',len(partial_bad),'score contradiction even when map coverage is partial')
    write(OUT/'structural_checks.csv',checks,list(checks[0]))
    write(OUT/'raw_map_shortfalls.csv',shortfalls,['season','match_id','declared_maps','raw_maps','missing_maps'])
    drafts=read(V/'data/curated/draft_reconciliation.csv')
    invalid_pick_sets=0;bad_map_dates=0;empty_rosters=0;draft_anomalies=[]
    match_lookup=m.set_index('match_id')
    for r in g.itertuples():
        bad=False
        try:
            picks=json.loads(r.picks)
            if any(len(picks.get(side,[]))!=5 or len(set(picks.get(side,[])))!=5 for side in ['blue','red']):bad=True
        except (ValueError,TypeError):bad=True
        if bad:
            invalid_pick_sets+=1;draft_anomalies.append(dict(map_id=r.id,match_id=r.match_id,season=int(r.season),game_number=int(r.game_number),raw_picks=r.picks,issue='not_two_complete_unique_five_hero_team_sets'))
        if r.match_id in match_lookup.index and r.match_timestamp[:10]!=str(match_lookup.loc[r.match_id,'match_timestamp'])[:10]:bad_map_dates+=1
        if r.blue_roster=='[]' or r.red_roster=='[]':empty_rosters+=1
    check('raw_invalid_or_incomplete_team_pick_sets',invalid_pick_sets,'shape only; a five-hero set may still be the wrong draft')
    check('raw_map_parent_date_disagreement',bad_map_dates,'structural chronology mismatch')
    check('raw_maps_missing_at_least_one_player_roster',empty_rosters,'do not infer actual participants from registration alone')
    write(OUT/'structural_checks.csv',checks,list(checks[0]))
    write(OUT/'raw_draft_anomalies.csv',draft_anomalies,['map_id','match_id','season','game_number','raw_picks','issue'])
    new_layers=['data/curated/s1_s3_score_derived_map_winners.csv','data/curated/s2_regular_season_map_observations.csv','data/patches/tournament_assignment_candidates.csv']
    not_registered=[p for p in new_layers if p not in LAYERS]
    inventory=[]
    for p in sorted((V/'data/curated').glob('*.csv')):
        x=read(p);grade_col=next((c for c in ['evidence_grade','verification','status','issue'] if c in x),None)
        inventory.append(dict(path=str(p.relative_to(V)),rows=len(x),registered_admission_layer=str(p.relative_to(V)) in LAYERS,
                              row_grades_json=json.dumps(dict(Counter(x[grade_col])) if grade_col else {})))
    write(OUT/'curated_file_inventory.csv',inventory,list(inventory[0]))
    compared={r['canonical_key'] for r in comparisons if r['status']=='primary_display_agrees'}
    report=dict(audited_on='2026-12-04',verdict='credible_core_series_outcomes_with_material_field_and_coverage_limits_not_fully_verified',
        frozen_series=len(f),raw_series=len(m),raw_maps=len(g),fresh_primary_rows=len(comparisons),
        fresh_primary_agreements=sum(r['status']=='primary_display_agrees' for r in comparisons),
        fresh_primary_nonagreements=[r for r in comparisons if r['status']!='primary_display_agrees'],
        frozen_not_freshly_rechecked=len(f)-len(compared),unchecked_seasons=sorted(set(f.season)-{r['season'] for r in comparisons}),
        primary_scope='Displayed teams, month/day and score only. No original-year, exact event-time, franchise/player identity, draft or patch certification.',
        primary_sources=fresh['summaries'],raw_map_shortfall=sum(r['missing_maps'] for r in shortfalls),
        raw_series_with_map_shortfall=len(shortfalls),structural_checks=checks,
        complete_raw_map_score_conflict_ids=complete_score_conflicts,
        draft_comparison_counts=dict(Counter(drafts.issue)),
        s5_review_rows=len(read(V/'outputs/continuation/s5_score_review.csv')),
        candidate_layers_missing_from_admission_registry=not_registered,
        exact_confirmed_patch_rows=len(read(V/'data/patches/tournament_assignments.csv')),
        field_judgments=dict(series_winners='supported_for_frozen_historical_experiment',map_order='mixed_observed_secondary_and_score_derived_do_not_pool',
            drafts_rosters='incomplete_and_some_conflicting',exact_timestamps='not_supported_by_midnight_placeholders',
            patch_features='unsupported_no_exact_confirmed_assignments',psychology='not_measured',
            early_extension='exploratory_dates_and_identity_guesses_do_not_treat_as_frozen_verified_sample'),
        original_input_sha256=before,inputs_unchanged=digest()==before,
        limitations='Official archive agreement is primary corroboration, not proof an official page is error-free. Fresh source results are retrieved now, not proof they were available before historic fixtures. FNV checksums and passing code tests are not independent factual certification. No model fit or automatic correction.')
    assert report['inputs_unchanged']
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['original_input_sha256','primary_sources','structural_checks']},indent=2))


if __name__=='__main__':main()
