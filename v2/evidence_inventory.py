"""Coverage inventory and graded S4 outcome supplement. Does not create a training set."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
import json
from continue_research import ROOT,V2,read,write

OUT=V2/'outputs/evidence_inventory'


def s4_records(claim):
    if claim['source_round']!='grand_final' or (int(claim['score_a']),int(claim['score_b']))!=(3,2):
        raise ValueError('This extraction is scoped to the reported 3-2 S4 grand final')
    a,b=claim['team_a'],claim['team_b']
    winners=claim['winners']
    if not isinstance(winners,list) or len(winners)!=5 or any(w not in {a,b} for w in winners):
        raise ValueError('Invalid five-map winner sequence')
    if Counter(winners)!=Counter({a:3,b:2}):raise ValueError('Sequence score disagreement')
    if winners != [b,b,a,a,a]:raise ValueError('Sequence does not represent the attributed reverse sweep')
    key='mplph:s4:2019-10-06:grand_final'
    series=dict(fixture_id=key,id_origin='local_source_round_key_not_league_id',season=4,
                date=claim['event_date'],round='grand_final',team_a=a,team_b=b,score_a=3,score_b=2,
                evidence_grade=claim['evidence_grade'],source_url=claim['source_url'],
                source_published_date=claim['source_published_date'],observed_on=claim['observed_on'],
                raw_merge_status='unresolved_legacy_round_do_not_merge',training_admitted=False)
    maps=[dict(fixture_id=key,season=4,date=claim['event_date'],game_number=i,winner=w,
               evidence_grade=claim['evidence_grade'],source_url=claim['source_url'],
               blue_team='',red_team='',duration_seconds='',lineup='',draft='',exact_known_at_utc='',
               raw_merge_status='unresolved_legacy_round_do_not_merge',training_admitted=False)
          for i,w in enumerate(winners,1)]
    return [series],maps


def raw_coverage(matches,games):
    by_id=defaultdict(list)
    for g in games:by_id[g['match_id']].append(g)
    rows=[]
    for season in sorted({int(m['season']) for m in matches}|{int(g['season']) for g in games}):
        ms=[m for m in matches if int(m['season'])==season]
        gs=[g for g in games if int(g['season'])==season]
        expected=0;missing=0;fewer=0;excess=0;invalid=0
        for m in ms:
            try:
                score=[int(m['series_score_a']),int(m['series_score_b'])]
                if min(score)<0:raise ValueError()
            except (ValueError,TypeError):invalid+=1;continue
            n=sum(score);observed=len(by_id[m['match_id']]);expected+=n
            missing+=max(0,n-observed);fewer+=observed<n;excess+=max(0,observed-n)
        rows.append(dict(season=season,raw_series_rows=len(ms),raw_map_rows=len(gs),
                         maps_declared_by_valid_original_scores=expected,
                         missing_map_rows_against_original_declared_scores=missing,
                         series_with_fewer_maps_than_declared=fewer,
                         excess_linked_map_rows=excess,invalid_original_score_rows=invalid,
                         scope='raw_file_structure_only_not_external_truth'))
    return rows


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    paths=[ROOT/'csv_data/matches.csv',ROOT/'csv_data/games.csv',
           V2/'data/curated/verified_series.csv',V2/'data/curated/verified_series_extended.csv']
    hashes=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before=hashes()
    s4=json.loads((V2/'data/evidence/s4_final_sequence_claim.json').read_text())
    series,maps=s4_records(s4)
    write(V2/'data/curated/s4_final_series_observation.csv',series)
    write(V2/'data/curated/s4_final_map_observations.csv',maps)
    coverage=raw_coverage(read(paths[0]),read(paths[1]));write(OUT/'raw_season_coverage.csv',coverage)
    s2=read(V2/'data/curated/s2_primary_playoff_map_results.csv')
    recent=read(V2/'data/curated/map_results.csv')
    index=[]
    for filename,kind,n,grade,limit in [
        ('data/curated/verified_series_extended.csv','series_outcomes',len(read(V2/'data/curated/verified_series_extended.csv')),'mixed_explicit_row_verification','S6-18; includes six S6 source resolutions; main frozen sample remains separate'),
        ('data/curated/s2_primary_playoff_series.csv','series_outcomes',len(read(V2/'data/curated/s2_primary_playoff_series.csv')),'primary_league_narrative','S2 playoffs only; no automatic team-history merge'),
        ('data/curated/s2_primary_playoff_map_results.csv','map_outcomes',len(s2),'primary_league_narrative_game_sequence','No actual sides, drafts or exact times'),
        ('data/curated/map_results.csv','map_outcomes',len(recent),'secondary_row_grades_preserved','S17-18 only; official raw winners remain preserved'),
        ('data/curated/s4_final_series_observation.csv','series_observation',1,s4['evidence_grade'],'Legacy-round reconciliation unresolved; not merged into training'),
        ('data/curated/s4_final_map_observations.csv','map_observations',len(maps),s4['evidence_grade'],'Sequence inferred from reported reverse sweep; no frame certification'),
        ('data/curated/s1_s3_score_derived_map_winners.csv','map_outcomes_derived',len(read(V2/'data/curated/s1_s3_score_derived_map_winners.csv')),'derived_from_legacy_series_score_not_observed','339 missing S1-S3 maps; 233 forced by series score, rest order_unknown; no sides/drafts; not admitted'),
        ('data/curated/s2_regular_season_map_observations.csv','map_observations',len(read(V2/'data/curated/s2_regular_season_map_observations.csv')),'contemporary_report_stated','One S2 series order from ESPN 2018 week-4 recap'),
        ('outputs/continuation/s5_score_review.csv','score_claim_reviews',len(read(V2/'outputs/continuation/s5_score_review.csv')),'contemporary_report_score_corroboration','Exact event dates not certified by this score review; not a complete S5 verification')]:
        index.append(dict(path=filename,record_type=kind,rows=n,grade=grade,limitation=limit))
    write(OUT/'data_catalog.csv',index)
    if hashes()!=before:raise RuntimeError('Original/frozen data modified')
    summary=dict(raw_seasons=len(coverage),
                 original_map_shortfall=sum(r['missing_map_rows_against_original_declared_scores'] for r in coverage),
                 original_series_with_map_shortfall=sum(r['series_with_fewer_maps_than_declared'] for r in coverage),
                 attributed_recent_map_winners=len(recent),attributed_s2_map_winners=len(s2),
                 s4_secondary_inferred_map_observations=len(maps),
                 combined_distinct_scoped_map_observations=len(recent)+len(s2)+len(maps),
                 combined_count_is_not_a_verified_training_sample=True,
                 s4_raw_merge_resolved=False,training_rows_added=0,
                 protected_inputs_unchanged=True,protected_sha256=before)
    (OUT/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    lines=['# Evidence coverage inventory','',
           'Internal counts describe the current raw files, not complete tournament history. Missing counts are conditional on original score labels and exclude entirely absent fixtures. Supplement rows are not silently added to raw counts.','',
           '| Season | Raw series | Raw maps | Declared maps | Map shortfall | Series affected |',
           '|---|---:|---:|---:|---:|---:|']
    for r in coverage:
        lines.append(f"| {r['season']} | {r['raw_series_rows']} | {r['raw_map_rows']} | {r['maps_declared_by_valid_original_scores']} | {r['missing_map_rows_against_original_declared_scores']} | {r['series_with_fewer_maps_than_declared']} |")
    lines+=['','The source-backed map-observation layers contain 341 recent secondary outcomes, 26 S2 primary narrative outcomes, and five S4 secondary sequence observations. Their combined 372 rows have different grades and cover different periods; this is not a trained dataset, independent-certification count, or reason to sum series and maps as separate evidence.','',
            'See data_catalog.csv for canonical paths and limitations, and notes/STATUS.md for remaining work.']
    (OUT/'COVERAGE.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='protected_sha256'},indent=2))


if __name__=='__main__':main()
