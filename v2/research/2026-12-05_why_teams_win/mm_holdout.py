"""Round 247: fresh out-of-region check on MLBB Super League Myanmar S1-S4 + Thailand S1-S2 (liquipedia_more layer,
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
fa, _ = walk(core); fb, _ = walk(sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g'])))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
# fit on 4 MPLs (all years) as in round 46
ev = {e['sid']: e for e in events()}; T = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fa and sa < need and sb < need:
            b0 = [mp, sa - sb, side.get(k, 0)]; T.append(dict(y=int(w == 1), nod=b0, a=b0 + fa[k][:2], b=b0 + fb[k][:2]))
        sa += w == 1; sb += w != 1
B = {k: fit(np.array([x[k] for x in T]), np.array([x['y'] for x in T])) for k in ('nod', 'a', 'b')}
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
S.sort(key=lambda s: s['date']); R = {}; tour = {}; X = []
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
            for n, w in enumerate(games, 1):
                k = (s['series_id'], n)
                if k in _fb2 and sa < need and sb < need:
                    b0 = [mp, sa - sb, MS.get(k, 0)]
                    X.append(dict(sid=s['series_id'], day=day, L=L, y=int(w == 1), nod=b0, a=b0 + _fa2[k][:2], b=b0 + _fb2[k][:2]))
                sa += w == 1; sb += w != 1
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
out = {}
for L in OTHER + ('all', 'MM S4'):
    idx = [i for i, x in enumerate(X) if L == 'all' or x['L'] == L or (L == 'MM S4' and x['L'] == 'MSL Myanmar' and x['day'] >= '2026-08-01')]
    if not idx: continue
    out[L] = dict(n_maps=len(idx), acc={k: round(sum((P[k][i] > .5) == X[i]['y'] for i in idx) / len(idx), 4) for k in P},
                  core_draft_vs_none=cmp('nod', 'a', idx), extra_vs_core=cmp('a', 'b', idx))
(HERE / 'out_mm_holdout.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
