"""Read-only admission audit. Retains a frozen baseline; never promotes supplements."""
import argparse,csv,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from input_validation import calendar_day,nonnegative_integer,https_source

V=Path(__file__).resolve().parent
BASE='data/curated/verified_series.csv'
EXT='data/curated/verified_series_extended.csv'
S2='data/curated/s2_primary_playoff_series.csv'
S2MAP='data/curated/s2_primary_playoff_map_results.csv'
RECENT='data/curated/map_results.csv'
S4='data/curated/s4_final_series_observation.csv'
S4MAP='data/curated/s4_final_map_observations.csv'
S5='outputs/continuation/s5_score_review.csv'
PLAYERS='data/curated/player_hero_observations.csv'
PATCH='data/patches/tournament_assignments.csv'
CHANGES='data/patches/verified_numeric_changes.csv'
OPENING='outputs/s5_opening/opening_review.csv'
DERIVED='data/curated/s1_s3_score_derived_map_winners.csv'
S2REG='data/curated/s2_regular_season_map_observations.csv'
CANDIDATES='data/patches/tournament_assignment_candidates.csv'
PRIMARY_REVIEW='outputs/dataset_audit_2026-12-04/fresh_primary_comparisons.csv'
S8_REVIEW='outputs/recovery_2026-12-04/s8_all_claim_comparisons.csv'
ADMIN_RESULTS='data/curated/administrative_series_results.csv'
LAYERS={BASE:'series_label',EXT:'series_label',S2:'series_label',S2MAP:'map_label',
        RECENT:'map_label',S4:'series_observation',S4MAP:'map_observation',
        S5:'score_claim',PLAYERS:'participant_observation',PATCH:'patch_assignment',CHANGES:'patch_change',OPENING:'source_comparison',
        DERIVED:'score_derived_map',S2REG:'map_observation',CANDIDATES:'unconfirmed_patch_candidate',PRIMARY_REVIEW:'primary_fixture_corroboration',
        S8_REVIEW:'contemporary_reporting_claim',ADMIN_RESULTS:'administrative_outcome_semantics'}
BASE_GRADES={'normalized_completed_fixture_set_matches_official_observation','official_schedule_observation'}
FROZEN_SHA256='e3709dabc5ae2306e66f3e7e805d53b0f6ec22aec9e7b610650ed6b38065e534'


def read(path):
    with path.open(newline='',encoding='utf-8') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or len(reader.fieldnames)!=len(set(reader.fieldnames)):
            raise ValueError(f'Invalid CSV header: {path}')
        rows=list(reader)
        if any(None in r or any(v is None for v in r.values()) for r in rows):
            raise ValueError(f'Malformed CSV row: {path}')
        return rows


def series_identity(r):
    season=nonnegative_integer(r.get('season'),'season')
    if not season:raise ValueError('season must be positive')
    day=calendar_day(r.get('date')).isoformat()
    a,b=[r.get(k,'') for k in ['team_a_code','team_b_code']]
    if any(not t.strip() or t!=t.strip() for t in [a,b]) or a==b:raise ValueError('invalid teams')
    scores=[nonnegative_integer(r.get(k),k) for k in ['score_a','score_b']]
    if scores[0]==scores[1]:raise ValueError('unfinished or tied series')
    if not r.get('source_fixture_id','').strip() or not r.get('canonical_key','').strip():raise ValueError('missing fixture identity')
    if not https_source(r.get('source_url')):raise ValueError('missing usable source URL')
    return (season,r['source_fixture_id']), (day,tuple(sorted(zip([a,b],scores))))


