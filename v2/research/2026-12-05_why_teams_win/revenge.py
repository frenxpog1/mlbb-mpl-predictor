"""Round 162: revenge rematches (Frenx-style hypothesis). For each domestic series in the rolling predictions, find
the two teams' previous meeting in the same tournament (season; playoff rematches of regular-season meetings
included). r = +1 if team1 lost that meeting, -1 if won. Does last meeting's loser beat the ensemble's expectation
(adaptation/prep) or does the winner keep a matchup edge (r coef < 0)? Variants: sign; sign x sweep; sign x close;
playoff-only; days-between split. Offset logistic on logit(ensemble), coef fitted on earlier years only;
rolling 2023-26, series bootstrap; tuning view 2021-22. Internationals have no rolling predictions (not tested)."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, ll, events
ev = events(); last = {}; info = {}
for e in ev:                                # list order = chronological
    if e['s1'] == e['s2']: continue
    a, b = e['teams']; key = frozenset((a, b))
    if key in last:
        pw, pm, pday, pl = last[key]
        r = 1 if pw == b else -1            # +1: team1 lost last time
        info[e['sid']] = dict(r=r, sweep=int(min(pm) == 0), gap=(dt.date.fromisoformat(e['day']) - dt.date.fromisoformat(pday)).days,
                              po='PL' in e['sid'].split('-')[1][-2:] or 'PL' in e['sid'].split('-')[1], prev_po=pl)
    w = a if e['s1'] > e['s2'] else b
    last[key] = (w, (e['s1'], e['s2']), e['day'], 'PL' in e['sid'].split('-')[1])
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), league=r['league'], p=p, o=math.log(p / (1 - p)), I=info.get(r['sid'])))
def feat(var, x):
    I = x['I']
    if not I: return 0.
    if var == 'sign': return I['r']
    if var == 'sweep': return I['r'] * I['sweep']
    if var == 'close': return I['r'] * (1 - I['sweep'])
    if var == 'playoff_rematch': return I['r'] * (I['po'] and not I['prev_po'])
    if var == 'short_gap': return I['r'] * (I['gap'] <= 21)
def fit1(xs, f):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x)
            if not v: continue
            q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b * 1.0) / h        # ridge 1
    return b
def roll(var, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(var, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(var, x))))) for x in R if x['year'] == yr]
    return out
def cmp(P):
    d = [(x['sid'], ll(p, x['y']) - ll(x['p'], x['y'])) for x, p in P]; n = len(d); rng = random.Random(162)
    bs = sorted(np.mean([rng.choice(d)[1] for _ in d]) for _ in range(2000))
    return dict(n=n, dLL=round(float(np.mean([v for _, v in d])), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
def desc(rows):
    rows = [x for x in rows if x['I']]
    lw = [(x['y'] if x['I']['r'] == 1 else 1 - x['y'], x['p'] if x['I']['r'] == 1 else 1 - x['p']) for x in rows]
    if not lw: return None
    a = np.array(lw); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), last_loser_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3),
                excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
T = [x for x in R if 2023 <= x['year'] <= 2026]
out = {'n_rolling': len(R), 'n_with_previous_meeting_2023_26': sum(1 for x in T if x['I'])}
out['describe_2019_26'] = desc(R); out['describe_2023_26'] = desc(T)
out['describe_split_2019_26'] = {
    'last_was_sweep': desc([x for x in R if x['I'] and x['I']['sweep']]), 'last_was_close': desc([x for x in R if x['I'] and not x['I']['sweep']]),
    'playoff_rematch_of_regular': desc([x for x in R if x['I'] and x['I']['po'] and not x['I']['prev_po']]),
    'gap_le_21d': desc([x for x in R if x['I'] and x['I']['gap'] <= 21]), 'gap_gt_21d': desc([x for x in R if x['I'] and x['I']['gap'] > 21])}
out['by_league_2019_26'] = {l: desc([x for x in R if x['league'] == l]) for l in sorted({x['league'] for x in R})}
VARS = ('sign', 'sweep', 'close', 'playoff_rematch', 'short_gap')
out['tune_2021_22'] = {v: cmp([(x, p) for x, p in roll(v, range(2021, 2023))])['dLL'] for v in VARS}
out['rolling_2023_26'] = {v: cmp(roll(v, range(2023, 2027))) for v in VARS}
out['full_coef'] = {v: round(fit1(R, lambda x, v=v: feat(v, x)), 3) for v in VARS}
(HERE / 'out_revenge.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
