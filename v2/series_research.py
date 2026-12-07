"""Separate pre-series task on reconciled results, with controlled logistic ablations."""
from collections import defaultdict
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from pipeline import ROOT, metrics, write_json
from input_validation import calendar_day, nonnegative_integer
from outcome_semantics import competitive_fixtures

OUT=ROOT/'v2/outputs/series_research'
BASE=['elo_diff']
FORM=BASE+['winrate_diff','form_diff','experience_diff']
H2H=FORM+['h2h_advantage']
REST=H2H+['rest_diff']
ROSTER=REST+['past_roster_stability_diff','past_roster_coverage_diff']
GROUPS={'rating_only':BASE,'plus_form':FORM,'plus_h2h':H2H,'plus_rest':REST,'plus_past_roster_exploratory':ROSTER}


def initial():return dict(elo=1500.,wins=0,n=0,recent=[],last=None,rosters=[])


def validate_fixtures(fixtures):
    required={'date','season','canonical_key','source_fixture_id','team_a_code','team_b_code','score_a','score_b'}
    missing=required-set(fixtures.columns)
    if missing:raise ValueError('Missing fixture columns: '+', '.join(sorted(missing)))
    if fixtures.canonical_key.isna().any() or fixtures.canonical_key.astype(str).str.strip().eq('').any() or fixtures.canonical_key.duplicated().any():
        raise ValueError('Fixture keys must be nonempty and unique')
    completed_ids=set()
    for row in fixtures.itertuples():
        calendar_day(row.date)
        teams=[row.team_a_code,row.team_b_code]
        if any(not isinstance(t,str) or not t.strip() or t!=t.strip() for t in teams) or teams[0]==teams[1]:
            raise ValueError('Fixture requires distinct nonempty team codes')
        scores=[nonnegative_integer(row.score_a,'score_a'),nonnegative_integer(row.score_b,'score_b')]
        query=getattr(row,'prediction_only',False)
        if not isinstance(query,(bool,np.bool_)):raise ValueError('prediction_only must be a boolean')
        if not query and (not isinstance(row.source_fixture_id,str) or not row.source_fixture_id.strip()):
            raise ValueError('Completed fixture requires a source fixture ID')
        if not query:
            source_key=(row.season,row.source_fixture_id)
            if source_key in completed_ids:raise ValueError('Duplicate completed source fixture')
            completed_ids.add(source_key)
        if not query and scores[0]==scores[1]:
            raise ValueError('Tied/unfinished series cannot supply a binary winner target')
    return fixtures


def linked_observations(fixtures,observations):
    # Participant facts must belong to an admitted fixture, on its date, for its team.
    required={'source_fixture_id','date','team_code','player','game_number'}
    if not required.issubset(observations.columns):raise ValueError('Missing participant linkage columns')
    keys={(str(r.source_fixture_id),r.date,team)
          for r in fixtures.itertuples() if not getattr(r,'prediction_only',False)
          for team in [r.team_a_code,r.team_b_code]}
    mask=[(str(r.source_fixture_id),r.date,r.team_code) in keys
          and isinstance(r.player,str) and bool(r.player.strip())
          for r in observations.itertuples()]
    return observations.loc[mask].copy()


def build_features(fixtures,observations,outcome_policy='played_only'):
    validate_fixtures(fixtures)
    fixtures=competitive_fixtures(fixtures,outcome_policy)
    observations=linked_observations(fixtures,observations)
    state={};h2h={};rows=[]
    # Known source conflict: do not let that map's lineup alter subsequent history.
    observations=observations[~((observations.source_fixture_id=='tnc-twis-20260418')&(observations.game_number==1))]
    for date,day in fixtures.groupby('date',sort=True):
        pending=[]
        for x in day.sort_values('canonical_key').itertuples():
            a,b=sorted([x.team_a_code,x.team_b_code])
            A,B=state.get(a,initial()),state.get(b,initial())
            actual=None if getattr(x,'prediction_only',False) else (int(nonnegative_integer(x.score_a,'score_a')>nonnegative_integer(x.score_b,'score_b')) if a==x.team_a_code else int(nonnegative_integer(x.score_b,'score_b')>nonnegative_integer(x.score_a,'score_a')))
            pair=(a,b);past=h2h.get(pair,[0,0])
            wr=lambda t:(t['wins']+2)/(t['n']+4)
            form=lambda t:(sum(t['recent'])+2)/(len(t['recent'])+4)
            gap=lambda t:min(30,(pd.Timestamp(date)-pd.Timestamp(t['last'])).days) if t['last'] else 30
            def stability(t):
                if len(t['rosters'])<2:return 0.5
                r,s=t['rosters'][-2:]
                return len(r&s)/len(r|s) if r|s else .5
            rows.append(dict(match_id=x.canonical_key,date=date,season=int(x.season),a=a,b=b,target=actual,
                elo_diff=A['elo']-B['elo'],winrate_diff=wr(A)-wr(B),form_diff=form(A)-form(B),
                experience_diff=np.log1p(A['n'])-np.log1p(B['n']),
                h2h_advantage=2*(past[0]+2)/(past[1]+4)-1,
                rest_diff=np.log1p(gap(A))-np.log1p(gap(B)),
                past_roster_stability_diff=stability(A)-stability(B),
                past_roster_coverage_diff=int(len(A['rosters'])>=2)-int(len(B['rosters'])>=2)))
            expected=1/(1+10**((B['elo']-A['elo'])/400))
            if actual is not None:pending.append((a,b,actual,24*(actual-expected)))
        daily_results=defaultdict(list)
        for a,b,actual,delta in pending:
            for team,won,d in [(a,actual,delta),(b,1-actual,-delta)]:
                t=state.setdefault(team,initial());t['elo']+=d;t['wins']+=won;t['n']+=1
                daily_results[team].append(won);t['last']=date
            pair=(a,b);h2h.setdefault(pair,[0,0]);h2h[pair][0]+=actual;h2h[pair][1]+=1
        for team, outcomes in daily_results.items():
            state[team]['recent']=(state[team]['recent']+[float(np.mean(outcomes))])[-5:]
        # Actual participants are historical observations only, admitted after their date is over.
        today=observations[observations.date==date]
        for team,g in today.groupby('team_code'):
            t=state.setdefault(team,initial())
            t['rosters']=(t['rosters']+[set(g.player.str.casefold())])[-2:]
    return pd.DataFrame(rows)