def audit(layers,legacy_matches=None):
    """One output per input row. Inputs and evidence grades are never rewritten."""
    if set(layers)!=set(LAYERS):raise ValueError('All registered layers must be supplied')
    decisions=[];baseline={};canonical={};issues=defaultdict(list)
    legacy={r['match_id']:r for r in (legacy_matches or [])}
    if len(legacy)!=len(legacy_matches or []):raise ValueError('Duplicate legacy fixture IDs')
    map_counts={p:Counter((r.get('match_id') or r.get('legacy_match_id'),r.get('game_number')) for r in layers[p]) for p in [DERIVED,S2REG]}
    # Repeated IDs/keys within a series layer are ambiguous, even if labels agree.
    for path in [BASE,EXT]:
        rows=layers[path]
        for field in ['canonical_key','source_fixture_id']:
            keys=[(r.get('season'),r.get(field)) for r in rows]
            counts=Counter(keys)
            for i,key in enumerate(keys):
                if counts[key]>1:issues[path,i].append('duplicate_'+field+'_within_layer')
    for i,r in enumerate(layers[BASE]):
        try:
            key,value=series_identity(r)
            if not issues[BASE,i] and r.get('verification') in BASE_GRADES:
                baseline[key]=value;canonical[r['canonical_key']]=(key,value)
        except ValueError:pass
    fixtures={}
    for r in layers[BASE]:
        try:
            key,value=series_identity(r)
            if baseline.get(key)==value:fixtures[str(key[0]),key[1]]=r
        except ValueError:pass
    parents={r['fixture_id']:r for r in layers[S2]}
    map_errors={}
    for path,parent_lookup in [(RECENT,fixtures),(S2MAP,parents)]:
        groups=defaultdict(list)
        for i,r in enumerate(layers[path]):
            key=(r.get('season'),r.get('source_fixture_id')) if path==RECENT else r.get('fixture_id')
            groups[key].append((i,r))
        for key,entries in groups.items():
            errors=[];parent=parent_lookup.get(key)
            try:
                if parent is None:raise ValueError('unlinked_map_fixture')
                numbers=[nonnegative_integer(r.get('game_number'),'game_number') for _,r in entries]
                scores=[nonnegative_integer(parent[k],k) for k in ['score_a','score_b']]
                if sorted(numbers)!=list(range(1,sum(scores)+1)):raise ValueError('incomplete_or_duplicate_map_sequence')
                teams=[parent[k] for k in (['team_a_code','team_b_code'] if path==RECENT else ['team_a_key','team_b_key'])]
                winners=[r.get('winner' if path==RECENT else 'winner_key') for _,r in entries]
                if set(winners)-set(teams) or [winners.count(t) for t in teams]!=scores:raise ValueError('map_winners_disagree_with_series_score')
                if path==RECENT and any(r.get('date')!=parent['date'] or r.get('season')!=parent['season'] for _,r in entries):raise ValueError('map_date_or_season_disagrees_with_fixture')
            except ValueError as e:errors.append(str(e))
            for i,_ in entries:map_errors[path,i]=errors
    for path,rows in layers.items():
        for i,r in enumerate(rows):
            reasons=list(issues[path,i]);decision='review_required';matched=''
            if path in [BASE,EXT]:
                try:
                    key,value=series_identity(r)
                    if path==BASE:
                        if r.get('verification') not in BASE_GRADES:reasons.append('unrecognized_baseline_evidence_grade')
                        if not reasons:decision='retained_existing_baseline';reasons=['existing_frozen_selection_not_new_certification']
                    else:
                        by_key=baseline.get(key);by_canonical=canonical.get(r['canonical_key'])
                        if by_key is not None or by_canonical is not None:
                            if by_key==value and by_canonical==(key,value):
                                decision='duplicate_existing_baseline';reasons.append('same_fixture_already_counted');matched=r['canonical_key']
                            else:decision='quarantined';reasons.append('identity_or_label_conflicts_with_baseline')
                        else:reasons+=['extended_sample_requires_separate_experiment','identity_and_date_review_before_merge']
                except ValueError as e:decision='quarantined';reasons.append(str(e))
                if issues[path,i]:decision='quarantined'
            elif path in [S2MAP,RECENT]:
                reasons+=map_errors[path,i]
                if reasons:decision='quarantined'
                reasons+=['separate_map_task_not_independent_series','no_automatic_training_merge']
                if path==RECENT:reasons.append('secondary_winner_evidence_not_primary_certification')
                else:reasons.append('season_specific_identity_and_chronology_review')
            elif path==S2:
                try:
                    adapted=dict(r,team_a_code=r.get('team_a_key',''),team_b_code=r.get('team_b_key',''),
                                 source_fixture_id=r.get('fixture_id',''),canonical_key=r.get('fixture_id',''))
                    series_identity(adapted)
                except ValueError as e:decision='quarantined';reasons.append(str(e))
                if sum(x.get('fixture_id')==r.get('fixture_id') for x in layers[S2])!=1:
                    decision='quarantined';reasons.append('duplicate_primary_fixture_id')
                reasons+=['primary_narrative_label','season_specific_identity_and_chronology_review','no_automatic_training_merge']
            elif path in [S4,S4MAP]:decision='quarantined';reasons+=['unresolved_legacy_round','inferred_sequence_not_individually_observed_maps']
            elif path==S5:decision='corroboration_only';reasons+=['score_claim_not_new_fixture','exact_event_date_not_certified']
            elif path in [DERIVED,S2REG]:
                identifier=r.get('match_id') or r.get('legacy_match_id');key=(identifier,r.get('game_number'))
                try:
                    n=nonnegative_integer(r.get('game_number'),'game_number')
                    scores=[nonnegative_integer(x,'series_score') for x in r.get('series_score','').split('-')]
                    if len(scores)!=2 or not 1<=n<=sum(scores):raise ValueError('invalid_map_number_or_series_score')
                    a,b=r.get('team_a',''),r.get('team_b','')
                    if not identifier or not a or not b or a==b:raise ValueError('missing_map_or_team_identity')
                    if map_counts[path][key]!=1:raise ValueError('duplicate_map_key_within_layer')
                    if legacy_matches is not None:
                        parent=legacy.get(identifier)
                        if parent is None:raise ValueError('unknown_legacy_fixture')
                        if (a,b)!=(parent['team_a_name'],parent['team_b_name']) or scores!=[int(parent['series_score_a']),int(parent['series_score_b'])]:
                            raise ValueError('map_claim_disagrees_with_legacy_parent')
                    if path==DERIVED:
                        forced=scores[0]!=scores[1] and (min(scores)==0 or n==sum(scores))
                        expected=a if scores[0]>scores[1] else b
                        if r.get('evidence_grade')!='derived_from_legacy_series_score_not_observed':raise ValueError('derived_grade_missing')
                        if str(r.get('training_admitted','')).lower()!='false':raise ValueError('derived_training_flag_must_remain_false')
                        if forced:
                            if r.get('inferred_map_winner')!=expected or r.get('status')!='forced_by_series_score':raise ValueError('incorrect_forced_winner')
                            decision='derived_not_observed'
                        else:
                            if r.get('inferred_map_winner') or r.get('status')!='order_unknown':raise ValueError('unknown_order_cannot_supply_winner')
                            decision='unresolved_map_order'
                        reasons+=['conditional_on_legacy_score_not_independent_verification','excluded_from_training']
                    else:
                        if r.get('map_winner') not in {a,b}:raise ValueError('map_winner_outside_teams')
                        reasons+=['attributed_outcome_requires_identity_and_date_adjudication','no_automatic_training_merge']
                    other=S2REG if path==DERIVED else DERIVED
                    if key in map_counts[other]:reasons.append('same_map_has_another_evidence_record_do_not_double_count')
                except (ValueError,TypeError) as e:decision='quarantined';reasons.append(str(e))
            elif path==CANDIDATES:
                reasons+=['candidate_not_confirmed','version_is_a_guess','requires_exact_fixture_assignment_and_known_at','excluded_from_patch_features']
            elif path==ADMIN_RESULTS:
                try:
                    parent=fixtures.get((r.get('season'),r.get('source_fixture_id')))
                    if not parent or r.get('date')!=parent['date']:raise ValueError('unlinked_administrative_award')
                    if r.get('result_type')!='administrative_default_no_play' or nonnegative_integer(r.get('actual_maps_played'),'actual_maps_played')!=0:raise ValueError('unsupported_administrative_outcome')
                    actual=tuple(sorted(zip([r.get('team_a_code'),r.get('team_b_code')],[nonnegative_integer(r.get(k),k) for k in ['awarded_score_a','awarded_score_b']])))
                    expected=tuple(sorted(zip([parent['team_a_code'],parent['team_b_code']],[int(parent['score_a']),int(parent['score_b'])])))
                    if actual!=expected:raise ValueError('administrative_award_disagrees_with_standings')
                    if r.get('evidence_grade')!='attributed_contemporary_default_award':raise ValueError('unsupported_administrative_grade')
                    decision='exclusion_policy_only';reasons+=['valid_standings_award_not_played_performance','raw_placeholder_maps_not_played_games','not_an_additional_training_label']
                except (ValueError,TypeError) as e:decision='quarantined';reasons.append(str(e))
            elif path==S8_REVIEW:
                try:
                    parent=fixtures.get((r.get('season'),r.get('source_fixture_id')))
                    if r.get('season')!='8' or not parent:raise ValueError('unknown_s8_parent')
                    scores=[nonnegative_integer(r.get(k),k) for k in ['score_a','score_b']]
                    pairs=tuple(sorted(zip([r.get('team_a_code'),r.get('team_b_code')],scores)))
                    expected=tuple(sorted(zip([parent['team_a_code'],parent['team_b_code']],[int(parent['score_a']),int(parent['score_b'])])))
                    if r.get('date')!=parent['date'] or pairs!=expected or r.get('comparison')!='agree':raise ValueError('reporting_claim_disagrees_with_baseline')
                    if str(r.get('new_training_admitted')).lower()!='false' or str(r.get('primary_recheck_complete')).lower()!='false':raise ValueError('reporting_claim_cannot_promote_evidence_scope')
                    if r.get('grade')!='secondary_report_corroboration_only':raise ValueError('invalid_reporting_grade')
                    decision='corroboration_only';reasons+=['contemporary_reporting_not_primary_results_table','same_fixture_not_an_extra_training_match','no_roster_time_patch_or_franchise_certification']
                except (ValueError,TypeError) as e:decision='quarantined';reasons.append(str(e))
            elif path==PRIMARY_REVIEW:
                try:
                    parent=canonical.get(r.get('canonical_key'))
                    if parent is None or r.get('status')!='primary_display_agrees':raise ValueError('no_agreeing_baseline_fixture')
                    key,value=parent
                    scores=[nonnegative_integer(r.get(k),k) for k in ['source_score_a','source_score_b']]
                    pair=tuple(sorted(zip([r.get('team_a_code'),r.get('team_b_code')],scores)))
                    if int(r.get('season'))!=key[0] or r.get('month_day')!=value[0][5:] or pair!=value[1]:raise ValueError('primary_review_disagrees_with_baseline')
                    decision='corroboration_only';reasons+=['same_fixture_not_an_extra_training_match','displayed_month_day_teams_score_scope_only','not_exact_time_roster_or_patch_certification']
                except (ValueError,TypeError) as e:decision='quarantined';reasons.append(str(e))
            elif path==OPENING:
                status=r.get('review_status','')
                if status in {'map_winner_corroborated','partial_mentions_corroborated'}:
                    decision='corroboration_only';reasons+=['existing_observation_comparison_not_new_training_row']
                elif status in {'partial_draft_conflict_or_missing','map_winner_conflict_or_missing'}:
                    decision='quarantined';reasons+=['raw_versus_narrative_conflict_requires_adjudication']
                else:reasons+=['announced_window_does_not_certify_actual_fixture_date']
                reasons+=['secondary_narrative_or_announcement_scope_preserved','no_automatic_correction']
            elif path==PLAYERS:
                parent=fixtures.get((r.get('season'),r.get('source_fixture_id')))
                if not parent or r.get('date')!=parent['date'] or r.get('team_code') not in [parent['team_a_code'],parent['team_b_code']]:
                    decision='quarantined';reasons.append('participant_not_linked_to_baseline_fixture_date_team')
                if not r.get('player','').strip():decision='quarantined';reasons.append('missing_player')
                if not r.get('hero','').strip():reasons.append('missing_hero_no_automatic_fill')
                reasons+=['post_game_observation_not_announced_current_roster','exploratory_history_only_not_additional_label','independent_identity_and_known_at_review']
            else:reasons+=['requires_fixture_cutoff_specific_patch_gate','release_date_alone_is_insufficient']
            url=r.get('winner_source_url') or r.get('source_url','')
            # This evidence layer explicitly uses semicolon-delimited multiple URLs.
            urls=[part.strip() for part in url.split(';')]
            if path==DERIVED:urls=[]  # Parent raw score is the lineage; no external observation is claimed.
            elif not all(https_source(part) for part in urls):decision='quarantined';reasons.append('missing_usable_source_url')
            decisions.append(dict(layer=path,row_number=i+2,record_type=LAYERS[path],
                record_id=r.get('canonical_key') or r.get('fixture_id') or r.get('source_fixture_id') or r.get('evidence_id') or r.get('legacy_match_id') or r.get('match_id') or r.get('patch_version') or r.get('patch_name',''),
                decision=decision,reasons=';'.join(reasons),matched_baseline_key=matched,
                evidence_grade=r.get('evidence_grade') or r.get('grade') or r.get('verification') or r.get('status',''),source_url=url,
                source_urls_json=json.dumps(urls),
                new_training_admitted=False,prospective_feature_certified=False))
    return decisions


