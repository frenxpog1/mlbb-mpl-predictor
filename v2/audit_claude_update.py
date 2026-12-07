"""Independent snapshot audit; does not overwrite Claude's experiments or models."""
import csv,hashlib,itertools,json
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from merged_training import CUR,V,populations,build,fit_predict,nll,boot,extra_features
from merged_training_round2 import round2_features
from series_research import linked_observations

OUT=V/'outputs/codex_audit_2026-12-04'


def file_hashes():
    paths=list((V/'data').rglob('*'))+list((V.parent/'csv_data').rglob('*'))
    paths += [V/'merged_training.py',V/'merged_training_round2.py',V/'merged_training_tests.py']
    paths += list((V/'outputs/merged_training').rglob('*'))
    paths += list((V/'outputs').rglob('*bundle.pkl'))
    return {str(p.relative_to(V.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}


def derived_audit():
    d=pd.read_csv(CUR/'s1_s3_score_derived_map_winners.csv',keep_default_na=False)
    matches=pd.read_csv(V.parent/'csv_data/matches.csv',keep_default_na=False).set_index('match_id')
    games=pd.read_csv(V.parent/'csv_data/games.csv',keep_default_na=False)
    rawkeys=set(zip(games.match_id,games.game_number.astype(int)))
    keys=list(zip(d.match_id,d.game_number.astype(int)));assert len(keys)==len(set(keys))
    assert not set(keys)&rawkeys
    for r in d.itertuples():
        m=matches.loc[r.match_id];a,b=int(m.series_score_a),int(m.series_score_b)
        number=int(r.game_number);assert 1<=number<=a+b
        winner=m.team_a_name if a>b else m.team_b_name
        forced=a!=b and (min(a,b)==0 or number==a+b)
        assert str(r.training_admitted).lower()=='false'
        assert r.evidence_grade=='derived_from_legacy_series_score_not_observed'
        if forced:assert r.inferred_map_winner==winner and r.status=='forced_by_series_score'
        else:assert r.inferred_map_winner=='' and r.status=='order_unknown'
    observed=pd.read_csv(CUR/'s2_regular_season_map_observations.csv')
    overlaps=set(keys)&set(zip(observed.legacy_match_id,observed.game_number.astype(int)))
    return dict(rows=len(d),status_counts=dict(Counter(d.status)),raw_map_overlap=0,
                separately_observed_s2_key_overlap=len(overlaps),all_training_flags_false=True,
                warning='Derived rows and separately observed rows sharing a key are evidence about the same map, never extra independent maps.')


def timing_check():
    # Independent hand calculation: A beats B 2-0, expected share .5, residual .5;
    # next day's A-v-C residual is .5. Two same-day A results both expect .5.
    f=pd.DataFrame([
        dict(date='2020-01-01',season=1,canonical_key='a',team_a_code='a',team_b_code='b',score_a=2,score_b=0),
        dict(date='2020-01-01',season=1,canonical_key='b',team_a_code='a',team_b_code='c',score_a=0,score_b=2),
        dict(date='2020-01-02',season=1,canonical_key='c',team_a_code='a',team_b_code='d',score_a=2,score_b=0)])
    r=round2_features(f).set_index('match_id')
    assert np.allclose(r.residual_diff,0)
    one=round2_features(f.drop(index=1)).set_index('match_id')
    assert one.loc['c','residual_diff']==.5
    changed=f.copy();changed.loc[2,['score_a','score_b']]=[0,2]
    assert np.allclose(r,round2_features(changed).set_index('match_id'))
    # Expected share in residual history uses map-share Elo, not the logistic
    # series-win probability. These are different targets.
    return dict(hand_calculated_pre_day_expectations_pass=True,current_day_outcome_invariant=True,
                residual_target='actual_map_win_share_minus_pre_day_elo_expected_share',
                not_a_measured_psychological_state=True)


def hero_linkage_probe(fixtures,obs):
    before=extra_features(fixtures,obs).set_index('match_id')
    # Fixture/date/team-invalid rows should never enter history; this probes the
    # exploratory hero helper without mutating real observations.
    added=obs.iloc[[0]].copy();added.loc[:,'source_fixture_id']='__unrelated_fixture__'
    added.loc[:,'hero']='__synthetic_hero__'
    added=pd.concat([added]*30,ignore_index=True)
    after=extra_features(fixtures,pd.concat([obs,added],ignore_index=True)).set_index('match_id')
    count=int(((before.hero_pool_diff-after.hero_pool_diff).abs()>1e-12).sum())
    corrected=extra_features(fixtures,linked_observations(fixtures,obs)).set_index('match_id')
    corrected_augmented=extra_features(fixtures,linked_observations(fixtures,pd.concat([obs,added],ignore_index=True))).set_index('match_id')
    pd.testing.assert_frame_equal(before,corrected)
    pd.testing.assert_frame_equal(corrected,corrected_augmented)
    return dict(unlinked_synthetic_rows_added=30,later_feature_rows_changed=count,
                issue_reproduced=count>0,scope='Exploratory hero features; not the selected map-plus-residual model.')


def run():
    before=file_hashes();OUT.mkdir(exist_ok=True,parents=True)
    fx=populations()['frozen_s7_s18'];obs=pd.read_csv(CUR/'player_hero_observations.csv',keep_default_na=False)
    frame=build(fx,obs).merge(round2_features(fx),on='match_id',validate='1:1')
    saved=pd.read_csv(V/'outputs/merged_training/round2/predictions.csv')
    results=[];preds=[]
    for season in range(12,19):
        tr,te=frame[frame.season<season],frame[frame.season==season]
        assert tr.date.max()<te.date.min() and len(te)==64
        z=te[['match_id','season','target']].copy()
        for name,cols in [('rating_only',['elo_diff']),('map_elo_only',['map_elo_diff']),('map_plus_residual',['map_elo_diff','residual_diff'])]:
            z[name]=fit_predict(tr,te,cols)
        preds.append(z)
    p=pd.concat(preds,ignore_index=True);p.to_csv(OUT/'reproduced_predictions.csv',index=False)
    paired=p.merge(saved,on=['match_id','season','target'],validate='1:1',suffixes=('_new','_saved'))
    parity={name:float(np.max(np.abs(paired[name+'_new']-paired[name+'_saved']))) for name in ['rating_only','map_elo_only','map_plus_residual']}
    assert max(parity.values())<1e-10
    q=p[p.season<=17].copy();q['delta']=nll(q.target,q.map_plus_residual)-nll(q.target,q.map_elo_only)
    season=q.groupby('season').delta.mean()
    cluster=np.array([np.mean(v) for v in itertools.product(season.to_numpy(),repeat=len(season))])
    fixture_interval=boot(q.delta.to_numpy())
    for s,g in p.groupby('season'):
        results.append(dict(season=int(s),n=len(g),reference_log_loss=float(nll(g.target,g.map_elo_only).mean()),
            residual_log_loss=float(nll(g.target,g.map_plus_residual).mean()),
            correct_reference=int(((g.map_elo_only>=.5)==g.target).sum()),
            correct_residual=int(((g.map_plus_residual>=.5)==g.target).sum())))
    report=dict(snapshot_zip_sha256='c237c796f8d6b83ad8ed6d3bfa66979bf56923a882fe63654874444c51fc07c2',
                source_hashes=before,derived=derived_audit(),timing=timing_check(),prediction_max_abs_difference=parity,
                seasons=results,development_n=len(q),development_delta=float(q.delta.mean()),
                reproduced_fixture_bootstrap95=fixture_interval,
                exact_season_cluster_bootstrap95=[float(v) for v in np.quantile(cluster,[.025,.975])],
                season_bootstrap_draws=len(cluster),season_deltas={str(k):float(v) for k,v in season.items()},
                uncertainty_limits='Season bootstrap treats six seasons as exchangeable independent clusters. Persistent teams, shared training histories and prior feature/model selection remain unaccounted for. Neither interval is selection-adjusted prospective evidence.',
                hero_linkage_probe=hero_linkage_probe(fx,obs),
                shuffle_control_scope='Saved control shuffles classifier training targets only; feature histories retain real results. This is not an end-to-end historical-label permutation test.',
                s5_claim_rows=len(pd.read_csv(V/'data/evidence/s5_contemporary_score_claims.csv')),
                confirmed_patch_rows=len(pd.read_csv(V/'data/patches/tournament_assignments.csv')),
                real_forecast_rows=len(pd.read_csv(V/'data/prospective_forecasts.csv')),
                protected_snapshot_unchanged=file_hashes()==before)
    assert report['protected_snapshot_unchanged']
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='source_hashes'},indent=2))


if __name__=='__main__':run()
