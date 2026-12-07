"""Versioned, fingerprinted bundle for the fixed map-share Elo + five-series residual candidate.

Created December 4, 2026. This is a SEPARATE research candidate, not the default reference model
(rating_played_only_v1_2026-12-04). Nothing here is selected or tuned: the feature pair, C=0.2 and the
mirrored logistic setup were fixed in round 2 on S12-S17. No prospective validation is claimed.

Commands (from the repository root):
  python3 v2/candidate_bundle.py train      # refuses to overwrite an existing version
  python3 v2/candidate_bundle.py verify     # fingerprint, refit and historical-parity checks
  python3 v2/candidate_bundle.py scenario --team-a tlph --team-b rora   # hypothetical only, never logged
"""
import argparse
import datetime
import hashlib
import json
import pickle
import platform
import shutil
import sys
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from merged_training import CUR, build, populations
from merged_training_round2 import K, RESID_N, round2_features
from outcome_semantics import competitive_fixtures
from pipeline import metrics

V = Path(__file__).resolve().parent
MODEL_VERSION = 'map_share_residual_v1_2026-12-04'
DIR = V / 'outputs/series_research/models' / MODEL_VERSION
BUNDLE = DIR / 'series_model_bundle.pkl'
FEATURES = ['map_elo_diff', 'residual_diff']
SETTINGS = dict(C=.2, fit_intercept=False, max_iter=2000, random_state=0, solver='lbfgs', mirror_augmentation=True)
CODE_FILES = ['candidate_bundle.py', 'merged_training.py', 'merged_training_round2.py', 'series_research.py',
              'outcome_semantics.py', 'input_validation.py', 'pipeline.py']
INPUTS = ['verified_series.csv', 'player_hero_observations.csv', 'administrative_series_results.csv']
REFERENCE_PREDICTIONS = V / 'outputs/administrative_results_2026-12-04/fixed_candidate_predictions.csv'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot_hash(): return hashlib.sha256(''.join(sha(CUR / n) for n in INPUTS).encode()).hexdigest()


def code_hashes(): return {n: sha(V / n) for n in CODE_FILES}


def load():
    fx = populations()['frozen_s7_s18']
    obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
    return fx, obs


def feature_frame(fx, obs):
    return build(fx, obs, outcome_policy='played_only').merge(
        round2_features(fx, outcome_policy='played_only'), on='match_id', validate='1:1')


def make_model():
    s = {k: v for k, v in SETTINGS.items() if k != 'mirror_augmentation'}
    return make_pipeline(StandardScaler(), LogisticRegression(**s))


def fit(frame):
    x = frame[FEATURES]
    m = make_model(); m.fit(pd.concat([x, -x], ignore_index=True), np.r_[frame.target, 1 - frame.target])
    return m


def end_state(fx):
    """Team map-share Elo and last-five residuals after ALL completed history.

    Mirrors the update rules in merged_training.extra_features and merged_training_round2.round2_features.
    test_end_state_matches_builders checks that it reproduces their next-day feature values.
    """
    fx = competitive_fixtures(fx, 'played_only')
    elo = defaultdict(lambda: 1500.); resid = defaultdict(lambda: deque(maxlen=RESID_N))
    for _, day in fx.groupby('date', sort=True):
        pending = []
        for x in day.sort_values('canonical_key').itertuples():
            a, b = sorted([x.team_a_code, x.team_b_code])
            sa, sb = (x.score_a, x.score_b) if a == x.team_a_code else (x.score_b, x.score_a)
            exp = 1 / (1 + 10 ** ((elo[b] - elo[a]) / 400))
            pending.append((a, b, sa / (sa + sb), exp))
        for a, b, share, exp in pending:
            d = K * (share - exp); elo[a] += d; elo[b] -= d
            resid[a].append(share - exp); resid[b].append((1 - share) - (1 - exp))
    return dict(elo=dict(elo), residual={t: (float(np.mean(v)) if v else 0.) for t, v in resid.items()})


def query_features(state, a, b):
    teams = set(state['elo'])
    if a == b or a not in teams or b not in teams: raise ValueError('Use two distinct known team codes')
    return pd.DataFrame([{'map_elo_diff': state['elo'][a] - state['elo'][b],
                          'residual_diff': state['residual'][a] - state['residual'][b]}])


def walkforward(frame):
    rows = []
    for season in range(12, 19):
        tr, te = frame[frame.season < season], frame[frame.season == season]
        z = te[['match_id', 'season', 'target']].copy(); z['p'] = fit(tr).predict_proba(te[FEATURES])[:, 1]
        rows.append(z)
    return pd.concat(rows, ignore_index=True)


