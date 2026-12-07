"""Round 106 (Frenx): veterans without a title. Core events (MPL + MSC/M). Per player: career start = first series day
on any roster card; title = won an MPL/MSC/M tournament (winner of the tournament's last-day deciding series) before the
series day. Per team at each series: mean career years of its card; share of 'title-less veterans' (career >= 3 years,
~6 seasons, no title yet); share of champions. Terms (A-B) next to the rolling ensemble logit, rolling by year 2022-26,
tournament bootstrap; team-season residual correlation; Frenx's examples."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, events
from live_calibration import fit
ev = events(); D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
first = {}; champ_day = collections.defaultdict(list)
byt = collections.defaultdict(list)
for e in ev:
    byt[e['tournament']].append(e)
    for t in e['players']:
        for p in t: first.setdefault(p, D(e['day']))
for t, es in byt.items():
    last = max(es, key=lambda e: (e['day'], e['order']))
    if last['s1'] == last['s2'] or last['bo'] < 3: continue
    w = 0 if last['s1'] > last['s2'] else 1
    for p in last['players'][w]: champ_day[p].append(D(last['day']))
def feats(e, i):
    d = D(e['day']); ps = e['players'][i]
    if not ps: return None
    yrs = [(d - first[p]) / 365 for p in ps]
    won = [any(c < d for c in champ_day.get(p, [])) for p in ps]
    vet = [y >= 3 and not w for y, w in zip(yrs, won)]
    return sum(yrs) / len(ps), sum(vet) / len(ps), sum(won) / len(ps)
E = {e['sid']: e for e in ev}; X = []
lg = lambda p: math.log(p / (1 - p))
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')):
    e = E[r['sid']]; fa, fb = feats(e, 0), feats(e, 1)
    if not fa or not fb: continue
    X.append(dict(sid=r['sid'], t=r['tournament'], year=int(r['year']), y=int(r['y']), z=lg(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)),
                  f=[a - b for a, b in zip(fa, fb)], teams=e['teams'], fa=fa, fb=fb, p=float(r['ensemble'])))
ll = lambda p, y: -math.log(p if y else 1 - p)
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
def cmp(A, B):
    by = collections.defaultdict(list)
    for (x, a), (_, b) in zip(A, B): by[x['t']].append(ll(b, x['y']) - ll(a, x['y']))
    T = list(by); rnd = random.Random(106); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    acc = lambda P: round(sum((p > .5) == x['y'] for x, p in P) / len(P), 4)
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], acc=[acc(A), acc(B)])
base, cb = roll(lambda x: [x['z']]); out = dict(n=len(X))
for k, j in (('career_years', 0), ('titleless_vet_share', 1), ('champion_share', 2)):
    P, c = roll(lambda x, j=j: [x['z'], x['f'][j]]); out[k] = dict(coef_full=c, **cmp(base, P))
P, c = roll(lambda x: [x['z']] + x['f']); out['all3'] = dict(coef_full=c, **cmp(base, P))
# team-season residuals 2022-26
ts = collections.defaultdict(lambda: [0., 0., [], 0])
for x in X:
    if x['year'] < 2022: continue
    for i, (t, f) in enumerate(zip(x['teams'], (x['fa'], x['fb']))):
        s = ts[t]; w = x['y'] if i == 0 else 1 - x['y']; pe = x['p'] if i == 0 else 1 - x['p']; s[0] += w; s[1] += pe; s[2].append(f); s[3] += 1
rows = [(s[0] / s[3] - s[1] / s[3], np.mean([f[1] for f in s[2]]), np.mean([f[0] for f in s[2]])) for s in ts.values() if s[3] >= 6]
r = np.array(rows); out['team_season_resid_corr'] = dict(n=len(r), vet_share=round(float(np.corrcoef(r[:, 0], r[:, 1])[0, 1]), 3), career=round(float(np.corrcoef(r[:, 0], r[:, 2])[0, 1]), 3))
hi = r[r[:, 1] >= 0.4]; out['teams_vet_share_ge_40pct'] = dict(n=len(hi), mean_resid_pts=round(float(hi[:, 0].mean() * 100), 1) if len(hi) else None)
# Frenx's examples: each team-season the player was on (all years), win share vs expected
ex = {}
for name in ('page:Pheww', 'page:EDWARD', 'page:OhMyV33NUS', 'page:Kelra', 'page:Ch4knu'):
    seas = collections.defaultdict(lambda: [0, 0., 0])
    for x in X:
        e = E[x['sid']]
        for i in (0, 1):
            if name in e['players'][i]:
                s = seas[e['teams'][i]]; s[0] += x['y'] if i == 0 else 1 - x['y']; s[1] += x['p'] if i == 0 else 1 - x['p']; s[2] += 1
                titled = any(c < D(e['day']) for c in champ_day.get(name, []))
    ex[name] = [dict(team=t, n=s[2], won=round(s[0] / s[2], 2), expected=round(s[1] / s[2], 2)) for t, s in list(seas.items())[-6:]]
    ex[name + '_titles'] = len(champ_day.get(name, []))
out['examples'] = ex
(HERE / 'out_veterans.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
