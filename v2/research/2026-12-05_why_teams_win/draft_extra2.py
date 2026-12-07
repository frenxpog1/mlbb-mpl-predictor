"""Round 47: push the extra-draft-data direction (2026-12-06). Pre-registered, all on core + extra maps:
  A weight : extra-layer maps count w (0.5, 1, 2) in hero form / counter statistics; w chosen on 2021-22 test years
  B rolecnt: hero-vs-hero counter rates shrunk toward the rate of their role pair (role = hero's most common pick slot so
             far, walk-forward) instead of toward 50%
  C slotform: hero form shrunk toward the hero's overall rate within its pick slot (hero, slot) when slot data exist
Same live map model (logit pre-series map p, score diff, team1 blue, form, counter), rolling fit, test 2023-26 on the
same 4-league maps. Compared with round 46 (core+extra, w=1). Series bootstrap; Holm over 3.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, Dec, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'


class WDec(Dec):
    def add(self, key, day, win, w=1.):
        a, g = self.get(key, day); self.v[key] = (a + w * win, g + w, day)


class St:
    def __init__(self, mode='base'):
        self.mode = mode; self.hero, self.pair, self.slot = WDec(90), WDec(365), WDec(90)
        self.rp = WDec(365); self.slotc = collections.defaultdict(collections.Counter)

    def role(self, h):
        c = self.slotc[h]; return c.most_common(1)[0][0] if c else -1

    def hrate(self, h, d, s):
        w, g = self.hero.get(h, d); base = (w + 5) / (g + 10)
        if self.mode == 'slotform':
            ws, gs = self.slot.get((h, s), d); return (ws + 5 * base) / (gs + 5)
        return base

    def prate(self, x, y, d):
        w, g = self.pair.get((x, y), d)
        if self.mode == 'rolecnt':
            rw, rg = self.rp.get((self.role(x), self.role(y)), d); prior = (rw + 10) / (rg + 20)
            return (w + 3 * prior) / (g + 3)
        return (w + 3) / (g + 6)

    def features(self, a, b, d):
        form = lambda hs: sum(lg(self.hrate(h, d, i)) for i, h in enumerate(hs))
        return [form(a) - form(b), sum(lg(self.prate(x, y, d)) for x in a for y in b) / 25]

    def update(self, a, b, y, d, w):
        for hs, win in ((a, y), (b, 1 - y)):
            for i, h in enumerate(hs):
                self.hero.add(h, d, win, w); self.slot.add((h, i), d, win, w); self.slotc[h][i] += w
        for x in a:
            for z in b:
                self.pair.add((x, z), d, y, w); self.pair.add((z, x), d, 1 - y, w)
                rx, rz = self.role(x), self.role(z)
                self.rp.add((rx, rz), d, y, w); self.rp.add((rz, rx), d, 1 - y, w)


def walk(maps, mode='base', w_extra=1.):
    st = St(mode); feat = {}; pend = []; cur = None
    for m in maps:
        if m['day'] != cur:
            for p in pend: st.update(*p)
            pend = []; cur = m['day']
        if not m.get('x'): feat[(m['sid'], m['g'])] = st.features(m['a'], m['b'], m['day'])
        pend.append((m['a'], m['b'], m['y'], m['day'], w_extra if m.get('x') else 1.))
    return feat


core = load_maps(); extra = load_maps(EXTRA)
for m in extra: m['x'] = True
allm = sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
def build(feat):
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat and sa < need and sb < need:
                X.append(dict(sid=r['sid'], year=int(r['year']), y=int(w == 1), z=[mp, sa - sb, side.get(k, 0)] + feat[k]))
            sa += w == 1; sb += w != 1
    return X
def roll(X, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        if not tr or not te: continue
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mean_ll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P)
V = {}
tune = {}
for w in (0.5, 1., 2.):
    X = build(walk(allm, 'base', w)); tune[w] = round(mean_ll(roll(X, (2021, 2022))), 5); V[f'w{w}'] = roll(X, range(2023, 2027))
wbest = min(tune, key=tune.get)
V['A_weight'] = V[f'w{wbest}']
V['B_rolecnt'] = roll(build(walk(allm, 'rolecnt')), range(2023, 2027))
V['C_slotform'] = roll(build(walk(allm, 'slotform')), range(2023, 2027))
base = V['w1.0']
def cmp(P):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(base, P): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(47); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); d = sum(sum(v) for v in by.values()) / n
    pval = sum(x >= 0 for x in bs) / len(bs) if d < 0 else 1.
    return dict(d_ll=round(d, 4), ci95=[round(bs[25], 4), round(bs[975], 4)], p_one_sided=round(pval, 3), acc=round(sum((p > .5) == y for _, p, y in P) / len(P), 4))
out = dict(tune_2021_22=tune, w_chosen=wbest, base_acc=round(sum((p > .5) == y for _, p, y in base) / len(base), 4),
           variants={k: cmp(V[k]) for k in ('A_weight', 'B_rolecnt', 'C_slotform')})
ps = sorted((v['p_one_sided'], k) for k, v in out['variants'].items()); m = 0
for i, (p, k) in enumerate(ps): m = max(m, min(1, (3 - i) * p)); out['variants'][k]['p_holm'] = round(m, 3)
(HERE / 'out_draft_extra2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
