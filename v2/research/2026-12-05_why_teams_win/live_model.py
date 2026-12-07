"""Round 3c: live (in-series) prediction across all leagues (2026-12-05).
Uses the finding that maps are independent given true strength: after each finished map, update both teams'
strength (Kalman step on that map) and recompute the chance to win the series from the current score.
Settings per league from round 1 (chosen on 2021-22). Scored on 2023-26. Baselines: pre-series model, and
'the game-1 winner wins'."""
import collections, copy, itertools, json, math
from common import HERE, LEAGUES, events, ll
from kalman_ml import Kalman, sig

def win_from(p, need_a, need_b):
    """P(A wins) when A needs need_a more maps and B needs need_b, independent maps with prob p."""
    if need_a == 0: return 1.
    if need_b == 0: return 0.
    return p * win_from(p, need_a - 1, need_b) + (1 - p) * win_from(p, need_a, need_b - 1)


def main():
    ev = events(); cfg = json.loads((HERE / 'out_kalman_ml.json').read_text())
    out = {}
    for lg in LEAGUES:
        k = Kalman(**cfg[lg]['kalman_all_leagues']['settings'])
        agg = collections.defaultdict(lambda: [0, 0, 0.])
        for _, g in itertools.groupby(ev, key=lambda e: e['day']):
            g = list(g)
            for e in g:
                if e['league'] != lg or e['day'][:4] < '2023' or e['s1'] == e['s2'] or e['bo'] not in (3, 5, 7): continue
                need = e['bo'] // 2 + 1; y = e['s1'] > e['s2']
                kk = copy.copy(k); kk.m, kk.v = dict(k.m), dict(k.v)
                a, b = 0, 0
                for gi, w in enumerate(e['maps'][:-1]):
                    pm = kk.predict(e)
                    if gi == 0:
                        pre = win_from(pm, need, need); r = agg['pre_series']; r[0] += (pre > .5) == y; r[1] += 1; r[2] += ll(pre, y)
                    # Kalman step on this map
                    one = dict(e, maps=[w], kind='international')  # 'international' so carry is not written mid-series
                    kk.update(one)
                    a += w == 1; b += w == 2
                    p = win_from(kk.predict(e), need - a, need - b)
                    key = f'after_game_{gi + 1}_bo{e["bo"]}'
                    r = agg[key]; r[0] += (p > .5) == y if p != .5 else .5; r[1] += 1; r[2] += ll(p, y)
                    if gi == 0:
                        r = agg[f'game1_winner_rule_bo{e["bo"]}']; r[0] += (w == 1) == y; r[1] += 1
            for e in g: k.update(e)
        out[lg] = {key: dict(n=v[1], acc=round(v[0] / v[1], 3), **({'ll': round(v[2] / v[1], 4)} if v[2] else {})) for key, v in sorted(agg.items())}
        print(lg, json.dumps(out[lg]))
    (HERE / 'out_live_model.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
