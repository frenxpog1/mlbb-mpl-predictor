"""Versioned research candidate: Kalman map ratings with a season-start uncertainty bump (kalman_map_v1_2026-12-04).

Created December 4, 2026 from the ambitious-methods round (research/2026-12-04_ambitious/). It is a SEPARATE research
candidate. The default reference model (rating_played_only_v1_2026-12-04) is unchanged.

Frozen settings: q=0.0 (no daily drift), season bump=0.4, initial variance=0.8. These are the settings the rolling
tuning procedure picked for S15-S18 using S9..S14+ only. Calibration: mirrored logistic, C=0.2, no intercept, on the
log-odds of the best-of-N series probability, trained on S7-S18 walk-forward scores.
Selection history: 13 candidates were compared on reused S12-S17; none was significant after Holm correction.
No prospective validation exists.

The bundle is JSON (no pickle). Commands, from FrenzPredictionModel/:
  python3 v2/kalman_candidate.py train                     # refuses to overwrite an existing version
  python3 v2/kalman_candidate.py verify                    # hash, refit and walk-forward parity checks
  python3 v2/kalman_candidate.py scenario --team-a tlph --team-b rora --best-of 3 --event-start 2027-03-01T17:00:00+08:00 --mpl-season 19 [--record --source-url https://...]
  python3 v2/kalman_candidate.py live --team-a tlph --team-b rora --best-of 5 --maps tlph,rora,tlph   # in-series, hypothetical unless --record
  python3 v2/kalman_candidate.py outcome --forecast-id ID --outcome-a 1 --source-url https://...
"""
import argparse, datetime, hashlib, json, sys, uuid
from math import comb
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
V = Path(__file__).resolve().parent
sys.path.insert(0, str(V))
from input_validation import aware_utc, https_source
from series_forecast import append_record, read_ledger

MODEL_VERSION = 'kalman_map_v1_2026-12-04'
DIR = V / 'outputs/series_research/models' / MODEL_VERSION
BUNDLE = DIR / 'kalman_bundle.json'
RES = V / 'research/2026-12-04_ambitious'
INPUTS = {'series': RES / 'data/series.csv', 'maps': RES / 'data/maps.csv'}
CODE_FILES = ['kalman_candidate.py', 'series_forecast.py', 'input_validation.py']
CONFIG = dict(q=0.0, bump=0.4, v0=0.8, C=0.2, first_calibration_season=7)
FORECASTS = V / 'data/prospective_forecasts_kalman_map_v1.csv'
OUTCOMES = V / 'data/prospective_outcomes_kalman_map_v1.csv'
LIVE = V / 'data/prospective_live_forecasts_kalman_map_v1.csv'
FIELDS = ['forecast_id', 'created_at_utc', 'event_start_utc', 'information_cutoff_utc', 'model_sha256',
          'data_snapshot_sha256', 'task', 'team_a', 'team_b', 'probability_a', 'source_fixture_url']
OUTCOME_FIELDS = ['forecast_id', 'outcome_observed_at_utc', 'outcome_a', 'outcome_source_url']
LIVE_FIELDS = FIELDS + ['best_of', 'maps_so_far', 'momentum_logit']
TASK = 'pre_series_winner_kalman_map_v1'
LIVE_TASK = 'in_series_winner_kalman_map_v1'


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot_hash(): return hashlib.sha256(''.join(sha(p) for p in INPUTS.values()).encode()).hexdigest()
def sig(x): return 1 / (1 + np.exp(-x))
def logit(p): p = min(max(p, 1e-9), 1 - 1e-9); return float(np.log(p / (1 - p)))


def series_p(p, best_of, wins_a=0, wins_b=0):
    """P(team A wins a best-of-N series) from map win probability p, given the current map score."""
    k = (best_of + 1) // 2
    need_a, need_b = k - wins_a, k - wins_b
    if need_a <= 0: return 1.0
    if need_b <= 0: return 0.0
    return sum(comb(need_a - 1 + j, j) * p ** need_a * (1 - p) ** j for j in range(need_b))


