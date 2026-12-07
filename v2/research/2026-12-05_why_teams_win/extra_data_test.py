"""Round 7: does the new data (MDL, Snapdragon/ESL, MCT, SEA Games/SIBOL, other MPL regions) improve predictions for
MPL PH/ID/MY/SG? (2026-12-05)

Same model family throughout (Kalman with player-seeded starts, round 1), same rolling-origin protocol as round 3
(settings for year Y chosen on Y-2..Y-1, 2019-26), same test series. Only what writes players' carried strength changes:
  A  core MPL ID/PH/MY/SG + internationals only (as before; refreshed snapshot)
  B  A + other MPL regions
  C  B + third-party, circuit and national events (preseason/off-season form)
  D  C + MDL development leagues, carried with an offset delta (MDL is weaker: a rookie from the MDL champion is not
     an MPL contender), delta in {0.3, 0.6, 1.0} chosen per year like the other settings
Tournament-block bootstrap vs A, Holm over 3."""
import collections, json, math, random
from common import HERE, LEAGUES, ll
import backtest as bt
from kalman_ml import Kalman, GRID
from load_all import load


class CarryKalman(Kalman):
    def __init__(self, carry_kinds=('domestic',), mdl_delta=None, **kw):
        super().__init__(**kw); self.kinds, self.delta = set(carry_kinds), mdl_delta

    def update(self, e):
        for i in (0, 1): self._init(e, i)
        a, b = e['teams']
        for w in e['maps']:
            p = 1 / (1 + math.exp(-(self.m[a] - self.m[b]))); h = p * (1 - p); S = h * h * (self.v[a] + self.v[b]) + h
            r = (w == 1) - p
            ka, kb = self.v[a] * h / S, self.v[b] * h / S
            self.m[a] += ka * r; self.m[b] -= kb * r
            self.v[a] -= self.v[a] ** 2 * h * h / S; self.v[b] -= self.v[b] ** 2 * h * h / S
        shift = None
        if e['kind'] in self.kinds: shift = 0.
        elif e['kind'] == 'development' and self.delta is not None: shift = -self.delta
        if shift is not None:
            for i in (0, 1):
                for p in e['players'][i]:
                    self.carry[p] = self.m[e['teams'][i]] + shift


def main():
    ev_all = load()
    core = {'MPL ID', 'MPL PH', 'MPL MY', 'MPL SG', 'International'}
    variants = {
        'A_core': ([e for e in ev_all if e['league'] in core], dict(carry_kinds=('domestic',))),
        'B_plus_other_mpl': ([e for e in ev_all if e['kind'] in ('domestic', 'international')], dict(carry_kinds=('domestic',))),
        'C_plus_offseason_events': ([e for e in ev_all if e['kind'] != 'development'], dict(carry_kinds=('domestic', 'third_party', 'circuit', 'national'))),
    }
    want = lambda e: e['league'] in LEAGUES
    years = [str(y) for y in range(2019, 2027)]
    preds = {}
    def rolling(ev, extra_grid):
        runs = [({**c, **x}, {r['sid']: r for r in bt.run(ev, CarryKalman(**c, **x), want)}) for c in GRID for x in extra_grid]
        out = {}
        for lg in LEAGUES:
            for Y in years:
                tune = [str(int(Y) - 2), str(int(Y) - 1)]
                best = None
                for cfg, rr in runs:
                    t = [r for r in rr.values() if r['league'] == lg and r['day'][:4] in tune]
                    if not t: continue
                    s = sum(ll(r['p'], r['y']) for r in t) / len(t)
                    if best is None or s < best[0]: best = (s, rr)
                if best:
                    out.update({s: r for s, r in best[1].items() if r['league'] == lg and r['day'][:4] == Y})
        return out
    for name, (ev, kw) in variants.items():
        preds[name] = rolling(ev, [kw]); print(name, len(preds[name]), flush=True)
    evD = ev_all
    preds['D_plus_mdl'] = rolling(evD, [dict(carry_kinds=('domestic', 'third_party', 'circuit', 'national'), mdl_delta=d) for d in (0.3, 0.6, 1.0)])
    ids = sorted(set.intersection(*[set(p) for p in preds.values()]))
    base = preds['A_core']; tour = {e['sid']: e['tournament'] for e in ev_all}
    res = {}
    for name, P in preds.items():
        R = [P[s] for s in ids]
        res[name] = dict(n=len(R), acc=round(sum((r['p'] > .5) == r['y'] for r in R) / len(R), 4), ll=round(sum(ll(r['p'], r['y']) for r in R) / len(R), 4),
                         by_league={lg: dict(acc=round(sum((P[s]['p'] > .5) == P[s]['y'] for s in ids if P[s]['league'] == lg) / max(1, sum(P[s]['league'] == lg for s in ids)), 4),
                                             ll=round(sum(ll(P[s]['p'], P[s]['y']) for s in ids if P[s]['league'] == lg) / max(1, sum(P[s]['league'] == lg for s in ids)), 4)) for lg in LEAGUES})
        if name == 'A_core': continue
        by_t = collections.defaultdict(list)
        for s in ids: by_t[tour[s]].append(ll(P[s]['p'], P[s]['y']) - ll(base[s]['p'], base[s]['y']))
        tours = sorted(by_t); rng = random.Random(1)
        bs = sorted(sum(sum(by_t[t]) for t in k) / sum(len(by_t[t]) for t in k) for k in ([rng.choice(tours) for _ in tours] for _ in range(2000)))
        res[name]['vs_A'] = dict(d_ll=round(sum(map(sum, by_t.values())) / len(ids), 4), ci95=[round(bs[49], 4), round(bs[1949], 4)],
                                 p=round(2 * min(sum(x >= 0 for x in bs), sum(x <= 0 for x in bs)) / 2000, 4))
    o = sorted([k for k in res if 'vs_A' in res[k]], key=lambda k: res[k]['vs_A']['p']); rm = 0
    for i, k in enumerate(o):
        rm = max(rm, min(1, (len(o) - i) * res[k]['vs_A']['p'])); res[k]['vs_A']['p_holm'] = round(rm, 4)
    # early-season subset (first third of each tournament)
    pos = collections.defaultdict(list)
    for e in ev_all:
        if e['league'] in LEAGUES: pos[e['tournament']].append(e['sid'])
    early = {s for t, ss in pos.items() for i, s in enumerate(ss) if 3 * i < len(ss)}
    res['early_season_acc'] = {n: round(sum((P[s]['p'] > .5) == P[s]['y'] for s in ids if s in early) / max(1, sum(s in early for s in ids)), 4) for n, P in preds.items()}
    res['early_season_ll'] = {n: round(sum(ll(P[s]['p'], P[s]['y']) for s in ids if s in early) / max(1, sum(s in early for s in ids)), 4) for n, P in preds.items()}
    (HERE / 'out_extra_data_test.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
