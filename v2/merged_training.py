"""First merged pre-series training set and fixed feature comparison (Dec 2, 2026).

New file; reads existing layers and writes only to v2/outputs/merged_training/.
It does not change any raw, curated, frozen or model-bundle file.

Design decisions fixed BEFORE looking at any result (see MERGED_TRAINING.md):
- Evaluation fixtures are the same 64-per-season S12-S18 fixtures as series_research.py.
- Same model: C=0.2 logistic, standardized, mirrored, no intercept, no search.
- Primary verdict uses pooled S12-S17 log loss (development seasons). S18 is reported
  as a reused diagnostic only, so nothing is selected on S18.
- Every guessed link or uncertain row carries an explicit flag column.
"""
from collections import defaultdict, deque
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from pipeline import ROOT, metrics, write_json
from series_research import build_features, linked_observations
from evidence_quality import complete_hero_history
from outcome_semantics import competitive_fixtures, ADMIN

V = ROOT / 'v2'
CUR = V / 'data/curated'
OUT = V / 'outputs/merged_training'
K = 24
HERO_WINDOW = 30   # last 30 hero picks, about six maps
HERO_MIN = 10      # fewer observed picks than this counts as "not covered"

# S5 team-name links into S6 codes. Exact = identical display name in the S6 file.
# Guess = name variant judged to be the same organisation; NOT a verified identity.
S5_LINKS = {
    'BSB': ('bsb', 'exact_display_name'),
    'Execration': ('exe', 'exact_display_name'),
    'ONIC PH': ('onic', 'exact_display_name'),
    'Blacklist International': ('blck', 'GUESS_name_variant'),
    'Bren Esports': ('bren', 'GUESS_name_variant'),
    'SGD Omega': ('omg', 'GUESS_name_variant'),
    # Added 2026-12-04 for the two rows appended by the gap-fill pass.
    'Blacklist Intl.': ('blck', 'exact_display_name'),   # identical to the S6 display name
}
# Spelling variants inside S5 itself, resolved before linking. Flagged as guesses.
S5_ALIASES = {'STI e-Olympians': 'STI'}

GROUPS = {
    'rating_only': ['elo_diff'],
    'plus_form': ['elo_diff', 'winrate_diff', 'form_diff', 'experience_diff'],
    'map_elo_only': ['map_elo_diff'],
    'plus_map_elo': ['elo_diff', 'map_elo_diff'],
    'plus_map_share': ['elo_diff', 'map_share_diff'],
    'plus_hero_pool_exploratory': ['elo_diff', 'hero_pool_diff', 'hero_coverage_diff'],
}


def s5_rows():
    d = pd.read_csv(V / 'outputs/continuation/s5_score_review.csv')
    rows = []
    for x in d.itertuples():
        def code(name):
            if name in S5_ALIASES:
                code_, _ = code(S5_ALIASES[name])
                return (code_, 'GUESS_s5_spelling_alias')
            if name in S5_LINKS:
                return S5_LINKS[name]
            return ('s5_' + name.lower().replace(' ', '_'), 'season_scoped_no_link')
        (a, la), (b, lb) = code(x.source_team_a), code(x.source_team_b)
        rows.append(dict(season=5, date=x.legacy_date, team_a_code=a, team_b_code=b,
            team_a_name=x.source_team_a, team_b_name=x.source_team_b,
            score_a=int(x.source_score_a), score_b=int(x.source_score_b),
            source_fixture_id=x.evidence_id, source_url=x.source_url,
            verification=x.verification, canonical_key=f's5|{x.evidence_id}',
            layer='s5_score_review', admission='corroboration_only',
            flags=';'.join(sorted({'GUESS_date_is_legacy_not_certified'} |
                                  {f'{n}:{l}' for n, l in [(x.source_team_a, la), (x.source_team_b, lb)] if l != 'exact_display_name'}))))
    return pd.DataFrame(rows)


def populations():
    frozen = pd.read_csv(CUR / 'verified_series.csv')
    ext = pd.read_csv(CUR / 'verified_series_extended.csv')
    frozen = frozen.assign(layer='frozen_baseline', admission='retained_existing_baseline', flags='')
    s6 = ext[~ext.canonical_key.isin(frozen.canonical_key)].copy()
    resolved = set(pd.read_csv(CUR / 's6_source_conflicts.csv').source_fixture_id)
    s6 = s6.assign(layer='s6_extended', admission='review_required',
                   flags=np.where(s6.source_fixture_id.isin(resolved), 'score_from_contemporary_report_not_archive', ''))
    s5 = s5_rows()
    cols = list(frozen.columns)
    return {
        'frozen_s7_s18': frozen,
        'merged_s6_s18': pd.concat([s6[cols], frozen], ignore_index=True),
        'merged_s5_s18_with_guesses': pd.concat([s5.reindex(columns=cols), s6[cols], frozen], ignore_index=True),
    }


