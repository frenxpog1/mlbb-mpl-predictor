"""Round 2 (Dec 2, 2026): can anything beat the map-share Elo from round 1?

New file; writes only to v2/outputs/merged_training/round2/.

Pre-registered before any round-2 result was seen:
- Population: frozen S7-S18 history (round 1 showed extra S5/S6 history does not help on S12-S17).
- New reference: map_elo_only from round 1. The old rating_only is still reported.
- PASS rule for a candidate: pooled S12-S17 log loss lower than map_elo_only, with the
  fixture-bootstrap 95% interval below zero AND improvement in at least 5 of 6 seasons.
  S18 is shown but never used to decide.
- No hyperparameter search. Every constant below is fixed in advance.
"""
from collections import defaultdict, deque
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from pipeline import metrics, write_json
from merged_training import (V, CUR, populations, build, fit_predict, nll, boot)
from outcome_semantics import competitive_fixtures

OUT = V / 'outputs/merged_training/round2'
K = 24
RESID_N = 5          # last five series for over/under-performance
SEASON_REGRESS = .25 # pull a quarter of the way back to 1500 at each new season
SHUFFLES = 20

FORM = ['winrate_diff', 'form_diff', 'experience_diff']
GROUPS = {
    'rating_only': ['elo_diff'],
    'map_elo_only': ['map_elo_diff'],
    'map_plus_form': ['map_elo_diff'] + FORM,
    'map_plus_residual': ['map_elo_diff', 'residual_diff'],
    'map_plus_h2h': ['map_elo_diff', 'h2h_advantage'],
    'map_plus_rest': ['map_elo_diff', 'rest_diff'],
    'map_plus_uncertainty': ['map_elo_diff', 'experience_diff', 'new_season_diff'],
    'map_elo_season_regress': ['map_elo_regress_diff'],
    'map_plus_all_logistic': ['map_elo_diff', 'residual_diff', 'h2h_advantage', 'rest_diff'] + FORM,
}
BOOST = {'map_plus_all_boosting': GROUPS['map_plus_all_logistic']}


def round2_features(fixtures,outcome_policy='played_only'):
    """Residual form and season-regressed map Elo; same daily-frozen chronology."""
    fixtures = competitive_fixtures(fixtures,outcome_policy)
    elo = defaultdict(lambda: 1500.); reg = defaultdict(lambda: 1500.)
    resid = defaultdict(lambda: deque(maxlen=RESID_N))
    season_games = defaultdict(int); last_season = {}
    rows = []
    for date, day in fixtures.groupby('date', sort=True):
        season = int(day.season.iloc[0])
        for t in list(reg):
            if last_season.get(t) is not None and last_season[t] < season:
                reg[t] = 1500 + (1 - SEASON_REGRESS) * (reg[t] - 1500); last_season[t] = season
        pending = []
        for x in day.sort_values('canonical_key').itertuples():
            a, b = sorted([x.team_a_code, x.team_b_code])
            sa, sb = (x.score_a, x.score_b) if a == x.team_a_code else (x.score_b, x.score_a)
            r = lambda t: np.mean(resid[t]) if resid[t] else 0.
            ns = lambda t: 1. / (1 + season_games[(t, season)])
            rows.append(dict(match_id=x.canonical_key, residual_diff=r(a) - r(b),
                             new_season_diff=ns(a) - ns(b), map_elo_regress_diff=reg[a] - reg[b]))
            exp = 1 / (1 + 10 ** ((elo[b] - elo[a]) / 400))
            expr = 1 / (1 + 10 ** ((reg[b] - reg[a]) / 400))
            share = sa / (sa + sb)
            pending.append((a, b, share, exp, expr))
        for a, b, share, exp, expr in pending:
            d, dr = K * (share - exp), K * (share - expr)
            elo[a] += d; elo[b] -= d; reg[a] += dr; reg[b] -= dr
            resid[a].append(share - exp); resid[b].append((1 - share) - (1 - exp))
            for t in (a, b):
                season_games[(t, season)] += 1; last_season.setdefault(t, season)
    return pd.DataFrame(rows)


