"""Round 64: where does the international overconfidence sit? 2022-26 internationals, pooled intl Elo (k32/r0.9/
off16). Calibration by Bo, stage, favourite size; map-level calibration (each map vs pre-series map p); and a
dependence check: series p from maps with logit scaled by c only at the series step (c tuned pre-2022)."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
def cal(pairs):
    if not pairs: return None
    f = [(max(p, 1 - p), (p > .5) == y) for p, y in pairs]
    return dict(n=len(f), fav_p=round(sum(a for a, _ in f) / len(f), 3), fav_win=round(sum(b for _, b in f) / len(f), 3))
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); S = []; M = []
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            pm = eng.predict(e); bo = max(e['bo'], 1)
            S.append(dict(year=e['day'][:4], t=e['tournament'], bo=bo, ko=any(k in e['sid'] for k in KO), pm=pm, y=int(e['s1'] > e['s2']),
                          cross=e['homes'][0] != e['homes'][1]))
            for i, w in enumerate(e['maps']): M.append(dict(year=e['day'][:4], p=pm, y=int(w == 1), idx=i))
        eng.update(e)
    T = [r for r in S if r['year'] >= '2022']; TM = [m for m in M if m['year'] >= '2022']
    sp = lambda r, c=1.: bt.series_p(1 / (1 + math.exp(-c * math.log(r['pm'] / (1 - r['pm'])))), r['bo'])
    out = dict(series_all=cal([(sp(r), r['y']) for r in T]),
               by_bo={b: cal([(sp(r), r['y']) for r in T if r['bo'] == b]) for b in (1, 3, 5, 7)},
               by_stage={k: cal([(sp(r), r['y']) for r in T if r['ko'] == v]) for k, v in (('group_swiss', False), ('knockout', True))},
               maps_all=cal([(m['p'], m['y']) for m in TM]),
               maps_by_index={i: cal([(m['p'], m['y']) for m in TM if m['idx'] == i]) for i in range(5)})
    bins = [(.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)]
    out['series_by_fav_size'] = {f'{a:.1f}-{b:.1f}': cal([(sp(r), r['y']) for r in T if a <= max(sp(r), 1 - sp(r)) < b]) for a, b in bins}
    out['maps_by_fav_size'] = {f'{a:.1f}-{b:.1f}': cal([(m['p'], m['y']) for m in TM if a <= max(m['p'], 1 - m['p']) < b]) for a, b in bins}
    # map-level slope (logistic recalibration of map logit), fitted pre-2022 and on 2022-26 (descriptive)
    def slope(R):
        best = None
        for c in [x / 20 for x in range(8, 31)]:
            ll = sum(-(m['y'] * math.log(1 / (1 + math.exp(-c * math.log(m['p'] / (1 - m['p']))))) + (1 - m['y']) * math.log(1 - 1 / (1 + math.exp(-c * math.log(m['p'] / (1 - m['p'])))))) for m in R)
            if best is None or ll < best[1]: best = (c, ll)
        return best[0]
    out['map_slope_pre2022'] = slope([m for m in M if m['year'] < '2022']); out['map_slope_2022_26'] = slope(TM)
    nll = lambda r, c: -(r['y'] * math.log(sp(r, c)) + (1 - r['y']) * math.log(1 - sp(r, c)))
    tune = [r for r in S if r['year'] < '2022']; C = [x / 20 for x in range(12, 25)]
    c = min(C, key=lambda c: sum(nll(r, c) for r in tune)); out['series_c_pre2022'] = c
    by = collections.defaultdict(list)
    for r in T: by[r['t']].append(nll(r, c) - nll(r, 1.))
    Ts = sorted(by); obs = sum(sum(v) for v in by.values()) / len(T); rng = random.Random(8); bs = []
    for _ in range(2000):
        x = [v for t in (rng.choice(Ts) for _ in Ts) for v in by[t]]; bs.append(sum(x) / len(x))
    bs.sort(); out['series_c_test'] = dict(d_ll=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)])
    (H / 'out_intl_calibration_where.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