def train():
    if DIR.exists() and any(DIR.iterdir()):
        raise FileExistsError(f'{MODEL_VERSION} already exists; choose a new version to preserve it')
    data_hash, code_hash = snapshot_hash(), code_hashes()
    fx, obs = load(); frame = feature_frame(fx, obs)
    model = fit(frame)
    feature_bytes = frame[['match_id', 'date', 'season', 'a', 'b', 'target'] + FEATURES].to_csv(index=False).encode()
    import sklearn, scipy
    meta = dict(task='pre_series_winner_research_candidate', model_version=MODEL_VERSION,
        status='research_candidate_not_default', reference_model='rating_played_only_v1_2026-12-04',
        features=FEATURES, model_settings=SETTINGS, k=K, residual_window_series=RESID_N,
        outcome_policy='played_only_known_no_play_awards_excluded', data_cutoff=str(fx.date.max()),
        training_series=len(frame), source_series=len(fx),
        excluded_series_keys=sorted(set(fx.canonical_key) - set(frame.match_id)),
        data_snapshot_sha256=data_hash, code_sha256=code_hash,
        training_features_sha256=hashlib.sha256(feature_bytes).hexdigest(),
        end_state=end_state(fx),
        created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        runtime=dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                     sklearn=sklearn.__version__, scipy=scipy.__version__),
        limitations='Fixed research candidate chosen on reused S12-S17 development seasons; S18 is a reused diagnostic. '
                    'Final fit uses all corrected history, so training-fit scores are not evidence of accuracy. '
                    'No roster, patch, side or draft input. Team-code continuity is assumed. No prospective validation.')
    if snapshot_hash() != data_hash or code_hashes() != code_hash:
        raise ValueError('Inputs changed during training; nothing saved')
    DIR.mkdir(parents=True, exist_ok=True); (DIR / 'inputs').mkdir(); (DIR / 'source').mkdir()
    with BUNDLE.open('xb') as f: f.write(pickle.dumps(dict(model=model, metadata=meta)))
    with (DIR / 'training_features.csv').open('xb') as f: f.write(feature_bytes)
    for n in INPUTS: shutil.copy2(CUR / n, DIR / 'inputs' / n)
    for n in CODE_FILES: shutil.copy2(V / n, DIR / 'source' / n)
    (DIR / 'requirements-observed.txt').write_text(
        ''.join(f'{k}=={meta["runtime"][k]}\n' for k in ['numpy', 'pandas', 'scipy']) +
        f'scikit-learn=={meta["runtime"]["sklearn"]}\n# Observed Python: {meta["runtime"]["python"]}\n')
    with (DIR / 'series_model_bundle.json').open('x') as f:
        f.write(json.dumps(dict(meta, model_sha256=sha(BUNDLE)), indent=2) + '\n')
    files = sorted(p for p in DIR.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json')
    (DIR / 'artifact_manifest.json').write_text(json.dumps({str(p.relative_to(DIR)): sha(p) for p in files}, indent=1) + '\n')
    print(json.dumps({k: v for k, v in meta.items() if k != 'end_state'}, indent=2))


def load_bundle():
    bundle = pickle.loads(BUNDLE.read_bytes()); meta = bundle['metadata']
    if meta['model_version'] != MODEL_VERSION: raise ValueError('Unexpected model version')
    if snapshot_hash() != meta['data_snapshot_sha256'] or code_hashes() != meta['code_sha256']:
        raise ValueError('Saved candidate dependencies differ; train a new version instead of loading this one')
    return bundle


def verify():
    manifest = json.loads((DIR / 'artifact_manifest.json').read_text())
    bad = [k for k, v in manifest.items() if sha(DIR / k) != v]
    if bad: raise ValueError(f'Artifact files changed: {bad}')
    bundle = load_bundle(); meta = bundle['metadata']
    fx, obs = load(); frame = feature_frame(fx, obs)
    fb = frame[['match_id', 'date', 'season', 'a', 'b', 'target'] + FEATURES].to_csv(index=False).encode()
    if hashlib.sha256(fb).hexdigest() != meta['training_features_sha256']: raise ValueError('Training features differ')
    saved = bundle['model'].predict_proba(frame[FEATURES])[:, 1]
    fresh = fit(frame).predict_proba(frame[FEATURES])[:, 1]
    state = end_state(fx)
    sym = []
    for a, b in [('tlph', 'rora'), ('onic', 'apbr'), ('tnc', 'twis')]:
        p = bundle['model'].predict_proba(query_features(state, a, b))[0, 1]
        q = bundle['model'].predict_proba(query_features(state, b, a))[0, 1]
        sym.append(abs(p + q - 1))
    wf = walkforward(frame); ref = pd.read_csv(REFERENCE_PREDICTIONS).set_index('match_id').loc[wf.match_id]
    out = dict(model_version=MODEL_VERSION, model_sha256=sha(BUNDLE), artifact_files_unchanged=True,
        refit_max_probability_difference=float(np.max(np.abs(saved - fresh))),
        orientation_max_sum_error=float(max(sym)),
        end_state_matches_saved=state == meta['end_state'],
        walkforward_vs_archived_fixed_candidate_max_difference=float(np.max(np.abs(wf.p.to_numpy() - ref.played_only.to_numpy()))),
        walkforward=[dict(window=w, **metrics(g.target, g.p)) for w, g in
                     [('S12-S17_reused_development', wf[wf.season <= 17]), ('S18_reused_diagnostic', wf[wf.season == 18])]],
        tolerances=dict(refit=1e-12, orientation=1e-12, walkforward=1e-12))
    ok = (out['refit_max_probability_difference'] <= 1e-12 and out['orientation_max_sum_error'] <= 1e-12
          and out['end_state_matches_saved'] and out['walkforward_vs_archived_fixed_candidate_max_difference'] <= 1e-12)
    out['all_checks_passed'] = bool(ok)
    print(json.dumps(out, indent=2))
    if not ok: raise SystemExit('Candidate verification FAILED')
    return out


def scenario(a, b):
    bundle = load_bundle(); x = query_features(bundle['metadata']['end_state'], a, b)
    p = float(bundle['model'].predict_proba(x)[0, 1])
    print(json.dumps(dict(model_version=MODEL_VERSION, status='hypothetical_scenario_not_logged',
        history_cutoff=bundle['metadata']['data_cutoff'], team_a=a, team_b=b, probability_a=p,
        inputs=x.iloc[0].to_dict(), missing_factors=['current roster', 'patch', 'side', 'draft']), indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('command', choices=['train', 'verify', 'scenario'])
    ap.add_argument('--team-a'); ap.add_argument('--team-b'); args = ap.parse_args()
    if args.command == 'train': train()
    elif args.command == 'verify': verify()
    else: scenario(args.team_a, args.team_b)
