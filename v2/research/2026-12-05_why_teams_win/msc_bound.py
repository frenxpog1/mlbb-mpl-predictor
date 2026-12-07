"""Round 186 (Frenx-style): MSC/M-bound teams in their last domestic games. For each MSC/M event, participating orgs
(rivalry.org of its team keys) and start date. A domestic series is 'pre-event' for a team if that team's org plays
the event and the series falls in the 30 days before its start (typically domestic playoffs right after
qualification). Do bound teams under-perform the rolling ensemble (saving strategies, travel prep)? Describe +
residual term (flag team1 minus team2), rolling 2023-26, series bootstrap, tuning 2021-22. Overlap: R4 found no
post-MSC/M slump; R92 MSC champs at next M."""
import collections, csv, json, math, datetime as dt
import numpy as np
from common import HERE, events
from rivalry import org, fit1, cmp
EV = events(); E = {e['sid']: e for e in EV}
ev_start = {}; ev_orgs = collections.defaultdict(set)
for e in EV:
    if e['kind'] == 'international' and (e['tournament'].startswith('MSC') or e['tournament'].startswith('M')):
        ev_start.setdefault(e['tournament'], e['day'])
        for k in e['teams']: ev_orgs[e['tournament']].add(org(k))
bound = collections.defaultdict(list)  # org -> [start dates]
for t, d in ev_start.items():
    for o in ev_orgs[t]: bound[o].append(dt.date.fromisoformat(d))
def flag(k, day):
    d = dt.date.fromisoformat(day); return any(0 < (s - d).days <= 30 for s in bound.get(org(k), []))
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), f=flag(e['teams'][0], e['day']) - flag(e['teams'][1], e['day']),
                  pl=r['sid'].split('-')[1].endswith('PL')))
def desc(rows):
    rows = [x for x in rows if x['f']]
    if not rows: return None
    a = np.array([(x['y'] if x['f'] > 0 else 1 - x['y'], x['p'] if x['f'] > 0 else 1 - x['p']) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), bound_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
def roll(years):
    o = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: x['f'])
        o += [(x, 1 / (1 + math.exp(-(x['o'] + b * x['f'])))) for x in R if x['year'] == yr]
    return o
out = {'events': len(ev_start), 'flagged_series': sum(1 for x in R if x['f']), 'all': desc(R), 'playoffs': desc([x for x in R if x['pl']]),
       'regular': desc([x for x in R if not x['pl']]), 'tune_2021_22': cmp(roll(range(2021, 2023)))['dLL'], 'rolling_2023_26': cmp(roll(range(2023, 2027))),
       'full_coef': round(fit1(R, lambda x: x['f']), 3)}
(HERE / 'out_msc_bound.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
