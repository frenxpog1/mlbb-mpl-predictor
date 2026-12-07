"""Round 23: does a team's hero-pool variety help before the match? (2026-12-05)
(Liquipedia roster 'left' marks are undated, so mid-season departures cannot be timed; per-map lineups were tested
in round 8.) For each team (Liquipedia team key) before each series, from its maps in the past 180 days (earlier
days only): pool = number of distinct heroes picked per 10 maps (variety), entropy of its picks (unpredictability),
and n maps. Feature = team1 minus team2, added to logit(rolling ensemble p) in a rolling logistic (test 2023-26),
tournament bootstrap.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll
from draft_features import load_maps, rd, SNAP


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
maps = load_maps()
hist = collections.defaultdict(list)  # team -> [(day, heroes)]
by_day = collections.defaultdict(list)
for m in maps: by_day[m['day']].append(m)
feat = {}
def stats(team, d):
    h = [x for day, x in hist[team] if d - 180 <= day < d]
    if len(h) < 6: return None
    c = collections.Counter(z for hs in h for z in hs); tot = sum(c.values())
    ent = -sum(v / tot * math.log(v / tot) for v in c.values())
    return [len(c) / len(h) * 10 / 5, ent]
for d in sorted(by_day):
    for m in by_day[d]:
        s = S[m['sid']]
        if m['sid'] not in feat:
            a, b = stats(s['team1_key'].casefold(), d), stats(s['team2_key'].casefold(), d)
            feat[m['sid']] = [a[0] - b[0], a[1] - b[1]] if a and b else None
    for m in by_day[d]:
        s = S[m['sid']]
        hist[s['team1_key'].casefold()].append((d, m['a'])); hist[s['team2_key'].casefold()].append((d, m['b']))
lg = lambda p: math.log(p / (1 - p))
X = [dict(year=int(r['year']), t=r['tournament'], y=int(r['y']), z=lg(float(r['ensemble'])), f=feat[r['sid']])
     for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')) if feat.get(r['sid'])]
res = collections.defaultdict(list); coefs = None
for yr in range(2023, 2027):
    tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
    for name, f in (('ensemble (recalibrated)', lambda x: [x['z']]), ('+variety', lambda x: [x['z'], x['f'][0]]),
                    ('+entropy', lambda x: [x['z'], x['f'][1]]), ('+both', lambda x: [x['z']] + x['f'])):
        b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr]))
        if name == '+both': coefs = [round(float(v), 3) for v in b]
        for x in te:
            p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x))))); res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
out = dict(n_series_with_history=len(X), coefs_both_last=coefs, models={}); ref = 'ensemble (recalibrated)'
for name, rows in res.items():
    o = dict(n=len(rows), ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
    if name != ref:
        by = collections.defaultdict(list)
        for a, b in zip(res[ref], rows): by[a['t']].append(b['l'] - a['l'])
        rng = random.Random(23); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        o['d_ll'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(res[ref], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
    out['models'][name] = o
(HERE / 'out_hero_pool.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
