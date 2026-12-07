"""Round 168: can a season's balance be read early? Per domestic tournament: early window = series in the first 21
days. Early Noll-Scully ratio (series win% SD over coin-flip SD) and early surprise (mean LL of the ensemble in the
window minus its expected LL). For the remaining series, ensemble logits are stretched by s = 1 + a + b*z(early
measure), a and b fitted on tournaments of earlier years (rolling 2023-26). Compared with unscaled and constant
stretch (b=0). Series bootstrap CIs."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, events, ll
ev = {e['sid']: e for e in events()}
T = collections.defaultdict(list)
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    T[r['tournament']].append(dict(sid=r['sid'], p=p, o=math.log(p / (1 - p)), y=int(r['y']), year=int(r['year']), teams=e['teams'], day=dt.date.fromisoformat(e['day'])))
rest = []
for t, L in T.items():
    L.sort(key=lambda x: x['day']); d0 = L[0]['day']
    early = [x for x in L if (x['day'] - d0).days < 21]; later = [x for x in L if (x['day'] - d0).days >= 21]
    if len(early) < 10 or len(later) < 10: continue
    w = collections.Counter(); g = collections.Counter()
    for x in early:
        a, b = x['teams']; g[a] += 1; g[b] += 1; w[a if x['y'] else b] += 1
    wp = np.array([w[k] / g[k] for k in g]); ns = float(wp.std() / (0.5 / math.sqrt(np.mean(list(g.values())))))
    sur = float(np.mean([ll(x['p'], x['y']) - (-(x['p'] * math.log(x['p']) + (1 - x['p']) * math.log(1 - x['p']))) for x in early]))
    for x in later: rest.append(dict(x, t=t, ns=ns, sur=sur))
def fit(rows, key):
    if key: mu = np.mean([r[key] for r in rows]); sd = np.std([r[key] for r in rows])
    best = None
    for a in np.arange(-.4, .41, .02):
        for b in (np.arange(-.3, .31, .02) if key else [0.]):
            L = sum(ll(1 / (1 + math.exp(-r['o'] * (1 + a + b * ((r[key] - mu) / sd if key else 0)))), r['y']) for r in rows)
            if best is None or L < best[0]: best = (L, a, b)
    return best[1], best[2], (mu, sd) if key else None
def roll(key):
    P = []; coefs = {}
    for yr in range(2023, 2027):
        tr = [r for r in rest if r['year'] < yr]; a, b, m = fit(tr, key); coefs[yr] = (round(float(a), 2), round(float(b), 2))
        for r in rest:
            if r['year'] == yr:
                z = (r[key] - m[0]) / m[1] if key else 0; P.append((r, 1 / (1 + math.exp(-r['o'] * (1 + a + b * z)))))
    return P, coefs
def cmp(P):
    d = [ll(p, r['y']) - ll(r['p'], r['y']) for r, p in P]; rng = random.Random(168)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
T23 = [r for r in rest if r['year'] >= 2023]
by_t = collections.defaultdict(list)
for r in rest: by_t[r['t']].append(r)
tl = [(v[0]['ns'], v[0]['sur'], np.mean([(r['p'] >= .5) == (r['y'] == 1) for r in v])) for v in by_t.values()]
A = np.array(tl)
out = {'tournaments': len(by_t), 'later_series': len(rest), 'later_series_2023_26': len(T23),
       'corr_early_ns_later_acc': round(float(np.corrcoef(A[:, 0], A[:, 2])[0, 1]), 3),
       'corr_early_surprise_later_acc': round(float(np.corrcoef(A[:, 1], A[:, 2])[0, 1]), 3)}
for name, key in (('constant_stretch', None), ('stretch_by_early_ns', 'ns'), ('stretch_by_early_surprise', 'sur')):
    P, c = roll(key); out[name] = dict(cmp(P), coefs=c)
(HERE / 'out_early_balance.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