class KalmanState:
    def __init__(s, q, bump, v0): s.q, s.b, s.v0 = q, bump, v0; s.mu, s.v = {}, {}; s.last = None; s.season = None
    def ensure(s, t):
        if t not in s.mu: s.mu[t], s.v[t] = 0.0, s.v0
    def season_start(s, teams):
        present = [t for t in teams if t in s.mu]
        if present:
            m = float(np.mean([s.mu[t] for t in present]))
            for t in s.mu: s.mu[t] -= m
        for t in s.v: s.v[t] += s.b
    def advance(s, date):
        if s.last is not None and s.q:
            dt = (pd.Timestamp(date) - pd.Timestamp(s.last)).days
            for t in s.v: s.v[t] = min(s.v[t] + s.q * dt, s.v0 + s.b)
        s.last = date
    def map_p(s, a, b):
        s.ensure(a); s.ensure(b)
        return float(sig((s.mu[a] - s.mu[b]) / np.sqrt(1 + np.pi * (s.v[a] + s.v[b]) / 8)))
    def update(s, results):
        """results: list of (a, b, y) map results from ONE matchday; batch moment-matched update."""
        g, h = {}, {}
        for a, b, y in results:
            s.ensure(a); s.ensure(b); p = sig(s.mu[a] - s.mu[b])
            for t, sg in [(a, 1), (b, -1)]: g[t] = g.get(t, 0) + sg * (y - p); h[t] = h.get(t, 0) + p * (1 - p)
        for t in g:
            s.v[t] = 1 / (1 / s.v[t] + h[t]); s.mu[t] += s.v[t] * g[t]
    def copy(s):
        c = KalmanState(s.q, s.b, s.v0); c.mu, c.v, c.last, c.season = dict(s.mu), dict(s.v), s.last, s.season; return c


def walk_forward(series, maps, cfg=CONFIG, on_series=None):
    """Replay history day by day. Each series is scored from ratings built only from earlier days.
    on_series(state, row) may be called before the day's update (used by the live backtest)."""
    st = KalmanState(cfg['q'], cfg['bump'], cfg['v0']); rows = []
    for date, day in series.sort_values(['date', 'canonical_key']).groupby('date', sort=True):
        season = int(day.season.iloc[0])
        if season != st.season:
            sd = series[series.season == season]
            st.season_start(sorted(set(sd.team_a_code) | set(sd.team_b_code))); st.season = season
        st.advance(date)
        for x in day.itertuples():
            a, b = sorted([x.team_a_code, x.team_b_code])
            y = int((x.score_a > x.score_b) if a == x.team_a_code else (x.score_b > x.score_a))
            pm = st.map_p(a, b)
            rows.append(dict(key=x.canonical_key, date=date, season=season, a=a, b=b, y=y, best_of=int(x.best_of), map_p=pm,
                             score=logit(series_p(pm, int(x.best_of)))))
            if on_series is not None: on_series(st, rows[-1])
        dm = maps[maps.canonical_key.isin(day.canonical_key)].sort_values(['canonical_key', 'game'])
        st.update([(m.blue, m.red, int(m.winner == m.blue)) for m in dm.itertuples()])
    return st, pd.DataFrame(rows)


def fit_calibrator(frame, C):
    x = frame[['score']].values; y = frame.y.values
    X = np.vstack([x, -x]); Y = np.r_[y, 1 - y]; scale = float(np.sqrt((X ** 2).mean()))
    m = LogisticRegression(C=C, fit_intercept=False, max_iter=2000).fit(X / scale, Y)
    return dict(coef=float(m.coef_[0, 0]), scale=scale)


def calibrate(score, cal): return float(sig(cal['coef'] * score / cal['scale']))


def load_inputs():
    return pd.read_csv(INPUTS['series']), pd.read_csv(INPUTS['maps'])


def build_bundle():
    ser, maps = load_inputs()
    st, wf = walk_forward(ser, maps)
    cal = fit_calibrator(wf[wf.season >= CONFIG['first_calibration_season']], CONFIG['C'])
    # Live momentum term is fixed at 0: once ratings update after each map, the fitted momentum is ~0 (-0.03 on S8-S18)
    # and adding it did not help in the rolling backtest (research/2026-12-04_ambitious/live_backtest.py).
    from_live = {'momentum_logit': 0.0}
    return dict(metadata=dict(model_version=MODEL_VERSION, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                              status='research_candidate_not_default', config=CONFIG, data_cutoff=str(ser.date.max()),
                              data_snapshot_sha256=snapshot_hash(), input_sha256={k: sha(p) for k, p in INPUTS.items()},
                              code_sha256={n: sha(V / n) for n in CODE_FILES}, series=len(ser), maps=len(maps),
                              last_season=int(ser.season.max()),
                              last_season_teams=sorted(set(ser[ser.season == ser.season.max()].team_a_code) | set(ser[ser.season == ser.season.max()].team_b_code)),
                              limitations=['Team codes only: off-season roster moves are not reflected until maps are played',
                                           'Only MPL PH teams are rated; teams from other leagues are unknown',
                                           'Retrospective evaluation on reused seasons only; no prospective record']),
                calibrator=cal, momentum_logit=float(from_live['momentum_logit']),
                state=dict(mu=st.mu, v=st.v, last=st.last, season=st.season),
                walkforward=wf[['key', 'season', 'y', 'score']].to_dict('records'))


