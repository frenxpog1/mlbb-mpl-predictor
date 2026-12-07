"""Round 30: does the loser of the previous map out-draft the winner on the next one? (2026-12-05)
Idea from coach interviews (Yeb vs MTB, MSC 2023: adjusting bans/picks game to game decides series). Using the frozen
draft weights (picks/draft_model.json: form 0.1627, counter 1.2989), draft edge = 0.1627*form + 1.2989*counter from the
previous map loser's view, for maps 2+ of a series (walk-forward features). Compared with map 1 edge of the team that
went on to lose map 1 (selection check: weaker teams may draft worse). By era (to 2022 / 2023+), tournament bootstrap.
Also: is the bounce-back (prev loser wins next map more than strength says) explained by the draft edge?
"""
import collections, json, random, statistics as stt
from draft_features import load_maps, walk, HERE
W = (0.1627, 1.2989)
maps = load_maps(); feat, _ = walk(maps)
by_s = collections.defaultdict(list)
for m in maps: by_s[m['sid']].append(m)
rows = []
for sid, ms in by_s.items():
    ms.sort(key=lambda m: m['g'])
    for prev, m in zip(ms, ms[1:]):
        if m['g'] != prev['g'] + 1: continue
        f = feat[(m['sid'], m['g'])]; e = W[0] * f[0] + W[1] * f[1]
        loser_is_1 = prev['y'] == 0
        rows.append(dict(sid=sid, yr=__import__('datetime').date.fromordinal(m['day']).year, g=m['g'], edge=e if loser_is_1 else -e,
                         won=m['y'] if loser_is_1 else 1 - m['y']))
    m1 = ms[0]
    if m1['g'] == 1:
        f = feat[(m1['sid'], 1)]; e = W[0] * f[0] + W[1] * f[1]
        rows.append(dict(sid=sid, yr=__import__('datetime').date.fromordinal(m1['day']).year, g=1, edge=-e if m1['y'] == 1 else e, won=0))
def boot(V):
    ids = list({r['sid'] for r in V}); by = collections.defaultdict(list)
    for r in V: by[r['sid']].append(r['edge'])
    rng = random.Random(30)
    bs = sorted(stt.mean([x for s in (rng.choice(ids) for _ in ids) for x in by[s]]) for _ in range(1000))
    return dict(n=len(V), mean_edge=round(stt.mean(r['edge'] for r in V), 4), ci95=[round(bs[25], 4), round(bs[975], 4)],
                pos_share=round(sum(r['edge'] > 0 for r in V) / len(V), 3))
out = {}
for era, keep in (('to2022', lambda y: y <= 2022), ('2023+', lambda y: y >= 2023)):
    V = [r for r in rows if keep(r['yr'])]
    nxt = [r for r in V if r['g'] >= 2]
    out[era] = dict(next_map_prev_loser=boot(nxt), map1_eventual_loser=boot([r for r in V if r['g'] == 1]),
                    prev_loser_won=round(stt.mean(r['won'] for r in nxt), 3),
                    won_when_edge_pos=round(stt.mean([r['won'] for r in nxt if r['edge'] > 0]), 3),
                    won_when_edge_neg=round(stt.mean([r['won'] for r in nxt if r['edge'] <= 0]), 3))
(HERE / 'out_loser_adapts.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# fair check: map-2 loser's edge on map 3 minus its edge on map 1 (map 1 drafted before the map-2 result)
D = collections.defaultdict(list)
for sid, ms in by_s.items():
    g = {m['g']: m for m in ms}
    if not all(k in g for k in (1, 2, 3)): continue
    e = lambda k: W[0] * feat[(sid, k)][0] + W[1] * feat[(sid, k)][1]
    s = 1 if g[2]['y'] == 0 else -1
    yr = __import__('datetime').date.fromordinal(g[1]['day']).year
    D['to2022' if yr <= 2022 else '2023+'].append((sid, s * (e(3) - e(1)), s * e(1), s * e(3)))
for era, V in D.items():
    rng = random.Random(30); bs = sorted(stt.mean(rng.choice(V)[1] for _ in V) for _ in range(1000))
    out[era]['map2_loser_edge_map3_minus_map1'] = dict(n=len(V), mean=round(stt.mean(v[1] for v in V), 4), ci95=[round(bs[25], 4), round(bs[975], 4)],
                                                     edge_map1=round(stt.mean(v[2] for v in V), 4), edge_map3=round(stt.mean(v[3] for v in V), 4))
(HERE / 'out_loser_adapts.json').write_text(json.dumps(out, indent=1)); print({k: v['map2_loser_edge_map3_minus_map1'] for k, v in out.items()})
