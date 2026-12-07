"""Fresh historical rating baseline and a real-time, append-only forecast ledger."""
import argparse,csv,datetime,fcntl,hashlib,io,json,pickle,uuid
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from pipeline import ROOT,write_json
from series_research import build_features
from input_validation import aware_utc, https_source, league_day

V=ROOT/'v2'
MODEL_VERSION='rating_played_only_v1_2026-12-04'
BUNDLE=V/'outputs/series_research/models'/MODEL_VERSION/'series_model_bundle.pkl'
FORECASTS=V/'data/prospective_forecasts.csv';OUTCOMES=V/'data/prospective_outcomes.csv'
OUTCOME_FIELDS=['forecast_id','outcome_observed_at_utc','outcome_a','outcome_source_url']
MODEL_CODE_FILES=['series_forecast.py','series_research.py','input_validation.py','outcome_semantics.py']
FIELDS=['forecast_id','created_at_utc','event_start_utc','information_cutoff_utc','model_sha256','data_snapshot_sha256','task','team_a','team_b','probability_a','source_fixture_url']


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_data():
    return (pd.read_csv(V/'data/curated/verified_series.csv'),pd.read_csv(V/'data/curated/player_hero_observations.csv',keep_default_na=False))


def snapshot_hash():
    return hashlib.sha256(''.join(sha(V/'data/curated'/n) for n in ['verified_series.csv','player_hero_observations.csv','administrative_series_results.csv']).encode()).hexdigest()


def train(bundle_path=None):
    destination=Path(bundle_path) if bundle_path is not None else BUNDLE
    sidecar=destination.with_suffix('.json')
    feature_path=destination.parent/'training_features.csv'
    if any(p.exists() for p in [destination,sidecar,feature_path]):
        raise FileExistsError('Model version already exists; choose a new output directory to preserve it')
    data_hash=snapshot_hash()
    code_hash={name:sha(V/name) for name in MODEL_CODE_FILES}
    fixtures,obs=load_data();frame=build_features(fixtures,obs)
    model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,fit_intercept=False,max_iter=2000,random_state=0))
    x=frame[['elo_diff']];model.fit(pd.concat([x,-x],ignore_index=True),np.r_[frame.target,1-frame.target])
    codes=sorted(set(fixtures.team_a_code)|set(fixtures.team_b_code))
    import platform,sklearn,scipy
    feature_bytes=frame[['match_id','date','season','a','b','target','elo_diff']].to_csv(index=False).encode()
    excluded=sorted(set(fixtures.canonical_key)-set(frame.match_id))
    meta=dict(task='pre_series_winner_rating_baseline',model_version=MODEL_VERSION,data_cutoff=str(fixtures.date.max()),outcome_policy='played_only_known_no_play_awards_excluded',
        data_snapshot_sha256=data_hash,code_sha256=code_hash,
        created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),training_series=len(frame),source_series=len(fixtures),excluded_series_keys=excluded,team_codes=codes,
        features=['elo_diff'],model_settings=dict(C=.2,fit_intercept=False,max_iter=2000,random_state=0,solver='lbfgs',mirror_augmentation=True),
        training_features_sha256=hashlib.sha256(feature_bytes).hexdigest(),
        runtime=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,sklearn=sklearn.__version__,scipy=scipy.__version__),
        data_date_timezone='Asia/Manila',participant_linkage='admitted_fixture_date_team_only',
        limitations='Neutral historical rating baseline, distinct from the map-share Elo plus residual research candidate. Current roster, confirmed tournament patch, side and draft are not modeled; historical team-code continuity is not independently certified. All available corrected history is used in this final fit; training-fit scores are not evidence of predictive accuracy. No prospective validation is claimed.')
    if snapshot_hash()!=data_hash or any(sha(V/name)!=value for name,value in code_hash.items()):
        raise ValueError('Inputs changed during training; no model was saved')
    destination.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation protects prior versions even when training is invoked twice.
    with destination.open('xb') as out:out.write(pickle.dumps(dict(model=model,metadata=meta)))
    with feature_path.open('xb') as out:out.write(feature_bytes)
    with sidecar.open('x') as out:out.write(json.dumps(dict(**meta,model_sha256=sha(destination)),indent=2)+'\n')
    print(json.dumps(meta,indent=2))
    return meta


