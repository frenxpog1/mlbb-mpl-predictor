"""Round 92 (Frenx's hypothesis, 2026-12-06): PH teams under-perform at MSC and bounce back at the M-series; MSC winners
don't carry it to M. (1) PH vs non-PH series at each international: PH expected (pooled engine, frozen walk-forward,
same-day grouping) vs actual, by event type. (2) Each MSC champion and top PH team at the next M: expected vs actual.
(3) Down-weighting MSC results: Elo k (and offset k) multiplied by w for MSC series; series LL on M-series and on
everything else, for w in 0..1.5; tournament bootstrap for the M-series difference."""
import collections, itertools, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KW = dict(scope='pooled', k=32, regress=0.9, k_off=16)
class W(bt.Engine):
    def __init__(self, w, **kw): super().__init__(**kw); self.w = w
    def update(self, e):
        if e['tournament'].startswith('MSC'):
            k0, o0 = self.k, self.k_off; self.k, self.k_off = k0 * self.w, o0 * self.w; super().update(e); self.k, self.k_off = k0, o0
        else: super().update(e)
def run(ev, eng):
    rows = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                rows.append(dict(t=e['tournament'], day=e['day'], teams=e['teams'], homes=e['homes'], p=p, y=y, l=-math.log(p if y else 1 - p)))
        for e in g: eng.update(e)
    return rows
def main():
    ev = bt.load(); base = run(ev, bt.Engine(**KW))
    # (1) PH vs non-PH by event
    ph = collections.OrderedDict()
    for r in base:
        a, b = (h == 'MPL PH' for h in r['homes'])
        if a == b: continue
        exp = r['p'] if a else 1 - r['p']; won = r['y'] if a else 1 - r['y']
        x = ph.setdefault(r['t'], [0, 0., 0]); x[0] += 1; x[1] += exp; x[2] += won
    per_event = {t: dict(n=n, ph_expected=round(e / n, 3), ph_won=round(w / n, 3), gap=round((w - e) / n, 3)) for t, (n, e, w) in ph.items()}
    agg = {}
    for typ, sel in (('MSC', lambda t: t.startswith('MSC')), ('M-series', lambda t: t.startswith('M') and not t.startswith('MSC'))):
        for per, ps in (('all', lambda t: True), ('2022_26', lambda t: any(str(y) in t for y in range(2022, 2027)) or t.split()[0] in ('M4', 'M5', 'M6', 'M7'))):
            X = [(t, v) for t, v in ph.items() if sel(t) and ps(t)]; n = sum(v[0] for _, v in X)
            agg[f'{typ}_{per}'] = dict(events=len(X), n=n, ph_expected=round(sum(v[1] for _, v in X) / n, 3), ph_won=round(sum(v[2] for _, v in X) / n, 3))
    # (2) MSC champion and next M
    champs = {}
    for t in [t for t in ph if t.startswith('MSC')] + ['MSC/2018', 'MSC/2019']:
        S = [e for e in ev if e['tournament'] == t and e['maps'] and e['s1'] != e['s2']]
        if not S: continue
        d = max(e['day'] for e in S); fin = [e for e in S if e['day'] == d and e['bo'] == max(x['bo'] for x in S if x['day'] == d)][0]
        champs[t] = fin['teams'][0 if fin['s1'] > fin['s2'] else 1].split('|', 1)[1]
    order = list(dict.fromkeys(r['t'] for r in base)); nxt = {}
    for i, t in enumerate(order):
        if t.startswith('MSC'):
            for u in order[i + 1:]:
                if u.startswith('M') and not u.startswith('MSC'): nxt[t] = u; break
    carry = {}
    for t, c in champs.items():
        u = nxt.get(t)
        if not u: carry[t] = dict(champion=c, next_m=None); continue
        R = [r for r in base if r['t'] == u and any(x.split('|', 1)[1] == c or x.split('|', 1)[1].startswith(c.split()[0]) for x in r['teams'])]
        exp = won = 0.
        for r in R:
            i = 0 if (r['teams'][0].split('|', 1)[1] == c or r['teams'][0].split('|', 1)[1].startswith(c.split()[0])) else 1
            exp += r['p'] if i == 0 else 1 - r['p']; won += r['y'] if i == 0 else 1 - r['y']
        carry[t] = dict(champion=c, next_m=u, series=len(R), expected_wins=round(exp, 1), actual_wins=int(won))
    # (3) MSC weight
    WS = [0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]; res = {}; R0 = {w: run(ev, W(w, **KW)) for w in WS}
    isM = lambda t: t.startswith('M') and not t.startswith('MSC')
    for w in WS:
        M = [r['l'] for r in R0[w] if isM(r['t'])]; O = [r['l'] for r in R0[w] if not isM(r['t'])]
        M22 = [r['l'] for r in R0[w] if isM(r['t']) and r['day'] >= '2022']
        res[w] = dict(m_series_ll=round(sum(M) / len(M), 5), m_2022_26_ll=round(sum(M22) / len(M22), 5), other_intl_ll=round(sum(O) / len(O), 5),
                      m_acc=round(sum((r['p'] > .5) == r['y'] for r in R0[w] if isM(r['t'])) / len(M), 4))
    best = min(WS, key=lambda w: res[w]['m_series_ll'])
    A = [r for r in R0[1.0] if isM(r['t'])]; B = [r for r in R0[best] if isM(r['t'])]; by = collections.defaultdict(list)
    for i, r in enumerate(A): by[r['t']].append(i)
    d = [b['l'] - a['l'] for a, b in zip(A, B)]; T = sorted(by); rnd = random.Random(92)
    bs = sorted(sum(d[j] for t in ts for j in by[t]) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    out = dict(ph_by_event=per_event, ph_by_type=agg, msc_champion_next_m=carry, msc_weight=res, best_w_on_m=best,
               dLL_m_best_vs_1=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)], m_series_n=len(A))
    (H / 'out_msc_vs_m.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