def boost_predict(train, test, feats, seed=0):
    X = train[feats]; aug = pd.concat([X, -X], ignore_index=True)
    y = np.r_[train.target, 1 - train.target]
    m = HistGradientBoostingClassifier(max_depth=2, learning_rate=.05, max_iter=150,
                                       min_samples_leaf=30, l2_regularization=1., random_state=seed)
    m.fit(aug, y)
    # average both perspectives so the forecast is symmetric
    return (m.predict_proba(test[feats])[:, 1] + 1 - m.predict_proba(-test[feats])[:, 1]) / 2


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
    fixtures = populations()['frozen_s7_s18']
    frame = build(fixtures, obs).merge(round2_features(fixtures), on='match_id', validate='1:1')
    frame.drop(columns=['flags']).to_csv(OUT / 'features.csv', index=False)
    preds, scores = [], []
    for season in range(12, 19):
        train, test = frame[frame.season < season], frame[frame.season == season]
        z = test[['match_id', 'season', 'target']].copy()
        for name, feats in GROUPS.items():
            z[name] = fit_predict(train, test, feats)
        for name, feats in BOOST.items():
            z[name] = boost_predict(train, test, feats)
        for name in list(GROUPS) + list(BOOST):
            scores.append(dict(season=season, model=name, **metrics(test.target, z[name])))
        preds.append(z)
    pred = pd.concat(preds, ignore_index=True)
    pd.DataFrame(scores).to_csv(OUT / 'metrics_by_season.csv', index=False)
    pred.to_csv(OUT / 'predictions.csv', index=False)

    rows = []
    for name in list(GROUPS) + list(BOOST):
        for ref in ['map_elo_only', 'rating_only']:
            for window, mask in [('S12-S17_dev', pred.season <= 17), ('S18_diagnostic', pred.season == 18)]:
                q = pred[mask]; delta = nll(q.target, q[name]) - nll(q.target, q[ref])
                lo, hi = boot(delta)
                better = int(sum(nll(g.target, g[name]).mean() < nll(g.target, g[ref]).mean() for _, g in q.groupby('season')))
                m = metrics(q.target, q[name])
                rows.append(dict(model=name, reference=ref, window=window, accuracy=m['accuracy'], log_loss=m['log_loss'],
                                 brier=m['brier'], dlogloss=float(delta.mean()), boot95_lo=lo, boot95_hi=hi, seasons_better=better))
    summ = pd.DataFrame(rows)
    dev = summ[(summ.reference == 'map_elo_only') & (summ.window == 'S12-S17_dev')]
    summ['passes_rule'] = summ.model.map(dict(zip(dev.model, (dev.boot95_hi < 0) & (dev.seasons_better >= 5))))
    summ.to_csv(OUT / 'summary.csv', index=False)

    # Shuffled-label control for the round-1 winner: training labels permuted within season.
    rng = np.random.default_rng(7); ctrl = []
    for rep in range(SHUFFLES):
        ps = []
        for season in range(12, 18):
            train, test = frame[frame.season < season].copy(), frame[frame.season == season]
            train['target'] = train.groupby('season').target.transform(lambda s: rng.permutation(s.to_numpy()))
            ps.append(pd.Series(fit_predict(train, test, ['map_elo_diff']), index=test.index))
        p = pd.concat(ps); y = frame.loc[p.index, 'target']
        ctrl.append(dict(repeat=rep, **metrics(y, p)))
    ctrl = pd.DataFrame(ctrl); ctrl.to_csv(OUT / 'shuffled_label_control.csv', index=False)
    write_json(OUT / 'manifest.json', dict(created='2026-12-02', script='v2/merged_training_round2.py',
        outcome_policy='played_only_known_no_play_awards_excluded',
        groups=GROUPS, boosting=BOOST, k=K, resid_n=RESID_N, season_regress=SEASON_REGRESS, shuffles=SHUFFLES,
        pass_rule='S12-S17 dlogloss vs map_elo_only: bootstrap 95% upper < 0 and >=5/6 seasons better'))
    print(summ[summ.reference == 'map_elo_only'].to_string(index=False))
    print(ctrl[['accuracy', 'log_loss']].describe().loc[['mean', 'min', 'max']])


if __name__ == '__main__':
    run()
