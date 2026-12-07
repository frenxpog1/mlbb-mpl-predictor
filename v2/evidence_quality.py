"""Field-level eligibility. Valid outcome rows do not imply valid draft/roster facts."""
import csv,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
import pandas as pd
from input_validation import https_source,nonnegative_integer
from outcome_semantics import administrative_results, competitive_fixtures, ADMIN

V=Path(__file__).resolve().parent;ROOT=V.parent;OUT=V/'outputs/quality_controls_2026-12-04'


def draft_issue(value):
    try:d=json.loads(value) if isinstance(value,str) else value
    except (ValueError,TypeError):return 'invalid_draft_json'
    if not isinstance(d,dict):return 'draft_must_have_two_sides'
    heroes=[]
    for side in ['blue','red']:
        names=d.get(side)
        if not isinstance(names,list) or len(names)!=5:return 'incomplete_team_draft'
        if any(not isinstance(n,str) or not n.strip() or n!=n.strip() for n in names):return 'missing_or_untrimmed_hero'
        normalized=[n.casefold() for n in names]
        if len(set(normalized))!=5:return 'duplicate_hero_within_team'
        heroes.extend(normalized)
    if len(set(heroes))!=10:return 'hero_repeated_between_teams'
    return ''


def roster_issue(value):
    try:names=json.loads(value) if isinstance(value,str) else value
    except (ValueError,TypeError):return 'invalid_roster_json'
    if not isinstance(names,list) or len(names)!=5:return 'missing_complete_actual_player_roster'
    if any(not isinstance(n,str) or not n.strip() for n in names):return 'invalid_player_name'
    if len({n.strip().casefold() for n in names})!=5:return 'duplicate_player'
    return ''


def known_conflicting_maps():
    p=V/'data/curated/draft_reconciliation.csv'
    d=pd.read_csv(p,keep_default_na=False)
    return {(str(r.source_fixture_id),int(r.game_number)) for r in d.itertuples() if r.issue=='substantive_source_conflict'}


def complete_hero_history(fixtures,observations,conflicts=None,with_decisions=False):
    """Admit complete post-game maps only; never certify upcoming player lineups."""
    required={'season','source_fixture_id','date','game_number','team_code','player','hero','source_url'}
    if not required.issubset(observations.columns):raise ValueError('Missing participant evidence fields')
    fixtures=competitive_fixtures(fixtures)
    obs=observations.reset_index(drop=True).copy();conflicts=known_conflicting_maps() if conflicts is None else conflicts
    parents={}
    for r in fixtures.itertuples():
        if getattr(r,'prediction_only',False):continue
        key=(str(r.season),str(r.source_fixture_id),r.date)
        if key in parents:raise ValueError('Ambiguous parent fixture')
        total=nonnegative_integer(r.score_a,'score_a')+nonnegative_integer(r.score_b,'score_b')
        parents[key]=({r.team_a_code,r.team_b_code},total)
    groups=defaultdict(list);eligible=[];decisions=[]
    for i,r in obs.iterrows():groups[(str(r.season),str(r.source_fixture_id),r.date,str(r.game_number))].append(i)
    for (season,fid,date,number),indices in groups.items():
        reasons=[];g=obs.loc[indices];parent=parents.get((season,fid,date));expected=parent[0] if parent else None
        try:
            n=nonnegative_integer(number,'game_number')
            if not n:raise ValueError()
        except ValueError:n=0;reasons.append('invalid_game_number')
        if parent and n>parent[1]:reasons.append('game_number_exceeds_parent_score')
        if not expected or set(g.team_code)!=expected:reasons.append('fixture_date_team_linkage_failed')
        if (fid,n) in conflicts:reasons.append('unresolved_source_draft_conflict')
        if len(g)!=10:reasons.append('map_requires_ten_participant_slots')
        for _,team in g.groupby('team_code'):
            if len(team)!=5:reasons.append('team_requires_five_players')
            if any(not isinstance(x,str) or not x.strip() or x!=x.strip() for x in team.player):reasons.append('invalid_player')
            if len({str(x).casefold() for x in team.player})!=5:reasons.append('duplicate_player_within_team')
            if any(not isinstance(x,str) or not x.strip() or x!=x.strip() for x in team.hero):reasons.append('missing_or_invalid_hero')
        if len({str(x).casefold() for x in g.hero})!=10:reasons.append('duplicate_or_missing_hero_in_map')
        if len({str(x).casefold() for x in g.player})!=10:reasons.append('duplicate_player_across_teams')
        if not all(https_source(x) for x in g.source_url):reasons.append('missing_usable_source_url')
        reasons=sorted(set(reasons))
        if not reasons:eligible.extend(indices)
        decisions.append(dict(season=season,source_fixture_id=fid,date=date,game_number=number,slots=len(g),
                              hero_history_eligible=not reasons,reasons=';'.join(reasons),
                              upcoming_roster_certified=False,grade='retrospective_source_observation_not_independently_certified'))
    clean=obs.loc[sorted(eligible)].copy()
    return (clean,decisions) if with_decisions else clean


