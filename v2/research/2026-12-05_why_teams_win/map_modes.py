"""Round 40: map-mode specialists (2026-12-06).
Since 2025 Liquipedia lists a map mode per game (Broken Walls, Dangerous Grass, Expanding Rivers, Flying Cloud, later
also Healing Turtle, Revealing Wisps, Golden Turret; abbreviations normalised). Map p = pre-series own-league Elo map
probability (common.walk_map_probs), 4 MPL leagues + all events where available via series ids.
(1) Do favourites win more on some modes? Map accuracy and mean residual by mode.
(2) Team x mode trait: team's past residual on that mode minus its residual on all moded maps, shrunk (n+5),
    walk-forward by day; b fitted on maps before 2026-03-01, tested after. Series bootstrap.
"""
import collections, json, math, random, itertools, datetime as dt
from draft_features import SNAP, rd, HERE
from common import LEAGUES, events, walk_map_probs, ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
AB = {'ht': 'Healing Turtle', 'rw': 'Revealing Wisps', 'gt': 'Golden Turret', 'fc': 'Flying Cloud', 'er': 'Expanding Rivers',
      'dg': 'Dangerous Grass', 'bw': 'Broken Walls'}
mode = {}
for m in rd(SNAP / 'maps.csv'):
    if m['mapmode']: mode[(m['series_id'], int(m['game_number']))] = AB.get(m['mapmode'].strip().lower(), m['mapmode'].strip().title())
ev = events(); P = {}
for L in LEAGUES:
    for e, p in walk_map_probs(ev, L): P[e['sid']] = p
tr = collections.defaultdict(lambda: [0., 0])  # (team, mode) -> [resid sum, n]; (team, '*')
rows = []
for _, g in itertools.groupby([e for e in ev if e['sid'] in P], key=lambda e: e['day']):
    g = list(g); upd = []
    for e in g:
        p = P[e['sid']]; names = [t.split('|', 1)[1] for t in e['teams']]
        for k, x in enumerate(e['maps'], 1):
            md = mode.get((e['sid'], k))
            if not md: continue
            def trait(i):
                s, n = tr[(names[i], md)]; s0, n0 = tr[(names[i], '*')]
                return s / (n + 5) - s0 / (n0 + 5)
            rows.append(dict(sid=e['sid'], day=e['day'], md=md, o=lg(p), y=int(x == 1), x=trait(0) - trait(1)))
            for i in (0, 1):
                r = (x == i + 1) - (p if i == 0 else 1 - p)
                upd += [((names[i], md), r), ((names[i], '*'), r)]
    for k, r in upd: tr[k][0] += r; tr[k][1] += 1
out = dict(n_maps=len(rows), by_mode={})
G = collections.defaultdict(list)
for r in rows: G[r['md']].append(r)
for md, V in sorted(G.items()):
    out['by_mode'][md] = dict(n=len(V), fav_acc=round(sum((r['o'] > 0) == r['y'] for r in V) / len(V), 3),
                              fav_won_minus_pred=round(sum(((r['y'] if r['o'] > 0 else 1 - r['y']) - sg(abs(r['o']))) for r in V) / len(V), 3))
trn = [r for r in rows if r['day'] < '2026-03-01']; tst = [r for r in rows if r['day'] >= '2026-03-01']
b = 0.
for _ in range(25):
    gr = h = 0.
    for r in trn:
        q = sg(r['o'] + b * r['x']); gr += (r['y'] - q) * r['x']; h += q * (1 - q) * r['x'] ** 2
    b += gr / (h + 1e-9)
d = collections.defaultdict(list)
for r in tst: d[r['sid']].append(ll(sg(r['o'] + b * r['x']), r['y']) - ll(sg(r['o']), r['y']))
rng = random.Random(40); ids = list(d)
bs = sorted(sum(sum(d[s]) for s in c) / sum(len(d[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
out['trait'] = dict(n_train=len(trn), n_test=len(tst), b=round(b, 3), d_ll=round(sum(sum(v) for v in d.values()) / len(tst), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_map_modes.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
