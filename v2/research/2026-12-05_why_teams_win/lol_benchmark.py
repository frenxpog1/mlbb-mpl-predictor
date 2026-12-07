"""Round 155: benchmark the pre-game spec of the LoL paper from the round-139 dive (arXiv 2609.08060) on our maps.
Their model: stable team strength from a ridge-shrunk paired-comparison (logistic) fit on earlier maps, plus an EWMA of
each team's recent same-side results, plus a side flag; no draft, no player features. Here: team identity = team name
carried across seasons; strength refit monthly on the previous 365 days of maps (ridge lambda tuned on 2021-22 from
0.3/1/3/10); EWMA same-side form half-life 90 days. Compared on 2023-26 core maps with the same rows as side_meta.py:
(a) game-1 maps only, ours = pre-series map chance (map_p of the rolling ensemble) + side; (b) all maps, both with
score difference and stomp added. Each final layer is a logistic fit on earlier years (rolling), series bootstrap."""
import collections, io, contextlib, json, math, random, runpy, datetime
import numpy as np
from common import HERE
from live_calibration import fit
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(HERE / 'side_meta.py'))
X, E, core = g['X'], g['E'], g['core']
side = {(m['sid'], m['g']): m['side'] for m in core}; day = {(m['sid'], m['g']): m['day'] for m in core}
name = lambda t: t.split('|', 1)[1]
# all core maps with side, ordered, for the LoL-style model
M = sorted([m for m in core if m['side'] in ('blue', 'red') and m['sid'] in E], key=lambda m: (m['day'], m['sid'], m['g']))
def ridge_fit(rows, lam):
    teams = sorted({t for a, b, s, y in rows for t in (a, b)}); ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    A = np.zeros((len(rows), n + 1)); y = np.array([r[3] for r in rows], float)
    for j, (a, b, s, _) in enumerate(rows): A[j, ix[a]] = 1; A[j, ix[b]] = -1; A[j, n] = s
    w = np.zeros(n + 1); reg = lam * np.ones(n + 1); reg[n] = 1e-3
    for _ in range(25):
        p = 1 / (1 + np.exp(-A @ w)); H = (A * (p * (1 - p))[:, None]).T @ A + np.diag(reg); w += np.linalg.solve(H, A.T @ (y - p) - reg * w)
    return {t: w[ix[t]] for t in teams}
def lol_features(lam):
    F = {}; strength = {}; month = None; hist = []
    ew = collections.defaultdict(lambda: [0., 0., None]); HL = 90.
    def ewv(k, d):
        a = ew[k]
        if a[2] is None: return 0.
        f = 0.5 ** ((d - a[2]) / HL); return a[0] * f / (a[1] * f + 1.)
    def ewadd(k, v, d):
        a = ew[k]; f = 0.5 ** ((d - a[2]) / HL) if a[2] is not None else 0.; a[0] = a[0] * f + v; a[1] = a[1] * f + 1; a[2] = d
    by = collections.defaultdict(list)
    for m in M: by[m['day']].append(m)
    for d in sorted(by):
        mo = datetime.date.fromordinal(d).strftime('%Y-%m')
        if mo != month:
            month = mo; recent = [h for h in hist if h[4] >= d - 365]
            strength = ridge_fit([h[:4] for h in recent], lam) if len(recent) > 50 else {}
        for m in by[d]:
            e = E[m['sid']]; A, B = name(e['teams'][0]), name(e['teams'][1]); s = 1 if m['side'] == 'blue' else -1
            sa, sb = ('blue', 'red') if s == 1 else ('red', 'blue')
            F[(m['sid'], m['g'])] = (strength.get(A, 0.) - strength.get(B, 0.), ewv((A, sa), d) - ewv((B, sb), d))
        for m in by[d]:
            e = E[m['sid']]; A, B = name(e['teams'][0]), name(e['teams'][1]); s = 1 if m['side'] == 'blue' else -1
            sa, sb = ('blue', 'red') if s == 1 else ('red', 'blue')
            hist.append((A, B, s, m['y'], d)); ewadd((A, sa), m['y'] - .5, d); ewadd((B, sb), .5 - m['y'], d)
    return F
def rows_for(F, g1only):
    out = []; seen = collections.Counter()
    for x in X:
        seen[x['sid']] += 1; k = (x['sid'], seen[x['sid']])
        if g1only and seen[x['sid']] > 1: continue
        if k not in F: continue
        out.append(dict(x, lol=F[k], gn=seen[x['sid']]))
    return out
def Z(x, kind, full):
    mp, sd_, sdw, fo, co, dm = x['z']
    base = [mp, sdw] if kind == 'ours' else [x['lol'][0], x['lol'][1], sdw]
    return base + ([sd_, dm] if full else [])
def roll(R, kind, full, years=range(2023, 2027)):
    P = []
    for yr in years:
        tr = [x for x in R if x['year'] < yr]; b = fit(np.array([Z(x, kind, full) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x, kind, full)))))) for x in R if x['year'] == yr]
    return P
nll = lambda y, p: -math.log(p if y else 1 - p)
def summ(P): return dict(n=len(P), ll=round(sum(nll(x['y'], p) for x, p in P) / len(P), 4), brier=round(sum((p - x['y']) ** 2 for x, p in P) / len(P), 4),
                         acc=round(100 * sum((p > .5) == x['y'] for x, p in P) / len(P), 1))
def cmp(A, B):
    by = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): by[x['sid']].append(nll(x['y'], pb) - nll(x['y'], pa))
    ids = list(by); rng = random.Random(155); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(dLL_lol_minus_ours=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
tune = {}
for lam in (0.3, 1., 3., 10.):
    F = lol_features(lam); R = rows_for(F, True); P = roll(R, 'lol', False, range(2021, 2023)); tune[lam] = summ(P)['ll']
lam = min(tune, key=tune.get); F = lol_features(lam)
out = dict(ridge_lambda_tune_ll_2021_22=tune, chosen_lambda=lam)
for lab, g1 in (('game1_maps', True), ('all_maps', False)):
    R = rows_for(F, g1); full = not g1; po, pl = roll(R, 'ours', full), roll(R, 'lol', full)
    out[lab] = dict(ours=summ(po), lol_spec=summ(pl), diff=cmp(po, pl))
(HERE / 'out_lol_benchmark.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
