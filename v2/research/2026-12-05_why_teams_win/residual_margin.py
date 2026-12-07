"""Round 388 (BRAINSTORM_R387 H2/H1/H7). Frame of residual_feedback.py: ensemble from out_rolling_predictions.csv,
early = either team < 5 series this tournament, c tuned on 2019-21 (grid C), scored 2022-26 with a tournament
bootstrap against the plain ensemble.
(a) map-share residual: maps won share minus its expectation. q = map win chance that reproduces the series p under
    first-to-n (n = winner's map count; bisection), expectation of the share = exact enumeration of first-to-n paths
    under q. Draws/unfinished (s1 == s2) use q = p and share expectation q.
(b) series + map residual together (two c's).
(c) cross-tournament: team's last series residual of its previous tournament in the same league (team name after '|')
    applied only to its first series of the next tournament (own c).
(d) cumulative: c/(1+n) * sum of all this-tournament residuals, applied to every series (a 'k bump' in series space)."""
import collections, csv, json, math, random
from functools import lru_cache
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
C = [0, .05, .1, .2, .3, .5]

def paths(q, n):  # list of (prob, a_maps, b_maps) for first-to-n
    out = []
    for k in range(n):  # loser maps
        pa = math.comb(n - 1 + k, k) * q ** n * (1 - q) ** k; pb = math.comb(n - 1 + k, k) * (1 - q) ** n * q ** k
        out += [(pa, n, k), (pb, k, n)]
    return out
def series_p(q, n): return sum(p for p, a, b in paths(q, n) if a == n)
@lru_cache(maxsize=None)
def inv(p, n):
    lo, hi = 1e-6, 1 - 1e-6
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if series_p(m, n) < p else (lo, m)
    return (lo + hi) / 2
def exp_share(q, n): return sum(p * a / (a + b) for p, a, b in paths(q, n))

rows = []; last = {}; lastm = {}; cum = collections.defaultdict(float); cnt = collections.Counter(); prevt = {}; carry = {}
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    nm = [t.split('|', 1)[1] for t in e['teams']]
    y = int(R[s]['y']); p = float(R[s]['ensemble']); a, b = e['s1'], e['s2']
    if a != b and a + b > 0:
        n = max(a, b); q = inv(round(p, 4), n); es = exp_share(q, n)
    else:
        q = p; es = p
    share = a / (a + b) if a + b else y
    n0, n1 = cnt[t0], cnt[t1]
    cx = (carry.get((e['league'], nm[0]), 0.) if n0 == 0 else 0.) - (carry.get((e['league'], nm[1]), 0.) if n1 == 0 else 0.)
    rows.append(dict(t=R[s]['tournament'], yr=R[s]['year'], y=y, p=p, early=min(n0, n1) < 5,
                     d=last.get(t0, 0.) - last.get(t1, 0.), dm=lastm.get(t0, 0.) - lastm.get(t1, 0.), dx=cx,
                     dc=cum[t0] / (1 + n0) - cum[t1] / (1 + n1)))
    r = y - p; rm = share - es
    last[t0], last[t1], lastm[t0], lastm[t1] = r, -r, rm, -rm; cum[t0] += r; cum[t1] -= r
    for k, t, rr in ((0, t0, r), (1, t1, -r)): carry[(e['league'], nm[k])] = rr
    cnt[t0] += 1; cnt[t1] += 1
V = {'series': lambda r, c: c * r['d'] * r['early'], 'map': lambda r, c: c * r['dm'] * r['early'],
     'cross': lambda r, c: c * r['dx'], 'cumulative': lambda r, c: c * r['dc']}
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
sc = lambda V_, f: sum(ll(sg(lg(r['p']) + f(r)), r['y']) for r in V_) / len(V_)
def boot(Vs, f):
    by = collections.defaultdict(list)
    for r in Vs: by[r['t']].append(ll(sg(lg(r['p']) + f(r)), r['y']) - ll(r['p'], r['y']))
    T = list(by); rnd = random.Random(388)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(Vs), d_ll=round(sum(map(sum, by.values())) / len(Vs), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = {}
for k, g in V.items():
    c = min(C, key=lambda c: sc(tr, lambda r: g(r, c)))
    out[k] = dict(c=c, all=boot(te, lambda r: g(r, c)), early=boot([r for r in te if r['early']], lambda r: g(r, c)))
best = min(((c1, c2) for c1 in C for c2 in C), key=lambda cc: sc(tr, lambda r: V['series'](r, cc[0]) + V['map'](r, cc[1])))
f = lambda r: V['series'](r, best[0]) + V['map'](r, best[1])
out['series+map'] = dict(c=best, all=boot(te, f), early=boot([r for r in te if r['early']], f))
out['corr_d_dm_early'] = round((lambda X, Y: sum((x - sum(X) / len(X)) * (y - sum(Y) / len(Y)) for x, y in zip(X, Y)) /
    math.sqrt(sum((x - sum(X) / len(X)) ** 2 for x in X) * sum((y - sum(Y) / len(Y)) ** 2 for y in Y)))(
    [r['d'] for r in te if r['early']], [r['dm'] for r in te if r['early']]), 3)
out['cross_n_nonzero_test'] = sum(r['dx'] != 0 for r in te)
(HERE / 'out_residual_margin.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
