"""M8 dry run (round 25, 2026-12-05): replay M7 World Championship as if it were M8.
Model chances come from the frozen international model (k32, regress 0.9, k_off 16) with ratings as they stood
before M7's first day (no updates during M7, as in the M8 pick log), and also walk-forward (updated after each day)
for reference. A stand-in 'Frenx' column (pick the team whose league has the better international record, 60%)
exercises score_picks.py; it is NOT Frenx. Writes dryrun_m7/frenx_picks_m7_dryrun.csv and prints the scorer output.
"""
import csv, datetime as dt, itertools, subprocess, sys
from pathlib import Path
V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else V / 'picks/dryrun_m7'
OUT.mkdir(parents=True, exist_ok=True)
ev = bt.load(); m7 = [e for e in ev if e['tournament'] == 'M7 World Championship' and e['s1'] != e['s2']]
start = min(e['day'] for e in m7)
eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); live = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16)
rec = {}
for day, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e in m7: rec[e['sid']] = dict(frozen=bt.series_p(eng.predict(e), e['bo']), walk=bt.series_p(live.predict(e), e['bo']))
    for e in g:
        if day < start: eng.update(e)
        live.update(e)
rows = []
for e in m7:
    a, b = (t.split('|', 1)[1] for t in e['teams']); ha, hb = e['homes']
    order = {'MPL PH': 3, 'MPL ID': 2, 'MPL MY': 1}
    pick = a if order.get(ha, 0) >= order.get(hb, 0) else b
    t0 = dt.datetime.fromisoformat(e['day'] + 'T00:00:00+00:00')
    rows.append(dict(logged_at_utc=(t0 - dt.timedelta(hours=2)).isoformat().replace('+00:00', 'Z'), match_start_utc=t0.isoformat().replace('+00:00', 'Z'),
                     league='International', event='M7 World Championship (dry run)', team_a=a, team_b=b, best_of=e['bo'], frenx_pick=pick,
                     frenx_confidence=60, reason_tags='region', model_prob_a=round(rec[e['sid']]['frozen'], 3), winner=a if e['s1'] > e['s2'] else b,
                     score=f"{e['s1']}-{e['s2']}", notes=f"walk-forward model {rec[e['sid']]['walk']:.3f}; stand-in picks, not Frenx"))
f = OUT / 'frenx_picks_m7_dryrun.csv'
with open(f, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
acc = lambda k: sum((rec[e['sid']][k] > .5) == (e['s1'] > e['s2']) for e in m7) / len(m7)
print(f'M7 series {len(m7)} from {start}; model frozen at start {acc("frozen"):.1%}, walk-forward {acc("walk"):.1%}')
print(subprocess.run([sys.executable, '-I', str(V / 'picks/score_picks.py'), str(f)], capture_output=True, text=True).stdout)
