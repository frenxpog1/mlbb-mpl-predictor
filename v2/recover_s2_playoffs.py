"""Recover primary-supported S2 playoff facts into new tables; never overwrite raw data."""
import hashlib
import json
from collections import Counter
from continue_research import ROOT, V2, read, write

TEAM_KEYS = {'Bren Esports': 's2_bren', 'Cignal Ultra': 's2_cignal',
             'Aether Main': 's2_aether_main', 'Execration': 's2_execration',
             'Finesse Solid': 's2_finesse_solid', 'ArkAngel Ownage': 's2_arkangel_ownage',
             'ArkAngel Wicked Minds': 's2_arkangel_wicked_minds', 'SxC Imbalance': 's2_sxc_imbalance'}
CURATED = V2/'data/curated'
OUT = V2/'outputs/continuation'


def validate_sources(claims, sequences):
    claims = [c for c in claims if str(c['season']) == '2']
    if len(claims) != 10 or len({c['claim_id'] for c in claims}) != 10:
        raise ValueError('This source snapshot requires ten distinct S2 playoff rounds')
    if len(sequences) != len({s['claim_id'] for s in sequences}):
        raise ValueError('Duplicate sequence claim')
    seqs = {s['claim_id']: s for s in sequences}
    if set(seqs) != {c['claim_id'] for c in claims}:
        raise ValueError('Source sequences must cover exactly the recovered rounds')
    for c in claims:
        s = seqs[c['claim_id']]
        if c['source_grade'] != 'primary_league_match_report' or s['source_url'] != c['source_url']:
            raise ValueError('Primary source/sequence lineage mismatch')
        winners = json.loads(s['winner_sequence'])
        if any(w not in {c['team_a'], c['team_b']} for w in winners):
            raise ValueError('Winner outside fixture team set')
        counts = Counter(winners)
        if (counts[c['team_a']], counts[c['team_b']]) != (int(c['score_a']), int(c['score_b'])):
            raise ValueError('Map sequence does not reconcile to reported series score')
        threshold = 3 if c['source_round'] == 'grand_final' else 2
        running = Counter()
        for i, winner in enumerate(winners):
            running[winner] += 1
            if max(running.values()) == threshold and i != len(winners)-1:
                raise ValueError('Sequence continues after series already ended')
        if max(running.values()) != threshold:
            raise ValueError('Incorrect series format threshold')
    return claims, seqs


def recover(claims, sequences, legacy_matches, legacy_games):
    claims, seqs = validate_sources(claims, sequences)
    series, maps = [], []
    for c in claims:
        a, b = c['team_a'], c['team_b']
        raw_a, raw_b = ('AP.Bren' if t == 'Bren Esports' else t for t in [a, b])
        candidates = [m for m in legacy_matches if m['season']=='2' and m['stage']=='Playoffs'
                      and m['match_timestamp'][:10]==c['event_date']
                      and {m['team_a_name'],m['team_b_name']}=={raw_a,raw_b}]
        # Collect all identity candidates first, then compare. An existing upper final
        # with another score is retained and cannot be rewritten as the grand final.
        compatible=[]
        for m in candidates:
            score=[int(m['series_score_a']),int(m['series_score_b'])]
            if m['team_a_name'] != raw_a:score.reverse()
            if score==[int(c['score_a']),int(c['score_b'])]:compatible.append(m)
        if len(compatible)>1:
            raise ValueError('Ambiguous legacy mapping; manual review required')
        legacy_id=compatible[0]['match_id'] if compatible else ''
        fixture_id='mplph:s2:'+c['event_date']+':'+c['source_round']
        series.append(dict(fixture_id=fixture_id,id_origin='local_source_round_key_not_league_id',
                           season=2,date=c['event_date'],stage='Playoffs',round=c['source_round'],
                           team_a=a,team_b=b,team_a_key=TEAM_KEYS[a],team_b_key=TEAM_KEYS[b],
                           score_a=c['score_a'],score_b=c['score_b'],
                           legacy_match_id=legacy_id,source_claim_id=c['claim_id'],source_url=c['source_url'],
                           verification='primary_league_narrative',observed_on=c['checked_on'],
                           scheduled_start='',actual_end='',patch_version='',
                           training_admitted=False))
        for number,winner in enumerate(json.loads(seqs[c['claim_id']]['winner_sequence']),1):
            old=[g for g in legacy_games if legacy_id and g['match_id']==legacy_id and g['game_number']==str(number)]
            if len(old)>1:raise ValueError('Duplicate legacy map number')
            original=old[0] if old else None
            raw_winner='AP.Bren' if winner=='Bren Esports' else winner
            maps.append(dict(fixture_id=fixture_id,game_number=number,winner=winner,winner_key=TEAM_KEYS[winner],
                             legacy_match_id=legacy_id,legacy_game_id=original['id'] if original else '',
                             legacy_winner=original['map_winner'] if original else '',
                             comparison=('agrees' if original['map_winner']==raw_winner else 'conflict')
                                        if original else 'no_legacy_map',
                             source_claim_id=c['claim_id'],source_url=c['source_url'],
                             verification='primary_league_narrative_game_sequence',
                             blue_team='',red_team='',duration_seconds='',draft='',lineup='',
                             exact_known_at_utc='',training_admitted=False))
    return series,maps


def main():
    protected=[ROOT/'csv_data/matches.csv',ROOT/'csv_data/games.csv',
               CURATED/'verified_series.csv',CURATED/'verified_series_extended.csv']
    hashes=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    before=hashes()
    series,maps=recover(read(V2/'data/evidence/early_playoff_round_claims.csv'),
                        read(V2/'data/evidence/s2_primary_map_sequences.csv'),
                        read(ROOT/'csv_data/matches.csv'),read(ROOT/'csv_data/games.csv'))
    write(CURATED/'s2_primary_playoff_series.csv',series)
    write(CURATED/'s2_primary_playoff_map_results.csv',maps)
    if hashes()!=before:raise RuntimeError('Protected data changed')
    result=dict(series=len(series),map_winners=len(maps),
                existing_series_linked=sum(bool(r['legacy_match_id']) for r in series),
                recovered_series_without_legacy_record=sum(not r['legacy_match_id'] for r in series),
                map_comparison=dict(Counter(m['comparison'] for m in maps)),
                raw_and_frozen_datasets_unchanged=True,training_rows_added=0,
                identity_scope='season_2_only_no_automatic_cross_season_team_merges',
                timing='event_date_only_no_actual_end_or_historical_known_at_certification',
                protected_sha256=before)
    (OUT/'s2_primary_recovery.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='protected_sha256'},indent=2))


if __name__=='__main__':main()
