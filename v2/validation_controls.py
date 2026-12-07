"""Dependence-aware uncertainty and isolated synthetic leakage/random-label controls."""
import argparse,json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from pipeline import ROOT,metrics,write_json
from recover_data import canonical
from series_research import build_features,GROUPS

OUT=ROOT/'v2/outputs/validation_controls'


def predict(train,test,features):
    x=train[features]
    model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,fit_intercept=False,max_iter=2000))
    model.fit(pd.concat([x,-x],ignore_index=True),np.r_[train.target,1-train.target])
    return model.predict_proba(test[features])[:,1]


def cluster_interval(frame,name,cluster,repeats=5000):
    y=frame.target.to_numpy();p=np.clip(frame[name].to_numpy(),1e-6,1-1e-6);q=np.clip(frame.rating_only.to_numpy(),1e-6,1-1e-6)
    frame=frame.copy();frame['delta']=-(y*np.log(p)+(1-y)*np.log(1-p))+(y*np.log(q)+(1-y)*np.log(1-q))
    groups=frame.groupby(cluster).delta.agg(['sum','count'])
    rng=np.random.default_rng(72);ix=rng.integers(0,len(groups),size=(repeats,len(groups)))
    draws=groups['sum'].to_numpy()[ix].sum(1)/groups['count'].to_numpy()[ix].sum(1)
    return dict(model=name,cluster=cluster,n=len(frame),clusters=len(groups),difference=float(frame.delta.mean()),
        lower=float(np.quantile(draws,.025)),upper=float(np.quantile(draws,.975)))


def shuffle_outcomes(fixtures,rng):
    synthetic=fixtures.copy()
    for season,group in fixtures.groupby('season'):
        original=[int((r.score_a>r.score_b)==(r.team_a_code<r.team_b_code)) for r in group.itertuples()]
        targets=rng.permutation(original)
        for (idx,r),target in zip(group.iterrows(),targets):
            winner=min(r.team_a_code,r.team_b_code) if target else max(r.team_a_code,r.team_b_code)
            hi,lo=max(r.score_a,r.score_b),min(r.score_a,r.score_b)
            sa,sb=(hi,lo) if winner==r.team_a_code else (lo,hi)
            synthetic.loc[idx,['score_a','score_b']]=[sa,sb]
            synthetic.loc[idx,'canonical_key']=canonical(r.date,r.team_a_code,r.team_b_code,sa,sb)
    return synthetic


def run(repeats):
    OUT.mkdir(exist_ok=True)
    data=ROOT/'v2/data/curated'
    fixtures=pd.read_csv(data/'verified_series.csv');obs=pd.read_csv(data/'player_hero_observations.csv',keep_default_na=False)
    pred=pd.read_csv(ROOT/'v2/outputs/series_research/predictions.csv')
    latest=pred[pred.season==18].copy()
    # Week blocks retain all same-week fixtures together; not a full team-dependence model.
    latest['week']=pd.to_datetime(latest.date).dt.to_period('W-SUN').astype(str)
    blocked=[]
    for name in GROUPS:
        blocked.append(dict(scope='s18_retrospective',**cluster_interval(latest,name,'week')))
        blocked.append(dict(scope='s12_s17_development',**cluster_interval(pred[pred.season<18],name,'season')))
    pd.DataFrame(blocked).to_csv(OUT/'blocked_intervals.csv',index=False)
    rows=[]
    for repetition in range(repeats):
        synthetic=shuffle_outcomes(fixtures,np.random.default_rng(9000+repetition))
        frame=build_features(synthetic,obs)
        collected={name:[] for name in GROUPS};targets=[]
        for season in range(12,19):
            train=frame[frame.season<season];test=frame[frame.season==season]
            targets.extend(test.target.tolist())
            for name,features in GROUPS.items():collected[name].extend(predict(train,test,features).tolist())
        for name,p in collected.items():rows.append(dict(repetition=repetition,model=name,**metrics(targets,p)))
        if (repetition+1)%10==0:print(f'Completed {repetition+1}/{repeats} full replay permutations',flush=True)
    controls=pd.DataFrame(rows);controls.to_csv(OUT/'permutation_results.csv',index=False)
    # Deliberately invalid post-outcome input, confined to this diagnostic process.
    frame=build_features(fixtures,obs);frame['forbidden_outcome']=2*frame.target-1
    train=frame[frame.season<18];test=frame[frame.season==18]
    leaked=predict(train,test,['forbidden_outcome'])
    positive=metrics(test.target,leaked)
    if positive['accuracy']!=1:raise AssertionError('Deliberate leakage control failed')
    if any('forbidden' in f for values in GROUPS.values() for f in values):raise AssertionError('Leakage feature entered production groups')
    write_json(OUT/'controls.json',dict(repetitions=repeats,permutation_scope='Shuffle winners within each season, rebuild all outcome-dependent historical features, refit every fixed feature group over rolling S12–18.',
        positive_control=positive,positive_control_status='deliberately_invalid_outcome_feature_isolated_from_real_models',
        limitations='Permutation keeps fixture schedules and recorded rosters fixed; it is a pipeline diagnostic, not a realistic alternative world or proof of causal validity. Week/season bootstrap has few independent blocks and does not fully account for recurrent teams. Multiple exploratory comparisons are not confirmatory tests.'))
    lines=['# Validation controls','',f'{repeats} synthetic label permutations rebuild historical rating/form/matchup state and refit all five logistic groups on rolling Seasons 12–18. Synthetic data is held in memory; source data is unchanged.','',
        '| Model | Mean shuffled accuracy | Mean shuffled log loss |','| --- | ---: | ---: |']
    for name,g in controls.groupby('model'):lines.append(f'| {name} | {g.accuracy.mean():.2%} | {g.log_loss.mean():.4f} |')
    lines+=['','An isolated positive control deliberately supplies the actual outcome as an input. It reaches 100% accuracy, illustrating how leakage can produce impressive numbers. That feature is absent from real model groups. Its result is not a valid forecast.','',
        '## Dependence-aware paired uncertainty','', 'Differences are added-model log loss minus rating-only log loss; negative values favor the added model. All fixtures in a sampled week (latest season) or season (earlier development) move together.','',
        '| Scope | Model | Blocks | Difference | Bootstrap 95% interval |','| --- | --- | ---: | ---: | --- |']
    for r in blocked:lines.append(f"| {r['scope']} | {r['model']} | {r['clusters']} | {r['difference']:.4f} | {r['lower']:.4f} to {r['upper']:.4f} |")
    lines+=['','These intervals are sensitivity checks with few blocks, not proof of independent sampling or prospective validity. Recurring teams, structural changes and multiple comparisons remain limitations. Do not select a new model from these latest-season results.']
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('Saved controls and block bootstrap intervals.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--repeats',type=int,default=40)
    args=parser.parse_args()
    if args.repeats<1:parser.error('repeats must be positive')
    run(args.repeats)
