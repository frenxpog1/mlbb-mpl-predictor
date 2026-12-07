"""Fixed-candidate sensitivity to a data-semantics correction; no model selection."""
import hashlib
import json
from pathlib import Path
from bs4 import BeautifulSoup
import numpy as np
import pandas as pd
from merged_training import V, CUR, populations, build, fit_predict
from merged_training_round2 import round2_features
from pipeline import metrics

OUT = V / 'outputs/administrative_results_2026-12-04'
E = V / 'data/evidence/administrative_results_2026-12-04'


def run():
    protected = [V.parent / 'csv_data/matches.csv', V.parent / 'csv_data/games.csv',
                 CUR / 'verified_series.csv', CUR / 'verified_series_extended.csv', CUR / 'player_hero_observations.csv']
    protected += list((V / 'outputs').rglob('*.pkl'))
    for directory in [V / 'outputs/merged_training', V / 'outputs/merged_training/round2']:
        protected += [directory / n for n in ['predictions.csv', 'metrics_by_season.csv', 'summary.csv'] if (directory / n).exists()]
    hashes = lambda: {str(p.relative_to(V.parent)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    before = hashes()
    anchors = [('source_1.html', 'win via default', 'March 13, 2022'),
               ('source_2.html', 'gained an automatic 2-0 win via default', 'March 13, 2022'),
               ('source_3.html', 'win via default', '14 Mar 2022')]
    for name, anchor, day in anchors:
        text = BeautifulSoup((E / name).read_text(), 'html.parser').get_text(' ', strip=True)
        if anchor not in text or day not in text: raise ValueError('Administrative source anchor missing')
    fx = populations()['frozen_s7_s18']
    obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
    frames = {policy: build(fx, obs, outcome_policy=policy).merge(round2_features(fx, outcome_policy=policy), on='match_id', validate='1:1')
              for policy in ['legacy_reproduction', 'played_only']}
    predictions, summaries = [], []
    for season in range(12, 19):
        rows = None
        for policy, frame in frames.items():
            tr, te = frame[frame.season < season], frame[frame.season == season]
            p = fit_predict(tr, te, ['map_elo_diff', 'residual_diff'])
            if rows is None: rows = te[['match_id', 'season', 'target']].copy()
            if rows.match_id.tolist() != te.match_id.tolist(): raise ValueError('Evaluation fixtures changed')
            rows[policy] = p
            summaries.append(dict(season=season, outcome_policy=policy, train_rows=len(tr), **metrics(te.target, p)))
        predictions.append(rows)
    pred = pd.concat(predictions, ignore_index=True)
    pred.to_csv(OUT / 'fixed_candidate_predictions.csv', index=False)
    pd.DataFrame(summaries).to_csv(OUT / 'fixed_candidate_metrics.csv', index=False)
    summary = dict(purpose='fixed_existing_candidate_data_correction_sensitivity_not_selection',
                   candidate=['map_elo_diff', 'residual_diff'], historical_rows={p: len(f) for p, f in frames.items()},
                   eval_rows=len(pred), max_probability_change=float(np.max(np.abs(pred.played_only-pred.legacy_reproduction))),
                   changed_winner_calls=int(((pred.played_only>=.5)!=(pred.legacy_reproduction>=.5)).sum()),
                   protected_unchanged=hashes()==before, protected_sha256=before,
                   source_capture_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in E.iterdir() if p.is_file()},
                   limits='No hyperparameters or candidate selected. S12-S17 are reused development; S18 is reused diagnostic. Historical metric/prediction files and saved bundles remain unchanged. Corrected code/data fingerprints require retraining before using a saved forecasting bundle.')
    assert summary['protected_unchanged']
    (OUT / 'manifest.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: val for k, val in summary.items() if not k.endswith('sha256')}, indent=2))


if __name__ == '__main__': run()
