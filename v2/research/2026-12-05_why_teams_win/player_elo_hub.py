"""Round 235: player ratings from actual lineups, PH/MY/ID S17-18 (MLBBHub per-map players; credit: Data: MLBBHub
(mpl.mlbbhub.com)). Extends R154 (ID only, id-mpl.com). Player rating in logit units; map chance = sigmoid(mean of A's
five - mean of B's five); every player moves by k*(y-p) after each map; ratings regress by factor r at S18 start.
Pre-series: each team's previous lineup (no peeking at game 1), series chance from the map chance and the best-of.
(k, r) chosen on S17 maps (k) - r fixed grid scored on S18 is reported for all values (no selection on S18 beyond
showing the grid). Evaluated on S18 series vs the rolling ensemble and a 50/50 logit blend; series bootstrap CI."""
import collections, json, math, random
src = open(__file__.replace('player_elo_hub.py', 'lineup_hub.py')).read().split("if __name__ == '__subs__': raise SystemExit")[0]
g = {'__file__': __file__.replace('player_elo_hub.py', 'lineup_hub.py'), '__name__': 'lineup_hub_part'}; exec(compile(src, 'lineup_hub.py', 'exec'), g)
SR, L, HERE, norm = g['SR'], g['L'], g['HERE'], g['norm']
sys_ = __import__('sys'); sys_.path.insert(0, str(HERE.parents[1] / 'picks'))
from draft_helper import win_from
sg = lambda z: 1 / (1 + math.exp(-z)); lg = lambda p: math.log(p / (1 - p))
nll = lambda y, p: -math.log(min(max(p if y else 1 - p, 1e-9), 1))
SRo = sorted(SR, key=lambda x: (x['s']['date'] or '', x['s']['match_id']))

def run(k, r):
    rt = collections.defaultdict(float); last = {}; out = []; maps17 = []; cur = None
    for x in SRo:
        s = x['s']; sea = s['season']
        if sea != cur:
            if cur is not None:
                for p in rt: rt[p] *= r
            cur = sea
        tA, tB = (s['region'], norm(s['team_a'])), (s['region'], norm(s['team_b']))
        bo = x['bo']; need = bo // 2 + 1
        if sea == '18' and x['pre'] is not None and tA in last and tB in last and x['rows']:
            mp = sg(sum(rt[p] for p in last[tA]) / 5 - sum(rt[p] for p in last[tB]) / 5)
            ps = win_from(mp, need, need); ya = sum(r_['y'] for r_ in x['rows']); y = int(ya > len(x['rows']) - ya)
            out.append(dict(sid=s['match_id'], reg=s['region'], y=y, ens=x['pre'], player=ps,
                            blend=sg((lg(min(max(x['pre'], 1e-6), 1 - 1e-6)) + lg(min(max(ps, 1e-6), 1 - 1e-6))) / 2)))
        for row in x['rows']:
            A, B = row['lu'].get('A'), row['lu'].get('B')
            if not A or not B or len(A) != 5 or len(B) != 5: continue
            p = sg(sum(rt[q] for q in A) / 5 - sum(rt[q] for q in B) / 5)
            if sea == '17': maps17.append(nll(row['y'], p))
            for q in A: rt[q] += k * (row['y'] - p)
            for q in B: rt[q] -= k * (row['y'] - p)
            last[tA], last[tB] = A, B
    return out, (sum(maps17) / len(maps17) if maps17 else None)

grid_k = [0.05, 0.1, 0.2, 0.3, 0.5]
k17 = {k: run(k, 0.7)[1] for k in grid_k}; kbest = min(k17, key=k17.get)
def cmp(rows, a, b, n=2000):
    by = collections.defaultdict(list)
    for r_ in rows: by[r_['sid']].append(r_)
    ks = list(by); rnd = random.Random(5); ds = []
    for _ in range(n):
        rs = [r_ for kk in (rnd.choice(ks) for _ in ks) for r_ in by[kk]]
        ds.append(sum(nll(r_['y'], r_[b]) - nll(r_['y'], r_[a]) for r_ in rs) / len(rs))
    ds.sort(); d = sum(nll(r_['y'], r_[b]) - nll(r_['y'], r_[a]) for r_ in rows) / len(rows)
    return dict(diff=round(d, 4), ci=[round(ds[int(.025 * n)], 4), round(ds[int(.975 * n)], 4)])
res = dict(k_on_S17_map_ll={str(k): round(v, 4) for k, v in k17.items()}, k_chosen=kbest, by_r={})
for r in (0.5, 0.7, 0.9):
    rows, _ = run(kbest, r)
    res['by_r'][str(r)] = dict(n=len(rows), ll={m: round(sum(nll(x['y'], x[m]) for x in rows) / len(rows), 4) for m in ('ens', 'player', 'blend')},
                               acc={m: round(100 * sum((x[m] > .5) == x['y'] for x in rows) / len(rows), 1) for m in ('ens', 'player', 'blend')},
                               player_vs_ens=cmp(rows, 'ens', 'player'), blend_vs_ens=cmp(rows, 'ens', 'blend'),
                               by_region={rg: dict(n=sum(1 for x in rows if x['reg'] == rg), blend_vs_ens=cmp([x for x in rows if x['reg'] == rg], 'ens', 'blend')) for rg in ('ph', 'id', 'my')})
res['note'] = 'Negative diff = better than the ensemble. Only S17 history (MY S18 has no S17 in the hub data, so MY player ratings start cold). R154 (ID 2022-26): blend -0.0062 n.s.'
(HERE / 'out_player_elo_hub.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
