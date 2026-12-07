"""Round 178 (Frenx-style): late-season 'nothing to play for'. Domestic regular seasons (sid code not ending PL).
Playoff spots K = distinct teams in that tournament's playoff series. Before each regular-season series (list
order), with current series wins W and remaining regular-season series R per team: locked_in(t) if fewer than K
other teams could still reach W(t) (W+R >= W(t)); locked_out(t) if K or more others already have more wins than
W(t)+R(t). Ties ignored, so locks are conservative. Seed-within-playoffs locks not modelled (byes vary by season).
Do locked teams beat or miss the rolling ensemble vs unlocked? Residual term (locked team1 minus team2; and
locked-vs-unlocked only), rolling 2023-26, series bootstrap. No earlier domestic stakes test (R66 was internationals)."""
import collections, csv, json, math
import numpy as np
from common import HERE, events
from rivalry import fit1, cmp
EV = events(); E = {e['sid']: e for e in EV}
by_t = collections.defaultdict(list)
for e in EV:
    if e['kind'] == 'domestic' and e['s1'] != e['s2']: by_t[e['tournament']].append(e)
lock = {}
for t, L in by_t.items():
    reg = [e for e in L if not e['sid'].split('-')[1].endswith('PL')]; pl = [e for e in L if e['sid'].split('-')[1].endswith('PL')]
    K = len({x for e in pl for x in e['teams']})
    if not reg or not K: continue
    teams = {x for e in reg for x in e['teams']}; W = collections.Counter(); R = collections.Counter(x for e in reg for x in e['teams'])
    for e in reg:
        st = {}
        for x in e['teams']:
            others = [o for o in teams if o != x]
            if sum(W[o] + R[o] >= W[x] for o in others) < K: st[x] = 'in'
            elif sum(W[o] > W[x] + R[x] for o in others) >= K: st[x] = 'out'
            else: st[x] = 'open'
        lock[e['sid']] = (st[e['teams'][0]], st[e['teams'][1]], K)
        a, b = e['teams']; R[a] -= 1; R[b] -= 1; W[a if e['s1'] > e['s2'] else b] += 1
Rw = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    if r['sid'] not in lock: continue
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); la, lb, K = lock[r['sid']]
    Rw.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), la=la, lb=lb))
def feat(v, x):
    a = x['la'] != 'open'; b = x['lb'] != 'open'
    if v == 'locked': return a - b
    if v == 'locked_in': return (x['la'] == 'in') - (x['lb'] == 'in')
    if v == 'locked_out': return (x['la'] == 'out') - (x['lb'] == 'out')
def desc(v):
    rows = [x for x in Rw if feat(v, x)]
    if not rows: return None
    a = np.array([(x['y'] if feat(v, x) > 0 else 1 - x['y'], x['p'] if feat(v, x) > 0 else 1 - x['p']) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in Rw if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in Rw if x['year'] == yr]
    return out
VARS = ('locked', 'locked_in', 'locked_out')
out = {'regular_series_rolling': len(Rw), 'states': dict(collections.Counter(s for x in Rw for s in (x['la'], x['lb']))),
       'locked_vs_open': {v: desc(v) for v in VARS},
       'tune_2021_22': {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS}, 'rolling_2023_26': {v: cmp(roll(v, range(2023, 2027))) for v in VARS}}
(HERE / 'out_tanking.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
