"""Round 256: as mm_holdout.py (R247) plus (a) the adopted previous-map stomp term dm = +-max(0,(16-min)/4) (R101/R102;
coef fitted on the 4 MPLs) and (b) Bo3 exact scores: Beta urn kappa 10 vs independent maps (R111/R127). Report only.
Round 247: fresh out-of-region check on MLBB Super League Myanmar S1-S4 + Thailand S1-S2 (liquipedia_more layer,
never used for fitting or for draft statistics; same as MLBBHub MSL Myanmar S4). Adapted from round 48 (2026-12-07).
Original round 48 notes:
Regions never used to fit anything: MPL Cambodia, MENA, LATAM, Brazil (2023-26; Myanmar has no maps after 2022).
Pre-series map chance: simple own-league Elo by team name (k 24, regress 0.7 at a team's first series of a new
tournament), walk-forward by day. Live map model coefficients are fitted on the 4 main MPLs (all years, from
out_rolling_predictions.csv as in round 46) and applied unchanged to the other regions:
(a) no draft, (b) draft statistics from core maps, (c) from core + extra maps. Series bootstrap.
"""
import collections, csv, json, math, random, itertools, datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, SNAP, rd
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
OTHER = ('MSL Myanmar', 'MSL Thailand')
def lgname(s):
    t = s['tournament']
    return 'MSL Myanmar' if t.startswith('MLBB Super League/Myanmar') else 'MSL Thailand' if t.startswith('MLBB Super League/Thailand') else None
core = load_maps(); extra = load_maps(EXTRA)
def mins(x):
    try: a, b = x.split(':'); return int(a) + int(b) / 60
    except Exception: return None
DUR = {(m['series_id'], int(m['game_number'])): mins(m['duration']) for m in rd(SNAP / 'maps.csv')}
DUR.update({(m['series_id'], int(m['game_number'])): mins(m['duration']) for m in rd(MORE / 'maps.csv')})
def dmf(sid, n, prev_w):
    d = DUR.get((sid, n - 1)) if n > 1 else None
    return 0. if not d else (-1 if prev_w == 1 else 1) * max(0., (16 - d) / 4)