def query_features(fixtures,obs,a,b,date):
    teams=set(fixtures.team_a_code)|set(fixtures.team_b_code)
    if a==b or a not in teams or b not in teams:raise ValueError('Use two distinct known team codes')
    day=league_day(date).isoformat()
    if day<=fixtures.date.max():raise ValueError('Scenario must follow the recovered historical cutoff')
    x=fixtures.copy();x['prediction_only']=False
    # Outcome is absent: build_features never uses this row to update historical state.
    query={c:'' for c in x.columns};query.update(date=day,season=999,canonical_key='__forecast_query__',
        team_a_code=a,team_b_code=b,score_a=0,score_b=0,prediction_only=True)
    frame=build_features(pd.concat([x,pd.DataFrame([query])],ignore_index=True),obs)
    row=frame[frame.match_id=='__forecast_query__'].iloc[0]
    if pd.notna(row.target):raise ValueError('Forecast query unexpectedly has an outcome')
    values=pd.DataFrame([{'elo_diff':float(row.elo_diff) if row.a==a else -float(row.elo_diff)}])
    return values


def parse_ledger(content,fields):
    """Validate the complete CSV shape and IDs before consuming or extending it."""
    if not content:return []
    try:rows=list(csv.reader(io.StringIO(content,newline=''),strict=True))
    except csv.Error as error:raise ValueError('Malformed ledger CSV') from error
    if not rows or rows[0]!=fields:raise ValueError('Ledger schema differs')
    records=[];seen=set()
    for values in rows[1:]:
        if not values:continue
        if len(values)!=len(fields):raise ValueError('Malformed ledger row width')
        row=dict(zip(fields,values));identifier=row['forecast_id']
        if not identifier.strip() or identifier in seen:raise ValueError('Empty or duplicate forecast ID in ledger')
        seen.add(identifier);records.append(row)
    return records


def read_ledger(path,fields):
    with Path(path).open(newline='',encoding='utf-8') as stream:
        fcntl.flock(stream,fcntl.LOCK_SH)
        return parse_ledger(stream.read(),fields)


def append_record(path,fields,row):
    """Validate first, then append under lock; preserve valid CSVs without a final newline."""
    if not fields or len(fields)!=len(set(fields)) or 'forecast_id' not in fields:
        raise ValueError('Invalid ledger schema')
    if set(row)!=set(fields):raise ValueError('Record fields differ from ledger schema')
    if not isinstance(row['forecast_id'],str) or not row['forecast_id'].strip():
        raise ValueError('Forecast ID must be nonempty')
    with Path(path).open('a+',newline='',encoding='utf-8') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX);stream.seek(0)
        content=stream.read();records=parse_ledger(content,fields)
        if any(x['forecast_id']==row['forecast_id'] for x in records):raise ValueError('Duplicate forecast ID')
        stream.seek(0,2)
        if content and not content.endswith(('\n','\r')):stream.write('\n')
        writer=csv.DictWriter(stream,fieldnames=fields)
        if not content:writer.writeheader()
        writer.writerow(row);stream.flush()
        import os
        os.fsync(stream.fileno())


