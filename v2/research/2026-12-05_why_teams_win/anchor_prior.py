"""Round 456: which prior inside the anchor? Frozen form (0.9 S4 + 0.1 prior series logit once both teams have >= 10
series); priors compared on late series, 2019-21 and 2022-26: (1) TP transfer-filled pooled engine at the team's first
series (A441), (2) plain pooled engine (no transfer fill), (3) same-name previous season: the TP engine's final rating of
the same team name in the previous edition of that league (else the TP prior), (4) TP prior with regress .7 (more
shrinkage of carried ratings), (5) own-league engine (scope league, k 32, regress .7) first rating. EB-Kalman and
two-season memory priors were not cheap to expose and are skipped."""
import collections, json, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'g456'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg, lg, bt, E, TP, load_moves, eng = g['V'], g['sg'], g['lg'], g['bt'], g['E'], g['TP'], g['load_moves'], g['eng']
def firsts(make):
    class Rec(make):
        def team(self, e, i):
            v = super().team(e, i); self.__dict__.setdefault('first', {}).setdefault(e['teams'][i], v); return v
    return Rec
MV = load_moves()
TPR = firsts(TP); e_tp7 = TPR(MV, scope='pooled', k=32, regress=0.7, k_off=16)
PL = firsts(bt.Engine); e_pl = PL(scope='pooled', k=32, regress=0.9, k_off=16)
OL = {}
for e in bt.load():
    if not e['maps']: continue
    for x in (e_tp7, e_pl): x.predict(e); x.update(e)
    L = e['league']
    if L not in OL: OL[L] = firsts(bt.Engine)(scope='league', league=L, k=32, regress=0.7)
    if OL[L].uses(e): OL[L].predict(e); OL[L].update(e)
# same-name previous edition: final TP rating of 'prevtournament|name'
tours = collections.defaultdict(list)
for e in bt.load(): tours[e['league']].append(e['tournament']) if e['tournament'] not in tours[e['league']] else None
prev = {}
for L, ts in tours.items():
    for a, b in zip(ts, ts[1:]): prev[b] = a
def p_prev(t):
    tour, name = t.split('|', 1); pt = prev.get(tour)
    k = f'{pt}|{name}' if pt else None
    return (eng.base[k] + eng.off[eng.home[k]]) if k in eng.base else eng.first[t]
def series_logit(ra, rb, bo): return lg(min(max(bt.series_p(bt.expect(ra, rb), max(bo, 1)), 1e-6), 1 - 1e-6))
P = {'tp_A441': lambda a, b, e: series_logit(eng.first[a], eng.first[b], e['bo']),
     'plain': lambda a, b, e: series_logit(e_pl.first[a], e_pl.first[b], e['bo']),
     'prev_season_final': lambda a, b, e: series_logit(p_prev(a), p_prev(b), e['bo']),
     'tp_regress_.7': lambda a, b, e: series_logit(e_tp7.first[a], e_tp7.first[b], e['bo']),
     'own_league': lambda a, b, e: series_logit(OL[e['league']].first.get(a, 0.), OL[e['league']].first.get(b, 0.), e['bo'])}
L_ = [r for r in V if r['n'] >= 10]
def boot(W, name, seed=456):
    by = collections.defaultdict(list)
    for r in W:
        e = E[r['sid']]; a, b = e['teams']; pr = P[name](a, b, e)
        by[r['t']].append(ll(sg(.9 * r['s4'] + .1 * pr), r['y']) - ll(sg(r['s4']), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = {name: {p: boot([r for r in L_ if f(r['yr'])], name) for p, f in (('2019_21', lambda y: y < '2022'), ('2022_26', lambda y: y >= '2022'))} for name in P}
(HERE / 'out_anchor_prior.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