def extra_features(fixtures, obs, hero_policy='complete_maps', outcome_policy='played_only'):
    """Map-margin and hero-pool features. Same daily-frozen chronology as build_features."""
    fixtures = competitive_fixtures(fixtures, outcome_policy)
    elo = defaultdict(lambda: 1500.)
    maps = defaultdict(lambda: [0, 0])          # won, played
    picks = defaultdict(lambda: deque(maxlen=HERO_WINDOW))
    # Same linkage contract as build_features: fixture, date and team must match an admitted fixture.
    obs = linked_observations(fixtures, obs)
    if hero_policy=='complete_maps':
        obs = complete_hero_history(fixtures, obs)
    elif hero_policy=='legacy_reproduction':
        # Explicit opt-in only for reproducing the archived exploratory ablation.
        obs = obs[~((obs.source_fixture_id == 'tnc-twis-20260418') & (obs.game_number == 1))]
        obs = obs[obs.hero.astype(str).str.strip() != '']
    else:raise ValueError('Unknown hero-evidence policy')
    rows = []
    for date, day in fixtures.groupby('date', sort=True):
        pending = []
        for x in day.sort_values('canonical_key').itertuples():
            a, b = sorted([x.team_a_code, x.team_b_code])
            sa, sb = (x.score_a, x.score_b) if a == x.team_a_code else (x.score_b, x.score_a)
            share = lambda t: (maps[t][0] + 2) / (maps[t][1] + 4)
            def pool(t):
                p = picks[t]
                return (len(set(p)) / len(p), 1) if len(p) >= HERO_MIN else (0.5, 0)
            (pa, ca), (pb, cb) = pool(a), pool(b)
            rows.append(dict(match_id=x.canonical_key, map_elo_diff=elo[a] - elo[b],
                             map_share_diff=share(a) - share(b),
                             hero_pool_diff=pa - pb, hero_coverage_diff=ca - cb,
                             hero_obs_both=int(ca and cb)))
            exp = 1 / (1 + 10 ** ((elo[b] - elo[a]) / 400))
            pending.append((a, b, int(sa), int(sb), K * (sa / (sa + sb) - exp)))
        for a, b, sa, sb, d in pending:
            elo[a] += d; elo[b] -= d
            maps[a][0] += sa; maps[a][1] += sa + sb
            maps[b][0] += sb; maps[b][1] += sa + sb
        for (team, fid, g), h in obs[obs.date == date].groupby(['team_code', 'source_fixture_id', 'game_number']):
            picks[team].extend(h.hero.str.casefold())
    return pd.DataFrame(rows)


def build(fixtures, obs, hero_policy='complete_maps', outcome_policy='played_only'):
    fixtures = competitive_fixtures(fixtures, outcome_policy)
    base = build_features(fixtures.drop(columns=['layer', 'admission', 'flags']), obs,outcome_policy=outcome_policy)
    extra = extra_features(fixtures, obs,hero_policy=hero_policy,outcome_policy=outcome_policy)
    meta = fixtures[['canonical_key', 'layer', 'admission', 'flags', 'source_fixture_id', 'score_a', 'score_b']]
    return base.merge(extra, on='match_id', validate='1:1').merge(
        meta.rename(columns={'canonical_key': 'match_id'}), on='match_id', validate='1:1')


def fit_predict(train, test, feats):
    X = train[feats]; aug = pd.concat([X, -X], ignore_index=True)
    y = np.r_[train.target, 1 - train.target]
    m = make_pipeline(StandardScaler(), LogisticRegression(C=.2, fit_intercept=False, max_iter=2000))
    m.fit(aug, y)
    return m.predict_proba(test[feats])[:, 1]


def nll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); y = np.asarray(y)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def boot(delta, repeats=5000):
    rng = np.random.default_rng(42)
    d = rng.choice(delta, size=(repeats, len(delta)), replace=True).mean(axis=1)
    return [float(v) for v in np.quantile(d, [.025, .975])]


def layer_ledger():
    n = lambda path: len(pd.read_csv(path))
    s6 = len(set(pd.read_csv(CUR / 'verified_series_extended.csv').canonical_key)
             - set(pd.read_csv(CUR / 'verified_series.csv').canonical_key))
    return pd.DataFrame([
        dict(layer='verified_series.csv', rows=n(CUR / 'verified_series.csv'), used='played-series subset of frozen S7-S18', reason='known no-play default award excluded from competitive history; original file retained'),
        dict(layer='administrative_series_results.csv', rows=n(ADMIN), used='exclusion policy only', reason='standings award retained as a fact, not two played maps'),
        dict(layer='verified_series_extended.csv (S6 rows)', rows=s6, used='yes, history only (never an evaluation fixture)', reason='review_required; 6 scores come from contemporary reports'),
        dict(layer='s5_score_review.csv', rows=n(V / 'outputs/continuation/s5_score_review.csv'), used='only in merged_s5_s18_with_guesses, history only', reason='dates are legacy, not certified; name-variant links and one S5 spelling alias are flagged guesses'),
        dict(layer='player_hero_observations.csv', rows=n(CUR / 'player_hero_observations.csv'), used='complete post-game maps only, after each date ends', reason='Requires linked fixture/date/team, ten unique players/heroes and usable sources; whole incomplete or disputed maps excluded; not upcoming-roster certification'),
        dict(layer='map_results.csv', rows=n(CUR / 'map_results.csv'), used='no', reason='S17-S18 map winners only add game order; counts already in series scores'),
        dict(layer='s2_primary_playoff_series.csv', rows=n(CUR / 's2_primary_playoff_series.csv'), used='no', reason='season-scoped team keys, two-year gap to S5, no identity link'),
        dict(layer='s4_final_series_observation.csv', rows=n(CUR / 's4_final_series_observation.csv'), used='no', reason='quarantined; legacy round unresolved'),
        dict(layer='patches/tournament_assignments.csv', rows=n(V / 'data/patches/tournament_assignments.csv'), used='no', reason='no confirmed patch assignments'),
    ])


