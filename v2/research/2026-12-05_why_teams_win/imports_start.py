"""Round 68: cross-league imports at season start. Own-league Elo per MPL (all_leagues settings) for p; a pooled
international engine run alongside supplies each player's last home league and league offsets known at the time.
For a team's first 5 series of a season: imports = listed players whose last team was in another league.
x = sum over imports of (offset[source] - offset[home]) / 100 (stronger-league imports positive); also n_imports.
Offset-logistic: logit(p) + w * (x_a - x_b), w fitted on years before each test year (2023-26)."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
def main():
    ev = bt.load(); pool = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16)
    own = {lg: bt.Engine(scope='league', league=lg, **s) for lg, s in SET.items()}
    seen = collections.Counter(); rows = []
    for e in ev:
        lg = e['league']
        if lg in own and e['kind'] == 'domestic' and e['s1'] != e['s2'] and e['maps']:
            n = min(seen[e['teams'][0]], seen[e['teams'][1]])
            if n < 5:
                p = min(max(bt.series_p(own[lg].predict(e), max(e['bo'], 1)), 1e-4), 1 - 1e-4); xs = []; ns = []
                for i in (0, 1):
                    imp = [pl for pl in e['players'][i] if pl in pool.carry and pool.carry[pl][1] != lg]
                    xs.append(sum(pool.off[pool.carry[pl][1]] - pool.off[lg] for pl in imp) / 100); ns.append(len(imp))
                rows.append(dict(t=e['tournament'], year=e['day'][:4], y=int(e['s1'] > e['s2']), z=math.log(p / (1 - p)), x=xs[0] - xs[1], ni=ns[0] - ns[1], any=sum(ns) > 0))
            for t in e['teams']: seen[t] += 1
        for eng in own.values(): eng.update(e)
        pool.update(e)
    def nll(R, w, key):
        s = 0
        for r in R:
            q = 1 / (1 + math.exp(-(r['z'] + w * r[key]))); q = min(max(q, 1e-9), 1 - 1e-9); s -= r['y'] * math.log(q) + (1 - r['y']) * math.log(1 - q)
        return s
    W = [x / 20 for x in range(-20, 21)]; out = dict(n_rows=len(rows), share_with_imports=round(sum(r['any'] for r in rows) / len(rows), 3),
                                                       n_rows_by_year=dict(collections.Counter(r['year'] for r in rows)))
    for key in ('x', 'ni'):
        test = []; chosen = {}
        for yr in ('2023', '2024', '2025', '2026'):
            tr = [r for r in rows if r['year'] < yr]; w = min(W, key=lambda w: nll(tr, w, key)); chosen[yr] = w
            test += [(r, w) for r in rows if r['year'] == yr]
        by = collections.defaultdict(list)
        for r, w in test: by[r['t']].append(nll([r], w, key) - nll([r], 0, key))
        T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(11); bs = []
        for _ in range(2000):
            xx = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(xx) / len(xx))
        bs.sort(); out[key] = dict(chosen=chosen, n=len(test), d_ll=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)],
                                   full_sample_w=min(W, key=lambda w: nll(rows, w, key)))
    (H / 'out_imports_start.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
