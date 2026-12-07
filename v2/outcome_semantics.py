"""Separate administrative standings awards from evidence of played performance."""
from pathlib import Path
import pandas as pd
from input_validation import calendar_day, https_source, nonnegative_integer

V = Path(__file__).resolve().parent
ADMIN = V / 'data/curated/administrative_series_results.csv'


def administrative_results():
    rows = pd.read_csv(ADMIN, keep_default_na=False).to_dict('records')
    seen = set()
    for r in rows:
        key = (int(r['season']), r['source_fixture_id'])
        if key in seen: raise ValueError('Duplicate administrative fixture')
        seen.add(key)
        calendar_day(r['date'])
        if r['result_type'] != 'administrative_default_no_play' or nonnegative_integer(r['actual_maps_played'],'actual_maps_played') != 0:
            raise ValueError('Unsupported administrative semantics')
        if r['evidence_grade']!='attributed_contemporary_default_award':raise ValueError('Unreviewed administrative grade')
        if r['team_a_code'] == r['team_b_code'] or not all(r[k] for k in ['team_a_code', 'team_b_code', 'source_fixture_id']):
            raise ValueError('Invalid administrative identity')
        if not all(https_source(u) for u in r['source_url'].split(';')):
            raise ValueError('Unattributed administrative result')
        scores = [nonnegative_integer(r[k], k) for k in ['awarded_score_a', 'awarded_score_b']]
        if scores[0] == scores[1]: raise ValueError('Administrative award must have a winner')
    return rows


def competitive_fixtures(fixtures, outcome_policy='played_only', claims=None):
    """Drop supported no-play awards before any performance history is accumulated.

    legacy_reproduction deliberately retains them solely for archived experiments.
    Unknown fixtures retain their existing status; this is not a universal forfeit audit.
    """
    if outcome_policy == 'legacy_reproduction': return fixtures.copy()
    if outcome_policy != 'played_only': raise ValueError('Unknown outcome policy')
    claims = administrative_results() if claims is None else claims
    excluded = []
    for i, (_, f) in enumerate(fixtures.iterrows()):
        if f.get('prediction_only', False): continue
        for r in claims:
            same_id = str(f.source_fixture_id) == r['source_fixture_id']
            same_event = (int(f.season) == int(r['season']) and f.date == r['date'] and
                          {f.team_a_code, f.team_b_code} == {r['team_a_code'], r['team_b_code']})
            if same_id or same_event:
                expected = {r['team_a_code']: int(r['awarded_score_a']), r['team_b_code']: int(r['awarded_score_b'])}
                actual = {f.team_a_code: nonnegative_integer(f.score_a, 'score_a'),
                          f.team_b_code: nonnegative_integer(f.score_b, 'score_b')}
                if not same_event or actual != expected:
                    raise ValueError('Administrative claim conflicts with supplied fixture')
                excluded.append(i)
    return fixtures.iloc[[i for i in range(len(fixtures)) if i not in set(excluded)]].copy()