def write_dataset(frame=None):
    """Write the merged set and layer ledger. No model is fitted here."""
    OUT.mkdir(exist_ok=True)
    if frame is None:
        obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
        frame = build(populations()['merged_s5_s18_with_guesses'], obs)
    frame.to_csv(OUT / 'merged_training_set.csv', index=False)
    layer_ledger().to_csv(OUT / 'layer_ledger.csv', index=False)
    dependencies=[V/'merged_training.py',V/'evidence_quality.py',V/'series_research.py',V/'outcome_semantics.py',ADMIN,
                  CUR/'verified_series.csv',CUR/'verified_series_extended.csv',CUR/'player_hero_observations.csv',
                  CUR/'draft_reconciliation.csv',V/'outputs/continuation/s5_score_review.csv']
    write_json(OUT/'dataset_manifest.json',dict(hero_evidence_policy='complete_post_game_maps_v1',outcome_policy='played_only_known_no_play_awards_excluded',series_rows=len(frame),
        model_fit_performed_by_this_write=False,sha256={str(p.relative_to(V)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies},
        archived_metrics_scope='Existing metric/prediction files retain their original evidence policy; dataset-only refresh does not recompute them.'))
    return frame


def run():
    OUT.mkdir(exist_ok=True)
    obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
    eval_keys = set(pd.read_csv(CUR / 'verified_series.csv').query('season>=12').canonical_key)
    scores, preds, frames = [], [], {}
    for pop, fixtures in populations().items():
        frame = build(fixtures, obs); frames[pop] = frame
        for season in range(12, 19):
            train = frame[frame.season < season]
            test = frame[(frame.season == season) & frame.match_id.isin(eval_keys)]
            assert len(test) == 64 and train.date.max() < test.date.min()
            z = test[['match_id', 'season', 'target']].assign(population=pop)
            for name, feats in GROUPS.items():
                z[name] = fit_predict(train, test, feats)
                scores.append(dict(population=pop, season=season, model=name, **metrics(test.target, z[name])))
            preds.append(z)
    write_dataset(frames['merged_s5_s18_with_guesses'])
    res = pd.DataFrame(scores); pred = pd.concat(preds, ignore_index=True)
    res.to_csv(OUT / 'metrics_by_season.csv', index=False); pred.to_csv(OUT / 'predictions.csv', index=False)

    ref = pred[pred.population == 'frozen_s7_s18'].set_index('match_id').rating_only
    summary = []
    for (pop, name), _ in res.groupby(['population', 'model']):
        p = pred[pred.population == pop].set_index('match_id')
        for window, mask in [('S12-S17_dev', p.season <= 17), ('S18_diagnostic', p.season == 18), ('S12-S18_all', p.season >= 12)]:
            q = p[mask]
            delta = nll(q.target, q[name]) - nll(q.target, ref.loc[q.index])
            m = metrics(q.target, q[name])
            lo, hi = boot(delta)
            summary.append(dict(population=pop, model=name, window=window, n=m['n'], accuracy=m['accuracy'],
                                log_loss=m['log_loss'], brier=m['brier'], dlogloss_vs_frozen_rating=float(delta.mean()),
                                boot95_lo=lo, boot95_hi=hi,
                                seasons_better=int(sum(
                                    nll(g.target, g[name]).mean() < nll(g.target, ref.loc[g.index]).mean()
                                    for _, g in q.groupby('season')))))
    summ = pd.DataFrame(summary); summ.to_csv(OUT / 'summary.csv', index=False)

    write_json(OUT / 'manifest.json', dict(created='2026-12-02', script='v2/merged_training.py',
        groups=GROUPS, k=K, hero_window=HERO_WINDOW, hero_min=HERO_MIN, s5_links=S5_LINKS,
        hero_evidence_policy='complete_post_game_maps_v1',
        outcome_policy='played_only_known_no_play_awards_excluded',
        primary_window='S12-S17_dev', reference='frozen_s7_s18 rating_only'))
    print(summ.to_string(index=False))


if __name__ == '__main__':
    import sys
    # --dataset-only rebuilds the merged set and ledger without refitting or reselecting models.
    write_dataset() if '--dataset-only' in sys.argv else run()
