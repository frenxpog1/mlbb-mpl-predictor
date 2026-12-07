"""Behavioral checks for merged_training.py. Run from repository root: python3 v2/merged_training_tests.py"""
import numpy as np
import pandas as pd
from merged_training import populations, build, extra_features, fit_predict, CUR, GROUPS, V
from pipeline import metrics
from merged_training_round2 import round2_features

OBS = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
POPS = populations()


def test_baseline_reproduced():
    # Archived baseline included an administrative award. Reproduce explicitly;
    # the played-only default is tested separately against physically deleting that row.
    f = build(POPS['frozen_s7_s18'], OBS,outcome_policy='legacy_reproduction')
    p = fit_predict(f[f.season < 18], f[f.season == 18], ['elo_diff'])
    ll = metrics(f[f.season == 18].target, p)['log_loss']
    assert abs(ll - 0.479505) < 1e-5, ll


def test_no_same_day_or_future_leakage():
    fx = POPS['frozen_s7_s18']
    full = extra_features(fx, OBS).set_index('match_id')
    rng = np.random.default_rng(0)
    for d in rng.choice(sorted(fx.date.unique())[20:], 8, replace=False):
        cut = fx[fx.date <= d].copy()
        # scramble every result on the cut-off day: its own features must not move
        today = cut.date == d
        cut.loc[today, ['score_a', 'score_b']] = cut.loc[today, ['score_b', 'score_a']].to_numpy()
        part = extra_features(cut, OBS[OBS.date < d]).set_index('match_id')
        keys = fx[fx.date == d].canonical_key
        cols = ['map_elo_diff', 'map_share_diff', 'hero_pool_diff', 'hero_coverage_diff']
        assert np.allclose(full.loc[keys, cols], part.loc[keys, cols]), d


def test_round2_no_same_day_or_future_leakage():
    fx = POPS['frozen_s7_s18']
    full = round2_features(fx).set_index('match_id')
    rng = np.random.default_rng(1)
    for d in rng.choice(sorted(fx.date.unique())[20:], 8, replace=False):
        cut = fx[fx.date <= d].copy(); today = cut.date == d
        cut.loc[today, ['score_a', 'score_b']] = cut.loc[today, ['score_b', 'score_a']].to_numpy()
        part = round2_features(cut).set_index('match_id')
        keys = fx[fx.date == d].canonical_key
        assert np.allclose(full.loc[keys], part.loc[keys]), d


def test_unlinked_observations_change_nothing():
    # Audit regression (2026-12-04): rows that do not link to an admitted fixture/date/team
    # must not reach hero-pool history, even when date and team match.
    fx = POPS['frozen_s7_s18']
    junk = pd.concat([OBS.iloc[[0]]] * 30, ignore_index=True)
    junk['source_fixture_id'] = '__unrelated_fixture__'; junk['hero'] = '__synthetic_hero__'
    clean = extra_features(fx, OBS)
    dirty = extra_features(fx, pd.concat([OBS, junk], ignore_index=True))
    pd.testing.assert_frame_equal(clean, dirty)


def test_hero_features_neutral_without_observations():
    f = extra_features(POPS['frozen_s7_s18'], OBS.iloc[:0])
    assert (f.hero_pool_diff == 0).all() and (f.hero_coverage_diff == 0).all()


def test_guess_rows_flagged_and_never_evaluated():
    m = POPS['merged_s5_s18_with_guesses']
    s5 = m[m.layer == 's5_score_review']
    assert len(s5) == len(pd.read_csv(V / 'outputs/continuation/s5_score_review.csv')) and s5['flags'].str.contains('GUESS_date').all()
    assert s5['flags'].str.contains('GUESS_name_variant').sum() > 0
    assert (m[m.season < 7].layer != 'frozen_baseline').all()


def test_mirror_symmetry():
    f = build(POPS['frozen_s7_s18'], OBS)
    tr, te = f[f.season < 18], f[f.season == 18]
    for feats in GROUPS.values():
        p = fit_predict(tr, te, feats)
        q = fit_predict(tr, te.assign(**{c: -te[c] for c in feats}), feats)
        assert np.allclose(p + q, 1)


if __name__ == '__main__':
    tests = [v for k, v in dict(globals()).items() if k.startswith('test_')]
    for t in tests:
        t(); print('PASS', t.__name__)
    print(f'{len(tests)} passed')
