"""Round 85: combine in-event K split (round 84, KE) with series-odds rating noise sd (round 59). Same-day grouping
(predict all series of a day before updating). Test 2022-26 internationals vs default (k32 r0.9 off16, sd 0), tournament
bootstrap; calibration slope (logit of outcome on logit p) by stage group/Swiss vs knockout."""
import collections, itertools, json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from intl_k_in_event import KE  # noqa: E402
from series_uncertainty import sp  # noqa: E402
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
def rows(ev, eng, sds):
    out = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
                d = eng.team(e, 0) - eng.team(e, 1); bo = max(e['bo'], 1)
                out.append(dict(year=int(e['day'][:4]), t=e['tournament'], ko=any(k in e['sid'] for k in KO), y=int(e['s1'] > e['s2']),
                                p={sd: min(max(sp(d, bo, sd), 1e-6), 1 - 1e-6) for sd in sds}))
        for e in g: eng.update(e)
    return out
def slope(R, sd):
    z = np.array([math.log(r['p'][sd] / (1 - r['p'][sd])) for r in R]); y = np.array([r['y'] for r in R], float); b = 1.0
    for _ in range(30):
        p = 1 / (1 + np.exp(-b * z)); b -= ((p - y) @ z) / ((p * (1 - p) * z) @ z)
    return round(float(b), 3)
def main():
    ev = bt.load(); SDS = (0, 50, 75, 100); kw = dict(scope='pooled', k=32, regress=0.9, k_off=16)
    variants = {'default': rows(ev, bt.Engine(**kw), SDS), 'ke32_16': rows(ev, KE(32, 16, **kw), SDS), 'ke48_8': rows(ev, KE(48, 8, **kw), SDS)}
    L = lambda r, sd: -math.log(r['p'][sd] if r['y'] else 1 - r['p'][sd])
    base = [r for r in variants['default'] if r['year'] >= 2022]; idx = collections.defaultdict(list)
    for i, r in enumerate(base): idx[r['t']].append(i)
    ts = sorted(idx); rnd = random.Random(1); boots = [[j for t in (rnd.choice(ts) for _ in ts) for j in idx[t]] for _ in range(2000)]
    out = {}
    for v, R in variants.items():
        tune = [r for r in R if r['year'] < 2022]; te = [r for r in R if r['year'] >= 2022]
        for sd in SDS:
            d = [L(a, sd) - L(b, 0) for a, b in zip(te, base)]; bs = sorted(sum(d[j] for j in ii) / len(ii) for ii in boots)
            out[f'{v}_sd{sd}'] = dict(tune_ll=round(sum(L(r, sd) for r in tune) / len(tune), 5), test_ll=round(sum(L(r, sd) for r in te) / len(te), 5),
                acc=round(sum((r['p'][sd] > .5) == r['y'] for r in te) / len(te), 4), dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                slope_group=slope([r for r in te if not r['ko']], sd), slope_ko=slope([r for r in te if r['ko']], sd))
    out['best_on_tune'] = min((k for k in out), key=lambda k: out[k]['tune_ll'])
    (H / 'out_intl_combo.json').write_text(json.dumps(out, indent=1))
    for k, v in out.items(): print(k, v)
if __name__ == '__main__': main()
