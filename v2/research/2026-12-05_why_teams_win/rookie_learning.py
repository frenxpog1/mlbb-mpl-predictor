"""R310: young-roster in-season learning. Rookie = roster-card player whose first domestic MPL tournament is this one. Team rookie share per series; residual y - p of the rolling ensemble by season phase (early/mid/late)
for rookie-heavy (share >= 0.4) vs other teams; then walk-forward logistic recalibration y ~ a + b*logit(p) vs the same
+ c*dshare + d*dshare*(phase-1), fit on earlier years (2019+), tournament bootstrap. Out: out_rookie_learning.json."""
import csv, json, math, random, collections
import numpy as np
from common import HERE, events, LEAGUES
ev = events(); first = {}; share = {}
for e in ev:  # first domestic MPL tournament per player (season roster cards are constant inside a tournament)
    if e['kind'] == 'domestic' and e['league'] in LEAGUES:
        for ps in e['players']:
            for p in ps:
                if p: first.setdefault(p, e['tournament'])
for e in ev:
    sh = []
    for ps in e['players']:
        ps = [p for p in ps if p]; sh.append(sum(first.get(p) == e['tournament'] for p in ps) / len(ps) if ps else None)
    share[e['sid']] = sh
PH = {'early': 0, 'mid': 1, 'late': 2}; R = []; SIDS = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')):
    sa, sb = share.get(r['sid'], [None, None])
    if sa is None or sb is None: continue
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(year=int(r['year']), y=int(r['y']), p=p, x=math.log(p / (1 - p)), sa=sa, sb=sb, ph=PH[r['phase']], t=r['tournament'])); SIDS.append(r['sid'])
out = dict(rows=len(R))
# descriptive: residual for team1 side and mirrored team2 side, by heavy flag and phase
cell = collections.defaultdict(list)
for r in R:
    cell[(r['sa'] >= .4, r['ph'])].append(r['y'] - r['p']); cell[(r['sb'] >= .4, r['ph'])].append((1 - r['y']) - (1 - r['p']))
out['residual_pts'] = {('rookie_heavy' if h else 'other') + '_' + ph: dict(n=len(cell[(h, i)]), resid=round(100 * float(np.mean(cell[(h, i)])), 2),
    se=round(100 * float(np.std(cell[(h, i)]) / math.sqrt(len(cell[(h, i)]))), 2)) for h in (True, False) for ph, i in PH.items()}
def fitlr(X, y):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + 1e-2 * np.eye(len(w)), X.T @ (y - p))
    return w
M0 = lambda S: np.array([[1, r['x']] for r in S]); M1 = lambda S: np.array([[1, r['x'], r['sa'] - r['sb'], (r['sa'] - r['sb']) * (r['ph'] - 1)] for r in S])
L = lambda p, y: -(y * np.log(p) + (1 - y) * np.log(1 - p))
D = []; T = []; Y = []; co = {}
for yr in range(2021, 2027):
    tr = [r for r in R if 2019 <= r['year'] < yr]; te = [r for r in R if r['year'] == yr]
    ytr = np.array([r['y'] for r in tr], float); yte = np.array([r['y'] for r in te], float)
    w0 = fitlr(M0(tr), ytr); w1 = fitlr(M1(tr), ytr); co[yr] = [round(float(v), 3) for v in w1[2:]]
    D += list(L(1 / (1 + np.exp(-M1(te) @ w1)), yte) - L(1 / (1 + np.exp(-M0(te) @ w0)), yte)); T += [r['t'] for r in te]; Y += [yr] * len(te)
D = np.array(D); T = np.array(T); Y = np.array(Y); tours = sorted(set(T)); ix = {t: np.where(T == t)[0] for t in tours}; rng = random.Random(310)
bs = sorted(float(D[np.concatenate([ix[t] for t in rng.choices(tours, k=len(tours))])].mean()) for _ in range(2000))
out['walk_forward'] = dict(n=len(D), dLL=round(float(D.mean()), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
    by_year={int(y): round(float(D[Y == y].mean()), 5) for y in sorted(set(Y))}, coefs_share_and_share_x_phase=co)
json.dump(out, open(HERE / 'out_rookie_learning.json', 'w'), indent=1); print(json.dumps(out, indent=1))
# --- does rookie share add beyond the frozen experienced-core index (R116)? same walk-forward, rows with both ---
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import core_index as CI
CIX = {x['sid']: x['i'] for x in CI.X}; RS = [dict(r, i=CIX[s]) for r, s in zip(R, SIDS) if s in CIX]
def wf(Mk):
    D = []; T = []
    for yr in range(2021, 2027):
        tr = [r for r in RS if 2019 <= r['year'] < yr]; te = [r for r in RS if r['year'] == yr]
        w = fitlr(Mk(tr), np.array([r['y'] for r in tr], float)); yte = np.array([r['y'] for r in te], float)
        D.append(L(1 / (1 + np.exp(-Mk(te) @ w)), yte)); T += [r['t'] for r in te]
    return np.concatenate(D), np.array(T)
LA, T2 = wf(lambda S: np.array([[1, r['x'], r['i']] for r in S])); LB, _ = wf(lambda S: np.array([[1, r['x'], r['i'], r['sa'] - r['sb']] for r in S]))
LC, _ = wf(lambda S: np.array([[1, r['x']] for r in S]))
D2 = LB - LA; tours = sorted(set(T2)); ix = {t: np.where(T2 == t)[0] for t in tours}; rng = random.Random(3102)
bs = sorted(float(D2[np.concatenate([ix[t] for t in rng.choices(tours, k=len(tours))])].mean()) for _ in range(2000))
out['beyond_core_index'] = dict(n=len(D2), core_index_vs_base=round(float((LA - LC).mean()), 5), share_beyond_index=round(float(D2.mean()), 5),
    ci=[round(bs[50], 5), round(bs[1949], 5)], corr_share_diff_index=round(float(np.corrcoef([r['sa'] - r['sb'] for r in RS], [r['i'] for r in RS])[0, 1]), 3))
json.dump(out, open(HERE / 'out_rookie_learning.json', 'w'), indent=1); print(json.dumps(out['beyond_core_index'], indent=1))
