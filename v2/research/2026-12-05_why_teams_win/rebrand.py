"""Round 176 (Frenx-style): franchise-slot sales / rebrands. Team-season player sets from the series lineups in
events() (players seen in 3+ of the team's series). For each team-season, the previous season of the same league:
'renamed_core' = org name (rivalry.org) not in the previous season but >=3 players come from one previous team;
'same_name_new' = same org name as a previous-season team but <=1 player shared with it; else 'normal' (incl. new
teams). First-5-series residuals (result minus rolling ensemble) per category; residual term (category flag team1
minus team2, first 5 series) on the rolling ensemble 2023-26, series bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from rivalry import org, fit1, cmp
EV = events(); E = {e['sid']: e for e in EV}
cnt = collections.defaultdict(collections.Counter); lg = {}; first = {}
for e in EV:
    if e['kind'] != 'domestic': continue
    lg[e['tournament']] = e['league']; first.setdefault(e['tournament'], e['day'])
    for t, ps in zip(e['teams'], e['players']):
        for p in ps: cnt[(e['tournament'], t)][p] += 1
core = {k: {p for p, c in v.items() if c >= 3} for k, v in cnt.items()}
byl = collections.defaultdict(list)
for t in first: byl[lg[t]].append(t)
for L in byl: byl[L].sort(key=lambda t: first[t])
cat = {}
for L, ts in byl.items():
    for i in range(1, len(ts)):
        prev = [k for k in core if k[0] == ts[i - 1]]; cur = [k for k in core if k[0] == ts[i]]
        porgs = {org(k[1]): core[k] for k in prev}
        for k in cur:
            o = org(k[1]); best = max((len(core[k] & core[q]) for q in prev), default=0)
            if o not in porgs and best >= 3: cat[k] = 'renamed_core'
            elif o in porgs and len(core[k] & porgs[o]) <= 1 and core[k]: cat[k] = 'same_name_new'
            else: cat[k] = 'normal'
R = []; seen = collections.Counter()
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); t = r['tournament']
    ka, kb = (t, e['teams'][0]), (t, e['teams'][1]); seen[ka] += 1; seen[kb] += 1
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)),
                  ca=cat.get(ka, 'normal') if seen[ka] <= 5 else 'later', cb=cat.get(kb, 'normal') if seen[kb] <= 5 else 'later'))
def feat(v, x): return (x['ca'] == v) - (x['cb'] == v)
def desc(v):
    rows = [x for x in R if feat(v, x)]
    if not rows: return None
    a = np.array([(x['y'] if feat(v, x) > 0 else 1 - x['y'], x['p'] if feat(v, x) > 0 else 1 - x['p']) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return out
VARS = ('renamed_core', 'same_name_new', 'normal')
out = {'team_seasons': collections.Counter(cat.values()), 'examples': {v: [f'{k[0]} | {k[1]}' for k, c in cat.items() if c == v][:6] for v in VARS[:2]},
       'first5_vs_expected': {v: desc(v) for v in VARS},
       'rolling_2023_26': {v: cmp(roll(v, range(2023, 2027))) for v in VARS[:2]}, 'tune_2021_22': {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS[:2]}}
(HERE / 'out_rebrand.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
