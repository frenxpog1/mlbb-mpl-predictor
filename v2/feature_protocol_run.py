"""Runner for notes/FEATURE_PROTOCOL_2026-12-04.md (one-at-a-time feature tests).

New file, December 4, 2026. Refuses to run if the protocol text changed after it was locked, and
refuses to overwrite earlier results. Writes only to v2/outputs/feature_protocol_2026-12-04/.
Run from the repository root: python3 v2/feature_protocol_run.py
"""
import hashlib
import json
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import pandas as pd

import candidate_bundle as cb
from merged_training import fit_predict, nll
from merged_training_round2 import K
from outcome_semantics import competitive_fixtures
from pipeline import metrics

V = Path(__file__).resolve().parent
OUT = V / 'outputs/feature_protocol_2026-12-04'
LOCK = OUT / 'protocol_lock.json'
BASE = ['map_elo_diff', 'residual_diff']
NEW = ['resid_volatility_diff', 'season_share_diff', 'recent_opp_strength_diff']
WINDOW, PSEUDO = 5, 6          # fixed in the protocol
ALPHA = .05 / len(NEW)         # Bonferroni for the fixture bootstrap
DEV = range(12, 18)


def protocol_features(fx):
    """The three protocol features, daily-frozen: a date's rows see only earlier dates."""
    fx = competitive_fixtures(fx, 'played_only')
    elo = defaultdict(lambda: 1500.)
    resid = defaultdict(lambda: deque(maxlen=WINDOW))
    opp = defaultdict(lambda: deque(maxlen=WINDOW))
    won, played = defaultdict(float), defaultdict(float)
    rows = []
    for _, day in fx.groupby('date', sort=True):
        season = int(day.season.iloc[0]); pending = []
        vol = lambda t: float(np.std(resid[t], ddof=1)) if len(resid[t]) >= 2 else 0.
        ssh = lambda t: (won[(t, season)] + PSEUDO / 2) / (played[(t, season)] + PSEUDO)
        ops = lambda t: float(np.mean(opp[t])) - 1500 if opp[t] else 0.
        for x in day.sort_values('canonical_key').itertuples():
            a, b = sorted([x.team_a_code, x.team_b_code])
            sa, sb = (x.score_a, x.score_b) if a == x.team_a_code else (x.score_b, x.score_a)
            rows.append(dict(match_id=x.canonical_key, resid_volatility_diff=vol(a) - vol(b),
                             season_share_diff=ssh(a) - ssh(b), recent_opp_strength_diff=ops(a) - ops(b)))
            exp = 1 / (1 + 10 ** ((elo[b] - elo[a]) / 400))
            pending.append((a, b, sa, sb, exp, elo[a], elo[b]))
        for a, b, sa, sb, exp, ea, eb in pending:
            share = sa / (sa + sb); d = K * (share - exp)
            elo[a] += d; elo[b] -= d
            resid[a].append(share - exp); resid[b].append((1 - share) - (1 - exp))
            opp[a].append(eb); opp[b].append(ea)
            for t, w in ((a, sa), (b, sb)):
                won[(t, season)] += w; played[(t, season)] += sa + sb
    return pd.DataFrame(rows)


def frame():
    fx, obs = cb.load()
    return cb.feature_frame(fx, obs).merge(protocol_features(fx), on='match_id', validate='1:1')


def walkforward(f, feats):
    out = []
    for s in range(12, 19):
        tr, te = f[f.season < s], f[f.season == s]
        out.append(pd.Series(fit_predict(tr, te, feats), index=te.index))
    return pd.concat(out)


def fixture_interval(delta, level, repeats=10000):
    rng = np.random.default_rng(42)
    d = rng.choice(delta, size=(repeats, len(delta)), replace=True).mean(axis=1)
    return [float(v) for v in np.quantile(d, [level / 2, 1 - level / 2])]


def season_interval(delta, season, repeats=10000):
    rng = np.random.default_rng(7); groups = [delta[season == s] for s in sorted(set(season))]
    d = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(repeats)]
    return [float(v) for v in np.quantile(d, [.025, .975])]


def compare(f, y, p_test, p_base, name, ref):
    rows = []
    for window, mask in [('S12-S17_dev', f.season <= 17), ('S18_diagnostic', f.season == 18)]:
        g = f[mask]; delta = nll(y[mask], p_test[mask]) - nll(y[mask], p_base[mask])
        seasons = g.season.to_numpy()
        per = {int(s): float(delta[seasons == s].mean()) for s in sorted(set(seasons))}
        m = metrics(y[mask], p_test[mask])
        rows.append(dict(model=name, compared_with=ref, window=window, n=int(mask.sum()), accuracy=m['accuracy'],
                         log_loss=m['log_loss'], brier=m['brier'], dlogloss=float(delta.mean()),
                         fixture_interval=fixture_interval(delta, ALPHA), fixture_level=1 - ALPHA,
                         season_block_interval=season_interval(delta, seasons) if len(per) > 1 else None,
                         seasons_better=sum(v < 0 for v in per.values()), per_season_dlogloss=per))
    return rows


def run():
    lock = json.loads(LOCK.read_text())
    if hashlib.sha256((V / lock['protocol']).read_bytes()).hexdigest() != lock['sha256']:
        raise SystemExit('Protocol text changed after locking; write a new dated protocol instead')
    if (OUT / 'results.json').exists():
        raise FileExistsError('Results already recorded under this protocol; they are not rerun or replaced')
    f = frame().reset_index(drop=True); ev = f[f.season >= 12].index
    y = f.loc[ev, 'target'].to_numpy(); e = f.loc[ev]
    p = {'base': walkforward(f, BASE).loc[ev].to_numpy(), 'rating_only': walkforward(f, ['elo_diff']).loc[ev].to_numpy()}
    rows = []
    for feat in NEW:
        p[feat] = walkforward(f, BASE + [feat]).loc[ev].to_numpy()
        rows += compare(e, y, p[feat], p['base'], f'base_plus_{feat}', 'base_map_share_residual')
    rows += compare(e, y, p['base'], p['rating_only'], 'base_map_share_residual', 'rating_only_reference')
    for r in rows:
        dev = r['window'] == 'S12-S17_dev' and r['compared_with'] == 'base_map_share_residual'
        r['passes_protocol'] = bool(r['dlogloss'] < 0 and r['fixture_interval'][1] < 0 and r['season_block_interval'][1] < 0
                                    and r['seasons_better'] >= 5) if dev else None
    corr = f.loc[f.season < 18, BASE + NEW + ['elo_diff']].corr().round(3)
    preds = e[['match_id', 'season', 'target']].assign(**{k: v for k, v in p.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    preds.to_csv(OUT / 'predictions.csv', index=False); corr.to_csv(OUT / 'feature_correlations.csv')
    f[['match_id', 'date', 'season'] + NEW].to_csv(OUT / 'protocol_features.csv', index=False)
    res = dict(protocol_sha256=lock['sha256'], locked_at_utc=lock['locked_at_utc'], rows=rows,
               passed=[r['model'] for r in rows if r['passes_protocol']],
               note='Retrospective screening on reused seasons. A pass only makes a feature eligible for a frozen prospective test.')
    with (OUT / 'results.json').open('x') as fh: fh.write(json.dumps(res, indent=1) + '\n')
    print(pd.DataFrame(rows)[['model', 'compared_with', 'window', 'accuracy', 'log_loss', 'dlogloss',
                              'fixture_interval', 'season_block_interval', 'seasons_better', 'passes_protocol']].to_string(index=False))
    print('passed:', res['passed'])


if __name__ == '__main__':
    run()