def build_views():
    paths=[ROOT/'csv_data/games.csv',ROOT/'csv_data/matches.csv',V/'data/curated/verified_series.csv',
           V/'data/curated/player_hero_observations.csv',V/'data/curated/draft_reconciliation.csv',V/'outputs/s5_opening/opening_review.csv',
           V/'data/curated/s1_s3_score_derived_map_winners.csv',V/'data/evidence/fresh_primary_fixture_audit_2026-12-04.json']
    from recovery_review import E, parse_regular, read_narratives, corroborate_series
    paths += sorted(p for p in E.iterdir() if p.is_file())
    paths += [ADMIN]
    hashes=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before=hashes();games=pd.read_csv(paths[0],keep_default_na=False);rows=[]
    fx=pd.read_csv(paths[2],keep_default_na=False)
    targets=set()
    for fid,n in known_conflicting_maps():
        parent=fx[fx.source_fixture_id==fid]
        if len(parent)!=1:raise ValueError('Known conflict has no unique fixture')
        r=parent.iloc[0];targets.add((int(r.season),r.date,n,frozenset([r.team_a_name,r.team_b_name])))
    opening=pd.read_csv(paths[5],keep_default_na=False)
    disputed={(r.legacy_match_id,int(r.game_number)) for r in opening.itertuples() if r.review_status=='partial_draft_conflict_or_missing'}
    admin={str(n):r for r in administrative_results() for n in r['raw_map_ids'].split(';')}
    for r in games.itertuples():
        draft=draft_issue(r.picks);roster=roster_issue(r.blue_roster) or roster_issue(r.red_roster)
        conflict=(int(r.season),str(r.match_timestamp)[:10],int(r.game_number),frozenset([r.blue_side_team,r.red_side_team])) in targets or (r.match_id,int(r.game_number)) in disputed
        no_play=str(r.id) in admin
        if no_play and r.match_id!=admin[str(r.id)]['source_fixture_id']:raise ValueError('Administrative raw-map linkage failed')
        rows.append(dict(map_id=r.id,match_id=r.match_id,draft_shape_eligible=not draft,draft_reason=draft,
                         draft_feature_eligible=not draft and not conflict and not no_play,source_conflict=conflict,
                         played_map_eligible=not no_play,map_winner_performance_eligible=not no_play,
                         outcome_semantics='administrative_default_no_play' if no_play else 'not_identified_as_administrative_in_this_review',
                         actual_roster_shape_eligible=not roster,roster_reason=roster,
                         exact_actual_time_eligible=False,time_reason='no_attributed_actual_start_evidence',
                         draft_independently_verified=False,player_identity_verified=False))
    OUT.mkdir(exist_ok=True,parents=True);pd.DataFrame(rows).to_csv(OUT/'raw_field_eligibility.csv',index=False)
    safe=games[[r['draft_feature_eligible'] for r in rows]][['id','match_id','season','game_number','picks']].copy()
    safe['evidence_grade']='shape_valid_legacy_draft_not_independently_verified'
    safe.to_csv(OUT/'usable_legacy_draft_shapes.csv',index=False)
    obs=pd.read_csv(paths[3],keep_default_na=False)
    clean,decisions=complete_hero_history(fx,obs,with_decisions=True)
    clean.to_csv(OUT/'complete_historical_hero_observations.csv',index=False)
    pd.DataFrame(decisions).to_csv(OUT/'participant_map_decisions.csv',index=False)
    queue=[]
    for r in rows:
        if not r['draft_feature_eligible']:
            queue.append(dict(kind='draft_review',record_id=str(r['map_id']),fixture_id=r['match_id'],
                              reason=r['draft_reason'] or 'unresolved_source_draft_conflict',
                              required_evidence='Attributable complete draft or final scoreboard for this map; retain both disputed versions until adjudicated',resolved=False))
    derived=pd.read_csv(V/'data/curated/s1_s3_score_derived_map_winners.csv',keep_default_na=False)
    for r in derived.itertuples():
        queue.append(dict(kind='missing_original_map',record_id=f'{r.match_id}:{r.game_number}',fixture_id=r.match_id,
                          reason='legacy_score_derivation_is_not_an_observed_map',required_evidence='Map-level source with outcome/order; actual participants, draft and times require their own evidence',resolved=False))
    fresh=json.loads((V/'data/evidence/fresh_primary_fixture_audit_2026-12-04.json').read_text())
    covered={int(r['season']) for r in fresh['fixtures']}
    for r in fx[~fx.season.isin(covered)].itertuples():
        queue.append(dict(kind='fixture_source_recheck',record_id=r.canonical_key,fixture_id=r.source_fixture_id,
                          reason='not_freshly_rechecked_against_primary_results',required_evidence='Archived league fixture or attributable contemporary result; do not substitute a checksum',resolved=False))
    for r in decisions:
        if not r['hero_history_eligible']:
            queue.append(dict(kind='participant_map_review',record_id=f"{r['source_fixture_id']}:{r['game_number']}",fixture_id=r['source_fixture_id'],
                              reason=r['reasons'],required_evidence='Complete ten-player/ten-hero map evidence with source and availability semantics',resolved=False))
    # The queue explicitly permits an attributable contemporary result as an alternative
    # to an archived league fixture. Close only that score/date scope, never draft/roster tasks.
    _,ledger=corroborate_series(parse_regular((E/'s8_oneesports.html').read_text()),read_narratives(),fx)
    support={r['source_fixture_id']:r for r in ledger}
    for r in queue:
        r['resolution_scope']='';r['resolution_source_url']='';r['primary_results_table_rechecked']=False
        if r['kind']=='fixture_source_recheck' and r['fixture_id'] in support:
            evidence=support[r['fixture_id']]
            r['resolved']=True
            r['resolution_scope']='historical_score_date_corroboration_via_attributable_contemporary_result'
            r['resolution_source_url']=evidence['source_url']
        if r['kind']=='draft_review' and r['record_id'] in admin:
            r['resolved']=True;r['resolution_scope']='no_play_award;actual_draft_not_applicable'
            r['resolution_source_url']=admin[r['record_id']]['source_url']
    pd.DataFrame(queue).to_csv(OUT/'repair_queue.csv',index=False)
    summary=dict(policy='complete_post_game_maps_v1',raw_maps=len(rows),
                 raw_draft_shape_excluded=sum(not r['draft_shape_eligible'] for r in rows),
                 raw_draft_features_excluded=sum(not r['draft_feature_eligible'] for r in rows),
                 raw_draft_source_conflicts=sum(r['source_conflict'] for r in rows),
                 raw_actual_roster_excluded=sum(not r['actual_roster_shape_eligible'] for r in rows),
                 raw_exact_time_excluded=len(rows),participant_slots_before=len(obs),participant_slots_eligible=len(clean),
                 administrative_placeholder_maps=sum(not r['played_map_eligible'] for r in rows),
                 participant_maps_before=len(decisions),participant_maps_eligible=sum(r['hero_history_eligible'] for r in decisions),
                 repair_queue_counts=dict(Counter(r['kind'] for r in queue)),
                 resolved_priority_tasks=sum(r['resolved'] for r in queue),
                 unresolved_priority_tasks=sum(not r['resolved'] for r in queue),
                 protected_sha256=before,inputs_unchanged=hashes()==before,
                 limits='Shape eligibility is not source certification. Hero history is retrospective only. No roster, exact actual start, patch, missing hero or missing match was fabricated.')
    assert summary['inputs_unchanged'];(OUT/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='protected_sha256'},indent=2));return summary


if __name__=='__main__':build_views()
