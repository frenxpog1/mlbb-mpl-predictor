"""Round 165 (Frenx-style): lower-bracket run momentum. Bracket coding differs across pages, so the bracket side is
defined from results: within a domestic playoff stage (sid code ending PL), a team that already lost a playoff series
and is still playing = lower-bracket team; a team with no playoff loss yet = upper. Lower-vs-upper meetings
(lower finals vs upper-final loser excluded: both have lost; so mainly grand finals and lower-bracket teams meeting
an unbeaten side) and run length (series won since its loss). Does the lower-bracket team beat the rolling
ensemble's expectation? Residual terms: lb (+1 if team1 lower, -1 if team2 lower), lb x run length. Rolling 2023-26,
series bootstrap, tuning 2021-22. Internationals not tested here (no rolling series predictions; knockout formats
vary). Overlaps: R69 previous-day maps (null), R117 streaks (null)."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
ev = events(); info = {}
lost = collections.defaultdict(set); run = collections.Counter()
for e in ev:
    if e['kind'] != 'domestic' or e['s1'] == e['s2']: continue
    code = e['sid'].split('-')[1]
    if not code.endswith('PL'): continue
    t = (e['tournament'], code); a, b = e['teams']
    la, lb_ = a in lost[t], b in lost[t]
    if la != lb_:
        info[e['sid']] = dict(lb=1 if la else -1, run=run[(t, a)] if la else run[(t, b)])
    elif la and lb_: info[e['sid']] = dict(lb=0, run=0, both=True)
    w, l = (a, b) if e['s1'] > e['s2'] else (b, a)
    lost[t].add(l); run[(t, w)] += 1 if w in lost[t] else 0
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), league=r['league'], p=p, o=math.log(p / (1 - p)), I=info.get(r['sid'])))
def feat(v, x):
    I = x['I']
    if not I or not I['lb']: return 0.
    return I['lb'] if v == 'lb' else I['lb'] * min(I['run'], 4)
def fit1(xs, f):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x)
            if not v: continue
            q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b) / h
    return b
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return out
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(165)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
def desc(rows):
    rows = [x for x in rows if x['I'] and x['I']['lb']]
    if not rows: return None
    a = np.array([(x['y'] if x['I']['lb'] == 1 else 1 - x['y'], x['p'] if x['I']['lb'] == 1 else 1 - x['p']) for x in rows])
    se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), lower_team_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3),
                excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
out = {'n_playoff_rolling': sum(1 for x in R if x['I']), 'lower_vs_upper': desc(R),
       'by_run': {str(k): desc([x for x in R if x['I'] and x['I']['lb'] and min(x['I']['run'], 3) == k]) for k in (0, 1, 2, 3)},
       'by_league': {l: desc([x for x in R if x['league'] == l]) for l in sorted({x['league'] for x in R})},
       'years_2023_26': desc([x for x in R if x['year'] >= 2023])}
out['tune_2021_22'] = {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in ('lb', 'lb_x_run')}
out['rolling_2023_26'] = {v: cmp(roll(v, range(2023, 2027))) for v in ('lb', 'lb_x_run')}
out['full_coef'] = {v: round(fit1(R, lambda x, v=v: feat(v, x)), 3) for v in ('lb', 'lb_x_run')}
(HERE / 'out_lower_bracket.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