def run(root=V,output=None):
    root=Path(root);output=Path(output) if output else root/'outputs/data_admission'
    inputs=[root/p for p in LAYERS]
    # Prevent output arguments from overwriting registered evidence directories/files.
    output=output.resolve()
    if output==root.resolve() or any(p.resolve().is_relative_to(output) or output.is_relative_to(p.parent.resolve()) for p in inputs):
        raise ValueError('Output must be separate from evidence directories')
    hashes=lambda:{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in LAYERS}
    before=hashes()
    if before[BASE]!=FROZEN_SHA256:raise ValueError('Frozen baseline differs from the reviewed checkpoint; explicit re-review required')
    layers={p:read(root/p) for p in LAYERS}
    legacy_path=root.parent/'csv_data/matches.csv'
    legacy_sha256=hashlib.sha256(legacy_path.read_bytes()).hexdigest()
    rows=audit(layers,read(legacy_path))
    output.mkdir(parents=True,exist_ok=True)
    with (output/'decisions.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(policy_version=4,mode='report_only_no_training_merge',observation_rows=len(rows),
                 decisions=dict(Counter(r['decision'] for r in rows)),new_training_rows_admitted=0,
                 layers={p:dict(rows=len(layers[p]),decisions=dict(Counter(r['decision'] for r in rows if r['layer']==p))) for p in LAYERS},
                 protected_input_sha256=before,legacy_parent_sha256=legacy_sha256,
                 inputs_unchanged=hashes()==before and hashlib.sha256(legacy_path.read_bytes()).hexdigest()==legacy_sha256,
                 limits='Retained baseline means existing experiment selection, not complete independent certification. Different units and duplicate views cannot be summed as independent fixtures. Exact known-at and official patch assignments remain unresolved.')
    if not summary['inputs_unchanged']:raise RuntimeError('Evidence changed during audit')
    (output/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    lines=['# Data-admission report','','Report-only: no observations were merged into training. Retained rows describe the existing frozen experiment, not newly verified truth. All decisions refer to CSV row numbers including the header.','','| Layer | Rows | Decisions |','|---|---:|---|']
    for p,s in summary['layers'].items():lines.append(f"| {p} | {s['rows']} | {s['decisions']} |")
    lines+=['','Read decisions.csv for every row, evidence grade, source and reason. Zero-row patch layers are visible above; absence of candidate rows is not successful patch verification.','',summary['limits']]
    (output/'REPORT.md').write_text('\n'.join(lines)+'\n');return summary


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);args=p.parse_args()
    print(json.dumps(run(output=args.output),indent=2))
