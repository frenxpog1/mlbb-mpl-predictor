"""Verify the corrected saved baseline and evaluate fixed historical splits separately."""
import contextlib
import hashlib
import io
import json
import pickle
from types import SimpleNamespace

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import series_forecast as sf
from series_research import build_features
from pipeline import metrics

OUT=sf.V/'outputs/baseline_retraining_2026-12-04'


def fit(frame):
    model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,fit_intercept=False,max_iter=2000,random_state=0))
    x=frame[['elo_diff']]
    model.fit(pd.concat([x,-x],ignore_index=True),np.r_[frame.target,1-frame.target])
    return model


def run():
    fixtures,obs=sf.load_data()
    frame=build_features(fixtures,obs)
    bundle=pickle.loads(sf.BUNDLE.read_bytes())
    meta=bundle['metadata'];saved=bundle['model'];fresh=fit(frame)
    artifact=sf.BUNDLE.parent/'training_features.csv'
    recreated=frame[['match_id','date','season','a','b','target','elo_diff']].to_csv(index=False).encode()
    if hashlib.sha256(recreated).hexdigest()!=meta['training_features_sha256'] or sf.sha(artifact)!=meta['training_features_sha256']:
        raise ValueError('Saved training membership/features differ from reconstruction')
    if sf.snapshot_hash()!=meta['data_snapshot_sha256'] or any(sf.sha(sf.V/name)!=value for name,value in meta['code_sha256'].items()):
        raise ValueError('Saved bundle dependencies differ')
    if len(frame)!=meta['training_series'] or meta['training_series']!=778:
        raise ValueError('Wrong corrected training population')
    p=saved.predict_proba(frame[['elo_diff']])[:,1]
    q=fresh.predict_proba(frame[['elo_diff']])[:,1]
    delta=float(np.max(np.abs(p-q)))
    if delta>1e-12:raise ValueError('Fresh fit differs from saved fit')
    # Exercise the public inference path, including its fingerprint checks, without recording.
    teams=sorted(set(fixtures[fixtures.season==18].team_a_code)|set(fixtures[fixtures.season==18].team_b_code))
    check=[]
    for a,b in [teams[:2],teams[:2][::-1]]:
        args=SimpleNamespace(team_a=a,team_b=b,event_start='2027-01-01T12:00:00+08:00',record=False,source_url=None)
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):sf.scenario(args)
        result=json.loads(stream.getvalue());check.append(result)
        if result['prospective_recorded'] or not result['hypothetical_scenario']:raise ValueError('Synthetic check recorded as real')
    mirror_error=abs(sum(r['probability_team_a'] for r in check)-1)
    if mirror_error>1e-12:raise ValueError('Inference orientation failed')
    # These fits only use earlier seasons; final full-history fit is never scored as a test.
    legacy=build_features(fixtures,obs,outcome_policy='legacy_reproduction')
    rows=[]
    for season in range(12,19):
        current=None
        for policy,features in [('legacy_reproduction',legacy),('played_only',frame)]:
            train=features[features.season<season];test=features[features.season==season]
            if len(test)!=64 or train.date.max()>=test.date.min():raise ValueError('Historical split changed')
            if current is None:current=test[['match_id','season','target']].copy()
            if current.match_id.tolist()!=test.match_id.tolist():raise ValueError('Different evaluation fixtures')
            current[policy]=fit(train).predict_proba(test[['elo_diff']])[:,1]
        rows.append(current)
    pred=pd.concat(rows,ignore_index=True)
    pred.to_csv(OUT/'walkforward_predictions.csv',index=False)
    scores=[]
    for policy in ['legacy_reproduction','played_only']:
        for name,part in [('S12-S17_reused_development',pred[pred.season<=17]),('S18_reused_diagnostic',pred[pred.season==18])]:
            scores.append(dict(outcome_policy=policy,window=name,**metrics(part.target,part[policy])))
    pd.DataFrame(scores).to_csv(OUT/'walkforward_metrics.csv',index=False)
    before=json.loads((OUT/'protected_before.json').read_text())
    changed=[name for name,value in before.items() if hashlib.sha256((sf.V.parent/name).read_bytes()).hexdigest()!=value]
    if changed:raise ValueError('Protected existing files changed: '+', '.join(changed))
    summary=dict(model_version=meta['model_version'],bundle=str(sf.BUNDLE.relative_to(sf.V)),
                 model_sha256=sf.sha(sf.BUNDLE),source_series=len(fixtures),training_series=len(frame),
                 excluded_series_keys=meta['excluded_series_keys'],fresh_fit_max_prediction_difference=delta,
                 public_inference_checks=2,orientation_probability_sum_error=mirror_error,
                 evaluation_rows=len(pred),walkforward_metrics=scores,
                 protected_existing_files=len(before),protected_existing_files_unchanged=True,
                 real_forecast_ledger_rows=len(sf.read_ledger(sf.FORECASTS,sf.FIELDS)),
                 scope='Versioned corrected rating reference baseline, not the separately selected map-share Elo plus residual candidate. Same fixed C=0.2; no model selection, no untouched test, no prospective accuracy claim. Synthetic inference checks never enter the real ledger.')
    (OUT/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':run()
