"""Round 268: Bo5/Bo7 exact-score check on MSL Myanmar/Thailand (liquipedia_more layer, never used for fitting).
Live tool (R127) prices Bo5/Bo7 final scores with independent maps; Bo3 uses a Beta urn (kappa 10).
Here: own-league map Elo walk-forward (k 24, regress 0.7 per tournament, as mm_holdout2.py), then for every
Bo5/Bo7 series compare exact-score log loss, independent vs urn kappa 10 (and 5, 20), series bootstrap CI, plus
predicted vs actual score distribution by favourite band. Report only.
"""
import collections, itertools, json, math, random
from common import HERE
from draft_features import rd
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
def lgname(s):
    t = s['tournament']
    return 'MSL Myanmar' if t.startswith('MLBB Super League/Myanmar') else 'MSL Thailand' if t.startswith('MLBB Super League/Thailand') else None
S = [dict(s, league=lgname(s)) for s in rd(MORE / 'series.csv') if lgname(s) and s['date'] and s['status'] == 'played']
M = collections.defaultdict(dict)
for m in rd(MORE / 'maps.csv'):
    if m['winner'] in ('1', '2'): M[m['series_id']][int(m['game_number'])] = int(m['winner'])
S.sort(key=lambda s: s['date']); R = {}; tour = {}; BO = []
exp = lambda a, b: 1 / (1 + 10 ** ((b - a) / 400))
for day, g in itertools.groupby(S, key=lambda s: s['date'][:10]):
    g = list(g); upd = []
    for s in g:
        L = s['league']; ks = [(L, s[f'team{i}_key'].casefold()) for i in (1, 2)]
        for k in ks:
            if tour.get(k) != s['tournament']: R[k] = 0.7 * R.get(k, 0.); tour[k] = s['tournament']
        games = [M[s['series_id']][n] for n in sorted(M[s['series_id']])]
        try: bo = int(s['best_of'])
        except ValueError: bo = 0
        need = bo // 2 + 1
        if bo in (5, 7) and max(games.count(1), games.count(2), 0) == need and sorted(M[s['series_id']]) == list(range(1, len(games) + 1)):
            BO.append(dict(sid=s['series_id'], L=L, bo=bo, m=exp(R[ks[0]], R[ks[1]]), games=games, day=day))
        upd.append((ks, games))
    for ks, games in upd:
        for w in games:
            r = (w == 1) - exp(R[ks[0]], R[ks[1]]); R[ks[0]] += 24 * r; R[ks[1]] -= 24 * r
def seqs(bo, a, b):
    """all orderings ending in the winner's last map, with final score (a, b)."""
    need = bo // 2 + 1; win = 1 if a == need else 2; out = []
    for pos in itertools.combinations(range(a + b - 1), (a if win == 2 else b)):
        q = [win] * (a + b - 1)
        for p in pos: q[p] = 3 - win
        out.append(q + [win])
    return out
def urn(m, k, seq):
    p = 1.; a = b = 0
    for w in seq:
        q = (m * k + a) / (k + a + b) if k else m; p *= q if w == 1 else 1 - q; a += w == 1; b += w != 1
    return p
def pscore(m, k, bo, a, b): return sum(urn(m, k, q) for q in seqs(bo, a, b))
def scores(bo):
    need = bo // 2 + 1; return [(need, j) for j in range(need)] + [(j, need) for j in range(need)]
K = (0, 5, 10, 20)
rows = []
for x in BO:
    m = min(max(x['m'], 1e-4), 1 - 1e-4); g = x['games']; sc = (g.count(1), g.count(2))
    rows.append(dict(x, sc=sc, ll={k: -math.log(pscore(m, k, x['bo'], *sc)) for k in K}))
def boot(idx, k):
    d = [rows[i]['ll'][k] - rows[i]['ll'][0] for i in idx]; rng = random.Random(268)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    return dict(d_ll=round(sum(d) / len(d), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
out = {}
for L in ('MSL Myanmar', 'MSL Thailand', 'all'):
    for bo in (5, 7):
        idx = [i for i, r in enumerate(rows) if r['bo'] == bo and (L == 'all' or r['L'] == L)]
        if not idx: continue
        out[f'{L} Bo{bo}'] = dict(n=len(idx), ll_indep=round(sum(rows[i]['ll'][0] for i in idx) / len(idx), 4),
                                  **{f'urn_k{k}_vs_indep': boot(idx, k) for k in K[1:]})
# distribution by favourite band (Bo5): fav = higher map chance; sweep / one loss / decider
band = lambda p: '50-60' if p < .6 else '60-70' if p < .7 else '70+'
D = collections.defaultdict(lambda: dict(n=0, act=[0, 0, 0, 0], ind=[0., 0., 0., 0.], urn10=[0., 0., 0., 0.]))
for r in rows:
    if r['bo'] != 5: continue
    fav = 1 if r['m'] >= .5 else 2; pf = max(r['m'], 1 - r['m'])
    # outcome classes: fav 3-0, fav 3-1/3-2, dog wins in 4-5, dog 3-0
    def cls(sc):
        a, b = sc if fav == 1 else sc[::-1]
        return 0 if (a, b) == (3, 0) else 1 if a == 3 else 3 if (a, b) == (0, 3) else 2
    d = D[band(pf)]; d['n'] += 1; d['act'][cls(r['sc'])] += 1
    for sc in scores(5):
        c = cls(sc); d['ind'][c] += pscore(r['m'], 0, 5, *sc); d['urn10'][c] += pscore(r['m'], 10, 5, *sc)
out['bo5_by_band'] = {b: dict(n=d['n'], classes=['fav 3-0', 'fav 3-1/3-2', 'dog 3-1/3-2', 'dog 3-0'],
    actual_pct=[round(100 * v / d['n'], 1) for v in d['act']], indep_pct=[round(100 * v / d['n'], 1) for v in d['ind']],
    urn10_pct=[round(100 * v / d['n'], 1) for v in d['urn10']]) for b, d in sorted(D.items())}
bo5 = [r for r in rows if r['bo'] == 5]
if bo5:
    out['bo5_length'] = dict(n=len(bo5), actual={n: sum(len(r['games']) == n for r in bo5) for n in (3, 4, 5)},
        indep={n: round(sum(sum(pscore(r['m'], 0, 5, *sc) for sc in scores(5) if sum(sc) == n) for r in bo5), 1) for n in (3, 4, 5)},
        urn10={n: round(sum(sum(pscore(r['m'], 10, 5, *sc) for sc in scores(5) if sum(sc) == n) for r in bo5), 1) for n in (3, 4, 5)})
(HERE / 'out_bo5_exact_msl.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
