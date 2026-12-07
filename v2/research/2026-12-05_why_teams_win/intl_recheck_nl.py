"""Round 94: recheck international candidates with the round-93 name link (NL) as the base: sd noise (round 59),
in-event K split 32/16 and 48/8 (round 84), and calibration slope by stage (round 85). 2022-26, tournament bootstrap."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
import intl_combo as C
from intl_name_link import NL
from intl_k_in_event import KE
import backtest as bt
class NLKE(NL, KE):
    def __init__(self, kf, ki, **kw):
        KE.__init__(self, kf, ki, **kw); self.lastseen = {}; self.links = []
    def update(self, e):
        KE.update(self, e)
        for t in e['teams']: self.lastseen[t] = e['day']
def main():
    ev = bt.load(); kw = dict(scope='pooled', k=32, regress=0.9, k_off=16); SDS = (0, 50, 75, 100)
    V = {'nl': C.rows(ev, NL(**kw), SDS), 'nl_ke32_16': C.rows(ev, NLKE(32, 16, **kw), SDS), 'nl_ke48_8': C.rows(ev, NLKE(48, 8, **kw), SDS)}
    import math, random, collections
    L = lambda r, sd: -math.log(r['p'][sd] if r['y'] else 1 - r['p'][sd])
    base = [r for r in V['nl'] if r['year'] >= 2022]; idx = collections.defaultdict(list)
    for i, r in enumerate(base): idx[r['t']].append(i)
    ts = sorted(idx); rnd = random.Random(94); boots = [[j for t in (rnd.choice(ts) for _ in ts) for j in idx[t]] for _ in range(2000)]
    out = {}
    for v, R in V.items():
        tune = [r for r in R if r['year'] < 2022]; te = [r for r in R if r['year'] >= 2022]
        for sd in SDS:
            d = [L(a, sd) - L(b, 0) for a, b in zip(te, base)]; bs = sorted(sum(d[j] for j in ii) / len(ii) for ii in boots)
            out[f'{v}_sd{sd}'] = dict(tune_ll=round(sum(L(r, sd) for r in tune) / len(tune), 5), test_ll=round(sum(L(r, sd) for r in te) / len(te), 5),
                acc=round(sum((r['p'][sd] > .5) == r['y'] for r in te) / len(te), 4), dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                slope_group=C.slope([r for r in te if not r['ko']], sd), slope_ko=C.slope([r for r in te if r['ko']], sd))
    out['best_on_tune'] = min(out, key=lambda k: out[k]['tune_ll'])
    (H / 'out_intl_recheck_nl.json').write_text(json.dumps(out, indent=1))
    for k, v in out.items(): print(k, v)
if __name__ == '__main__': main()