def record_forecast(event_time,a,b,p,model_hash,data_hash,url,path=FORECASTS):
    if not isinstance(a,str) or not isinstance(b,str) or not a.strip() or not b.strip() or a.strip()==b.strip():
        raise ValueError('Forecast requires distinct nonempty team codes')
    now=pd.Timestamp.now(tz='UTC');event=pd.Timestamp(aware_utc(event_time))
    if event<=now:raise ValueError('Cannot record a prospective forecast after its event time')
    if not np.isfinite(p) or not 0<=p<=1:raise ValueError('Probability must be between zero and one')
    if not https_source(url):raise ValueError('An attributable fixture source URL is required')
    if any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in [model_hash,data_hash]):raise ValueError('Expected SHA-256 hashes')
    row=dict(forecast_id=str(uuid.uuid4()),created_at_utc=now.isoformat(),event_start_utc=event.isoformat(),
        information_cutoff_utc=now.isoformat(),model_sha256=model_hash,data_snapshot_sha256=data_hash,
        task='pre_series_winner_rating_baseline',team_a=a,team_b=b,probability_a=p,source_fixture_url=url)
    append_record(path,FIELDS,row)
    return row


def record_outcome(forecast_id,outcome,url,forecasts=FORECASTS,outcomes=OUTCOMES):
    rows=[r for r in read_ledger(forecasts,FIELDS) if r['forecast_id']==forecast_id]
    if len(rows)!=1:raise ValueError('Expected one existing forecast')
    now=pd.Timestamp.now(tz='UTC')
    if pd.Timestamp(rows[0]['event_start_utc'])>=now:raise ValueError('Event has not started')
    if outcome not in [0,1] or not https_source(url):raise ValueError('Expected binary outcome and source URL')
    row=dict(forecast_id=forecast_id,outcome_observed_at_utc=now.isoformat(),outcome_a=int(outcome),outcome_source_url=url)
    append_record(outcomes,OUTCOME_FIELDS,row)
    return row


def scenario(args):
    # Check event-time contract before loading model or attempting inference.
    aware_utc(args.event_start)
    # Only the trusted locally generated bundle is supported.
    bundle=pickle.loads(BUNDLE.read_bytes());meta=bundle['metadata']
    if snapshot_hash()!=meta['data_snapshot_sha256']:raise ValueError('Data changed; retrain before forecasting')
    if set(meta['code_sha256'])!=set(MODEL_CODE_FILES):raise ValueError('Model dependency manifest changed; retrain before forecasting')
    if any(sha(V/name)!=value for name,value in meta['code_sha256'].items()):raise ValueError('Model code changed; retrain before forecasting')
    fixtures,obs=load_data();features=query_features(fixtures,obs,args.team_a,args.team_b,args.event_start)
    p=float(bundle['model'].predict_proba(features)[0,1])
    result=dict(probability_team_a=p,team_a=args.team_a,team_b=args.team_b,event_start=args.event_start,model_version=meta.get('model_version','unversioned'),
        historical_data_cutoff=meta['data_cutoff'],scope=meta['limitations'],prospective_recorded=False,
        hypothetical_scenario=not args.record,event_confirmation_status='not_verified_by_this_command')
    if args.record:
        if not args.source_url:raise ValueError('--record requires --source-url')
        result['ledger_record']=record_forecast(args.event_start,args.team_a,args.team_b,p,sha(BUNDLE),snapshot_hash(),args.source_url)
        result['prospective_recorded']=True
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    t=sub.add_parser('train');t.add_argument('--output',type=Path,help='New version output path; existing versions cannot be overwritten')
    o=sub.add_parser('outcome');o.add_argument('--forecast-id',required=True);o.add_argument('--outcome-a',type=int,choices=[0,1],required=True);o.add_argument('--source-url',required=True)
    q=sub.add_parser('scenario');q.add_argument('--team-a',required=True);q.add_argument('--team-b',required=True)
    q.add_argument('--event-start',required=True);q.add_argument('--record',action='store_true');q.add_argument('--source-url')
    args=parser.parse_args()
    if args.command=='train':train(args.output)
    elif args.command=='scenario':scenario(args)
    else:print(json.dumps(record_outcome(args.forecast_id,args.outcome_a,args.source_url),indent=2))
