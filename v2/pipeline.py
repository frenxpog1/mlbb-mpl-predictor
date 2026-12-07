"""Auditable, day-batched MPL map forecasting. Run from any working directory."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import pickle
import platform
import warnings

import numpy as np
import pandas as pd
import scipy
from scipy.optimize import minimize, linprog
from input_validation import nonnegative_integer, league_day
from outcome_semantics import administrative_results
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss, brier_score_loss
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / 'outputs'
FEATURES = ['elo_diff', 'winrate_diff', 'form_diff', 'experience_diff',
            'series_score_diff', 'previous_result', 'game_number', 'is_playoffs']
SIGNED = FEATURES[:6]
NAMES = ['elo', 'logistic', 'forest', 'boosting', 'neural']


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def audit_data(data_dir=ROOT / 'csv_data'):
    """Quarantine inconsistent whole series. No synthetic corrections or inferred lineups."""
    m = pd.read_csv(data_dir / 'matches.csv', keep_default_na=False)
    g = pd.read_csv(data_dir / 'games.csv', keep_default_na=False)
    issues = []
    for df in [m, g]:
        df['date'] = pd.to_datetime(df.match_timestamp, errors='coerce').dt.normalize()
        for c in ['team_a_name', 'team_b_name', 'blue_side_team', 'red_side_team', 'map_winner']:
            if c in df: df[c] = df[c].astype(str).str.strip()
    duplicate_ids = set(m.loc[m.match_id.duplicated(False), 'match_id'])
    groups = {mid: x for mid, x in g.groupby('match_id')}
    accepted = []
    no_play_ids={r['source_fixture_id'] for r in administrative_results()}
    for r in m.itertuples(index=False):
        reasons = []
        if r.match_id in no_play_ids: reasons.append('administrative_award_no_play')
        maps = groups.get(r.match_id, g.iloc[:0])
        a, b = r.team_a_name, r.team_b_name
        try:
            sa, sb = float(r.series_score_a), float(r.series_score_b)
            if not np.isfinite([sa, sb]).all() or sa < 0 or sb < 0 or sa != int(sa) or sb != int(sb):
                raise ValueError()
            sa, sb = int(sa), int(sb)
        except (ValueError, TypeError):
            sa, sb = 0, 0
            reasons.append('invalid_series_score')
        if r.match_id in duplicate_ids: reasons.append('duplicate_series_id')
        if pd.isna(r.date): reasons.append('invalid_date')
        if not a or not b or a == b: reasons.append('invalid_teams')
        if sa == sb: reasons.append('unfinished_or_tied_series')
        if len(maps) == 0: reasons.append('no_maps')
        else:
            nums = pd.to_numeric(maps.game_number, errors='coerce')
            if sorted(nums.fillna(-1).tolist()) != list(range(1, len(maps) + 1)):
                reasons.append('missing_or_duplicate_map_number')
            if len(maps) != sa + sb: reasons.append('map_count_vs_series_score')
            if any({x.blue_side_team, x.red_side_team} != {a, b} for x in maps.itertuples()):
                reasons.append('map_teams_vs_fixture')
            if any(x.map_winner not in {x.blue_side_team, x.red_side_team} for x in maps.itertuples()):
                reasons.append('invalid_map_winner')
            wins = Counter(maps.map_winner)
            if wins[a] != sa or wins[b] != sb: reasons.append('map_wins_vs_series_score')
            if not maps.season.eq(r.season).all() or not maps.date.eq(r.date).all():
                reasons.append('map_metadata_vs_fixture')
        if reasons:
            issues.append(dict(match_id=r.match_id, season=int(r.season), team_a=a, team_b=b,
                               reasons=';'.join(reasons), maps=len(maps)))
        else: accepted.append(r.match_id)
    orphan = g[~g.match_id.isin(m.match_id)]
    for mid, x in orphan.groupby('match_id'):
        issues.append(dict(match_id=mid, season=int(x.season.iloc[0]), team_a='', team_b='',
                           reasons='orphan_maps', maps=len(x)))
    valid = g[g.match_id.isin(accepted)].merge(
        m[['match_id', 'stage', 'team_a_name', 'team_b_name', 'series_score_a', 'series_score_b']],
        on='match_id', validate='many_to_one')
    valid = valid.sort_values(['date', 'match_id', 'game_number']).reset_index(drop=True)
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(data_dir.glob('*.csv'))}
    summary = dict(raw_series=len(m), raw_maps=len(g), accepted_series=len(accepted),
                   accepted_maps=len(valid), quarantined_series=len(issues),
                   issue_counts=dict(Counter(z for x in issues for z in x['reasons'].split(';'))),
                   raw_season_counts={str(k): int(v) for k,v in g.groupby('season').size().items()},
                   accepted_season_counts={str(k): int(v) for k,v in valid.groupby('season').size().items()},
                   latest_raw_date=str(g.date.max().date()),
                   per_map_lineups='unavailable; never imputed',
                   identity_policy='exact source team name after whitespace trim; no unverified franchise merges',
                   external_verification='not externally certified; structural consistency only',
                   file_sha256=manifest)
    return valid, pd.DataFrame(issues), summary


def blank_team():
    return dict(elo=1500., wins=0, games=0, recent=[])


def feature_row(state, blue, red, game_number=1, score_blue=0, score_red=0,
                previous_winner=None, is_playoffs=False):
    """Same function for replay and inference; state contains only completed earlier dates."""
    game_number=nonnegative_integer(game_number,'game_number')
    score_blue=nonnegative_integer(score_blue,'score_blue')
    score_red=nonnegative_integer(score_red,'score_red')
    if blue == red: raise ValueError('Teams must differ')
    if game_number < 1 or score_blue < 0 or score_red < 0 or score_blue + score_red != game_number - 1:
        raise ValueError('Game number and known series score disagree')
    if previous_winner not in [None, blue, red]: raise ValueError('Invalid previous winner')
    if game_number > 1 and previous_winner is None:
        raise ValueError('Later-map predictions require the previous map winner')
    if game_number == 1 and previous_winner is not None:
        raise ValueError('Game 1 has no previous map winner')
    if previous_winner == blue and score_blue == 0 or previous_winner == red and score_red == 0:
        raise ValueError('Previous winner contradicts the known series score')
    b, r = state.get(blue, blank_team()), state.get(red, blank_team())
    wr = lambda t: (t['wins'] + 2) / (t['games'] + 4)
    form = lambda t: (sum(t['recent']) + 2) / (len(t['recent']) + 4)
    return dict(elo_diff=b['elo']-r['elo'], winrate_diff=wr(b)-wr(r),
                form_diff=form(b)-form(r), experience_diff=np.log1p(b['games'])-np.log1p(r['games']),
                series_score_diff=score_blue-score_red,
                previous_result=0 if previous_winner is None else (1 if previous_winner == blue else -1),
                game_number=int(game_number), is_playoffs=int(is_playoffs))


def replay(valid):
    state, rows = {}, []
    # All cross-series features are frozen for a full date. Only the same series' prior maps are visible.
    for date, day in valid.groupby('date', sort=True):
        deltas = defaultdict(float)
        daily_results = defaultdict(list)
        for mid, maps in day.groupby('match_id', sort=True):
            maps = maps.sort_values('game_number')
            scores, prev = Counter(), None
            for x in maps.itertuples():
                b, r = x.blue_side_team, x.red_side_team
                f = feature_row(state, b, r, x.game_number, scores[b], scores[r], prev,
                                'playoff' in str(x.stage).lower())
                rows.append(dict(match_id=mid, date=str(date.date()), season=int(x.season),
                                 blue=b, red=r, target=int(x.map_winner==b), **f))
                scores[x.map_winner] += 1
                prev = x.map_winner
                daily_results[b].append((mid, x.game_number, int(x.map_winner==b)))
                daily_results[r].append((mid, x.game_number, int(x.map_winner==r)))
            first = maps.iloc[0]
            a, b = first.team_a_name, first.team_b_name
            ra, rb = state.get(a, blank_team())['elo'], state.get(b, blank_team())['elo']
            p = 1 / (1 + 10 ** ((rb-ra)/400))
            d = 24 * (int(scores[a]>scores[b]) - p)
            deltas[a] += d
            deltas[b] -= d
        for team in sorted(daily_results):
            t = state.setdefault(team, blank_team())
            t['elo'] += deltas[team]
            res = [r for _,_,r in sorted(daily_results[team])]
            t['games'] += len(res)
            t['wins'] += sum(res)
            # Whole days form the window; no invented same-day fixture ordering.
            t['recent'] = (t['recent'] + [float(np.mean(res))])[-5:]
    return pd.DataFrame(rows), state


def mirror(X):
    y = X.copy()
    y[SIGNED] *= -1
    return y


def fit_models(train):
    X, y = train[FEATURES], train.target
    X = pd.concat([X, mirror(X)], ignore_index=True)
    y = np.r_[y, 1-y]
    models = dict(
        logistic=make_pipeline(StandardScaler(), LogisticRegression(C=.2, max_iter=1000)),
        forest=RandomForestClassifier(n_estimators=150, max_depth=4, min_samples_leaf=25,
                                      n_jobs=1, random_state=42),
        boosting=HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=7,
                                                l2_regularization=10, early_stopping=False, random_state=42),
        neural=make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(12, 6),
                    alpha=2., max_iter=400, early_stopping=False, random_state=42)))
    for model in models.values(): model.fit(X, y)
    return models


def probabilities(models, frame):
    X = frame[FEATURES]
    p = {'elo': 1/(1+10**(-X.elo_diff.to_numpy()/400))}
    for n, model in models.items():
        p[n] = (model.predict_proba(X)[:,1] + 1-model.predict_proba(mirror(X))[:,1])/2
    return np.column_stack([p[n] for n in NAMES])


def blend_weights(P, y):
    if len(y) < 50: return np.ones(len(NAMES))/len(NAMES)
    # Convex probability blend; optimize only predictions made before the target season.
    loss = lambda w: log_loss(y, np.clip(P@w, 1e-6, 1-1e-6), labels=[0,1]) + .01*np.sum(w*w)
    r = minimize(loss, np.ones(len(NAMES))/len(NAMES), method='SLSQP',
                 bounds=[(0,1)]*len(NAMES), constraints=[dict(type='eq', fun=lambda w:w.sum()-1)])
    if not r.success: raise RuntimeError('Blend fitting failed: '+r.message)
    w = np.maximum(r.x, 0)
    return w/w.sum()


def metrics(y, p):
    return dict(n=len(y), accuracy=float(accuracy_score(y,np.asarray(p)>=.5)),
                log_loss=float(log_loss(y,p,labels=[0,1])), brier=float(brier_score_loss(y,p)))


def cluster_interval(frame, p, repeats=1000):
    correct = (np.asarray(p)>=.5)==frame.target.to_numpy()
    z = pd.DataFrame(dict(mid=frame.match_id.to_numpy(), correct=correct)).groupby('mid').correct.agg(['sum','count']).to_numpy()
    rng=np.random.default_rng(42)
    idx=rng.integers(0,len(z),size=(repeats,len(z)))
    samples=z[idx].sum(axis=1)
    low,high=np.quantile(samples[:,0]/samples[:,1],[.025,.975])
    return [float(low),float(high)]


def team_profiles(valid):
    """Descriptive historical rates with sample counts; no mental-state or causal claims."""
    latest=int(valid.season.max())
    records=[]
    for mid,g in valid[valid.season==latest].groupby('match_id'):
        g=g.sort_values('game_number');first=g.iloc[0]
        for team in [first.team_a_name,first.team_b_name]:
            won=g.map_winner.eq(team)
            records.append(dict(team=team,match_id=mid,series_win=int(won.sum()>len(g)/2),
                maps=len(g),map_wins=int(won.sum()),first_win=int(won.iloc[0]),
                after_loss_trials=int((~won.shift(fill_value=True)).iloc[1:].sum()),
                after_loss_wins=int((won & ~won.shift(fill_value=True)).iloc[1:].sum()),
                blue_trials=int(g.blue_side_team.eq(team).sum()),
                blue_wins=int((won & g.blue_side_team.eq(team)).sum()),
                red_trials=int(g.red_side_team.eq(team).sum()),
                red_wins=int((won & g.red_side_team.eq(team)).sum())))
    profile=pd.DataFrame(records).groupby('team').agg(
        series=('match_id','count'),series_wins=('series_win','sum'),maps=('maps','sum'),
        map_wins=('map_wins','sum'),first_map_wins=('first_win','sum'),
        after_loss_trials=('after_loss_trials','sum'),after_loss_wins=('after_loss_wins','sum'),
        blue_trials=('blue_trials','sum'),blue_wins=('blue_wins','sum'),
        red_trials=('red_trials','sum'),red_wins=('red_wins','sum')).reset_index()
    profile['season']=latest
    profile['map_rate_beta22']=(profile.map_wins+2)/(profile.maps+4)
    profile['after_loss_rate_beta22']=(profile.after_loss_wins+2)/(profile.after_loss_trials+4)
    return profile


def series_win_probability(p, best_of=3, blue_score=0, red_score=0):
    """Scenario calculator: constant independent per-map p, NOT an empirically validated series model."""
    best_of=nonnegative_integer(best_of,'best_of')
    blue_score=nonnegative_integer(blue_score,'blue_score')
    red_score=nonnegative_integer(red_score,'red_score')
    if not np.isfinite(p) or not 0<=p<=1 or best_of<1 or best_of%2!=1: raise ValueError('Invalid probability or best-of')
    need=best_of//2+1
    if min(blue_score,red_score)<0 or max(blue_score,red_score)>need or (blue_score==need and red_score==need):
        raise ValueError('Invalid score')
    @lru_cache(None)
    def solve(a,b):
        if a>=need:return 1.
        if b>=need:return 0.
        return p*solve(a+1,b)+(1-p)*solve(a,b+1)
    return solve(blue_score,red_score)


def mixed_strategy(payoffs):
    """Maximin row strategy for a supplied payoff matrix. Does not invent draft payoffs."""
    A=np.asarray(payoffs,dtype=float)
    if A.ndim!=2 or not A.size or not np.isfinite(A).all(): raise ValueError('Invalid payoff matrix')
    m,n=A.shape
    result=linprog(np.r_[np.zeros(m),-1.],A_ub=np.c_[-A.T,np.ones(n)],b_ub=np.zeros(n),
                   A_eq=[np.r_[np.ones(m),0]],b_eq=[1.],bounds=[(0,None)]*m+[(None,None)],method='highs')
    if not result.success:raise RuntimeError(result.message)
    return dict(strategy=result.x[:m].tolist(),value=float(result.x[-1]))


def run():
    OUT.mkdir(exist_ok=True)
    valid, issues, audit=audit_data()
    write_json(OUT/'data_audit.json',audit)
    issues.to_csv(OUT/'quarantine.csv',index=False)
    valid.to_csv(OUT/'accepted_maps.csv',index=False)
    frame,state=replay(valid)
    frame.to_csv(OUT/'features.csv',index=False)
    previous_P,previous_y=[],[]
    scores,predictions=[],[]
    last=int(frame.season.max())
    # Predeclared settings: rolling seasons 10..16 for development; latest is a reused diagnostic.
    for season in sorted(s for s in frame.season.unique() if s>=10):
        train=frame[frame.season<season];test=frame[frame.season==season]
        if train.empty or test.empty:continue
        if train.date.max()>=test.date.min():raise ValueError('Season chronology overlaps')
        models=fit_models(train)
        P=probabilities(models,test)
        w=blend_weights(np.vstack(previous_P),np.concatenate(previous_y)) if previous_P else np.ones(len(NAMES))/len(NAMES)
        blend=P@w
        for name,p in list(zip(NAMES,P.T))+[('ensemble',blend),('constant_50',np.full(len(test),.5))]:
            scores.append(dict(season=int(season),model=name,**metrics(test.target,p)))
        z=test[['match_id','date','season','blue','red','target','game_number']].copy()
        for n,p in zip(NAMES,P.T):z[n]=p
        z['ensemble']=blend
        predictions.append(z)
        if season<last:
            previous_P.append(P);previous_y.append(test.target.to_numpy())
        print(f'Season {season}: '+json.dumps(metrics(test.target,blend)),flush=True)
    results=pd.DataFrame(scores);pred=pd.concat(predictions,ignore_index=True)
    results.to_csv(OUT/'metrics.csv',index=False);pred.to_csv(OUT/'predictions.csv',index=False)
    weights=blend_weights(np.vstack(previous_P),np.concatenate(previous_y))
    latest=pred[pred.season==last]
    diagnostics={n:dict(**metrics(latest.target,latest[n]),accuracy_cluster_95=cluster_interval(latest,latest[n])) for n in NAMES+['ensemble']}
    # Deployment fit after diagnostic reporting; no scores computed using this full-data model.
    deployment=fit_models(frame)
    bundle=dict(models=deployment,weights=weights,features=FEATURES,state=state,
                state_as_of=frame.date.max(),minimum_prediction_date=str((pd.Timestamp(frame.date.max())+pd.Timedelta(days=1)).date()),
                source_hashes=audit['file_sha256'],identity_policy=audit['identity_policy'])
    with open(OUT/'model_bundle.pkl','wb') as f:pickle.dump(bundle,f)
    write_json(OUT/'state.json',dict(state=state,state_as_of=bundle['state_as_of']))
    write_json(OUT/'run.json',dict(feature_names=FEATURES,weights=dict(zip(NAMES,map(float,weights))),
        latest_season=last,latest_diagnostics=diagnostics,
        evaluation_status='Retrospective diagnostic. Season 17 was already examined in v1; no untouched prospective test exists.',
        selection='Fixed candidate settings; convex weights fit only earlier-season forward predictions; no latest-season tuning.',
        python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,
        scipy=scipy.__version__,sklearn=sklearn.__version__,source_hashes=audit['file_sha256']))
    team_profiles(valid).to_csv(OUT/'team_profiles.csv',index=False)
    lines=['# V2 run results','', 'These are retrospective diagnostics on structurally checked source data, not externally certified truth or promised future accuracy.','',
           f"Accepted {audit['accepted_maps']} / {audit['raw_maps']} maps; {audit['accepted_series']} series. Quarantined {audit['quarantined_series']} series.",'',
           '## Latest available season diagnostic','', '| Model | Maps | Accuracy | Log loss | Brier | Series bootstrap accuracy interval |',
           '| --- | ---: | ---: | ---: | ---: | --- |']
    for n,d in diagnostics.items():lines.append(f"| {n} | {d['n']} | {d['accuracy']:.2%} | {d['log_loss']:.4f} | {d['brier']:.4f} | {d['accuracy_cluster_95'][0]:.1%}–{d['accuracy_cluster_95'][1]:.1%} |")
    lines+=['','## Ensemble weights (learned on earlier forward predictions)','',str(dict(zip(NAMES,map(float,np.round(weights,4))))), '',
        'Use metrics.csv for every season, predictions.csv for every forecast, quarantine.csv for excluded fixtures, and run.json for versions and source hashes.', '',
        'Models stay fixed within each test season. Historical feature state updates after each completed date. Game 2+ sees earlier maps only in its own series. Exact team names are intentionally not merged across unverified rebrands.', '',
        'No claim of an untouched holdout: this source snapshot and latest season were already examined during the v1 audit. Freeze this version and collect genuinely new fixtures for prospective evaluation. The latest source season is incomplete.']
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')


def predict(args):
    # Load only our own locally generated bundle, never an untrusted external pickle.
    with open(OUT/'model_bundle.pkl','rb') as f:bundle=pickle.load(f)
    if pd.Timestamp(league_day(args.date))<pd.Timestamp(bundle['minimum_prediction_date']):
        raise ValueError('Use replay for historical forecasts; deployment state contains later outcomes')
    unknown=[t for t in [args.blue,args.red] if t not in bundle['state']]
    if unknown:raise ValueError('Unknown exact team name(s): '+', '.join(unknown))
    x=pd.DataFrame([feature_row(bundle['state'],args.blue,args.red,args.game,args.blue_score,
                               args.red_score,args.previous_winner,args.playoffs)])
    P=probabilities(bundle['models'],x)[0]
    print(json.dumps(dict(blue=args.blue,red=args.red,blue_probability=float(P@bundle['weights']),
        component_probabilities=dict(zip(NAMES,map(float,P))),state_as_of=bundle['state_as_of'],
        requested_date=args.date,warning='Historical snapshot; exact identities, missing newer results, patches and rosters limit applicability.'),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('run')
    p=sub.add_parser('predict');p.add_argument('--blue',required=True);p.add_argument('--red',required=True)
    p.add_argument('--date',required=True);p.add_argument('--game',type=int,default=1)
    p.add_argument('--blue-score',type=int,default=0);p.add_argument('--red-score',type=int,default=0)
    p.add_argument('--previous-winner');p.add_argument('--playoffs',action='store_true')
    args=parser.parse_args()
    if args.command=='run':run()
    else:predict(args)
