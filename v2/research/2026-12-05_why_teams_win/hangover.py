"""Round 173 (Frenx-style): champion hangover. Domestic champion / runner-up = winner / loser of the last playoff
series (sid code ending PL) of each league-season; MSC/M champion = winner of each international's last series.
Orgs matched by name as in rivalry.py. Flags for every series of the next domestic season of that league (for
international champions: the org's first domestic season starting after the event). Does the flagged team beat the
rolling ensemble (full season, first 21 days)? Residual terms: champ (team1 minus team2), runner_up, intl_champ.
Rolling 2023-26, series bootstrap, tuning 2021-22."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, ll, events
from rivalry import org, fit1, cmp   # noqa  (rivalry.py runs its analysis on import; outputs unchanged)
EV = events(); E = {e['sid']: e for e in EV}
seasons = collections.defaultdict(list)
for e in EV:
    if e['s1'] != e['s2']: seasons[(e['kind'], e['league'] if e['kind'] == 'domestic' else 'INTL', e['tournament'])].append(e)
start = {k[2]: min(x['day'] for x in v) for k, v in seasons.items()}
dom = collections.defaultdict(list)
for (kind, lg, t), v in seasons.items():
    if kind == 'domestic': dom[lg].append(t)
for lg in dom: dom[lg].sort(key=lambda t: start[t])
flags = collections.defaultdict(dict)   # tournament -> org -> set of flags
for lg, ts in dom.items():
    for i, t in enumerate(ts[:-1]):
        pl = [e for e in seasons[('domestic', lg, t)] if e['sid'].split('-')[1].endswith('PL')]
        if not pl: continue
        f = pl[-1]; w, l = (f['teams'][0], f['teams'][1]) if f['s1'] > f['s2'] else (f['teams'][1], f['teams'][0])
        nxt = ts[i + 1]; flags[nxt].setdefault(org(w), set()).add('champ'); flags[nxt].setdefault(org(l), set()).add('runner_up')
for (kind, lg, t), v in seasons.items():
    if kind != 'international': continue
    f = v[-1]; w = f['teams'][0] if f['s1'] > f['s2'] else f['teams'][1]; o = org(w); end = f['day']
    for L, ts in dom.items():
        later = [x for x in ts if start[x] > end and any(org(a) == o for e in seasons[('domestic', L, x)] for a in e['teams'])]
        if later: flags[later[0]].setdefault(o, set()).add('intl_champ'); break
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); fl = flags.get(r['tournament'], {})
    a, b = org(e['teams'][0]), org(e['teams'][1])
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), fa=fl.get(a, set()), fb=fl.get(b, set()),
                  early=(dt.date.fromisoformat(e['day']) - dt.date.fromisoformat(start[r['tournament']])).days < 21))
def feat(v, x): return (v in x['fa']) - (v in x['fb'])
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return out
def desc(v, rows):
    rows = [x for x in rows if feat(v, x)]
    if not rows: return None
    a = np.array([(x['y'] if feat(v, x) > 0 else 1 - x['y'], x['p'] if feat(v, x) > 0 else 1 - x['p']) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
VARS = ('champ', 'runner_up', 'intl_champ')
out = {'flagged_team_seasons': sum(len(v) for v in flags.values())}
out['describe'] = {v: {'season': desc(v, R), 'first_21_days': desc(v, [x for x in R if x['early']]), 'rest': desc(v, [x for x in R if not x['early']])} for v in VARS}
out['tune_2021_22'] = {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS}
out['rolling_2023_26'] = {v: cmp(roll(v, range(2023, 2027))) for v in VARS}
(HERE / 'out_hangover.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
