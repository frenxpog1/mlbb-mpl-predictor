"""Round 14: what is behind the draft signal? (2026-12-05)
(a) Patch meta. Is decayed hero form just "what is strong on this patch"? Extra features per map:
    patch_form : sum of logit(shrunk hero win rate since the current patch started), team1 minus team2
    buff_nerf  : picks buffed (+1) / nerfed (-1) in the current patch (csv_data/patches.csv), team1 minus team2
    Patch list ends 2026-05-13, so this test uses maps up to 2026-05-31 (test years 2023-26).
(b) Lanes. From 2023 Liquipedia lists picks in role order (exp, jungle, mid, gold, roam; ~90% of heroes in their
    usual slot, vs 20-55% before). lane = mean logit of same-slot hero-vs-hero rate (5 lane pairs) vs the 25-pair
    counter. Fitted on 2023+ maps only, tested on 2024-26.
Base and protocol as rounds 11-13 (rolling logistic; tournament-bootstrap CIs).
"""
import bisect, collections, csv, json, math, random
import datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, State, lg, Dec


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def rolling(X, f, years, first_train=0):
    res = []
    for yr in years:
        tr = [x for x in X if first_train <= x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr]))
        for x in te:
            p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x))))); res.append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
    return res


def compare(runs, ref):
    out = {}
    for name, rows in runs.items():
        o = dict(n=len(rows), ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
        if name != ref:
            by = collections.defaultdict(list)
            for a, b in zip(runs[ref], rows): by[a['t']].append(b['l'] - a['l'])
            rng = random.Random(14); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o[f'd_ll_vs_{ref}'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(runs[ref], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out[name] = o
    return out


def main():
    maps = load_maps()
    P = []
    for r in csv.DictReader(open(HERE.parents[2] / 'csv_data/patches.csv')):
        adj = {k.casefold(): v for k, v in json.loads(r['hero_adjustments'] or '{}').items()}
        P.append((dt.date.fromisoformat(r['release_timestamp'][:10]).toordinal(), adj))
    P.sort(key=lambda x: x[0]); pdays = [p[0] for p in P]
    st = State(); patch = {}; cur_patch = None; feat = {}; pending = []; cur = None
    for m in maps:
        d = m['day']
        if d != cur:
            for a, b, y, dd in pending:
                st.update(a, b, y, dd)
                for hs, w in ((a, y), (b, 1 - y)):
                    for h in hs:
                        x = patch.setdefault(h, [0, 0]); x[0] += w; x[1] += 1
            pending = []; cur = d
            i = bisect.bisect_right(pdays, d) - 1
            if i != cur_patch: cur_patch = i; patch = {}   # new patch: restart since-patch counts
        f = st.features(m['a'], m['b'], d)
        pf = lambda hs: sum(lg((patch.get(h, [0, 0])[0] + 5) / (patch.get(h, [0, 0])[1] + 10)) for h in hs)
        adj = P[cur_patch][1] if cur_patch is not None and cur_patch >= 0 else {}
        bn = lambda hs: sum({'buff': 1, 'nerf': -1}.get(adj.get(h, '').casefold(), 0) for h in hs)
        lane = sum(lg(st.pair_rate(x, z, d)[0]) for x, z in zip(m['a'], m['b'])) / 5
        feat[(m['sid'], m['g'])] = dict(form=f[0], counter=f[1], patch_form=pf(m['a']) - pf(m['b']), bn=bn(m['a']) - bn(m['b']), lane=lane, day=d)
        pending.append((m['a'], m['b'], m['y'], d))
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}; X = []
    with open(HERE / 'out_rolling_predictions.csv', newline='') as fh:
        for r in csv.DictReader(fh):
            e = ev[r['sid']]
            if e['bo'] not in (3, 5, 7): continue
            mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
            for i, w in enumerate(e['maps']):
                k = (r['sid'], i + 1)
                if k in feat: X.append(dict(year=int(r['year']), t=r['tournament'], y=int(w == 1), base=[mp, diff, side[k]], **feat[k]))
                diff += 1 if w == 1 else -1
    fc = lambda x: x['base'] + [x['form'], x['counter']]
    cut = dt.date(2026, 5, 31).toordinal()
    Xa = [x for x in X if x['day'] <= cut]
    a = compare({'form+counter': rolling(Xa, fc, range(2023, 2027)),
                 'patch form instead of decayed form': rolling(Xa, lambda x: x['base'] + [x['patch_form'], x['counter']], range(2023, 2027)),
                 '+patch form': rolling(Xa, lambda x: fc(x) + [x['patch_form']], range(2023, 2027)),
                 '+buff/nerf': rolling(Xa, lambda x: fc(x) + [x['bn']], range(2023, 2027))}, 'form+counter')
    b = compare({'form+counter': rolling(X, fc, range(2024, 2027), 2023),
                 'lane pairs instead of all pairs': rolling(X, lambda x: x['base'] + [x['form'], x['lane']], range(2024, 2027), 2023),
                 '+lane pairs': rolling(X, lambda x: fc(x) + [x['lane']], range(2024, 2027), 2023)}, 'form+counter')
    out = dict(patches=len(P), patch_test=a, lane_test=b)
    (HERE / 'out_draft_round14.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
