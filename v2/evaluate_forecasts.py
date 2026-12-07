"""Read-only scoring of locally timestamped forecasts; no fabricated track record."""
import argparse
import datetime
import json
import math
import re
from collections import Counter,defaultdict
from pathlib import Path
from input_validation import aware_utc,https_source
from series_forecast import FORECASTS,OUTCOMES,FIELDS,OUTCOME_FIELDS,read_ledger

TASK='pre_series_winner_rating_baseline'
EPSILON=1e-15


def metrics(rows):
    if not rows:return None
    n=len(rows)
    return dict(n=n,accuracy=sum((r['p']>=.5)==bool(r['y']) for r in rows)/n,
                brier=sum((r['p']-r['y'])**2 for r in rows)/n,
                clipped_log_loss=sum(-math.log(max(EPSILON,min(1-EPSILON,r['p'] if r['y'] else 1-r['p']))) for r in rows)/n)


def evaluate_records(forecasts,outcomes,as_of=None):
    now=aware_utc(as_of) if as_of else datetime.datetime.now(datetime.timezone.utc)
    valid={};bad_f=[];bad_o=[]
    ids=[r.get('forecast_id') for r in forecasts]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate forecast IDs prevent reliable scoring')
    for r in forecasts:
        identifier=r.get('forecast_id','')
        try:
            if set(r)!=set(FIELDS):raise ValueError('forecast schema')
            created,event,cutoff=[aware_utc(r[k]) for k in ['created_at_utc','event_start_utc','information_cutoff_utc']]
            if created>now:raise ValueError('creation is after evaluation time')
            if created>=event or cutoff>created:raise ValueError('not a pre-event information boundary')
            p=float(r['probability_a'])
            if not math.isfinite(p) or not 0<=p<=1:raise ValueError('invalid probability')
            a,b=r['team_a'],r['team_b']
            if not a or not b or a!=a.strip() or b!=b.strip() or a==b:raise ValueError('invalid teams')
            if r['task']!=TASK:raise ValueError('unsupported forecast task')
            if not identifier or not https_source(r['source_fixture_url']):raise ValueError('missing ID or fixture source')
            if any(not re.fullmatch('[0-9a-f]{64}',r[k]) for k in ['model_sha256','data_snapshot_sha256']):raise ValueError('invalid provenance hash')
            key=(r['task'],event.isoformat(),*sorted([a,b]))
            valid[identifier]=dict(raw=r,p=p,created=created,event=event,key=key)
        except (ValueError,TypeError,KeyError,AttributeError) as error:
            bad_f.append(dict(forecast_id=identifier,reason=str(error)))
    outcome_ids=[r.get('forecast_id') for r in outcomes]
    if len(outcome_ids)!=len(set(outcome_ids)):raise ValueError('Duplicate outcome IDs prevent reliable scoring')
    resolved={}
    for r in outcomes:
        identifier=r.get('forecast_id','')
        try:
            if set(r)!=set(OUTCOME_FIELDS):raise ValueError('outcome schema')
            if identifier not in valid:raise ValueError('outcome has no valid forecast')
            observed=aware_utc(r['outcome_observed_at_utc'])
            if observed>now or observed<valid[identifier]['event']:raise ValueError('outcome observation time outside eligible window')
            if str(r['outcome_a']) not in {'0','1'} or not https_source(r['outcome_source_url']):raise ValueError('invalid binary result or source')
            resolved[identifier]=int(r['outcome_a'])
        except (ValueError,TypeError,KeyError) as error:
            bad_o.append(dict(forecast_id=identifier,reason=str(error)))
    groups=defaultdict(list)
    for identifier,r in valid.items():groups[r['key']].append(identifier)
    selected=[];superseded=[];conflicted=[]
    for group in groups.values():
        ordered=sorted(group,key=lambda identifier:(valid[identifier]['created'],identifier))
        selected.append(ordered[0]);superseded.extend(ordered[1:])
        winners={valid[i]['raw']['team_a'] if resolved[i] else valid[i]['raw']['team_b'] for i in ordered if i in resolved}
        if len(winners)>1:conflicted.append(ordered[0])
    scored=[];pending=[]
    for identifier in selected:
        r=valid[identifier]
        if identifier in conflicted:continue
        if identifier not in resolved:
            pending.append(identifier);continue
        scored.append(dict(forecast_id=identifier,p=r['p'],y=resolved[identifier],model=r['raw']['model_sha256']))
    bins=[]
    for i in range(5):
        entries=[r for r in scored if min(int(r['p']*5),4)==i]
        bins.append(dict(lower=i/5,upper=(i+1)/5,n=len(entries),
                         mean_probability=sum(r['p'] for r in entries)/len(entries) if entries else None,
                         observed_team_a_win_rate=sum(r['y'] for r in entries)/len(entries) if entries else None))
    return dict(evaluated_at_utc=now.isoformat(),status='scored_local_records' if scored else 'no_scored_prospective_evidence',
                forecast_rows=len(forecasts),outcome_rows=len(outcomes),valid_forecasts=len(valid),
                distinct_fixture_groups=len(groups),selected_first_forecast_ids=selected,
                superseded_revision_ids=superseded,pending_first_forecast_ids=pending,
                conflicting_outcome_first_forecast_ids=conflicted,
                invalid_forecasts=bad_f,invalid_outcomes=bad_o,metrics=metrics(scored),
                constant_50_baseline=dict(brier=.25,clipped_log_loss=math.log(2)) if scored else None,
                scored_model_counts=dict(Counter(r['model'] for r in scored)),calibration=bins,
                log_loss_probability_floor=EPSILON,
                policy='First valid forecast per exact task/UTC event-start/unordered team pair; earliest created_at then ID. Score only its own attributed outcome; later revisions never substitute for missing first outcomes.',
                limitations='Local CSV timestamps and URLs are not independent publication or source verification. Rescheduled events/aliases require adjudication. Pending or missing outcomes can bias observed coverage; small samples do not establish model superiority. No causal or financial performance claim.')


def evaluate_files(forecasts=FORECASTS,outcomes=OUTCOMES,as_of=None):
    return evaluate_records(read_ledger(forecasts,FIELDS),read_ledger(outcomes,OUTCOME_FIELDS),as_of)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--forecasts',type=Path,default=FORECASTS)
    parser.add_argument('--outcomes',type=Path,default=OUTCOMES)
    parser.add_argument('--as-of')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=evaluate_files(args.forecasts,args.outcomes,args.as_of)
    text=json.dumps(result,indent=2,allow_nan=False)+'\n'
    if args.output:args.output.write_text(text)
    print(text)