def paired_interval(y,p,q,repeats=5000):
    y=np.asarray(y)
    losses=lambda v:-(y*np.log(np.clip(v,1e-6,1-1e-6))+(1-y)*np.log(np.clip(1-v,1e-6,1-1e-6)))
    delta=losses(p)-losses(q)
    rng=np.random.default_rng(42)
    draws=rng.choice(delta,size=(repeats,len(delta)),replace=True).mean(axis=1)
    return dict(log_loss_difference=float(delta.mean()),bootstrap_95=list(map(float,np.quantile(draws,[.025,.975]))))


def run():
    OUT.mkdir(exist_ok=True)
    data=ROOT/'v2/data/curated'
    fixtures=pd.read_csv(data/'verified_series.csv')
    obs=pd.read_csv(data/'player_hero_observations.csv',keep_default_na=False)
    frame=build_features(fixtures,obs);frame.to_csv(OUT/'features.csv',index=False)
    scores=[];predictions=[];coefs=[]
    for season in range(12,19):
        train=frame[frame.season<season];test=frame[frame.season==season]
        if train.empty or test.empty:continue
        if train.date.max()>=test.date.min():raise ValueError('Overlapping chronological seasons')
        z=test[['match_id','date','season','a','b','target']].copy()
        z['elo_rule']=1/(1+10**(-test.elo_diff/400))
        scores.append(dict(season=season,model='elo_rule',**metrics(test.target,z.elo_rule)))
        for name,features in GROUPS.items():
            X=train[features];aug=pd.concat([X,-X],ignore_index=True)
            y=np.r_[train.target,1-train.target]
            model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,fit_intercept=False,max_iter=2000))
            model.fit(aug,y);p=model.predict_proba(test[features])[:,1]
            z[name]=p;scores.append(dict(season=season,model=name,**metrics(test.target,p)))
            if season==18:
                for feature,c in zip(features,model[-1].coef_[0]):coefs.append(dict(model=name,feature=feature,standardized_logit_coefficient=float(c)))
        predictions.append(z)
    result=pd.DataFrame(scores);pred=pd.concat(predictions,ignore_index=True)
    result.to_csv(OUT/'metrics.csv',index=False);pred.to_csv(OUT/'predictions.csv',index=False)
    pd.DataFrame(coefs).to_csv(OUT/'coefficients_before_s18.csv',index=False)
    frame[ROSTER].corr().to_csv(OUT/'feature_correlations.csv')
    latest=pred[pred.season==18];pairs=[]
    for name in GROUPS:
        pairs.append(dict(model=name,reference='rating_only',**paired_interval(latest.target,latest[name],latest.rating_only)))
    write_json(OUT/'paired_comparisons.json',pairs)
    lines=['# Pre-series research: controlled comparisons','',
        'Task: predict the winner of an entire series before it starts. This differs from the original per-map task. Features use completed prior dates; no current-series scores, actual current lineup, draft or post-game statistics are used.', '',
        'Data: 779 source-reconciled completed series, Seasons 7–18. Season-specific source labels are used; this is not a verified player/franchise identity graph. Season 6 is excluded for unresolved source discrepancies.', '',
        'Fixed protocol: C=0.2 logistic regression, standardized numeric inputs, mirrored perspectives, no hyperparameter search. Earlier seasons train each next-season model. Season 18 is a retrospective diagnostic, not a prospective or pristine holdout.', '',
        '## Season 18: 64 fixtures','', '| Model | Accuracy | Log loss | Brier |','| --- | ---: | ---: | ---: |']
    for x in result[result.season==18].itertuples():lines.append(f'| {x.model} | {x.accuracy:.2%} | {x.log_loss:.4f} | {x.brier:.4f} |')
    lines+=['','## Paired difference versus rating-only logistic','',
        'Negative log-loss differences favor the added features. Intervals resample fixtures; serial dependence between teams/seasons is not fully modeled. No causal effect or universal model superiority follows.', '',
        '| Model | Difference | Bootstrap 95% interval |','| --- | ---: | --- |']
    for x in pairs:lines.append(f"| {x['model']} | {x['log_loss_difference']:.4f} | {x['bootstrap_95'][0]:.4f} to {x['bootstrap_95'][1]:.4f} |")
    lines+=['','## Interpretation limits','',
        '- Past-roster features describe previously observed participants only. Coverage is limited to Seasons 17–18; names are not a validated global player identity registry. One known conflicting source map is excluded from roster history. Treat this ablation as exploratory.',
        '- Patch features are deliberately not estimated: no exact tournament deployment assignment has been verified. This is a data gate, not evidence that patches have no effect.',
        '- Standardized coefficients are conditional predictive associations. They do not establish causes, and correlated factors can change coefficients substantially.',
        '- The pre-series target cannot establish in-game tactical weaknesses or psychological traits.',
        '- See metrics.csv for every earlier season; do not choose a winner from a single latest-season accuracy number.']
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print(result[result.season==18].to_string(index=False))


if __name__=='__main__':run()
