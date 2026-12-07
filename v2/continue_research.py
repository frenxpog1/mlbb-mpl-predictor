"""Scoped evidence review; preserves training inputs and all raw observations."""
import csv
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / 'v2'
SUPPLEMENT = V2 / 'research/2026-11-29/MLBB-continuation'
OUT = V2 / 'outputs/continuation'
ALIASES = {'Bren Esports': 'AP.Bren', 'Blacklist International': 'Blacklist Intl.',
           'STI': 'STI e-Olympians'}  # S5 source-name reconciliation only.


def read(path):
    with Path(path).open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def write(path, rows):
    if not rows:
        raise ValueError('Refusing schema-less empty output')
    with Path(path).open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def review_score(claim, matches):
    """Do not select a source row by its score: the score is what is tested."""
    a, b = (ALIASES.get(claim[k], claim[k]) for k in ['source_team_a', 'source_team_b'])
    candidates = [r for r in matches if r['season'] == str(claim['season'])
                  and r['stage'] == claim['stage']
                  and {r['team_a_name'], r['team_b_name']} == {a, b}
                  and claim['source_window_start'] <= r['match_timestamp'][:10]
                  <= claim['source_window_end']]
    result = dict(claim)
    result.update(legacy_match_id='', legacy_date='', legacy_score_a='', legacy_score_b='',
                  score_agrees=False, review_status='no_unique_fixture_in_source_window')
    if len(candidates) != 1:
        return result
    row = candidates[0]
    sa, sb = int(row['series_score_a']), int(row['series_score_b'])
    if row['team_a_name'] != a:
        sa, sb = sb, sa
    agrees = (sa, sb) == (int(claim['source_score_a']), int(claim['source_score_b']))
    result.update(legacy_match_id=row['match_id'], legacy_date=row['match_timestamp'][:10],
                  legacy_score_a=sa, legacy_score_b=sb, score_agrees=agrees,
                  review_status='score_corroborated_date_not_certified' if agrees else 'score_conflict')
    return result


def review_player_candidate(claim, observations):
    if claim['claim_type'] != 'player_hero':
        raise ValueError('Team draft claims cannot repair a player assignment')
    rows = [r for r in observations if r['date'] == claim['event_date']
            and r['game_number'] == str(claim['game_number'])
            and r['player'].casefold() == claim['player'].casefold()
            and r['source_team_label'] == claim['team']]
    if len(rows) != 1:
        raise ValueError('Candidate does not identify exactly one participant')
    row = rows[0]
    return dict(evidence_id=claim['evidence_id'], source_fixture_id=row['source_fixture_id'],
                date=row['date'], game_number=row['game_number'], team_code=row['team_code'],
                player=row['player'], raw_hero=row['hero'], candidate_hero=claim['hero'],
                grade=claim['grade'], conflict=bool(row['hero'] and row['hero'] != claim['hero']),
                source_url='https://www.youtube.com/watch?v=uw9-6X9ENqE',
                video_offset=claim['video_offset'],
                review_status='caption_corroborated_candidate_only',
                preseries_eligible=False, exact_known_at_utc='', training_admitted=False)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    protected = [ROOT/'csv_data/matches.csv', ROOT/'csv_data/games.csv',
                 V2/'data/curated/player_hero_observations.csv',
                 V2/'data/curated/verified_series.csv', V2/'data/curated/verified_series_extended.csv',
                 V2/'data/patches/tournament_assignments.csv']
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    matches = read(ROOT/'csv_data/matches.csv')
    claims = read(V2/'data/evidence/s5_contemporary_score_claims.csv')
    if len({r['evidence_id'] for r in claims}) != len(claims):
        raise ValueError('Duplicate score evidence IDs')
    reviewed = [review_score(c, matches) for c in claims]
    ids = [r['legacy_match_id'] for r in reviewed if r['legacy_match_id']]
    if len(set(ids)) != len(ids):
        raise ValueError('Multiple primary claims counted as different fixtures')
    write(OUT/'s5_score_review.csv', reviewed)
    linked = set(ids)
    unreviewed = [dict(r, reason='no_contemporary_score_claim_in_this_pass') for r in matches
                  if r['season'] == '5' and r['match_id'] not in linked]
    write(OUT/'s5_unreviewed.csv', unreviewed)
    broadcast = read(SUPPLEMENT/'evidence/claims.csv')
    # Run the retained consistency checker against current local original picks.
    spec = importlib.util.spec_from_file_location('broadcast_audit', SUPPLEMENT/'audit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sources = {s['source_id']: s for s in read(SUPPLEMENT/'evidence/sources.csv')}
    consistency = [module.match_claim(c, read(ROOT/'csv_data/games.csv'), sources) for c in broadcast]
    obs = read(V2/'data/curated/player_hero_observations.csv')
    candidates = [review_player_candidate(c, obs) for c in broadcast if c['claim_type'] == 'player_hero']
    write(OUT/'hero_candidates.csv', candidates)
    date_concerns = [r for r in reviewed if 'date concern' in r['note'] or 'CSV says Feb 28' in r['note']]
    write(OUT/'s5_date_concerns.csv', date_concerns)
    summary = dict(checked_on='2026-11-29', s5_total=55,
                   s5_claimed_unique=len(linked), s5_score_agreement=sum(r['score_agrees'] for r in reviewed),
                   s5_review_status=dict(Counter(r['review_status'] for r in reviewed)),
                   s5_unreviewed=len(unreviewed), s5_exact_dates_certified=0,
                   broadcast_consistency_checks=len(consistency), hero_candidates=len(candidates),
                   new_training_rows_admitted=0, new_exact_tournament_patch_assignments=0,
                   raw_sha256_before=before)
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    if before != after:
        raise RuntimeError('Protected input unexpectedly changed')
    summary['protected_inputs_unchanged'] = True
    (OUT/'manifest.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k != 'raw_sha256_before'}, indent=2))


if __name__ == '__main__':
    main()