def train():
    if DIR.exists(): raise SystemExit(f'{DIR} exists; versions are never overwritten')
    b = build_bundle(); DIR.mkdir(parents=True)
    BUNDLE.write_text(json.dumps(b, indent=1, sort_keys=True))
    (DIR / 'artifact_manifest.json').write_text(json.dumps(dict(bundle_sha256=sha(BUNDLE), **{k: b['metadata'][k] for k in ['model_version', 'data_snapshot_sha256', 'code_sha256', 'input_sha256']}), indent=1))
    print(json.dumps(dict(written=str(BUNDLE), sha256=sha(BUNDLE)), indent=1))


def load_bundle(check=True):
    b = json.loads(BUNDLE.read_text()); m = b['metadata']
    if check:
        if snapshot_hash() != m['data_snapshot_sha256']: raise SystemExit('Data changed; train a new version before forecasting')
        bad = [n for n, h in m['code_sha256'].items() if sha(V / n) != h]
        if bad: raise SystemExit('Model code changed (' + ', '.join(bad) + '); train a new version before forecasting')
        man = json.loads((DIR / 'artifact_manifest.json').read_text())
        if man['bundle_sha256'] != sha(BUNDLE): raise SystemExit('Bundle file altered')
    return b


def verify():
    b = load_bundle(); new = build_bundle(); out = {}
    out['calibrator_refit_abs_diff'] = abs(new['calibrator']['coef'] - b['calibrator']['coef'])
    out['state_refit_max_abs_diff'] = max(abs(new['state']['mu'][t] - b['state']['mu'][t]) for t in b['state']['mu'])
    old = pd.DataFrame(b['walkforward']); nw = pd.DataFrame(new['walkforward'])
    out['walkforward_score_max_abs_diff'] = float((old.score - nw.score).abs().max())
    # parity with the research run for seasons where rolling tuning picked this same configuration
    rp = pd.read_csv(RES / 'out_predictions.csv'); chosen = json.loads((RES / 'out_chosen_configs.json').read_text())
    same = [s for s in range(12, 19) if chosen[f'kalman|S{s}'] == 'S:kalman_q0.0_b0.4_v0.8']
    nw2 = nw.copy(); preds = []
    for s in same:
        cal = fit_calibrator(nw2[(nw2.season >= 7) & (nw2.season < s)], CONFIG['C'])
        preds += [(k, calibrate(sc, cal)) for k, sc in nw2[nw2.season == s][['key', 'score']].values]
    P = pd.DataFrame(preds, columns=['key', 'p']).merge(rp[['key', 'kalman']], on='key')
    out['research_parity_seasons'] = same; out['research_parity_max_abs_diff'] = float((P.p - P.kalman).abs().max())
    y = nw2.set_index('key').loc[P.key, 'y'].values
    out['frozen_config_S15_S18_accuracy'] = float(((P.p > .5) == y).mean()); out['n'] = len(P)
    out['passed'] = out['calibrator_refit_abs_diff'] < 1e-9 and out['state_refit_max_abs_diff'] < 1e-9 and out['research_parity_max_abs_diff'] < 1e-9
    (V / f'outputs/series_research/models/{MODEL_VERSION}_verification.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    if not out['passed']: raise SystemExit(1)


def state_for(b, event_start, season=None):
    st = KalmanState(CONFIG['q'], CONFIG['bump'], CONFIG['v0'])
    st.mu, st.v, st.last, st.season = dict(b['state']['mu']), dict(b['state']['v']), b['state']['last'], b['state']['season']
    if season is not None and season > st.season:  # a new MPL PH season: same uncertainty bump as in training
        st.season_start(b['metadata']['last_season_teams']); st.season = season
    st.advance(pd.Timestamp(aware_utc(event_start)).date().isoformat())
    return st


def predict(b, a, bt, best_of, event_start, maps_so_far=(), season=None):
    if best_of not in (1, 3, 5, 7): raise SystemExit('best-of must be 1, 3, 5 or 7')
    for t in (a, bt):
        if t not in b['state']['mu']: raise SystemExit(f'Unknown team code {t!r}; this model only rates MPL PH teams: ' + ', '.join(sorted(b['state']['mu'])))
    st = state_for(b, event_start, season); wa = wb = 0; mom = 0.0
    for w in maps_so_far:
        if w not in (a, bt): raise SystemExit('Map winners must be one of the two teams')
        st.update([(a, bt, int(w == a))]); wa += w == a; wb += w == bt
        mom = b['momentum_logit'] if w == a else -b['momentum_logit']
    if max(wa, wb) >= (best_of + 1) // 2: raise SystemExit('Series already decided')
    pm = st.map_p(a, bt); pm_next = float(sig(logit(pm) + mom))
    if not maps_so_far: return dict(probability_a=calibrate(logit(series_p(pm, best_of)), b['calibrator']), map_p=pm)
    # live: next map with momentum, later maps without
    k = (best_of + 1) // 2
    p = pm_next * series_p(pm, best_of, wa + 1, wb) + (1 - pm_next) * series_p(pm, best_of, wa, wb + 1)
    return dict(probability_a=float(p), map_p=pm, next_map_p=pm_next, score=f'{wa}-{wb}', momentum_logit=mom)


def record(path, fields, row): append_record(path, fields, row); return row


def scenario(args, live=False):
    b = load_bundle(); maps_so_far = [m for m in (args.maps.split(',') if live and args.maps else []) if m]
    res = predict(b, args.team_a, args.team_b, args.best_of, args.event_start, maps_so_far, args.mpl_season)
    res['mpl_season'] = args.mpl_season
    res.update(team_a=args.team_a, team_b=args.team_b, best_of=args.best_of, model_version=MODEL_VERSION,
               data_cutoff=b['metadata']['data_cutoff'], limitations=b['metadata']['limitations'], recorded=False)
    if args.record:
        now = pd.Timestamp.now(tz='UTC'); event = pd.Timestamp(aware_utc(args.event_start))
        if event <= now: raise SystemExit('Cannot record: event time is not in the future (for live, use the next map start time)')
        if not args.source_url or not https_source(args.source_url): raise SystemExit('--record needs an https --source-url for the fixture')
        row = dict(forecast_id=str(uuid.uuid4()), created_at_utc=now.isoformat(), event_start_utc=event.isoformat(),
                   information_cutoff_utc=now.isoformat(), model_sha256=sha(BUNDLE), data_snapshot_sha256=snapshot_hash(),
                   task=LIVE_TASK if live else TASK, team_a=args.team_a, team_b=args.team_b,
                   probability_a=res['probability_a'], source_fixture_url=args.source_url)
        if live: row.update(best_of=args.best_of, maps_so_far='|'.join(maps_so_far), momentum_logit=res.get('momentum_logit', 0.0))
        path, fields = (LIVE, LIVE_FIELDS) if live else (FORECASTS, FIELDS)
        same = lambda r: (r['task'] == row['task'] and r['event_start_utc'] == row['event_start_utc'] and
                          sorted([r['team_a'], r['team_b']]) == sorted([row['team_a'], row['team_b']]) and
                          (not live or r['maps_so_far'] == row['maps_so_far']))
        if path.exists() and any(same(r) for r in read_ledger(path, fields)):
            raise SystemExit('A forecast for this fixture (and map state) is already recorded; the first one stands')
        res['ledger_record'] = record(LIVE if live else FORECASTS, LIVE_FIELDS if live else FIELDS, row); res['recorded'] = True
    print(json.dumps(res, indent=1))


def outcome(args):
    rows = [r for p, f in [(FORECASTS, FIELDS), (LIVE, LIVE_FIELDS)] if p.exists() for r in read_ledger(p, f) if r['forecast_id'] == args.forecast_id]
    if len(rows) != 1: raise SystemExit('Expected exactly one existing forecast with that ID')
    now = pd.Timestamp.now(tz='UTC')
    if pd.Timestamp(rows[0]['event_start_utc']) >= now: raise SystemExit('Event has not started')
    if not https_source(args.source_url): raise SystemExit('Need an https result source')
    row = dict(forecast_id=args.forecast_id, outcome_observed_at_utc=now.isoformat(), outcome_a=int(args.outcome_a), outcome_source_url=args.source_url)
    print(json.dumps(record(OUTCOMES, OUTCOME_FIELDS, row), indent=1))


if __name__ == '__main__':
    pa = argparse.ArgumentParser(); sub = pa.add_subparsers(dest='command', required=True)
    sub.add_parser('train'); sub.add_parser('verify')
    for name in ['scenario', 'live']:
        q = sub.add_parser(name); q.add_argument('--team-a', required=True); q.add_argument('--team-b', required=True)
        q.add_argument('--best-of', type=int, default=3); q.add_argument('--event-start', default=datetime.datetime.now(datetime.timezone.utc).isoformat())
        q.add_argument('--record', action='store_true'); q.add_argument('--source-url')
        q.add_argument('--mpl-season', type=int, help='MPL PH season number for a regular MPL match (e.g. 19). Omit for non-MPL events such as M8.')
        if name == 'live': q.add_argument('--maps', required=True, help='comma-separated winners of the maps played so far, in order')
    o = sub.add_parser('outcome'); o.add_argument('--forecast-id', required=True); o.add_argument('--outcome-a', type=int, choices=[0, 1], required=True); o.add_argument('--source-url', required=True)
    a = pa.parse_args()
    {'train': lambda: train(), 'verify': lambda: verify(), 'scenario': lambda: scenario(a), 'live': lambda: scenario(a, True), 'outcome': lambda: outcome(a)}[a.command]()