fa, _ = walk(core); fb, _ = walk(sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g'])))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
# fit on 4 MPLs (all years) as in round 46
ev = {e['sid']: e for e in events()}; T = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    prev = None
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fa and sa < need and sb < need:
            b0 = [mp, sa - sb, side.get(k, 0)]; dm = dmf(r['sid'], i + 1, prev)
            T.append(dict(y=int(w == 1), nod=b0, a=b0 + fa[k][:2], b=b0 + fb[k][:2], st=b0 + [dm], ast=b0 + fa[k][:2] + [dm]))
        sa += w == 1; sb += w != 1; prev = w
B = {k: fit(np.array([x[k] for x in T]), np.array([x['y'] for x in T])) for k in ('nod', 'a', 'b', 'st', 'ast')}
# other regions
S = [dict(s, league=lgname(s)) for s in rd(MORE / 'series.csv') if lgname(s) and s['date'] and s['status'] == 'played']
M = collections.defaultdict(dict)
MS = {}
for m in rd(MORE / 'maps.csv'):
    if m['winner'] in ('1', '2'): M[m['series_id']][int(m['game_number'])] = int(m['winner'])
    MS[(m['series_id'], int(m['game_number']))] = 1 if m['team1_side'] == 'blue' else -1 if m['team1_side'] == 'red' else 0
SIDS = {x['series_id'] for x in S}
more = [m for m in load_maps(MORE) if m['sid'] in SIDS]  # only MSL maps feed the walk (walk-forward)
_fa2, _ = walk(sorted(core + more, key=lambda m: (m['day'], m['sid'], m['g'])))
_fb2, _ = walk(sorted(core + extra + more, key=lambda m: (m['day'], m['sid'], m['g'])))
S.sort(key=lambda s: s['date']); R = {}; tour = {}; X = []; BO3 = []
exp = lambda a, b: 1 / (1 + 10 ** ((b - a) / 400))
for day, g in itertools.groupby(S, key=lambda s: s['date'][:10]):
    g = list(g); upd = []
    for s in g:
        L = s['league']; ks = [(L, s[f'team{i}_key'].casefold()) for i in (1, 2)]
        for k in ks:
            if tour.get(k) != s['tournament']: R[k] = 0.7 * R.get(k, 0.); tour[k] = s['tournament']
        mpp = exp(R[ks[0]], R[ks[1]]); games = [M[s['series_id']][n] for n in sorted(M[s['series_id']])]
        try: bo = int(s['best_of'])
        except ValueError: bo = 0
        if day >= '2023' and bo in (3, 5, 7):
            need = bo // 2 + 1; sa = sb = 0; mp = lg(min(max(mpp, 1e-4), 1 - 1e-4))
            prev = None
            if bo == 3 and len(games) >= 2: BO3.append(dict(sid=s['series_id'], L=L, mpp=mpp, games=games))
            for n, w in enumerate(games, 1):
                k = (s['series_id'], n)
                if k in _fb2 and sa < need and sb < need:
                    b0 = [mp, sa - sb, MS.get(k, 0)]; dm = dmf(s['series_id'], n, prev)
                    X.append(dict(sid=s['series_id'], day=day, L=L, y=int(w == 1), dmz=dm != 0, nod=b0, a=b0 + _fa2[k][:2], b=b0 + _fb2[k][:2], st=b0 + [dm], ast=b0 + _fa2[k][:2] + [dm]))
                sa += w == 1; sb += w != 1; prev = w
        upd.append((ks, games))
    for ks, games in upd:
        for w in games:
            r = (w == 1) - exp(R[ks[0]], R[ks[1]]); R[ks[0]] += 24 * r; R[ks[1]] -= 24 * r
P = {k: [1 / (1 + math.exp(-(B[k][0] + B[k][1:] @ np.array(x[k])))) for x in X] for k in B}
def cmp(a, b, idx):
    by = collections.defaultdict(list)
    for i in idx: by[X[i]['sid']].append(ll(P[b][i], X[i]['y']) - ll(P[a][i], X[i]['y']))
    rng = random.Random(247); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values())
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 4), ci95=[round(bs[25], 4), round(bs[975], 4)])
out = dict(coef_stomp_mpl=dict(st=[round(float(v), 4) for v in B['st']], ast=[round(float(v), 4) for v in B['ast']]))
for L in OTHER + ('all',):
    idx = [i for i, x in enumerate(X) if L == 'all' or x['L'] == L]
    out[L] = dict(n_maps=len(idx), n_after_stomp=sum(X[i]['dmz'] for i in idx), stomp_vs_none=cmp('nod', 'st', idx), stomp_with_draft=cmp('a', 'ast', idx),
                  stomp_vs_none_states=cmp('nod', 'st', [i for i in idx if X[i]['dmz']]))
# Bo3 exact scores: series map chance from own-league Elo (mpp is a map-level Elo chance here)
def urn(m, k, seq):
    p = 1.; a = b = 0
    for w in seq:
        q = (m * k + a) / (k + a + b); p *= q if w == 1 else 1 - q; a += w == 1; b += w != 1
    return p
def indep(m, seq): return math.prod(m if w == 1 else 1 - m for w in seq)
SEQ = {(2, 0): [[1, 1]], (2, 1): [[1, 2, 1], [2, 1, 1]], (1, 2): [[1, 2, 2], [2, 1, 2]], (0, 2): [[2, 2]]}
res = collections.defaultdict(lambda: [0., 0., 0])
for x in BO3:
    g = x['games']; sc = (sum(w == 1 for w in g), sum(w != 1 for w in g))
    if sc not in SEQ: continue
    m = min(max(x['mpp'], 1e-4), 1 - 1e-4)
    pi = sum(indep(m, q) for q in SEQ[sc]); pu = sum(urn(m, 10, q) for q in SEQ[sc])
    for L in (x['L'], 'all'): r = res[L]; r[0] -= math.log(pi); r[1] -= math.log(pu); r[2] += 1
sweeps = [x for x in BO3 if len(x['games']) == 2]
out['bo3_exact'] = {L: dict(n=r[2], ll_indep=round(r[0] / r[2], 4), ll_urn_k10=round(r[1] / r[2], 4)) for L, r in res.items()}
out['bo3_sweep_rate'] = dict(n=len(BO3), actual=round(len(sweeps) / len(BO3), 3),
    pred_indep=round(sum(m ** 2 + (1 - m) ** 2 for m in (x['mpp'] for x in BO3)) / len(BO3), 3),
    pred_urn=round(sum(urn(m, 10, [1, 1]) + urn(m, 10, [2, 2]) for m in (x['mpp'] for x in BO3)) / len(BO3), 3))
(HERE / 'out_mm_holdout2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
