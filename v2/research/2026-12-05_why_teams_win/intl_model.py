"""Round 24: a better international model for M8? (2026-12-05)
Base: pooled Elo with league offsets (research/2026-12-05_all_leagues; M8 model k32/regress0.9/k_off16, chosen on
pre-2022 internationals). Variants:
  dom_carry  : a new team's start rating comes only from players' DOMESTIC ratings (internationals don't overwrite
               carry; round 1 showed internationals overwriting carry hurt PH)
  off_shrink : after every international map, offsets shrink toward 0 by a factor (1 - s) (forget old region gaps)
Rolling origin on internationals: for test year Y (2022-26), settings with the best log loss on internationals of
Y-2..Y-1. Compared with the frozen M8 settings and with the rolling base grid. Tournament bootstrap; Holm.
"""
import collections, json, math, random
from common import HERE, events, ll
import backtest as bt


class Intl(bt.Engine):
    def __init__(self, dom_carry=False, s=0., **kw):
        super().__init__(scope='pooled', **kw); self.dom, self.s = dom_carry, s

    def update(self, e):
        a, b = e['teams']
        for w in e['maps']:
            res = (w == 1) - bt.expect(self.team(e, 0), self.team(e, 1))
            self.base[a] += self.k * res; self.base[b] -= self.k * res
            ha, hb = self.home[a], self.home[b]
            if e['kind'] == 'international' and self.k_off and ha != hb:
                self.off[ha] += self.k_off * res; self.off[hb] -= self.k_off * res
                if self.s:
                    for h in list(self.off): self.off[h] *= (1 - self.s)
        if self.dom and e['kind'] != 'domestic': return
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])


ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
want = lambda e: e['kind'] == 'international'
grid = [dict(k=k, regress=g, k_off=ko, dom_carry=dc, s=s) for k in (16, 32) for g in (0.7, 0.9) for ko in (8, 16, 32)
        for dc in (False, True) for s in (0., 0.002, 0.01)]
runs = [{r['sid']: r for r in bt.run(ev, Intl(**c), want)} for c in grid]
frozen = grid.index(dict(k=32, regress=0.9, k_off=16, dom_carry=False, s=0.))
def pick(year, allowed):
    tune = [str(year - 2), str(year - 1)]; best = None
    for i, rs in enumerate(runs):
        if not allowed(grid[i]): continue
        t = [r for r in rs.values() if r['day'][:4] in tune]
        if t:
            sc = sum(ll(r['p'], r['y']) for r in t) / len(t)
            if best is None or sc < best[0]: best = (sc, i)
    return best[1]
models = {'frozen M8 (k32 r0.9 off16)': lambda c: c == grid[frozen],
          'rolling base grid': lambda c: not c['dom_carry'] and c['s'] == 0,
          'rolling + domestic carry': lambda c: c['s'] == 0,
          'rolling + offset shrink': lambda c: not c['dom_carry'],
          'rolling all variants': lambda c: True}
rows = collections.defaultdict(dict); chosen = collections.defaultdict(list)
for year in range(2022, 2027):
    for name, allowed in models.items():
        i = pick(year, allowed); chosen[name].append(grid[i])
        for sid, r in runs[i].items():
            if r['day'][:4] == str(year): rows[name][sid] = dict(r, t=tour[sid], cross=r['homes'][0] != r['homes'][1])
ref = 'frozen M8 (k32 r0.9 off16)'; out = dict(models={}); pv = {}
for name, R in rows.items():
    V = list(R.values()); C = [r for r in V if r['cross']]
    o = dict(n=len(V), acc=round(sum((r['p'] > .5) == r['y'] for r in V) / len(V), 4), ll=round(sum(ll(r['p'], r['y']) for r in V) / len(V), 4),
             cross_region_acc=round(sum((r['p'] > .5) == r['y'] for r in C) / len(C), 4), chosen=chosen[name])
    if name != ref:
        by = collections.defaultdict(list)
        for sid, r in R.items(): by[r['t']].append(ll(r['p'], r['y']) - ll(rows[ref][sid]['p'], r['y']))
        rng = random.Random(24); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        o['d_ll'] = round(sum(sum(v) for v in by.values()) / len(V), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        pv[name] = 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / len(bs)
    out['models'][name] = o
for i, k in enumerate(sorted(pv, key=pv.get)): out['models'][k]['p_holm'] = round(min(1, pv[k] * (len(pv) - i)), 3)
(HERE / 'out_intl_model.json').write_text(json.dumps(out, indent=1))
for k, v in out['models'].items(): print(k, {x: v.get(x) for x in ('n', 'acc', 'll', 'cross_region_acc', 'd_ll', 'ci95', 'p_holm')})
