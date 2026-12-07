"""Reconcile the 339 missing-original-map tasks with map observations already stored (Dec 4, 2026).

Read-only on every existing file. Writes only to v2/outputs/missing_maps_2026-12-04/.
One map identity = (legacy match_id, game_number). An observation never becomes a second
independent map: derived and observed records for the same identity are joined, compared and
kept with their own grades. Nothing is admitted to training here.
"""
import json
import pandas as pd
from pathlib import Path

V = Path(__file__).resolve().parent
CUR = V / 'data/curated'
OUT = V / 'outputs/missing_maps_2026-12-04'

# Same-season display aliases needed to compare winner labels. S2 legacy rows use the
# later organisation label "AP.Bren"; the S2 league narrative calls the same entrant
# "Bren Esports". Applies to S2 comparison only; not a franchise identity claim.
S2_LABEL_ALIASES = {'Bren Esports': 'AP.Bren'}


def observed_layers():
    reg = pd.read_csv(CUR / 's2_regular_season_map_observations.csv')
    po = pd.read_csv(CUR / 's2_primary_playoff_map_results.csv')
    a = reg.rename(columns={'legacy_match_id': 'match_id', 'map_winner': 'observed_winner'})[
        ['match_id', 'game_number', 'observed_winner', 'source_url', 'evidence_grade']].assign(
        layer='s2_regular_season_map_observations.csv')
    b = po.rename(columns={'legacy_match_id': 'match_id', 'winner': 'observed_winner', 'verification': 'evidence_grade'})[
        ['match_id', 'game_number', 'observed_winner', 'source_url', 'evidence_grade', 'fixture_id']].assign(
        layer='s2_primary_playoff_map_results.csv')
    c = pd.read_csv(V / 'data/evidence/s2_espn_map_claims_2026-12-04.csv').rename(
        columns={'legacy_match_id': 'match_id', 'map_winner': 'observed_winner'})[
        ['match_id', 'game_number', 'observed_winner', 'source_url', 'evidence_grade']].assign(
        layer='evidence/s2_espn_map_claims_2026-12-04.csv')
    obs = pd.concat([a, b, c], ignore_index=True)
    dup = obs[obs.match_id.notna()].duplicated(['match_id', 'game_number'], keep=False)
    if dup.any():
        raise ValueError('Two observation layers claim the same map; adjudicate before reconciling')
    return obs


def reconcile():
    derived = pd.read_csv(CUR / 's1_s3_score_derived_map_winners.csv')
    obs = observed_layers()
    linked = obs[obs.match_id.notna()]
    m = derived.merge(linked, on=['match_id', 'game_number'], how='left', validate='1:1')
    norm = lambda s: S2_LABEL_ALIASES.get(s, s) if isinstance(s, str) else s
    m['observed_norm'] = m.observed_winner.map(norm)
    def outcome(r):
        if pd.isna(r.observed_winner):
            return 'no_observation'
        if r.observed_norm not in (r.team_a, r.team_b):
            return 'observed_label_not_a_participant'
        if r.status == 'forced_by_series_score':
            return 'observed_agrees_with_forced' if r.observed_norm == r.inferred_map_winner else 'observed_conflicts_with_forced'
        return 'observed_supplies_unknown_order'
    m['reconciliation'] = m.apply(outcome, axis=1)
    # A 2-1 / 1-2 order needs games 1-2 split between the teams. When one early game is observed,
    # the other follows from the score: record it as derived-after-observation, not as observed.
    for mid, g in m[m.reconciliation == 'observed_supplies_unknown_order'].groupby('match_id'):
        early = m[(m.match_id == mid) & (m.status == 'order_unknown')].sort_values('game_number')
        seen = early[early.observed_norm.notna()]
        if len(early) != 2 or seen.observed_norm.nunique() != len(seen):
            m.loc[early.index, 'reconciliation'] = 'observed_order_incomplete_or_inconsistent'
        elif len(seen) == 1:
            other = early[early.observed_norm.isna()].index[0]
            pair = {early.iloc[0].team_a, early.iloc[0].team_b}
            m.loc[other, 'inferred_map_winner'] = (pair - {seen.observed_norm.iloc[0]}).pop()
            m.loc[other, 'reconciliation'] = 'order_completed_from_one_observed_game_and_score'
    # Whole events present in an observed layer but absent from the legacy match table.
    unlinked = obs[obs.match_id.isna()]
    return m, unlinked


def triage(m):
    open_ = m[m.reconciliation == 'no_observation']
    return (open_.groupby(['season', 'stage', 'status']).size().rename('open_maps').reset_index()
            .assign(series=lambda t: [open_[(open_.season == r.season) & (open_.stage == r.stage) & (open_.status == r.status)].match_id.nunique() for r in t.itertuples()]))


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    m, unlinked = reconcile()
    cols = ['match_id', 'season', 'stage', 'legacy_date', 'team_a', 'team_b', 'series_score', 'game_number',
            'status', 'inferred_map_winner', 'observed_winner', 'layer', 'evidence_grade_y', 'source_url', 'reconciliation']
    m = m.rename(columns={'evidence_grade_x': 'derived_grade'})
    m[cols[:-1] + ['derived_grade', 'reconciliation']].to_csv(OUT / 'map_identity_reconciliation.csv', index=False)
    unlinked.to_csv(OUT / 'observed_events_absent_from_legacy.csv', index=False)
    t = triage(m); t.to_csv(OUT / 'open_missing_map_triage.csv', index=False)
    counts = m.reconciliation.value_counts().to_dict()
    progress = m[m.reconciliation.isin(['observed_agrees_with_forced', 'observed_supplies_unknown_order',
                                        'order_completed_from_one_observed_game_and_score'])][
        ['match_id', 'game_number', 'reconciliation', 'layer', 'source_url']].copy()
    progress['record_id'] = progress.match_id + ':' + progress.game_number.astype(str)
    progress['resolution_scope'] = 'observed_map_outcome_and_order_from_existing_layer;participants_draft_sides_times_still_unknown'
    progress['original_queue_row_changed'] = False
    progress.to_csv(OUT / 'repair_queue_progress.csv', index=False)
    summary = dict(created='2026-12-04', derived_rows=len(m), reconciliation=counts,
                   tasks_with_observed_outcome=len(progress), unlinked_observed_maps=len(unlinked),
                   unlinked_fixtures=sorted(unlinked.fixture_id.dropna().unique().tolist()),
                   aliases_used=S2_LABEL_ALIASES, training_admitted=0,
                   note='Original repair_queue.csv is unchanged; this progress file records which open tasks now have observed outcome/order evidence.')
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    print(json.dumps(summary, indent=1)); print(t.to_string(index=False))


if __name__ == '__main__':
    run()
